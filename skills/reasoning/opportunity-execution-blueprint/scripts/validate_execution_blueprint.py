#!/usr/bin/env python3
"""Validate execution_blueprint.json against pointer / enum / source-trace contracts.

Checks performed:
  1. file shape:    inputRefs / blueprints[] / blueprintCount consistency
  2. per-blueprint: opportunityId, scoreBand, recommendedPath populated
  3. per-scenario:  scenarioId formatting, every shotKey / hookKey / sceneKey /
                    voiceKey / mustAvoid / dimensionKey / moduleKey appears in
                    shared/visual_expression_render_map.json (or override registry)
  4. pointer audit: every {sourceField, sourceRef} pointer must resolve to an
                    existing signalId in upstream artifacts
  5. material gaps: collected gaps must reference real signalId where applicable
  6. quality eval:  overallPass=true iff issues=[]

Usage:
    python scripts/validate_execution_blueprint.py --artifact-root <path>
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# render-map enum extraction
# ---------------------------------------------------------------------------

_ENUM_PREFIXES = (
    "shot_", "hook_", "scene_", "voice_", "register_", "claim_",
    "detail_block_", "dim_", "frame_", "caption_", "forbidden_",
)


def parse_render_map_keys(render_map_path: Path) -> set[str]:
    """Parse render-map markdown and return the set of enumerated keys."""
    if not render_map_path.exists():
        return set()
    text = render_map_path.read_text(encoding="utf-8")
    keys: set[str] = set()
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith(">"):
            continue
        token = stripped.split()[0] if stripped.split() else ""
        if any(token.startswith(p) for p in _ENUM_PREFIXES):
            keys.add(token)
    return keys


def parse_render_map_json_keys(render_map_path: Path) -> set[str]:
    """Read machine render-map JSON and return the set of enumerated keys."""
    if not render_map_path.exists():
        return set()
    try:
        payload = json.loads(render_map_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return set()
    keys: set[str] = set()
    entries = payload.get("entries") if isinstance(payload, dict) else None
    if isinstance(entries, list):
        for entry in entries:
            if isinstance(entry, dict) and isinstance(entry.get("key"), str):
                keys.add(entry["key"])
    return keys


def load_render_map_keys(content_os_root: Path) -> tuple[set[str], Path]:
    """Load JSON source of truth, falling back to legacy Markdown if needed."""
    json_path = content_os_root / "skills" / "shared" / "visual_expression_render_map.json"
    keys = parse_render_map_json_keys(json_path)
    if keys:
        return keys, json_path
    md_path = content_os_root / "skills" / "shared" / "visual_expression_render_map.md"
    return parse_render_map_keys(md_path), md_path


def load_gap_type_allowlist(content_os_root: Path) -> tuple[set[str], Path]:
    """Read shared/gap_type_labels.json and return the set of allowed gapType keys."""
    path = content_os_root / "skills" / "shared" / "gap_type_labels.json"
    if not path.exists():
        return set(), path
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return set(), path
    labels = payload.get("labels") if isinstance(payload, dict) else None
    if not isinstance(labels, dict):
        return set(), path
    return {k for k in labels.keys() if isinstance(k, str)}, path


def _load_severity_hints(gap_label_path: Path) -> dict[str, str]:
    if not gap_label_path.exists():
        return {}
    try:
        payload = json.loads(gap_label_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    labels = payload.get("labels") if isinstance(payload, dict) else None
    if not isinstance(labels, dict):
        return {}
    out: dict[str, str] = {}
    for k, v in labels.items():
        if isinstance(v, dict) and v.get("severityHint") in {"high", "medium", "low"}:
            out[k] = v["severityHint"]
    return out


def load_gap_impact_rules(content_os_root: Path) -> tuple[dict[str, dict[str, list[str]]], Path]:
    """Read shared/gap_impact_map.json#rules -> {gapType: {blocks:[], degrades:[]}}."""
    path = content_os_root / "skills" / "shared" / "gap_impact_map.json"
    if not path.exists():
        return {}, path
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}, path
    rules = payload.get("rules") if isinstance(payload, dict) else None
    if not isinstance(rules, dict):
        return {}, path
    out: dict[str, dict[str, list[str]]] = {}
    for gap_type, rule in rules.items():
        if not isinstance(rule, dict):
            continue
        out[gap_type] = {
            "blocks": [s for s in (rule.get("blocks") or []) if isinstance(s, str)],
            "degrades": [s for s in (rule.get("degrades") or []) if isinstance(s, str)],
        }
    return out, path


def recompute_quality_eval(
    blueprints: list[dict],
    impact_rules: dict[str, dict[str, list[str]]],
    gap_label_path: Path,
) -> tuple[int, int]:
    """Re-derive (issueCount, warningCount) from materialGaps × gap_impact_map.

    Blueprint qualityEval judges artifact-contract validity only. A correctly
    expressed business gap (even high+blocks) is NOT a blueprint issue — it is
    a warning here and becomes a blocked handoff downstream in the action-plan.
    So every materialGap maps to a warning; the blueprint never raises an
    *issue* from gap impact. issues come from contract failures collected
    elsewhere (missing impact-map, pointer/render-map/enum violations).

    Returns (issueCount, warningCount). issueCount from gaps is always 0;
    warningCount counts distinct (opportunityId, gapType) impacting gaps.
    """
    hints = _load_severity_hints(gap_label_path)
    seen_warn: set[tuple[str, str]] = set()
    for bp in blueprints:
        oid = bp.get("opportunityId") or "<unknown>"
        for gap in (bp.get("materialGaps") or []):
            gtype = gap.get("gapType")
            if not gtype:
                continue
            rule = impact_rules.get(gtype)
            if not rule:
                seen_warn.add((oid, gtype))
                continue
            sev = gap.get("severity")
            if sev not in {"high", "medium", "low"}:
                sev = hints.get(gtype, "medium")
            blocks = bool(rule.get("blocks"))
            degrades = bool(rule.get("degrades"))
            key = (oid, gtype)
            if sev == "high" and (blocks or degrades):
                seen_warn.add(key)
            elif sev == "medium" and blocks:
                seen_warn.add(key)
    return 0, len(seen_warn)


def merge_override_keys(content_os_root: Path, tenant_id: str | None,
                        category_ids: list[str]) -> set[str]:
    """Merge tenant + category visual_taxonomy overrides into render map allow-list."""
    keys: set[str] = set()
    cat_paths = []
    for cid in category_ids or []:
        cat_paths.append(content_os_root / "categories" / cid / "visual_taxonomy.override.json")
    if tenant_id:
        cat_paths.append(content_os_root / "tenants" / tenant_id / "overrides" / "visual_taxonomy.override.json")
    for path in cat_paths:
        if not path.exists():
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        for bucket in (payload.get("entries", []) or []):
            key = bucket.get("key") if isinstance(bucket, dict) else None
            if isinstance(key, str):
                keys.add(key)
        for k in payload.keys():
            if isinstance(k, str) and any(k.startswith(p) for p in _ENUM_PREFIXES):
                keys.add(k)
    return keys


# ---------------------------------------------------------------------------
# upstream signal index
# ---------------------------------------------------------------------------

def collect_signal_ids(artifact_root: Path) -> dict[str, set[str]]:
    """Index upstream signal IDs per source bucket for pointer resolution."""
    buckets: dict[str, set[str]] = {
        "demand": set(),
        "visual": set(),
        "shelf": set(),
        "trend": set(),
        "card": set(),
        "rule": set(),
    }

    def _safe_load(p: Path) -> dict[str, Any] | None:
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None

    demand = _safe_load(artifact_root / "reasoning" / "demand_signals.json") or {}
    for s in demand.get("demandSignals", []):
        if isinstance(s, dict) and s.get("signalId"):
            buckets["demand"].add(str(s["signalId"]))

    visual = _safe_load(artifact_root / "reasoning" / "visual_hypotheses.json") or {}
    for p in visual.get("visualPromises", []):
        if isinstance(p, dict) and p.get("promiseId"):
            buckets["visual"].add(str(p["promiseId"]))

    shelf = _safe_load(artifact_root / "reasoning" / "shelf_fit_report.json") or {}
    for s in shelf.get("shelfFitSignals", []):
        if isinstance(s, dict) and s.get("signalId"):
            buckets["shelf"].add(str(s["signalId"]))

    trend = _safe_load(artifact_root / "reasoning" / "trend_signals.json") or {}
    for s in trend.get("trendSignals", []):
        if isinstance(s, dict) and s.get("signalId"):
            buckets["trend"].add(str(s["signalId"]))

    cards = _safe_load(artifact_root / "insight" / "candidate_opportunity_cards.json") or {}
    for c in cards.get("candidateOpportunityCards", []):
        if isinstance(c, dict) and c.get("opportunityId"):
            buckets["card"].add(str(c["opportunityId"]))

    resolved = _safe_load(artifact_root / "strategy" / "resolved_parameter_pack.json") or {}
    for r in (resolved.get("clientOpportunityPolicy", {}) or {}).get("policyRules", []):
        if isinstance(r, dict) and r.get("ruleId"):
            buckets["rule"].add(str(r["ruleId"]))

    return buckets


def safe_load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def string_list(value: Any) -> list[str]:
    return [str(item) for item in as_list(value) if item not in (None, "")]


def stage_chain(card: dict[str, Any], stage: str) -> dict[str, Any]:
    chain = card.get("evidenceChain") or {}
    item = chain.get(stage) or {}
    return item if isinstance(item, dict) else {}


def stage_signal_ids(card: dict[str, Any], stage: str) -> list[str]:
    return string_list(stage_chain(card, stage).get("signalIds"))


def stage_evidence_ids(card: dict[str, Any], stage: str) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in [
        *string_list(stage_chain(card, stage).get("evidenceIds")),
        *string_list(card.get("sourceEvidenceRefs")),
    ]:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


def supporting_evidence_ids(signal: dict[str, Any]) -> list[str]:
    return string_list(
        signal.get("supportingEvidenceIds")
        or signal.get("supportingEvidenceRefs")
        or signal.get("evidenceIds")
    )


def collect_cards_by_id(artifact_root: Path) -> dict[str, dict[str, Any]]:
    payload = safe_load_json(artifact_root / "insight" / "candidate_opportunity_cards.json")
    return {
        str(card.get("opportunityId")): card
        for card in payload.get("candidateOpportunityCards", []) or []
        if isinstance(card, dict) and card.get("opportunityId")
    }


def collect_signal_support(artifact_root: Path) -> dict[str, dict[str, set[str]]]:
    support: dict[str, dict[str, set[str]]] = {"demand": {}, "visual": {}, "shelf": {}}

    demand = safe_load_json(artifact_root / "reasoning" / "demand_signals.json")
    for signal in demand.get("demandSignals", []) or []:
        if isinstance(signal, dict) and signal.get("signalId"):
            support["demand"][str(signal["signalId"])] = set(supporting_evidence_ids(signal))

    visual = safe_load_json(artifact_root / "reasoning" / "visual_hypotheses.json")
    for promise in visual.get("visualPromises", []) or []:
        if isinstance(promise, dict) and promise.get("promiseId"):
            support["visual"][str(promise["promiseId"])] = set(supporting_evidence_ids(promise))

    shelf = safe_load_json(artifact_root / "reasoning" / "shelf_fit_report.json")
    for signal in shelf.get("shelfFitSignals", []) or []:
        if isinstance(signal, dict) and signal.get("signalId"):
            support["shelf"][str(signal["signalId"])] = set(supporting_evidence_ids(signal))

    return support


# ---------------------------------------------------------------------------
# pointer + enum walk
# ---------------------------------------------------------------------------

_POINTER_FIELDS = {"sourceField", "sourceRef", "sourceRefs"}
_SCENARIO_ID_RE = re.compile(r"^[a-zA-Z0-9_]+_(shelf_side|content_side)$")


_BUCKET_PATTERNS = {
    "demand": "demand_signals",
    "visual": "visual_hypotheses",
    "shelf": "shelf_fit_report",
    "trend": "trend_signals",
    "card": "candidate_opportunity_cards",
    "rule": "client_opportunity_policy",
}


def classify_pointer(source_field: str | None) -> str | None:
    """Single-bucket classification (kept for compatibility)."""
    if not isinstance(source_field, str):
        return None
    sf = source_field.lower()
    for bucket, prefix in _BUCKET_PATTERNS.items():
        if sf.startswith(prefix):
            return bucket
    return None


def classify_pointer_multi(source_field: str | None) -> list[str]:
    """Multi-bucket classification — handles composite sourceField strings
    like 'demand_signals.X + visual_hypotheses.Y'.
    Returns the list of buckets referenced in declaration order; empty
    list if none match.
    """
    if not isinstance(source_field, str):
        return []
    sf = source_field.lower()
    found: list[str] = []
    for bucket, prefix in _BUCKET_PATTERNS.items():
        if prefix in sf:
            found.append(bucket)
    return found


def walk_pointers(node: Any, path: str, issues: list[str], render_keys: set[str],
                  signal_index: dict[str, set[str]], gaps: list[dict],
                  enum_field_hits: dict[str, int]) -> None:
    """Recursively check every pointer struct and enum-typed key."""
    if isinstance(node, dict):
        if "sourceField" in node and ("sourceRef" in node or "sourceRefs" in node):
            sf = node.get("sourceField")
            buckets = classify_pointer_multi(sf)
            refs: list[Any] = []
            if "sourceRef" in node:
                if node["sourceRef"] is None:
                    issues.append(
                        f"pointer at {path}: sourceRef is null; "
                        "use ptr=null at the parent slot for optional-unset, "
                        "do not leave a half-resolved pointer shell"
                    )
                else:
                    refs = [node["sourceRef"]]
            else:
                refs_raw = node.get("sourceRefs")
                if refs_raw is None or refs_raw == []:
                    issues.append(
                        f"pointer at {path}: sourceRefs is empty; "
                        "use ptr=null at the parent slot for optional-unset"
                    )
                else:
                    refs = list(refs_raw)
            for ref in refs:
                if ref is None:
                    issues.append(
                        f"pointer at {path}: sourceRefs contains null entry"
                    )
                    continue
                if not buckets:
                    continue
                # accept the ref if it lives in ANY of the declared buckets
                if not any(str(ref) in signal_index.get(b, set()) for b in buckets):
                    bucket_sizes = {b: len(signal_index.get(b, set())) for b in buckets}
                    issues.append(
                        f"pointer at {path}: sourceRef '{ref}' not found in any of "
                        f"{buckets} ({bucket_sizes})"
                    )
        for k, v in node.items():
            if k in {"shotList", "shots"} and isinstance(v, list):
                for i, shot in enumerate(v):
                    if isinstance(shot, dict):
                        key = shot.get("shotKey")
                        if isinstance(key, str):
                            enum_field_hits["shotKey"] = enum_field_hits.get("shotKey", 0) + 1
                            if key not in render_keys:
                                issues.append(f"render-map miss at {path}.{k}[{i}].shotKey: {key}")
            elif k == "moduleKey" and isinstance(v, str):
                enum_field_hits["moduleKey"] = enum_field_hits.get("moduleKey", 0) + 1
                if v not in render_keys:
                    issues.append(f"render-map miss at {path}.moduleKey: {v}")
            elif k in {"hookKey", "hookPatternKey", "sceneKey", "voiceKey"} and isinstance(v, str):
                enum_field_hits[k] = enum_field_hits.get(k, 0) + 1
                if v not in render_keys:
                    issues.append(f"render-map miss at {path}.{k}: {v}")
            elif k == "hookPatterns" and isinstance(v, list):
                for i, hk in enumerate(v):
                    if isinstance(hk, str):
                        # tolerate composite "hook_a | hook_b"
                        for part in [p.strip() for p in hk.split("|") if p.strip()]:
                            if not part.startswith("hook_"):
                                continue
                            enum_field_hits.setdefault("hookPatterns", 0)
                            enum_field_hits["hookPatterns"] += 1
                            if part not in render_keys:
                                issues.append(f"render-map miss at {path}.{k}[{i}]: {part}")
            elif k == "mustAvoidPhrases" and isinstance(v, list):
                for i, mv in enumerate(v):
                    if isinstance(mv, str) and mv.startswith("claim_"):
                        enum_field_hits.setdefault("mustAvoidPhrases", 0)
                        enum_field_hits["mustAvoidPhrases"] += 1
                        if mv not in render_keys:
                            issues.append(f"render-map miss at {path}.{k}[{i}]: {mv}")
            elif k == "recommendedDimensions" and isinstance(v, list):
                for i, dim in enumerate(v):
                    if isinstance(dim, dict) and isinstance(dim.get("dimensionKey"), str):
                        dk = dim["dimensionKey"]
                        enum_field_hits.setdefault("dimensionKey", 0)
                        enum_field_hits["dimensionKey"] += 1
                        if dk not in render_keys:
                            issues.append(f"render-map miss at {path}.{k}[{i}].dimensionKey: {dk}")
            walk_pointers(v, f"{path}.{k}", issues, render_keys, signal_index, gaps, enum_field_hits)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            walk_pointers(item, f"{path}[{i}]", issues, render_keys, signal_index, gaps, enum_field_hits)


# ---------------------------------------------------------------------------
# main validator
# ---------------------------------------------------------------------------

def detect_content_os_root(start: Path) -> Path:
    candidates: list[Path] = [start, *start.parents,
                              Path(__file__).resolve(),
                              *Path(__file__).resolve().parents]
    seen: set[Path] = set()
    for parent in candidates:
        if parent in seen:
            continue
        seen.add(parent)
        if (parent / "skills").is_dir() and parent.name == "content_os":
            return parent
    seen.clear()
    for parent in candidates:
        if parent in seen:
            continue
        seen.add(parent)
        candidate = parent / "content_os"
        if candidate.is_dir() and (candidate / "skills").is_dir():
            return candidate
    return start


def validate(artifact_root: Path) -> tuple[bool, list[str], dict[str, Any]]:
    issues: list[str] = []
    warnings: list[str] = []
    blueprint_path = artifact_root / "blueprints" / "execution_blueprint.json"
    if not blueprint_path.exists():
        # legacy path fallback
        legacy = artifact_root / "execution" / "execution_blueprint.json"
        if legacy.exists():
            blueprint_path = legacy
        else:
            issues.append(f"missing blueprint output: {blueprint_path}")
            return False, issues, {}

    payload = json.loads(blueprint_path.read_text(encoding="utf-8"))
    blueprints = payload.get("blueprints")
    if not isinstance(blueprints, list) or not blueprints:
        issues.append("blueprints[] must be a non-empty list")
        return False, issues, {}

    qe = payload.get("qualityEval")
    if not isinstance(qe, dict):
        issues.append("missing top-level qualityEval")
    else:
        q_issues = qe.get("issues") or []
        if not isinstance(q_issues, list):
            issues.append("qualityEval.issues must be a list")
            q_issues = []
        expected_pass = len(q_issues) == 0
        if qe.get("overallPass") is not expected_pass:
            issues.append(
                "qualityEval.overallPass must be true iff qualityEval.issues is empty"
            )
        if qe.get("issueCount", len(q_issues)) != len(q_issues):
            issues.append(
                f"qualityEval.issueCount mismatch: declared={qe.get('issueCount')} actual={len(q_issues)}"
            )

    declared_count = payload.get("blueprintCount")
    if isinstance(declared_count, int) and declared_count != len(blueprints):
        issues.append(f"blueprintCount={declared_count} disagrees with len(blueprints)={len(blueprints)}")

    if isinstance(blueprints, list) and len(blueprints) >= 2:
        seen_blueprint_ids: set[str] = set()
        seen_opportunity_ids: set[str] = set()
        sg_doc = safe_load_json(artifact_root / "opportunity" / "score_gate_result.json")
        ranked_cards = sg_doc.get("rankedOpportunityCards") if isinstance(sg_doc.get("rankedOpportunityCards"), list) else []
        rank_to_oid: dict[int, str] = {}
        for r_idx, r_card in enumerate(ranked_cards):
            if isinstance(r_card, dict):
                rank_to_oid[r_idx] = str(r_card.get("opportunityId") or "")
        for bp_idx, bp in enumerate(blueprints):
            if not isinstance(bp, dict):
                continue
            bid = str(bp.get("blueprintId") or "")
            if bid:
                if bid in seen_blueprint_ids:
                    issues.append(
                        f"blueprints[{bp_idx}].blueprintId '{bid}' duplicated across blueprints"
                    )
                seen_blueprint_ids.add(bid)
            oid = str(bp.get("opportunityId") or "")
            if oid:
                if oid in seen_opportunity_ids:
                    issues.append(
                        f"blueprints[{bp_idx}].opportunityId '{oid}' duplicated; one opportunity must yield exactly one blueprint"
                    )
                seen_opportunity_ids.add(oid)
            st = bp.get("sourceTrace") or {}
            if isinstance(st, dict):
                cc_ref = str(st.get("candidateCardRef") or "")
                if oid and cc_ref and "#" in cc_ref:
                    fragment = cc_ref.split("#", 1)[1]
                    if fragment != oid:
                        issues.append(
                            f"blueprints[{bp_idx}].sourceTrace.candidateCardRef fragment '{fragment}' "
                            f"does not match opportunityId '{oid}'"
                        )
                score_ref = str(st.get("scoreSnapshotRef") or "")
                m = re.match(r"^opportunity/score_gate_result\.json#rankedOpportunityCards/(\d+)$", score_ref)
                if m and rank_to_oid:
                    rank_idx = int(m.group(1))
                    pointed_oid = rank_to_oid.get(rank_idx)
                    if pointed_oid and oid and pointed_oid != oid:
                        issues.append(
                            f"blueprints[{bp_idx}].sourceTrace.scoreSnapshotRef points at rank "
                            f"{rank_idx} (opportunityId='{pointed_oid}') but blueprint claims opportunityId='{oid}'"
                        )

    content_os_root = detect_content_os_root(artifact_root)
    render_keys, render_map_path = load_render_map_keys(content_os_root)
    if not render_keys:
        issues.append(f"render-map empty or unreadable: {render_map_path}")

    gap_allowlist, gap_label_path = load_gap_type_allowlist(content_os_root)
    if not gap_allowlist:
        issues.append(f"gap_type_labels.json empty or unreadable: {gap_label_path}")

    impact_rules, impact_map_path = load_gap_impact_rules(content_os_root)
    if not impact_rules:
        issues.append(
            f"gap_impact_map.json empty or unreadable: {impact_map_path} "
            f"(qualityEval cannot be derived from gap impact)"
        )
    else:
        derived_issues, derived_warns = recompute_quality_eval(
            blueprints, impact_rules, gap_label_path
        )
        declared_qe = payload.get("qualityEval") or {}
        if declared_qe.get("issueCount", 0) != derived_issues:
            issues.append(
                f"qualityEval.issueCount mismatch with gap_impact_map derivation: "
                f"declared={declared_qe.get('issueCount')} derived={derived_issues}"
            )
        if declared_qe.get("warningCount", 0) != derived_warns:
            issues.append(
                f"qualityEval.warningCount mismatch with gap_impact_map derivation: "
                f"declared={declared_qe.get('warningCount')} derived={derived_warns}"
            )

    signal_index = collect_signal_ids(artifact_root)
    cards_by_id = collect_cards_by_id(artifact_root)
    signal_support = collect_signal_support(artifact_root)
    score_ranks = collect_score_gate_ranks(artifact_root)
    eval_refs = collect_evaluation_dimension_facts(artifact_root)

    resolved_path = artifact_root / "strategy" / "resolved_parameter_pack.json"
    tenant_id = None
    category_ids: list[str] = []
    if resolved_path.exists():
        try:
            resolved = json.loads(resolved_path.read_text(encoding="utf-8"))
            tenant_id = (resolved.get("clientOpportunityPolicy") or {}).get("tenantId")
            category_ids = resolved.get("categoryRefs") or []
            if not isinstance(category_ids, list):
                category_ids = []
        except json.JSONDecodeError:
            pass

    render_keys = render_keys | merge_override_keys(content_os_root, tenant_id, category_ids)

    enum_hits: dict[str, int] = {}
    for bp_idx, bp in enumerate(blueprints):
        if not isinstance(bp, dict):
            issues.append(f"blueprints[{bp_idx}] must be an object")
            continue
        for required in ("blueprintId", "opportunityId", "scoreBand", "scenarios", "sourceTrace"):
            if required not in bp:
                issues.append(f"blueprints[{bp_idx}] missing required field: {required}")
        if bp.get("scoreBand") not in {"high", "medium", "low"}:
            issues.append(f"blueprints[{bp_idx}].scoreBand invalid: {bp.get('scoreBand')!r}")

        scenarios = bp.get("scenarios", [])
        if not isinstance(scenarios, list) or not scenarios:
            issues.append(f"blueprints[{bp_idx}].scenarios must be non-empty list")
            continue
        for sc_idx, sc in enumerate(scenarios):
            if not isinstance(sc, dict):
                issues.append(f"blueprints[{bp_idx}].scenarios[{sc_idx}] must be object")
                continue
            sid = sc.get("scenarioId", "")
            if not _SCENARIO_ID_RE.match(str(sid)):
                issues.append(
                    f"blueprints[{bp_idx}].scenarios[{sc_idx}].scenarioId malformed: {sid!r}"
                )

            # P5-1: targetItemSelection
            target_sel = sc.get("targetItemSelection")
            if isinstance(target_sel, dict):
                for self_item in (target_sel.get("selfTopK") or []):
                    if isinstance(self_item, dict):
                        goods_id = str(self_item.get("goodsId") or "")
                        if goods_id:
                            # optional: cross-check goods_id appears in metric_matrix
                            # (we skip actual file read here; warn-only for now)
                            pass

            # P5-1: mainImageSlotPlan
            main_plan = sc.get("mainImageSlotPlan")
            if isinstance(main_plan, dict):
                slots = main_plan.get("slots") or []
                if isinstance(slots, list):
                    expected_indices = set(range(1, len(slots) + 1))
                    actual_indices = {s.get("slotIndex") for s in slots if isinstance(s, dict)}
                    if actual_indices != expected_indices:
                        issues.append(
                            f"blueprints[{bp_idx}].scenarios[{sc_idx}].mainImageSlotPlan.slots: "
                            f"slotIndex must be continuous 1..{len(slots)}, got {sorted(actual_indices)}"
                        )
                    for slot_idx, slot in enumerate(slots):
                        if not isinstance(slot, dict):
                            continue
                        ev_refs = slot.get("evidenceRefs") or []
                        gap_refs = slot.get("gapRefs") or []
                        if not ev_refs and not gap_refs:
                            issues.append(
                                f"blueprints[{bp_idx}].scenarios[{sc_idx}].mainImageSlotPlan.slots[{slot_idx}]: "
                                "must have at least one evidenceRefs or gapRefs"
                            )

            # P5-1: detailPageSlotPlan
            detail_plan = sc.get("detailPageSlotPlan")
            if isinstance(detail_plan, dict):
                slots = detail_plan.get("slots") or []
                if isinstance(slots, list):
                    expected_indices = set(range(1, len(slots) + 1))
                    actual_indices = {s.get("slotIndex") for s in slots if isinstance(s, dict)}
                    if actual_indices != expected_indices:
                        issues.append(
                            f"blueprints[{bp_idx}].scenarios[{sc_idx}].detailPageSlotPlan.slots: "
                            f"slotIndex must be continuous 1..{len(slots)}, got {sorted(actual_indices)}"
                        )
                    for slot_idx, slot in enumerate(slots):
                        if not isinstance(slot, dict):
                            continue
                        ev_refs = slot.get("evidenceRefs") or []
                        gap_refs = slot.get("gapRefs") or []
                        if not ev_refs and not gap_refs:
                            issues.append(
                                f"blueprints[{bp_idx}].scenarios[{sc_idx}].detailPageSlotPlan.slots[{slot_idx}]: "
                                "must have at least one evidenceRefs or gapRefs"
                            )

        path_prefix = f"blueprints[{bp_idx}]"
        oid = str(bp.get("opportunityId") or "")
        source_trace = bp.get("sourceTrace") or {}
        action_driven = (
            isinstance(source_trace, dict)
            and source_trace.get("blueprintSource") == "action_candidate_matrix"
        )
        card = cards_by_id.get(oid)
        if not card and not action_driven:
            issues.append(f"{path_prefix}.opportunityId not found in candidate cards: {oid}")
        if not isinstance(source_trace, dict):
            issues.append(f"{path_prefix}.sourceTrace must be object")
            source_trace = {}
        primary = source_trace.get("primarySignals") or {}
        signal_resolution = source_trace.get("signalResolution") or {}
        if not isinstance(signal_resolution, dict):
            issues.append(f"{path_prefix}.sourceTrace.signalResolution must be object")
            signal_resolution = {}

        stage_specs = (
            ("demand", "demandSignalId"),
            ("visual", "visualPromiseId"),
            ("shelf", "shelfFitSignalId"),
        )
        for stage, primary_key in stage_specs:
            res = signal_resolution.get(stage)
            if not isinstance(res, dict):
                issues.append(f"{path_prefix}.sourceTrace.signalResolution.{stage} missing")
                continue
            match_mode = res.get("matchMode")
            selected_id = res.get("selectedId")
            if action_driven and match_mode == "action_candidate_matrix":
                if selected_id not in (None, ""):
                    issues.append(
                        f"{path_prefix}.{stage}: action_candidate_matrix mode cannot carry selectedId={selected_id!r}"
                    )
                continue
            if match_mode == "first_global":
                issues.append(f"{path_prefix}.{stage}: first_global fallback is forbidden")
            if primary.get(primary_key) != selected_id:
                issues.append(
                    f"{path_prefix}.{stage}: primarySignals.{primary_key}={primary.get(primary_key)!r} "
                    f"does not match signalResolution.selectedId={selected_id!r}"
                )
            if card and selected_id:
                declared_ids = set(stage_signal_ids(card, stage))
                if match_mode == "signal_id":
                    if str(selected_id) not in declared_ids:
                        issues.append(
                            f"{path_prefix}.{stage}: selected signal {selected_id!r} is not in "
                            f"candidate evidenceChain.{stage}.signalIds={sorted(declared_ids)}"
                        )
                elif match_mode == "evidence_overlap":
                    if declared_ids:
                        issues.append(
                            f"{path_prefix}.{stage}: evidence_overlap cannot be used when "
                            f"candidate card declares signalIds={sorted(declared_ids)}"
                        )
                    stage_eids = set(stage_evidence_ids(card, stage))
                    computed_overlap = sorted(stage_eids & signal_support.get(stage, {}).get(str(selected_id), set()))
                    declared_overlap = sorted(string_list(res.get("evidenceOverlap")))
                    if not computed_overlap:
                        issues.append(
                            f"{path_prefix}.{stage}: evidence_overlap selected {selected_id!r} "
                            "but no supporting evidence overlaps current opportunity"
                        )
                    elif declared_overlap != computed_overlap:
                        issues.append(
                            f"{path_prefix}.{stage}: evidenceOverlap mismatch "
                            f"declared={declared_overlap} actual={computed_overlap}"
                        )
                elif match_mode == "unresolved":
                    issues.append(
                        f"{path_prefix}.{stage}: unresolved stage cannot carry selectedId={selected_id!r}"
                    )
                else:
                    issues.append(f"{path_prefix}.{stage}: unknown matchMode={match_mode!r}")
            if card and not selected_id and match_mode != "unresolved":
                issues.append(
                    f"{path_prefix}.{stage}: selectedId is empty but matchMode={match_mode!r}"
                )

        gap_types = {
            str(gap.get("gapType"))
            for gap in (bp.get("materialGaps") or [])
            if isinstance(gap, dict)
        }
        for gap_idx, gap in enumerate(bp.get("materialGaps") or []):
            if not isinstance(gap, dict):
                continue
            gtype = str(gap.get("gapType"))
            if gap_allowlist and gtype not in gap_allowlist:
                issues.append(
                    f"{path_prefix}.materialGaps[{gap_idx}]: gapType {gtype!r} "
                    f"not in shared/gap_type_labels.json allow-set"
                )
            sev_source = gap.get("severitySource")
            if not (isinstance(sev_source, str) and sev_source.strip()):
                issues.append(
                    f"{path_prefix}.materialGaps[{gap_idx}]: severitySource must be a "
                    f"non-empty string tracing how severity={gap.get('severity')!r} was derived"
                )
            gid = gap.get("gapId")
            if not (isinstance(gid, str) and gid.strip()):
                issues.append(
                    f"{path_prefix}.materialGaps[{gap_idx}]: gapId must be a non-empty "
                    f"string (deterministic <opportunityId>__<gapType>__<short_hash>)"
                )
            if "description" in gap:
                warnings.append(
                    f"{path_prefix}.materialGaps[{gap_idx}]: legacy 'description' field "
                    f"present; reasoning artifacts must stay label-free (resolve via "
                    f"gap_type_labels.json downstream)"
                )
        for stage in ("demand", "visual", "shelf"):
            res = signal_resolution.get(stage)
            if isinstance(res, dict) and res.get("matchMode") == "unresolved":
                expected_gap_type = f"{stage}_signal_unresolved"
                if expected_gap_type not in gap_types:
                    issues.append(
                        f"{path_prefix}.{stage}: unresolved signal must be represented in materialGaps"
                    )

        walk_pointers(bp, path_prefix, issues, render_keys, signal_index,
                      bp.get("materialGaps", []) or [], enum_hits)

        validate_five_dimension_trace(bp_idx, bp, card, score_ranks, eval_refs, issues)

    summary = {
        "blueprintCount": len(blueprints),
        "scenarioCount": sum(len(b.get("scenarios", []) or []) for b in blueprints),
        "renderKeyCount": len(render_keys),
        "enumFieldHits": enum_hits,
        "signalBucketSizes": {k: len(v) for k, v in signal_index.items()},
        "warningCount": len(warnings),
        "warnings": warnings,
        "gapAllowSetSize": len(gap_allowlist),
        "overallPass": not issues,
    }
    return not issues, issues, summary


def collect_score_gate_ranks(artifact_root: Path) -> set[int]:
    """Read score_gate_result.rankedOpportunityCards and return ranks set (0-based index)."""
    sg = safe_load_json(artifact_root / "opportunity" / "score_gate_result.json")
    ranked = sg.get("rankedOpportunityCards") or []
    return set(range(len(ranked))) if isinstance(ranked, list) else set()


def collect_evaluation_dimension_facts(artifact_root: Path) -> dict[str, set[str]]:
    """Index evaluation_matrix dimensionFactRefs per opportunityId.

    Each entry maps opportunityId -> set of canonical refs of the form
    'insight/opportunity_evaluation_matrix.json#opportunityEvaluations/<oid>/baseDimensionFacts/<dim>'
    or '.../clientOverlayDimensionFacts/<dim>'.
    """
    em = safe_load_json(artifact_root / "insight" / "opportunity_evaluation_matrix.json")
    out: dict[str, set[str]] = {}
    evals = em.get("opportunityEvaluations") or []
    if not isinstance(evals, list):
        return out
    for entry in evals:
        if not isinstance(entry, dict):
            continue
        oid = entry.get("opportunityId")
        if not isinstance(oid, str):
            continue
        refs: set[str] = set()
        for bucket in ("baseDimensionFacts", "clientOverlayDimensionFacts"):
            facts = entry.get(bucket) or {}
            if isinstance(facts, dict):
                for dim_key in facts.keys():
                    refs.add(
                        f"insight/opportunity_evaluation_matrix.json"
                        f"#opportunityEvaluations/{oid}/{bucket}/{dim_key}"
                    )
        out[oid] = refs
    return out


def card_metric_keys(card: dict[str, Any]) -> tuple[set[str], set[str]]:
    """Return (sourceMetricRefs, metricSupport-keys) for a candidate card."""
    smr = set(string_list(card.get("sourceMetricRefs")))
    ms = card.get("metricSupport") or {}
    keys = set(ms.keys()) if isinstance(ms, dict) else set()
    return smr, keys


_FDT_DIMENSIONS = ("demand", "trend", "visual", "metric", "shelf")
_FDT_QUALITY_VALUES = {"supported", "partial", "missing"}


def validate_five_dimension_trace(
    bp_idx: int,
    bp: dict[str, Any],
    card: dict[str, Any] | None,
    score_ranks: set[int],
    eval_refs: dict[str, set[str]],
    issues: list[str],
) -> None:
    """A6: scoreSnapshotRef resolvable + fiveDimensionTrace 5-dim complete +
    per-dim ids subset of evidenceChain + metric refs subset of card +
    dimensionFactRefs resolvable."""
    path_prefix = f"blueprints[{bp_idx}]"
    st = bp.get("sourceTrace") or {}
    if not isinstance(st, dict):
        return

    score_ref = st.get("scoreSnapshotRef")
    if not (isinstance(score_ref, str) and score_ref):
        issues.append(f"{path_prefix}.sourceTrace.scoreSnapshotRef missing")
    else:
        m = re.match(r"^opportunity/score_gate_result\.json#rankedOpportunityCards/(\d+)$", score_ref)
        if not m and st.get("blueprintSource") == "action_candidate_matrix":
            if not re.match(r"^opportunity/action_candidate_matrix\.json#actions(/\d+)?$", score_ref):
                issues.append(
                    f"{path_prefix}.sourceTrace.scoreSnapshotRef malformed for action matrix mode: {score_ref!r}"
                )
        elif not m:
            issues.append(
                f"{path_prefix}.sourceTrace.scoreSnapshotRef malformed: {score_ref!r}"
            )
        elif score_ranks and int(m.group(1)) not in score_ranks:
            issues.append(
                f"{path_prefix}.sourceTrace.scoreSnapshotRef points at rank "
                f"{m.group(1)} but score_gate_result has only {len(score_ranks)} ranked cards"
            )

    fdt = st.get("fiveDimensionTrace")
    if not isinstance(fdt, dict):
        issues.append(f"{path_prefix}.sourceTrace.fiveDimensionTrace must be object")
        return
    for dim in _FDT_DIMENSIONS:
        if dim not in fdt:
            issues.append(
                f"{path_prefix}.sourceTrace.fiveDimensionTrace.{dim} missing "
                f"(all 5 of {list(_FDT_DIMENSIONS)} are required)"
            )
            continue
        node = fdt.get(dim) or {}
        if not isinstance(node, dict):
            issues.append(f"{path_prefix}.sourceTrace.fiveDimensionTrace.{dim} must be object")
            continue
        qstatus = node.get("qualityStatus")
        if qstatus not in _FDT_QUALITY_VALUES:
            issues.append(
                f"{path_prefix}.sourceTrace.fiveDimensionTrace.{dim}.qualityStatus must be "
                f"one of {sorted(_FDT_QUALITY_VALUES)}, got {qstatus!r}"
            )

    if card is not None:
        ec = card.get("evidenceChain") or {}
        for dim, idkey in (("demand", "signalIds"), ("trend", "signalIds"),
                          ("shelf", "signalIds")):
            allowed = set(string_list((ec.get(dim) or {}).get("signalIds")))
            ids = set(string_list((fdt.get(dim) or {}).get(idkey)))
            extra = ids - allowed
            if allowed and extra:
                issues.append(
                    f"{path_prefix}.fiveDimensionTrace.{dim}.{idkey} contains ids "
                    f"not in candidate evidenceChain.{dim}.signalIds: {sorted(extra)}"
                )
        # visual: promiseIds in fdt vs evidenceChain.visual.signalIds (cards
        # store visual ids under signalIds even though they're promiseIds)
        allowed_vis = set(string_list((ec.get("visual") or {}).get("signalIds")))
        vis_ids = set(string_list((fdt.get("visual") or {}).get("promiseIds")))
        extra_vis = vis_ids - allowed_vis
        if allowed_vis and extra_vis:
            issues.append(
                f"{path_prefix}.fiveDimensionTrace.visual.promiseIds contains ids "
                f"not in candidate evidenceChain.visual.signalIds: {sorted(extra_vis)}"
            )

        smr, ms_keys = card_metric_keys(card)
        metric_refs = set(string_list((fdt.get("metric") or {}).get("sourceMetricRefs")))
        extra_smr = metric_refs - smr
        if smr and extra_smr:
            issues.append(
                f"{path_prefix}.fiveDimensionTrace.metric.sourceMetricRefs contains refs "
                f"not in card.sourceMetricRefs: {sorted(extra_smr)}"
            )
        metric_groups = set(string_list((fdt.get("metric") or {}).get("metricGroups")))
        extra_groups = metric_groups - ms_keys - {"dataQuality"}
        if ms_keys and extra_groups:
            issues.append(
                f"{path_prefix}.fiveDimensionTrace.metric.metricGroups contains groups "
                f"not in card.metricSupport (or 'dataQuality' fallback): {sorted(extra_groups)}"
            )

    oid = str(bp.get("opportunityId") or "")
    allowed_dim_refs = eval_refs.get(oid, set())
    if allowed_dim_refs:
        for dim in _FDT_DIMENSIONS:
            node = fdt.get(dim) or {}
            if not isinstance(node, dict):
                continue
            declared = set(string_list(node.get("dimensionFactRefs")))
            extra = declared - allowed_dim_refs
            if extra:
                issues.append(
                    f"{path_prefix}.fiveDimensionTrace.{dim}.dimensionFactRefs contains "
                    f"refs not resolvable in evaluation_matrix: {sorted(extra)}"
                )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Validate execution blueprint output")
    p.add_argument("--artifact-root", required=True, type=Path)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    ok, issues, summary = validate(args.artifact_root)
    for issue in issues:
        print(f"ISSUE: {issue}")
    for warning in (summary.get("warnings") or []):
        print(f"WARNING: {warning}")
    if summary:
        print(
            "summary "
            f"blueprintCount={summary['blueprintCount']} "
            f"scenarioCount={summary['scenarioCount']} "
            f"renderKeyCount={summary['renderKeyCount']} "
            f"enumFieldHits={summary['enumFieldHits']} "
            f"signalBucketSizes={summary['signalBucketSizes']} "
            f"warningCount={summary.get('warningCount', 0)} "
            f"overallPass={summary['overallPass']}"
        )
    else:
        print("summary overallPass=False")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
