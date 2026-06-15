#!/usr/bin/env python3
"""Build the opportunity-action-plan handoff bundle.

Thin handoff generator that translates execution_blueprint.json scenarios
into a deterministic dispatch table for downstream execution skills (七剑客).

This script intentionally does NO inference, NO copy generation, NO scoring.
Every handoff input is a JSON-pointer-style string into the blueprint.
The decision summary md/html contains only structural fields and is free
of category language.

Usage:
    python scripts/build_opportunity_action_plan.py --artifact-root <path>
                                                    [--opportunity-id <id>]
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONTENT_OS_ROOT = Path(__file__).resolve().parents[4]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage

# ---------------------------------------------------------------------------
# Routing table — single source of truth for executionSkill ←→ blueprint
# ---------------------------------------------------------------------------

EXECUTION_SKILLS = (
    "title-optimizer",
    "main-image-spec",
    "detail-page-builder",
    "video-storyboard",
    "content-script",
    "link-fission-planner",
    "new-product-validation",
)

ACTION_TYPE_TO_EXECUTION_SKILL = {
    "title_optimizer": "title-optimizer",
    "main_image_spec": "main-image-spec",
    "detail_page_builder": "detail-page-builder",
    "video_storyboard": "video-storyboard",
    "content_script": "content-script",
    "link_fission": "link-fission-planner",
    "new_product_validation": "new-product-validation",
    "modify_product": "new-product-validation",
}

TRACE_COVERAGE_BY_SKILL: dict[str, dict[str, list[str]]] = {
    "title-optimizer":         {"requiredDimensions": ["demand"],                     "contextDimensions": ["trend", "metric"]},
    "main-image-spec":         {"requiredDimensions": ["demand", "visual", "shelf"],  "contextDimensions": []},
    "detail-page-builder":     {"requiredDimensions": ["demand", "visual", "shelf"],  "contextDimensions": ["metric"]},
    "video-storyboard":        {"requiredDimensions": ["demand", "visual"],           "contextDimensions": ["trend", "metric"]},
    "content-script":          {"requiredDimensions": ["demand", "visual"],           "contextDimensions": ["trend", "metric"]},
    "link-fission-planner":    {"requiredDimensions": ["demand", "shelf", "metric"],  "contextDimensions": ["trend"]},
    "new-product-validation":  {"requiredDimensions": ["demand", "shelf", "metric"],  "contextDimensions": ["trend", "visual"]},
}


def trace_coverage_for(skill_id: str) -> dict[str, list[str]]:
    cov = TRACE_COVERAGE_BY_SKILL.get(skill_id) or {"requiredDimensions": [], "contextDimensions": []}
    return {"requiredDimensions": list(cov["requiredDimensions"]), "contextDimensions": list(cov["contextDimensions"])}


ROUTING_TABLE: dict[str, dict[str, Any]] = {
    "title-optimizer": {
        "stage": "both",
        "requires": ["scenario.firstScreen.headlinePtr", "scenario.firstScreen.sublinePtr"],
        "scenarioFilter": lambda sc: True,
    },
    "main-image-spec": {
        "stage": "shelf",
        "requires": ["scenario.shotList[*]", "scenario.firstScreen.proofAssetPtr"],
        "scenarioFilter": lambda sc: sc.get("scenarioType") == "shelf_side",
    },
    "detail-page-builder": {
        "stage": "shelf",
        "requires": ["scenario.detailPageBlocks[*]"],
        "scenarioFilter": lambda sc: sc.get("scenarioType") == "shelf_side",
    },
    "video-storyboard": {
        "stage": "both",
        "requires": ["scenario.shotList[*]", "scenario.renderEnums.hookPatterns[*]"],
        "scenarioFilter": lambda sc: True,
    },
    "content-script": {
        "stage": "content",
        "requires": ["scenario.contentVariants[*]"],
        "scenarioFilter": lambda sc: sc.get("scenarioType") == "content_side",
    },
    "link-fission-planner": {
        "stage": "shelf",
        "requires": ["opportunity.linkFissionHints.recommendedDimensions[*]"],
        "scenarioFilter": lambda sc: sc.get("scenarioType") == "shelf_side",
        "opportunityLevel": True,
    },
    "new-product-validation": {
        "stage": "both",
        "requires": ["opportunity.newProductHypothesis"],
        "scenarioFilter": lambda sc: True,
        "opportunityLevel": True,
        "recommendedPathFilter": lambda p: p in {
            "new_product_validation", "modify_existing_product", "new_product_or_sku_validation",
        },
    },
}

PRIORITY_TABLE = {
    ("high", "modify_existing_product"): "P0",
    ("high", "link_fission_test"): "P0",
}


# ---------------------------------------------------------------------------
# Theme-based execution routing (P7-A.X-5)
# ---------------------------------------------------------------------------

def theme_priority_routing(theme_key: str | None) -> dict[str, int]:
    """Return skill_id -> weight bonus for theme-specific execution routing.
    
    Multi-theme scenarios route ready actions by adding these weights to a 
    stable sort key. Single-theme (primary or None) returns empty dict → 
    zero weights → preserves insertion order → g1 byte-stable.
    
    Args:
        theme_key: themeProvenance.themeKey from candidate card
        
    Returns:
        dict mapping executionSkill IDs to weight bonus (higher = earlier)
    """
    if not theme_key or theme_key == "primary":
        return {}
    
    routing_table = {
        "demand_pain_chain": {
            "content-script": 2,
            "title-optimizer": 2,
            "video-storyboard": 1,
        },
        "shelf_consistency_chain": {
            "detail-page-builder": 2,
            "main-image-spec": 2,
            "video-storyboard": 1,
        },
        "demand_trend_alignment": {
            "link-fission-planner": 2,
            "video-storyboard": 1,
            "content-script": 1,
        },
        "visual_consistency_chain": {
            "main-image-spec": 2,
            "video-storyboard": 2,
            "detail-page-builder": 1,
        },
    }
    
    return routing_table.get(theme_key, {})


# ---------------------------------------------------------------------------
# IO helpers
# ---------------------------------------------------------------------------

def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def action_quality_index(action_quality_report: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    actions = (action_quality_report or {}).get("actions") or []
    return {
        str(action.get("actionId")): action
        for action in actions
        if isinstance(action, dict) and action.get("actionId")
    }


def action_readiness_to_handoff_status(readiness: Any, gate_decision: str) -> str:
    if gate_decision == "reject":
        return "skipped"
    if readiness in {"action_ready", "proof_ready"}:
        return "ready"
    if readiness in {"data_needed", "blocked"}:
        return "blocked"
    return "blocked"


def detect_content_os_root(start: Path) -> Path:
    candidates: list[Path] = []
    try:
        candidates.append(start.resolve())
    except FileNotFoundError:
        candidates.append(start)
    candidates.append(Path(__file__).resolve())
    seen: set[Path] = set()
    for anchor in candidates:
        for parent in [anchor, *anchor.parents]:
            if parent in seen:
                continue
            seen.add(parent)
            if parent.name == "content_os" and (parent / "skills").is_dir():
                return parent
            sibling = parent / "content_os"
            if sibling.is_dir() and (sibling / "skills").is_dir():
                return sibling
    return start


def load_gap_labels(content_os_root: Path, override_path: Path | None = None) -> dict[str, dict[str, str]]:
    path = override_path or (content_os_root / "skills" / "shared" / "gap_type_labels.json")
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    labels = payload.get("labels") if isinstance(payload, dict) else None
    return labels if isinstance(labels, dict) else {}


def load_gap_impact_map(content_os_root: Path, override_path: Path | None = None) -> dict[str, dict[str, list[str]]]:
    """Return rules: {gapType: {blocks: [skillId|"*"], degrades: [skillId|"*"]}}.

    Missing file or malformed payload returns {} so the builder still produces a
    bundle; qualityEval will then surface zero impact edges, which is the
    conservative safe-default."""
    path = override_path or (content_os_root / "skills" / "shared" / "gap_impact_map.json")
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    rules = payload.get("rules") if isinstance(payload, dict) else None
    if not isinstance(rules, dict):
        return {}
    cleaned: dict[str, dict[str, list[str]]] = {}
    for gap_type, rule in rules.items():
        if not isinstance(rule, dict):
            continue
        cleaned[gap_type] = {
            "blocks": [s for s in (rule.get("blocks") or []) if isinstance(s, str)],
            "degrades": [s for s in (rule.get("degrades") or []) if isinstance(s, str)],
        }
    return cleaned


def load_action_plan_render_map(content_os_root: Path) -> dict[str, Any]:
    path = content_os_root / "skills" / "shared" / "action_plan_render_map.json"
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def label_for(gap_labels: dict[str, dict[str, str]], gap_type: str | None,
              field: str = "zh") -> str:
    if not gap_type:
        return "<missing gapType>"
    entry = gap_labels.get(gap_type)
    if isinstance(entry, dict) and isinstance(entry.get(field), str):
        return entry[field]
    return f"<unregistered:{gap_type}>"


# ---------------------------------------------------------------------------
# Gap → handoff impact graph
# ---------------------------------------------------------------------------

def _resolve_gap_severity(gap: dict[str, Any],
                          gap_labels: dict[str, dict[str, str]]) -> str:
    """Severity priority: explicit gap.severity > labels[gapType].severityHint > 'medium'."""
    sev = gap.get("severity")
    if sev in {"high", "medium", "low"}:
        return sev
    label = gap_labels.get(gap.get("gapType") or "") or {}
    hint = label.get("severityHint") if isinstance(label, dict) else None
    if hint in {"high", "medium", "low"}:
        return hint
    return "medium"


def _expand_targets(targets: list[str], handoff_skills: set[str]) -> set[str]:
    out: set[str] = set()
    for t in targets:
        if t == "*":
            out |= handoff_skills
        elif t in handoff_skills:
            out.add(t)
    return out


def compute_gap_impact_graph(
    opportunity_handoffs: list[dict[str, Any]],
    material_gaps_rollup: list[dict[str, Any]],
    impact_rules: dict[str, dict[str, list[str]]],
    gap_labels: dict[str, dict[str, str]],
) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]], dict[str, dict[str, list[dict[str, Any]]]]]:
    """Join gaps × handoffs through gap_impact_map.

    Returns:
        edges:                   flat gap→handoff impact edges
        handoff_index:           {handoffId: [{gapType, severity, mode}, ...]}
        handoff_index_by_opp:    {opportunityId: {<oppId>::<skillId>: [...]}}
                                  cross-opportunity reverse-lookup index.
                                  In single-opp tasks (g1) this collapses to
                                  one bucket and is informationally redundant
                                  with handoff_index, but the structure is
                                  required for N-card isolation guarantees.
    """
    handoffs_by_opp: dict[str, list[dict[str, Any]]] = {}
    for opp in opportunity_handoffs:
        handoffs_by_opp.setdefault(str(opp.get("opportunityId")), []).extend(
            opp.get("executionHandoffs") or []
        )

    edges: list[dict[str, Any]] = []
    handoff_index: dict[str, list[dict[str, Any]]] = {}
    handoff_index_by_opp: dict[str, dict[str, list[dict[str, Any]]]] = {}

    for gap in material_gaps_rollup:
        gap_type = gap.get("gapType")
        if not gap_type:
            continue
        rule = impact_rules.get(gap_type)
        if not rule:
            continue
        oid = str(gap.get("opportunityId") or "")
        opp_handoffs = handoffs_by_opp.get(oid) or []
        if not opp_handoffs:
            continue
        skills_in_play = {ho.get("executionSkill") for ho in opp_handoffs if ho.get("executionSkill")}
        severity = _resolve_gap_severity(gap, gap_labels)

        for mode in ("blocks", "degrades"):
            targets = _expand_targets(rule.get(mode) or [], skills_in_play)
            if not targets:
                continue
            for ho in opp_handoffs:
                if ho.get("executionSkill") not in targets:
                    continue
                edge = {
                    "opportunityId": oid,
                    "gapId": gap.get("gapId"),
                    "gapType": gap_type,
                    "gapSourceRef": gap.get("sourceRef"),
                    "gapMissingFieldPath": gap.get("missingFieldPath"),
                    "severity": severity,
                    "handoffId": ho.get("handoffId"),
                    "executionSkill": ho.get("executionSkill"),
                    "mode": mode,
                    "handoffStatus": ho.get("status"),
                }
                edges.append(edge)
                handoff_entry = {
                    "gapId": gap.get("gapId"),
                    "gapType": gap_type,
                    "gapSourceRef": gap.get("sourceRef"),
                    "severity": severity,
                    "mode": mode,
                }
                handoff_index.setdefault(ho.get("handoffId") or "", []).append(handoff_entry)
                composite_key = f"{oid}::{ho.get('executionSkill')}"
                handoff_index_by_opp.setdefault(oid, {}).setdefault(
                    composite_key, []
                ).append({
                    **handoff_entry,
                    "handoffId": ho.get("handoffId"),
                })

    severity_rank = {"high": 0, "medium": 1, "low": 2}
    mode_rank = {"blocks": 0, "degrades": 1}
    edges.sort(key=lambda e: (
        severity_rank.get(e["severity"], 1),
        mode_rank.get(e["mode"], 1),
        e.get("handoffId") or "",
    ))
    return edges, handoff_index, handoff_index_by_opp


def derive_quality_eval(
    edges: list[dict[str, Any]],
    impact_rules: dict[str, dict[str, list[str]]],
    rollup: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """qualityEval is a function of (gap_impact_map ⋈ real handoff status)
    plus the dimension_fact_missing quality branch (P2-B1 superset formula).

    Main rules:
        issues   = handoff status=blocked × gap severity=high × mode=blocks
        warnings = handoff status=ready   × gap severity=high × mode=degrades
                 ∪ rollup[gapType=dimension_fact_missing]   (quality issue,
                   not registered in gap_impact_map.skill matrix)

    Each (handoffId, gapType, mode) triple is counted at most once on the
    edge side; each gapId at most once on the rollup side. When impact_rules
    is empty (file missing/corrupt) we cannot derive anything → return a
    neutral evaluator with explicit issue so it's never silently fake-green.

    The result is by construction a subset of the legacy compat_v1 formula
    (high+other-mode/status and medium+blocks edges are dropped), and on
    well-formed inputs (g1) lands on the same counts as compat_v1.
    """
    if not impact_rules:
        return {
            "overallPass": False,
            "score": 0,
            "warningCount": 0,
            "issueCount": 1,
            "issues": ["gap_impact_map.json missing or empty; cannot derive qualityEval"],
            "warnings": [],
        }

    rollup = rollup or []
    issues: list[str] = []
    warnings: list[str] = []
    seen_issue: set[tuple[str, str, str]] = set()
    seen_warn: set[tuple[str, str, str]] = set()

    for e in edges:
        sev = e["severity"]
        mode = e["mode"]
        status = e.get("handoffStatus")
        key = (e.get("handoffId") or "", e["gapType"], mode)

        if sev == "high" and mode == "blocks" and status == "blocked":
            if key not in seen_issue:
                seen_issue.add(key)
                issues.append(
                    f"{e['handoffId']} blocked by high-severity gap {e['gapType']}"
                )
        elif sev == "high" and mode == "degrades" and status == "ready":
            if key not in seen_warn:
                seen_warn.add(key)
                warnings.append(
                    f"{e['handoffId']} affected by high-severity gap {e['gapType']} (mode=degrades, status=ready)"
                )

    seen_dfm: set[str] = set()
    for g in rollup:
        if (g.get("gapType") or g.get("kind")) != "dimension_fact_missing":
            continue
        gid = g.get("gapId") or ""
        if gid in seen_dfm:
            continue
        seen_dfm.add(gid)
        opp = g.get("opportunityId") or "?"
        sr = g.get("sourceRef") or "?"
        warnings.append(
            f"opportunity {opp} dimension_fact_missing at {sr} (quality)"
        )

    _qe_self_check_b1_subset(edges, issues, warnings)

    score = max(0, 100 - 25 * len(issues) - 5 * len(warnings))
    return {
        "overallPass": len(issues) == 0,
        "score": score,
        "warningCount": len(warnings),
        "issueCount": len(issues),
        "issues": issues,
        "warnings": warnings,
        "derivation": "b1_superset",
    }


def _qe_self_check_b1_subset(
    edges: list[dict[str, Any]],
    new_issues: list[str],
    new_warnings: list[str],
) -> None:
    """Verify the B1 main formula is a strict subset of the compat_v1 formula
    on the same edge stream. compat_v1 was:
        issues   = high × blocks × blocked
        warnings = high × (other mode/status) ∪ medium × blocks
    B1:
        issues   = high × blocks × blocked            (same as compat)
        warnings = high × degrades × ready             (⊆ compat warnings)
                 ∪ dimension_fact_missing             (orthogonal branch)
    The check runs every build; baseline regression on g1 is caught by
    qualityeval_regression.py separately.
    """
    legacy_issue_keys: set[tuple[str, str, str]] = set()
    legacy_warn_keys: set[tuple[str, str, str]] = set()
    new_issue_keys: set[tuple[str, str, str]] = set()
    new_warn_keys_edge: set[tuple[str, str, str]] = set()

    for e in edges:
        sev = e["severity"]
        mode = e["mode"]
        status = e.get("handoffStatus")
        key = (e.get("handoffId") or "", e["gapType"], mode)
        if sev == "high" and mode == "blocks" and status == "blocked":
            legacy_issue_keys.add(key)
            new_issue_keys.add(key)
        elif sev == "high" and mode == "degrades" and status == "ready":
            legacy_warn_keys.add(key)
            new_warn_keys_edge.add(key)
        elif sev == "high":
            legacy_warn_keys.add(key)
        elif sev == "medium" and mode == "blocks":
            legacy_warn_keys.add(key)

    if not new_issue_keys.issubset(legacy_issue_keys):
        raise AssertionError(
            "qualityEval B1 issues not subset of compat_v1: "
            f"{sorted(new_issue_keys - legacy_issue_keys)}"
        )
    if not new_warn_keys_edge.issubset(legacy_warn_keys):
        raise AssertionError(
            "qualityEval B1 edge-warnings not subset of compat_v1: "
            f"{sorted(new_warn_keys_edge - legacy_warn_keys)}"
        )

    if len(new_issues) != len(new_issue_keys):
        raise AssertionError(
            f"qualityEval B1 issue count mismatch: lines={len(new_issues)} keys={len(new_issue_keys)}"
        )
    edge_warn_lines = [w for w in new_warnings if "(quality)" not in w]
    if len(edge_warn_lines) != len(new_warn_keys_edge):
        raise AssertionError(
            f"qualityEval B1 edge-warning count mismatch: lines={len(edge_warn_lines)} keys={len(new_warn_keys_edge)}"
        )


# ---------------------------------------------------------------------------
# Status promotion: high+blocks gap turns ready handoffs into blocked
# ---------------------------------------------------------------------------

def promote_blocked_by_gaps(
    opportunity_handoffs: list[dict[str, Any]],
    material_gaps_rollup: list[dict[str, Any]],
    impact_rules: dict[str, dict[str, list[str]]],
    gap_labels: dict[str, dict[str, str]],
) -> None:
    """Mutate handoffs in-place: ready × high+blocks gap → blocked.

    Also attaches `materialGapRefs[]` and `gapImpacts[]` to every handoff
    that has at least one impacting gap (regardless of mode), so consumers
    can render a per-handoff blast radius without re-walking the graph.
    Skipped handoffs (gate reject) are not promoted; already-blocked
    handoffs (required slot missing) only get refs/impacts appended.
    """
    if not impact_rules:
        return

    handoffs_by_opp: dict[str, list[dict[str, Any]]] = {}
    for opp in opportunity_handoffs:
        handoffs_by_opp.setdefault(str(opp.get("opportunityId")), []).extend(
            opp.get("executionHandoffs") or []
        )

    for gap in material_gaps_rollup:
        gtype = gap.get("gapType")
        if not gtype:
            continue
        rule = impact_rules.get(gtype)
        if not rule:
            continue
        oid = str(gap.get("opportunityId") or "")
        opp_handoffs = handoffs_by_opp.get(oid) or []
        if not opp_handoffs:
            continue
        skills_in_play = {ho.get("executionSkill") for ho in opp_handoffs if ho.get("executionSkill")}
        sev = _resolve_gap_severity(gap, gap_labels)
        gap_ref = {
            "gapId": gap.get("gapId"),
            "gapType": gtype,
            "sourceRef": gap.get("sourceRef"),
            "missingFieldPath": gap.get("missingFieldPath"),
            "severity": sev,
            "severitySource": gap.get("severitySource"),
        }

        for mode in ("blocks", "degrades"):
            targets = _expand_targets(rule.get(mode) or [], skills_in_play)
            if not targets:
                continue
            for ho in opp_handoffs:
                if ho.get("executionSkill") not in targets:
                    continue
                refs = ho.setdefault("materialGapRefs", [])
                impacts = ho.setdefault("gapImpacts", [])
                if gap_ref not in refs:
                    refs.append(gap_ref)
                impact_entry = {"gapType": gtype, "mode": mode, "severity": sev}
                if impact_entry not in impacts:
                    impacts.append(impact_entry)

                if (
                    sev == "high"
                    and mode == "blocks"
                    and ho.get("status") == "ready"
                ):
                    ho["status"] = "blocked"
                    reason = (
                        f"high-severity gap {gtype} blocks {ho.get('executionSkill')}"
                    )
                    reasons = ho.setdefault("blockedReasons", [])
                    if reason not in reasons:
                        reasons.append(reason)


def recount_handoff_tallies(opportunity_handoffs: list[dict[str, Any]]) -> dict[str, int]:
    ready = blocked = skipped = 0
    for opp in opportunity_handoffs:
        for ho in opp.get("executionHandoffs") or []:
            st = ho.get("status")
            if st == "ready":
                ready += 1
            elif st == "blocked":
                blocked += 1
            elif st == "skipped":
                skipped += 1
    return {"ready": ready, "blocked": blocked, "skipped": skipped}


# ---------------------------------------------------------------------------
# Field-presence checks
# ---------------------------------------------------------------------------

def _ptr_resolves(scenario: dict[str, Any], opportunity: dict[str, Any], dotted: str) -> bool:
    """Resolve a dotted path of the form 'scenario.x.y' or 'opportunity.x[*]'.
    Returns True iff the path resolves to a non-empty value (lists must be ≥1).
    """
    root, _, rest = dotted.partition(".")
    node = scenario if root == "scenario" else opportunity
    parts = rest.split(".")
    for part in parts:
        if part.endswith("[*]"):
            key = part[:-3]
            if not isinstance(node, dict):
                return False
            child = node.get(key)
            if not isinstance(child, list) or not child:
                return False
            node = child
            return True
        if not isinstance(node, dict):
            return False
        node = node.get(part)
        if node is None or node == "" or node == [] or node == {}:
            return False
    return True


def gather_block_reasons(scenario: dict[str, Any], opportunity: dict[str, Any],
                         requirements: list[str]) -> list[str]:
    return [r for r in requirements if not _ptr_resolves(scenario, opportunity, r)]


# ---------------------------------------------------------------------------
# Handoff builder
# ---------------------------------------------------------------------------

def derive_priority(score_band: str, recommended_path: str, gate_decision: str) -> str:
    if gate_decision == "reject":
        return "P2"
    if score_band == "low":
        return "P2"
    key = (score_band, recommended_path)
    if key in PRIORITY_TABLE:
        return PRIORITY_TABLE[key]
    if score_band == "high":
        return "P1"
    return "P1"


def derive_status(score_band: str, gate_decision: str, blocked_reasons: list[str]) -> str:
    if gate_decision == "reject":
        return "skipped"
    if blocked_reasons:
        return "blocked"
    return "ready"


def build_handoffs_for_blueprint(blueprint: dict[str, Any],
                                  ranked_meta: dict[str, Any],
                                  gate_base: str,
                                  gate_client: str,
                                  quality_by_action_id: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    handoffs: list[dict[str, Any]] = []
    opportunity_id = blueprint["opportunityId"]
    score_band = blueprint.get("scoreBand", "medium")
    recommended_path = blueprint.get("recommendedPath") or ranked_meta.get("recommendedPath", "")
    gate_decision = gate_client or gate_base or "evaluate"
    quality_by_action_id = quality_by_action_id or {}

    scenarios = blueprint.get("scenarios", []) or []
    action_scenarios = [sc for sc in scenarios if isinstance(sc, dict) and sc.get("sourceActionId")]
    if action_scenarios:
        for scenario in action_scenarios:
            action_id = str(scenario.get("sourceActionId") or "")
            action_type = str(scenario.get("actionType") or "")
            skill_id = ACTION_TYPE_TO_EXECUTION_SKILL.get(action_type, "new-product-validation")
            scenario_id = scenario.get("scenarioId", "")
            action_quality = quality_by_action_id.get(action_id) or {}
            readiness = action_quality.get("readiness") or scenario.get("actionReadiness") or "data_needed"
            status = action_readiness_to_handoff_status(readiness, gate_decision)
            blocked = [] if status == "ready" else list(action_quality.get("readinessReasons") or ["action readiness is not executable"])
            priority = derive_priority(score_band, recommended_path, gate_decision)
            source_action = scenario.get("sourceAction") or {}
            handoffs.append({
                "handoffId": f"{opportunity_id}__{scenario_id}__{skill_id}",
                "actionId": action_id,
                "actionType": action_type,
                "actionReadiness": readiness,
                "executionSkill": skill_id,
                "executionStage": "content" if scenario.get("scenarioType") == "content_side" else "shelf",
                "scenarioRef": (
                    f"blueprints/execution_blueprint.json#"
                    f"{blueprint.get('blueprintId')}/{scenario_id}"
                ),
                "sliceKey": scenario.get("scenarioType"),
                "inputs": {
                    "scenarioPtr": (
                        f"$.blueprints[?(@.opportunityId=='{opportunity_id}')]"
                        f".scenarios[?(@.scenarioId=='{scenario_id}')]"
                    ),
                    "actionCandidatePtr": source_action.get("actionCandidatePtr"),
                    "actionQualityPtr": source_action.get("actionQualityPtr"),
                    "requires": [
                        "scenario.sourceAction.actionCandidatePtr",
                        "scenario.sourceAction.actionQualityPtr",
                    ],
                },
                "status": status,
                "blockedReasons": blocked,
                "priorityHint": priority,
                "traceCoverage": trace_coverage_for(skill_id),
            })
        return handoffs

    for skill_id, rule in ROUTING_TABLE.items():
        path_filter = rule.get("recommendedPathFilter")
        if path_filter and not path_filter(recommended_path):
            continue

        if rule.get("opportunityLevel"):
            blocked = gather_block_reasons({}, blueprint, rule["requires"])
            status = derive_status(score_band, gate_decision, blocked)
            priority = derive_priority(score_band, recommended_path, gate_decision)
            handoffs.append({
                "handoffId": f"{opportunity_id}__opportunity_level__{skill_id}",
                "executionSkill": skill_id,
                "executionStage": rule["stage"],
                "scenarioRef": f"blueprints/execution_blueprint.json#{blueprint.get('blueprintId')}",
                "sliceKey": None,
                "inputs": {
                    "blueprintPtr": f"$.blueprints[?(@.opportunityId=='{opportunity_id}')]",
                    "requires": rule["requires"],
                },
                "status": status,
                "blockedReasons": blocked,
                "priorityHint": priority,
                "traceCoverage": trace_coverage_for(skill_id),
            })
            continue

        for scenario in scenarios:
            if not rule["scenarioFilter"](scenario):
                continue
            scenario_id = scenario.get("scenarioId", "")
            blocked = gather_block_reasons(scenario, blueprint, rule["requires"])
            status = derive_status(score_band, gate_decision, blocked)
            priority = derive_priority(score_band, recommended_path, gate_decision)
            handoffs.append({
                "handoffId": f"{opportunity_id}__{scenario_id}__{skill_id}",
                "executionSkill": skill_id,
                "executionStage": rule["stage"],
                "scenarioRef": (
                    f"blueprints/execution_blueprint.json#"
                    f"{blueprint.get('blueprintId')}/{scenario_id}"
                ),
                "sliceKey": (scenario.get("slicePointer") or {}).get("sliceType"),
                "inputs": {
                    "scenarioPtr": (
                        f"$.blueprints[?(@.opportunityId=='{opportunity_id}')]"
                        f".scenarios[?(@.scenarioId=='{scenario_id}')]"
                    ),
                    "requires": rule["requires"],
                },
                "status": status,
                "blockedReasons": blocked,
                "priorityHint": priority,
                "traceCoverage": trace_coverage_for(skill_id),
            })

    return handoffs


def build_opportunity_handoff(blueprint: dict[str, Any],
                                ranked_meta: dict[str, Any],
                                theme_provenance: dict[str, Any] | None = None,
                                multi_theme: bool = False,
                                optimization_hints: list[dict[str, Any]] | None = None,
                                quality_by_action_id: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    gate_base = ((ranked_meta.get("baseScoreTrace") or {}).get("decision") or "")
    gate_client = ((ranked_meta.get("clientAdjustedScoreTrace") or {}).get("decision") or "")
    handoffs = build_handoffs_for_blueprint(
        blueprint,
        ranked_meta,
        gate_base,
        gate_client,
        quality_by_action_id=quality_by_action_id,
    )
    
    # P7-A.X-5: theme-based routing — multi-theme only, single-theme/primary
    # short-circuits with empty weights → preserves insertion order → g1 byte-stable.
    theme_key = None
    theme_label = None
    if isinstance(theme_provenance, dict):
        theme_key = theme_provenance.get("themeKey")
        theme_label = theme_provenance.get("label")
    weights = theme_priority_routing(theme_key) if multi_theme else {}
    if weights:
        # Stable sort: ready handoffs with higher weight float earlier;
        # blocked/skipped retain relative order; original index breaks ties.
        indexed = list(enumerate(handoffs))
        def sort_key(pair):
            i, ho = pair
            status_rank = 0 if ho.get("status") == "ready" else 1
            weight = weights.get(ho.get("executionSkill"), 0)
            return (status_rank, -weight, i)
        indexed.sort(key=sort_key)
        handoffs = [ho for _, ho in indexed]
    
    # Attach themeRoutingHint to each handoff (optional metadata field).
    # Single-theme: hint omitted entirely → g1 byte-stable.
    if multi_theme and theme_key:
        for ho in handoffs:
            ho["themeRoutingHint"] = {
                "themeKey": theme_key,
                "label": theme_label or "",
                "weight": weights.get(ho.get("executionSkill"), 0),
            }
    
    # P7-D-4: 反向证据通路 — 把 candidate.optimizationHints 按 actionHint 挂到匹配的
    # executionSkill handoff 上。多卡/单卡都生效；空 hints 时不写出字段，保持 g1 字节稳定。
    hints_list = [h for h in (optimization_hints or []) if isinstance(h, dict)]
    if hints_list:
        skill_to_refs: dict[str, list[dict[str, Any]]] = {}
        for hint in hints_list:
            action_skills = hint.get("actionHint") or []
            if isinstance(action_skills, str):
                action_skills = [action_skills]
            ref = {
                "stage": hint.get("stage") or "",
                "type": hint.get("type") or "",
                "evidenceIds": list(hint.get("evidenceIds") or []),
                "text": hint.get("text") or "",
            }
            for sk in action_skills:
                skill_to_refs.setdefault(str(sk), []).append(ref)
        for ho in handoffs:
            refs = skill_to_refs.get(str(ho.get("executionSkill")), [])
            if refs:
                ho["counterEvidenceRefs"] = refs

    bp_id = blueprint.get("blueprintId")
    bp_source_trace = blueprint.get("sourceTrace", {}) or {}
    score_snapshot_ref = bp_source_trace.get("scoreSnapshotRef")
    five_dim_trace_ref = (
        f"blueprints/execution_blueprint.json#blueprints/{bp_id}/sourceTrace/fiveDimensionTrace"
        if bp_id else None
    )
    trace_coverage_rollup = {
        ho["executionSkill"]: ho.get("traceCoverage") or trace_coverage_for(ho["executionSkill"])
        for ho in handoffs
    }
    result = {
        "opportunityId": blueprint["opportunityId"],
        "blueprintId": bp_id,
        "scoreBand": blueprint.get("scoreBand"),
        "recommendedPath": blueprint.get("recommendedPath") or ranked_meta.get("recommendedPath"),
        "gateDecision": {"base": gate_base, "clientAdjusted": gate_client},
        "sideRouting": blueprint.get("sideRouting") or {
            "shelfSide": any(s.get("scenarioType") == "shelf_side" for s in blueprint.get("scenarios", []) or []),
            "contentSide": any(s.get("scenarioType") == "content_side" for s in blueprint.get("scenarios", []) or []),
        },
        "sourceTrace": bp_source_trace,
        "scoreSnapshotRef": score_snapshot_ref,
        "fiveDimensionTraceRef": five_dim_trace_ref,
        "traceCoverageRollup": trace_coverage_rollup,
        "executionHandoffs": handoffs,
        "materialGapsCount": len(blueprint.get("materialGaps", []) or []),
    }
    # Surface themeProvenance at opportunity level only in multi-theme;
    # single-theme path returns identical schema → g1 byte-stable.
    if multi_theme and theme_key:
        result["themeProvenance"] = {
            "themeKey": theme_key,
            "label": theme_label or "",
        }
    return result


# ---------------------------------------------------------------------------
# Decision summary (md / html)
# ---------------------------------------------------------------------------

def _join_inline(value: Any) -> str:
    if value is None or value == []:
        return "—"
    if isinstance(value, list):
        return ", ".join(str(item) for item in value if item not in (None, "")) or "—"
    return str(value)


def _render_label(render_map: dict[str, Any], section: str, key: Any, default: str | None = None) -> str:
    if key is None or key == "":
        return default or "—"
    section_map = render_map.get(section) if isinstance(render_map, dict) else None
    if isinstance(section_map, dict):
        value = section_map.get(str(key))
        if isinstance(value, str) and value:
            return value
    return default or str(key)


def _dimension_label(render_map: dict[str, Any], dim: str) -> str:
    return _render_label(render_map, "dimension", dim, dim)


def _quality_status_label(render_map: dict[str, Any], status: Any) -> str:
    return _render_label(render_map, "qualityStatus", status, "待确认")


def _status_label(render_map: dict[str, Any], status: Any) -> str:
    return _render_label(render_map, "status", status, "待确认")


def _skill_label(render_map: dict[str, Any], skill_id: Any) -> str:
    return _render_label(render_map, "skill", skill_id, str(skill_id or "未知动作"))


def _stage_label(render_map: dict[str, Any], stage: Any) -> str:
    return _render_label(render_map, "stage", stage, str(stage or "未分组"))


def _path_label(render_map: dict[str, Any], path: Any) -> str:
    return _render_label(render_map, "path", path, str(path or "待判断"))


def _severity_label(render_map: dict[str, Any], severity: Any) -> str:
    return _render_label(render_map, "severity", severity, str(severity or "中"))


def _source_bucket_from_path(value: Any) -> str:
    text = str(value or "")
    if "demand" in text:
        return "demand"
    if "trend" in text:
        return "trend"
    if "visual" in text:
        return "visual"
    if "metric" in text:
        return "metric"
    if "shelf" in text:
        return "shelf"
    return "unknown"


def _gap_source_label(render_map: dict[str, Any], gap: dict[str, Any]) -> str:
    bucket = _source_bucket_from_path(
        gap.get("missingFieldPath") or gap.get("sourceRef") or gap.get("gapType")
    )
    return _render_label(render_map, "gapSource", bucket, "证据链")


def _dimension_trace_summary(dim: str, node: dict[str, Any]) -> str:
    if dim == "visual":
        primary = node.get("promiseIds")
    elif dim == "metric":
        primary = node.get("sourceMetricRefs") or node.get("metricGroups")
    else:
        primary = node.get("signalIds")
    evidence = node.get("evidenceIds")
    facts = node.get("dimensionFactRefs")
    parts = [
        f"ids={_join_inline(primary)}",
        f"evidence={_join_inline(evidence)}",
        f"facts={len(facts) if isinstance(facts, list) else 0}",
    ]
    return "; ".join(parts)


def _trace_coverage_summary(trace_coverage: dict[str, Any] | None,
                            render_map: dict[str, Any] | None = None) -> str:
    render_map = render_map or {}
    tc = trace_coverage or {}
    required = [_dimension_label(render_map, d) for d in (tc.get("requiredDimensions") or [])]
    context = [_dimension_label(render_map, d) for d in (tc.get("contextDimensions") or [])]
    return (
        f"必须依赖：{_join_inline(required)}；"
        f"参考判断：{_join_inline(context)}"
    )


def _dimension_counts(node: dict[str, Any], dim: str) -> tuple[int, int, int]:
    if dim == "visual":
        primary = node.get("promiseIds") or []
    elif dim == "metric":
        primary = node.get("sourceMetricRefs") or node.get("metricGroups") or []
    else:
        primary = node.get("signalIds") or []
    evidence = node.get("evidenceIds") or []
    facts = node.get("dimensionFactRefs") or []
    return (
        len(primary) if isinstance(primary, list) else int(bool(primary)),
        len(evidence) if isinstance(evidence, list) else int(bool(evidence)),
        len(facts) if isinstance(facts, list) else int(bool(facts)),
    )


def _visible_gap_line(
    gap: dict[str, Any],
    gap_labels: dict[str, dict[str, str]],
    render_map: dict[str, Any],
) -> str:
    gtype = gap.get("gapType")
    return (
        f"{label_for(gap_labels, gtype, 'zh')}；"
        f"严重度：{_severity_label(render_map, gap.get('severity'))}；"
        f"来源：{_gap_source_label(render_map, gap)}"
    )


def _business_next_step(
    opp: dict[str, Any],
    gap_labels: dict[str, dict[str, str]],
    render_map: dict[str, Any],
) -> str:
    blocked = [ho for ho in (opp.get("executionHandoffs") or []) if ho.get("status") == "blocked"]
    if not blocked:
        ready_skills = [
            _skill_label(render_map, ho.get("executionSkill"))
            for ho in (opp.get("executionHandoffs") or [])
            if ho.get("status") == "ready"
        ]
        return "可直接进入执行：" + _join_inline(ready_skills[:5])
    first_refs = blocked[0].get("materialGapRefs") or []
    if first_refs:
        ref = first_refs[0]
        return (
            f"先补齐{label_for(gap_labels, ref.get('gapType'), 'zh')}，"
            f"再推进{_skill_label(render_map, blocked[0].get('executionSkill'))}。"
        )
    return f"先处理阻断原因，再推进{_skill_label(render_map, blocked[0].get('executionSkill'))}。"


def render_md(
    bundle: dict[str, Any],
    gap_labels: dict[str, dict[str, str]] | None = None,
    render_map: dict[str, Any] | None = None,
) -> str:
    gap_labels = gap_labels or {}
    render_map = render_map or {}
    lines: list[str] = []
    lines.append(f"# 机会动作卡 — {bundle.get('taskId', '')}\n")
    lines.append(f"生成时间：{bundle.get('createdAt')}\n")

    qe = bundle.get("qualityEval") or {}
    tallies = bundle.get("handoffTallies") or {}
    chain_state = "可执行" if qe.get("overallPass") else "存在执行阻断"
    lines.append(f"机会数：{bundle.get('opportunityCount', 0)}")
    lines.append(f"执行链状态：{chain_state}")
    lines.append(
        f"可执行动作：{tallies.get('ready', 0)}；"
        f"需补证据：{tallies.get('blocked', 0)}；"
        f"暂不执行：{tallies.get('skipped', 0)}\n"
    )
    lines.append("[查看完整机会推理卡片报告](reasoning_card_report.html)\n")

    lines.append("## 机会动作卡\n")

    for opp in bundle.get("opportunityHandoffs", []) or []:
        lines.append(f"### 机会 {opp.get('opportunityId')}\n")
        sr = opp.get("sideRouting") or {}
        lines.append(
            f"- 评分档位：{opp.get('scoreBand') or '待确认'}\n"
            f"- 建议路径：{_path_label(render_map, opp.get('recommendedPath'))}\n"
            f"- 适用方向：货架承接={'是' if sr.get('shelfSide') else '否'}；"
            f"内容种草={'是' if sr.get('contentSide') else '否'}\n"
            f"- 下一步：{_business_next_step(opp, gap_labels, render_map)}"
        )
        lines.append("")

        lines.append("#### 证据覆盖\n")
        fdt = ((opp.get("sourceTrace") or {}).get("fiveDimensionTrace") or {})
        if isinstance(fdt, dict) and fdt:
            lines.append("| 维度 | 覆盖状态 | 覆盖说明 |")
            lines.append("|------|----------|----------|")
            for dim in ("demand", "trend", "visual", "metric", "shelf"):
                node = fdt.get(dim) or {}
                if not isinstance(node, dict):
                    node = {}
                source_count, evidence_count, fact_count = _dimension_counts(node, dim)
                lines.append(
                    f"| {_dimension_label(render_map, dim)} "
                    f"| {_quality_status_label(render_map, node.get('qualityStatus'))} "
                    f"| 信号/指标 {source_count}；证据 {evidence_count}；评分事实 {fact_count} |"
                )
        lines.append("")

        lines.append("#### 动作与证据依赖\n")
        lines.append("| 状态 | 优先级 | 动作项 | 场景 | 证据依赖 | 需补证据 |")
        lines.append("|------|--------|--------|------|----------|----------|")
        for ho in opp.get("executionHandoffs") or []:
            gap_refs = ho.get("materialGapRefs") or []
            gap_text = "—"
            if gap_refs:
                gap_text = "；".join(
                    _visible_gap_line(ref, gap_labels, render_map)
                    for ref in gap_refs
                    if isinstance(ref, dict)
                )
            lines.append(
                f"| {_status_label(render_map, ho.get('status'))} "
                f"| {ho.get('priorityHint') or '—'} "
                f"| {_skill_label(render_map, ho.get('executionSkill'))} "
                f"| {_stage_label(render_map, ho.get('executionStage'))} "
                f"| {_trace_coverage_summary(ho.get('traceCoverage'), render_map)} "
                f"| {gap_text} |"
            )
        lines.append("")

        lines.append("### 证据链详情")
        lines.append("<details>")
        lines.append("<summary>展开技术溯源字段</summary>\n")
        lines.append(f"- scoreSnapshotRef: `{opp.get('scoreSnapshotRef')}`")
        lines.append(f"- fiveDimensionTraceRef: `{opp.get('fiveDimensionTraceRef')}`")
        lines.append(
            "- sourceTrace.primarySignals: "
            f"`{json.dumps(((opp.get('sourceTrace') or {}).get('primarySignals') or {}), ensure_ascii=False)}`"
        )
        lines.append("")
        lines.append("| handoffId | executionSkill | scenarioRef | traceCoverage | materialGapRefs |")
        lines.append("|-----------|----------------|-------------|---------------|-----------------|")
        for ho in opp.get("executionHandoffs") or []:
            lines.append(
                f"| `{ho.get('handoffId')}` "
                f"| `{ho.get('executionSkill')}` "
                f"| `{ho.get('scenarioRef')}` "
                f"| `{json.dumps(ho.get('traceCoverage') or {}, ensure_ascii=False)}` "
                f"| `{json.dumps(ho.get('materialGapRefs') or [], ensure_ascii=False)}` |"
            )
        lines.append("</details>\n")

    gaps = bundle.get("materialGapsRollup") or []
    if gaps:
        lines.append("## 需补证据汇总\n")
        for g in gaps:
            lines.append(f"- 机会 {g.get('opportunityId')}：{_visible_gap_line(g, gap_labels, render_map)}")
        lines.append("")

    edges = bundle.get("gapImpactGraph") or []
    if edges:
        lines.append("## 技术溯源：gapImpactGraph\n")
        lines.append("<details>")
        lines.append("<summary>展开 gapImpactGraph</summary>\n")
        lines.append("| severity | mode | gapId | gapType | handoff | status |")
        lines.append("|----------|------|-------|---------|---------|--------|")
        for e in edges:
            lines.append(
                f"| {e.get('severity')} "
                f"| {e.get('mode')} "
                f"| `{e.get('gapId')}` "
                f"| `{e.get('gapType')}` "
                f"| `{e.get('handoffId')}` "
                f"| {e.get('handoffStatus')} |"
            )
        lines.append("</details>")
        lines.append("")

    qe_issues = (bundle.get("qualityEval") or {}).get("issues") or []
    qe_warns = (bundle.get("qualityEval") or {}).get("warnings") or []
    if qe_issues or qe_warns:
        lines.append("## 执行链质量判断\n")
        if qe_issues:
            lines.append("### 阻断")
            for i in qe_issues:
                lines.append(f"- {i}")
            lines.append("")
        if qe_warns:
            lines.append("### 预警")
            for w in qe_warns:
                lines.append(f"- {w}")
            lines.append("")
    return "\n".join(lines)


def render_html(
    bundle: dict[str, Any],
    gap_labels: dict[str, dict[str, str]] | None = None,
    render_map: dict[str, Any] | None = None,
) -> str:
    gap_labels = gap_labels or {}
    render_map = render_map or {}

    def esc(value: Any) -> str:
        if value is None or value == "":
            return "—"
        return html.escape(str(value), quote=True)

    def code(value: Any) -> str:
        return f"<code>{esc(value)}</code>"

    def status_badge(status: str | None) -> str:
        cls = esc(status or "unknown")
        label = esc(_status_label(render_map, status))
        return f'<span class="status {cls}">{label}</span>'

    def inline_dims(value: Any) -> str:
        if not value:
            return '<span class="muted">—</span>'
        if isinstance(value, list):
            labels = [_dimension_label(render_map, str(item)) for item in value]
            return "、".join(esc(item) for item in labels) or '<span class="muted">—</span>'
        return esc(value)

    def gap_refs_html(refs: list[dict[str, Any]] | None) -> str:
        items = [ref for ref in (refs or []) if isinstance(ref, dict)]
        if not items:
            return '<span class="muted">—</span>'
        lines = ['<ul class="gaprefs">']
        for ref in items:
            lines.append(
                "<li>"
                f"<strong>{esc(label_for(gap_labels, ref.get('gapType'), 'zh'))}</strong>"
                f"<span>严重度：{esc(_severity_label(render_map, ref.get('severity')))}</span>"
                f"<small>来源：{esc(_gap_source_label(render_map, ref))}</small>"
                "</li>"
            )
        lines.append("</ul>")
        return "".join(lines)

    def dimension_rows(fdt: dict[str, Any]) -> str:
        rows: list[str] = []
        for dim in ("demand", "trend", "visual", "metric", "shelf"):
            node = fdt.get(dim) if isinstance(fdt, dict) else {}
            if not isinstance(node, dict):
                node = {}
            source_count, evidence_count, fact_count = _dimension_counts(node, dim)
            rows.append(
                "<tr>"
                f"<th>{esc(_dimension_label(render_map, dim))}</th>"
                f"<td><span class=\"quality {esc(node.get('qualityStatus') or 'unknown')}\">"
                f"{esc(_quality_status_label(render_map, node.get('qualityStatus')))}</span></td>"
                f"<td>信号/指标 {esc(source_count)}；证据 {esc(evidence_count)}；评分事实 {esc(fact_count)}</td>"
                "</tr>"
            )
        return "".join(rows)

    def technical_json(value: Any) -> str:
        return html.escape(json.dumps(value, ensure_ascii=False, indent=2), quote=False)

    def technical_handoff_rows(opp: dict[str, Any]) -> str:
        rows: list[str] = []
        for ho in opp.get("executionHandoffs") or []:
            rows.append(
                "<tr>"
                f"<td>{code(ho.get('handoffId'))}</td>"
                f"<td>{code(ho.get('executionSkill'))}</td>"
                f"<td>{code(ho.get('scenarioRef'))}</td>"
                f"<td><pre>{technical_json(ho.get('traceCoverage') or {})}</pre></td>"
                f"<td><pre>{technical_json(ho.get('materialGapRefs') or [])}</pre></td>"
                "</tr>"
            )
        return "".join(rows)

    qe = bundle.get("qualityEval") or {}
    tallies = bundle.get("handoffTallies") or {}
    title = f"机会动作卡 — {bundle.get('taskId', '')}"
    chain_state = "可执行" if qe.get("overallPass") else "存在执行阻断"

    parts: list[str] = [
        "<!doctype html>",
        "<html><head><meta charset=\"utf-8\">",
        f"<title>{esc(title)}</title>",
        "<style>",
        ":root{color-scheme:light;--ink:#162026;--muted:#65717c;--line:#d9e0e6;"
        "--soft:#f7f9fb;--ready:#177245;--blocked:#b42318;--skipped:#725c00;--accent:#2457c5}",
        "*{box-sizing:border-box}body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"
        "'Segoe UI',sans-serif;color:var(--ink);background:#fff;line-height:1.5}",
        "main{max-width:1240px;margin:0 auto;padding:28px 24px 56px}",
        "header{border-bottom:1px solid var(--line);padding-bottom:18px;margin-bottom:22px}",
        "h1{font-size:28px;line-height:1.2;margin:0 0 10px}h2{font-size:21px;margin:0 0 12px}"
        "h3{font-size:15px;margin:22px 0 10px;color:#25313a}",
        "p{margin:8px 0}.lead{font-size:15px;color:#38444d;max-width:860px}",
        ".summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:16px}",
        ".metric{border:1px solid var(--line);background:var(--soft);padding:10px;border-radius:6px}"
        ".metric b{display:block;font-size:20px}.metric span{color:var(--muted);font-size:12px}",
        ".opportunity-card{border:1px solid var(--line);border-radius:8px;padding:18px;margin:18px 0 24px;background:#fff}",
        ".meta{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 14px}.pill{border:1px solid var(--line);"
        "border-radius:999px;padding:4px 9px;font-size:12px;background:var(--soft)}",
        "table{width:100%;border-collapse:collapse;margin:10px 0 16px;font-size:13px}"
        "th,td{border:1px solid var(--line);padding:8px 9px;vertical-align:top;text-align:left}"
        "th{background:#f2f5f8;font-weight:600}",
        ".handoff-table th:nth-child(1),.handoff-table td:nth-child(1){width:82px}"
        ".handoff-table th:nth-child(2),.handoff-table td:nth-child(2){width:92px}",
        "code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;background:#f2f5f8;"
        "border:1px solid #e5ebf0;border-radius:4px;padding:1px 4px;font-size:12px}",
        "pre{white-space:pre-wrap;margin:0;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px}",
        ".status{display:inline-block;border-radius:999px;padding:2px 8px;font-size:12px;font-weight:700}"
        ".status.ready{background:#e8f6ef;color:var(--ready)}.status.blocked{background:#fdeceb;color:var(--blocked)}"
        ".status.skipped{background:#fff7d6;color:var(--skipped)}",
        ".quality{font-weight:700}.quality.supported{color:var(--ready)}.quality.partial{color:#8a5b00}"
        ".quality.missing{color:var(--blocked)}",
        ".muted{color:var(--muted)}.refs{font-size:12px;color:var(--muted)}",
        ".report-link{display:inline-flex;margin-top:10px;color:var(--accent);font-weight:700;text-decoration:none}",
        ".gaprefs{margin:0;padding-left:16px}.gaprefs li{margin:0 0 6px}.gaprefs small{display:block;color:var(--muted)}",
        ".issues li{margin-bottom:6px}.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}"
        ".next-step{border-left:3px solid var(--accent);padding:8px 12px;background:#f6f8fc;margin:12px 0 14px}"
        "details.technical-trace{border:1px dashed var(--line);border-radius:6px;padding:10px;margin-top:14px;background:#fbfcfd}"
        "details.technical-trace summary{cursor:pointer;color:var(--muted);font-size:13px}",
        "@media(max-width:860px){main{padding:18px 12px}.grid2{grid-template-columns:1fr}table{font-size:12px}}",
        "</style></head><body><main>",
        f"<header><h1>{esc(title)}</h1>",
        "<p class=\"lead\">默认视图只展示业务动作、证据覆盖、阻断原因和下一步；完整技术溯源保留在折叠区。</p>",
        "<a class=\"report-link\" href=\"reasoning_card_report.html\">查看完整机会推理卡片报告</a>",
        f"<p class=\"muted\">生成时间：{esc(bundle.get('createdAt'))}</p>",
        "<div class=\"summary\">",
        f"<div class=\"metric\"><b>{esc(bundle.get('opportunityCount', 0))}</b><span>机会数</span></div>",
        f"<div class=\"metric\"><b>{esc(chain_state)}</b><span>执行链状态</span></div>",
        f"<div class=\"metric\"><b>{esc(tallies.get('ready', 0))}</b><span>可执行动作</span></div>",
        f"<div class=\"metric\"><b>{esc(tallies.get('blocked', 0))}</b><span>需补证据动作</span></div>",
        f"<div class=\"metric\"><b>{esc(qe.get('issueCount', 0))}</b><span>阻断数</span></div>",
        f"<div class=\"metric\"><b>{esc(qe.get('warningCount', 0))}</b><span>预警数</span></div>",
        "</div></header>",
    ]

    for opp in bundle.get("opportunityHandoffs", []) or []:
        sr = opp.get("sideRouting") or {}
        fdt = ((opp.get("sourceTrace") or {}).get("fiveDimensionTrace") or {})
        parts.extend([
            '<section class="opportunity-card">',
            f"<h2>机会 {esc(opp.get('opportunityId'))}</h2>",
            '<div class="meta">',
            f'<span class="pill">评分档位：{esc(opp.get("scoreBand"))}</span>',
            f'<span class="pill">建议路径：{esc(_path_label(render_map, opp.get("recommendedPath")))}</span>',
            f'<span class="pill">货架承接：{esc("是" if sr.get("shelfSide") else "否")}</span>',
            f'<span class="pill">内容种草：{esc("是" if sr.get("contentSide") else "否")}</span>',
            f'<span class="pill">需补证据：{esc(opp.get("materialGapsCount", 0))}</span>',
            "</div>",
            f"<div class=\"next-step\"><strong>下一步：</strong>{esc(_business_next_step(opp, gap_labels, render_map))}</div>",
            "<h3>证据覆盖</h3>",
            "<table><thead><tr><th>维度</th><th>覆盖状态</th><th>覆盖说明</th></tr></thead>",
            f"<tbody>{dimension_rows(fdt)}</tbody></table>",
            "<h3>动作与证据依赖</h3>",
            '<table class="handoff-table"><thead><tr><th>状态</th><th>优先级</th><th>动作项</th>'
            "<th>场景</th><th>证据依赖</th><th>需补证据</th></tr></thead><tbody>",
        ])
        for ho in opp.get("executionHandoffs") or []:
            tc = ho.get("traceCoverage") or {}
            parts.append(
                "<tr>"
                f"<td>{status_badge(ho.get('status'))}</td>"
                f"<td>{esc(ho.get('priorityHint'))}</td>"
                f"<td>{esc(_skill_label(render_map, ho.get('executionSkill')))}</td>"
                f"<td>{esc(_stage_label(render_map, ho.get('executionStage')))}</td>"
                f"<td><strong>必须依赖</strong>：{inline_dims(tc.get('requiredDimensions'))}"
                f"<br><strong>参考判断</strong>：{inline_dims(tc.get('contextDimensions'))}</td>"
                f"<td>{gap_refs_html(ho.get('materialGapRefs'))}</td>"
                "</tr>"
            )
        parts.append("</tbody></table>")
        blocked = [ho for ho in opp.get("executionHandoffs") or [] if ho.get("status") == "blocked"]
        if blocked:
            parts.append("<h3>阻断原因</h3><ul class=\"issues\">")
            for ho in blocked:
                reasons = ho.get("blockedReasons") or []
                parts.append(
                    f"<li><strong>{esc(_skill_label(render_map, ho.get('executionSkill')))}</strong>："
                    f"{esc('；'.join(str(r) for r in reasons) or '需补齐关键证据')}</li>"
                )
            parts.append("</ul>")
        parts.append(
            '<details class="technical-trace"><summary>证据链详情</summary>'
            "<table><tbody>"
            f"<tr><th>scoreSnapshotRef</th><td>{code(opp.get('scoreSnapshotRef'))}</td></tr>"
            f"<tr><th>fiveDimensionTraceRef</th><td>{code(opp.get('fiveDimensionTraceRef'))}</td></tr>"
            f"<tr><th>sourceTrace.primarySignals</th><td><pre>{technical_json(((opp.get('sourceTrace') or {}).get('primarySignals') or {}))}</pre></td></tr>"
            "</tbody></table>"
            "<table><thead><tr><th>handoffId</th><th>executionSkill</th><th>scenarioRef</th>"
            "<th>traceCoverage</th><th>materialGapRefs</th></tr></thead>"
            f"<tbody>{technical_handoff_rows(opp)}</tbody></table>"
            "</details>"
        )
        parts.append("</section>")

    gaps = bundle.get("materialGapsRollup") or []
    if gaps:
        parts.append("<section><h2>需补证据汇总</h2><table><thead><tr>"
                     "<th>机会</th><th>缺口</th><th>严重度</th><th>来源</th></tr></thead><tbody>")
        for gap in gaps:
            gtype = gap.get("gapType")
            parts.append(
                "<tr>"
                f"<td>{esc(gap.get('opportunityId'))}</td>"
                f"<td>{esc(label_for(gap_labels, gtype, 'zh'))}</td>"
                f"<td>{esc(_severity_label(render_map, gap.get('severity')))}</td>"
                f"<td>{esc(_gap_source_label(render_map, gap))}</td>"
                "</tr>"
            )
        parts.append("</tbody></table></section>")

    edges = bundle.get("gapImpactGraph") or []
    if edges:
        parts.append('<section><details class="technical-trace"><summary>gapImpactGraph</summary>'
                     "<table><thead><tr>"
                     "<th>Severity</th><th>Mode</th><th>GapId</th><th>Gap Type</th>"
                     "<th>Handoff</th><th>Status</th></tr></thead><tbody>")
        for edge in edges:
            parts.append(
                "<tr>"
                f"<td>{esc(edge.get('severity'))}</td>"
                f"<td>{esc(edge.get('mode'))}</td>"
                f"<td>{code(edge.get('gapId'))}</td>"
                f"<td>{esc(edge.get('gapType'))}</td>"
                f"<td>{code(edge.get('handoffId'))}</td>"
                f"<td>{status_badge(edge.get('handoffStatus'))}</td>"
                "</tr>"
            )
        parts.append("</tbody></table></details></section>")

    issues = qe.get("issues") or []
    warnings = qe.get("warnings") or []
    if issues or warnings:
        parts.append('<section><h2>执行链质量判断</h2><div class="grid2">')
        parts.append("<div><h3>阻断</h3><ul class=\"issues\">")
        for item in issues:
            parts.append(f"<li>{esc(item)}</li>")
        if not issues:
            parts.append('<li class="muted">无</li>')
        parts.append("</ul></div><div><h3>预警</h3><ul class=\"issues\">")
        for item in warnings:
            parts.append(f"<li>{esc(item)}</li>")
        if not warnings:
            parts.append('<li class="muted">无</li>')
        parts.append("</ul></div></div></section>")

    parts.append("</main></body></html>\n")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build opportunity-action-plan handoff bundle")
    p.add_argument("--artifact-root", required=True, type=Path)
    p.add_argument("--opportunity-id", default=None)
    p.add_argument("--gap-labels", type=Path, default=None,
                   help="override path to shared/gap_type_labels.json (default: auto-detect)")
    p.add_argument("--gap-impact-map", type=Path, default=None,
                   help="override path to shared/gap_impact_map.json (default: auto-detect)")
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    artifact_root: Path = args.artifact_root

    score_gate_path = artifact_root / "opportunity" / "score_gate_result.json"
    blueprint_path = artifact_root / "blueprints" / "execution_blueprint.json"
    if not blueprint_path.exists():
        legacy = artifact_root / "execution" / "execution_blueprint.json"
        if legacy.exists():
            blueprint_path = legacy
    resolved_path = artifact_root / "strategy" / "resolved_parameter_pack.json"
    action_candidate_matrix_path = artifact_root / "opportunity" / "action_candidate_matrix.json"
    action_quality_report_path = artifact_root / "opportunity" / "action_quality_report.json"

    json_out = artifact_root / "opportunity" / "opportunity_action_plan.json"
    md_out = artifact_root / "opportunity" / "opportunity_action_plan.md"
    html_out = artifact_root / "opportunity" / "opportunity_action_plan.html"

    if args.dry_run:
        for label, p in [("score_gate", score_gate_path), ("blueprint", blueprint_path),
                          ("resolved_pack", resolved_path),
                          ("action_candidate_matrix", action_candidate_matrix_path),
                          ("action_quality_report", action_quality_report_path),
                          ("json_out", json_out), ("md_out", md_out), ("html_out", html_out)]:
            print(f"  {label:14s} {'OK' if p.exists() else 'MISSING':8s} {p}")
        return

    if not score_gate_path.exists():
        print(f"ERROR: missing {score_gate_path}; run opportunity-score-gate", file=sys.stderr)
        sys.exit(1)
    if not blueprint_path.exists():
        print(f"ERROR: missing {blueprint_path}; run opportunity-execution-blueprint", file=sys.stderr)
        sys.exit(1)
    if not resolved_path.exists():
        print(f"ERROR: missing {resolved_path}; run parameter-pack-management", file=sys.stderr)
        sys.exit(1)

    score_gate = load_json(score_gate_path)
    blueprint_doc = load_json(blueprint_path)
    action_quality_report = load_json(action_quality_report_path) if action_quality_report_path.exists() else {}
    quality_by_action_id = action_quality_index(action_quality_report)
    
    # P7-A.X-5: Load candidate cards to retrieve themeProvenance.
    # Optional: missing file or no themeProvenance → single-theme fallback.
    candidate_cards_path = artifact_root / "insight" / "candidate_opportunity_cards.json"
    candidate_index: dict[str, dict[str, Any]] = {}
    multi_theme = False
    if candidate_cards_path.exists():
        try:
            cards_doc = load_json(candidate_cards_path)
            cards = cards_doc.get("candidateOpportunityCards") or []
            multi_theme = len(cards) > 1
            for card in cards:
                if isinstance(card, dict):
                    oid = card.get("opportunityId")
                    if oid:
                        candidate_index[str(oid)] = card
        except Exception:
            pass  # silently fall back to single-theme mode

    ranked_index = {
        str(item.get("opportunityId")): item
        for item in (score_gate.get("rankedOpportunityCards") or [])
        if isinstance(item, dict)
    }

    blueprints = blueprint_doc.get("blueprints") or []
    if args.opportunity_id:
        blueprints = [b for b in blueprints if b.get("opportunityId") == args.opportunity_id]

    opportunity_handoffs: list[dict[str, Any]] = []
    material_gaps_rollup: list[dict[str, Any]] = []

    for bp in blueprints:
        oid = bp.get("opportunityId")
        ranked_meta = ranked_index.get(str(oid), {})
        
        # P7-A.X-5: retrieve themeProvenance from candidate card
        card = candidate_index.get(str(oid), {})
        theme_provenance = card.get("themeProvenance") if isinstance(card, dict) else None
        optimization_hints = card.get("optimizationHints") if isinstance(card, dict) else None
        
        opp = build_opportunity_handoff(
            bp,
            ranked_meta,
            theme_provenance,
            multi_theme,
            optimization_hints,
            quality_by_action_id=quality_by_action_id,
        )
        opportunity_handoffs.append(opp)
        for gap in bp.get("materialGaps") or []:
            material_gaps_rollup.append({
                "opportunityId": oid,
                "gapId": gap.get("gapId"),
                "gapType": gap.get("gapType") or gap.get("kind"),
                "sourceRef": gap.get("sourceRef"),
                "missingFieldPath": gap.get("missingFieldPath"),
                "expectedSignalIds": gap.get("expectedSignalIds") or [],
                "evidenceOverlap": gap.get("evidenceOverlap") or [],
                "severity": gap.get("severity") or "medium",
                "severitySource": gap.get("severitySource"),
            })

    severity_rank = {"high": 0, "medium": 1, "low": 2}
    material_gaps_rollup.sort(key=lambda g: severity_rank.get(g.get("severity") or "medium", 1))

    content_os_root = detect_content_os_root(artifact_root)
    gap_labels = load_gap_labels(content_os_root, args.gap_labels)
    impact_rules = load_gap_impact_map(content_os_root, args.gap_impact_map)
    render_map = load_action_plan_render_map(content_os_root)

    # Promote ready handoffs to blocked when a high-severity gap blocks them.
    # This must happen BEFORE computing the impact graph and qualityEval so
    # that the graph carries truthful handoffStatus and the eval picks up
    # real high+blocks+blocked issues. Tallies are recounted AFTER promotion.
    promote_blocked_by_gaps(
        opportunity_handoffs, material_gaps_rollup, impact_rules, gap_labels
    )

    gap_impact_graph, handoff_gap_index, handoff_gap_index_by_opportunity = compute_gap_impact_graph(
        opportunity_handoffs, material_gaps_rollup, impact_rules, gap_labels
    )
    quality_eval = derive_quality_eval(
        gap_impact_graph, impact_rules, rollup=material_gaps_rollup
    )

    tallies = recount_handoff_tallies(opportunity_handoffs)
    ready, blocked, skipped = tallies["ready"], tallies["blocked"], tallies["skipped"]

    bundle = {
        "taskId": score_gate.get("taskId", ""),
        "skillName": "opportunity-action-plan",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "scoreGateRef": str(score_gate_path),
            "blueprintRef": str(blueprint_path),
            "resolvedParameterPackRef": str(resolved_path),
            "actionCandidateMatrixRef": str(action_candidate_matrix_path) if action_candidate_matrix_path.exists() else "",
            "actionQualityReportRef": str(action_quality_report_path) if action_quality_report_path.exists() else "",
        },
        "opportunityCount": len(opportunity_handoffs),
        "handoffTallies": tallies,
        "opportunityHandoffs": opportunity_handoffs,
        "materialGapsRollup": material_gaps_rollup,
        "gapImpactGraph": gap_impact_graph,
        "handoffGapIndex": handoff_gap_index,
        "handoffGapIndexByOpportunity": handoff_gap_index_by_opportunity,
        "qualityEval": quality_eval,
    }
    bundle["qualityEval"].setdefault("metrics", {})
    bundle["qualityEval"]["metrics"]["actionPlanRecomputeReadinessCount"] = 0

    with_lineage(
        bundle,
        [
            score_gate_path,
            blueprint_path,
            resolved_path,
            candidate_cards_path,
            action_candidate_matrix_path,
            action_quality_report_path,
            args.gap_labels or content_os_root / "skills/shared/gap_type_labels.json",
            args.gap_impact_map or content_os_root / "skills/shared/gap_impact_map.json",
            content_os_root / "skills/shared/action_plan_render_map.json",
        ],
        artifact_root=artifact_root,
    )
    write_json(json_out, bundle)
    write_text(md_out, render_md(bundle, gap_labels=gap_labels, render_map=render_map))
    write_text(html_out, render_html(bundle, gap_labels=gap_labels, render_map=render_map))
    print(
        f"OK  wrote {json_out}  ({len(opportunity_handoffs)} opp(s), "
        f"ready={ready} blocked={blocked} skipped={skipped}, "
        f"issues={quality_eval['issueCount']} warnings={quality_eval['warningCount']})"
    )


if __name__ == "__main__":
    main()
