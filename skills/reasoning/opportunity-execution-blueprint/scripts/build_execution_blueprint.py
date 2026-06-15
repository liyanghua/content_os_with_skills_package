#!/usr/bin/env python3
"""Build execution blueprints from scored opportunity cards + upstream reasoning signals.

Usage:
    python scripts/build_execution_blueprint.py \
        --artifact-root <path>   # e.g. projects/<project_id>/opportunity_tasks/<task_id>
        --content-os-root <path> # default: auto-detect from cwd
        [--opportunity-id op1]   # optional single opportunity
        [--opportunity-ids op1,op2]  # optional comma-separated list
        [--dry-run]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONTENT_OS_ROOT = Path(__file__).resolve().parents[4]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage


def derive_gap_id(opportunity_id: str, gap_type: str, *parts: Any) -> str:
    """Deterministic gapId = <opp>__<gapType>__<sha1[:8]>.

    Hash inputs collapse sourceRef / missingFieldPath / dimension into a
    stable key so the same upstream evidence always yields the same gapId
    across builder runs. When sourceRef is None we still hash missingFieldPath
    so per-stage / per-index gaps stay distinguishable.
    """
    raw = "|".join("" if p is None else str(p) for p in parts)
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:8]
    return f"{opportunity_id}__{gap_type}__{digest}"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be a JSON object")
    return data


def load_optional_json(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.exists():
        return None
    return load_json(path)


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


ACTION_TYPE_TO_SCENARIO_TYPE = {
    "title_optimizer": "shelf_side",
    "main_image_spec": "shelf_side",
    "detail_page_builder": "shelf_side",
    "link_fission": "shelf_side",
    "new_product_validation": "shelf_side",
    "modify_product": "shelf_side",
    "content_script": "content_side",
    "video_storyboard": "content_side",
}


def safe_id(value: Any) -> str:
    text = str(value or "unknown")
    cleaned = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in text)
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    return cleaned.strip("_") or "unknown"


def first_non_empty(*values: Any) -> str:
    for value in values:
        if value not in (None, "", []):
            return str(value)
    return ""


def group_actions_by_opportunity(actions: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for action in actions:
        oid = action.get("opportunityId")
        aid = action.get("actionId")
        if not oid or not aid:
            continue
        grouped.setdefault(str(oid), []).append(action)
    return grouped


def action_quality_index(action_quality_report: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    actions = (action_quality_report or {}).get("actions") or []
    return {
        str(action.get("actionId")): action
        for action in actions
        if isinstance(action, dict) and action.get("actionId")
    }


# ---------------------------------------------------------------------------
# Shared gap registry loaders (label table + impact map)
# ---------------------------------------------------------------------------

def load_gap_labels(content_os_root: Path) -> dict[str, dict[str, Any]]:
    path = content_os_root / "skills" / "shared" / "gap_type_labels.json"
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    labels = payload.get("labels") if isinstance(payload, dict) else None
    return labels if isinstance(labels, dict) else {}


def load_gap_impact_rules(content_os_root: Path) -> dict[str, dict[str, list[str]]]:
    path = content_os_root / "skills" / "shared" / "gap_impact_map.json"
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    rules = payload.get("rules") if isinstance(payload, dict) else None
    if not isinstance(rules, dict):
        return {}
    out: dict[str, dict[str, list[str]]] = {}
    for gap_type, rule in rules.items():
        if not isinstance(rule, dict):
            continue
        out[gap_type] = {
            "blocks": [s for s in (rule.get("blocks") or []) if isinstance(s, str)],
            "degrades": [s for s in (rule.get("degrades") or []) if isinstance(s, str)],
        }
    return out


def gap_severity(gap: dict[str, Any], labels: dict[str, dict[str, Any]]) -> str:
    sev = gap.get("severity")
    if sev in {"high", "medium", "low"}:
        return sev
    label = labels.get(gap.get("gapType") or "") or {}
    hint = label.get("severityHint") if isinstance(label, dict) else None
    return hint if hint in {"high", "medium", "low"} else "medium"


def find_card(cards: list[dict], opportunity_id: str) -> dict | None:
    for c in cards:
        if c.get("opportunityId") == opportunity_id:
            return c
    return None


def find_demand_signal(signals: list[dict], signal_id: str) -> dict | None:
    for s in signals:
        if s.get("signalId") == signal_id:
            return s
    return None


def find_visual_promise(promises: list[dict], promise_id: str) -> dict | None:
    for p in promises:
        if p.get("promiseId") == promise_id:
            return p
    return None


def find_shelf_signal(signals: list[dict], signal_id: str) -> dict | None:
    for s in signals:
        if s.get("signalId") == signal_id:
            return s
    return None


def as_list(value: Any) -> list[Any]:
    """Normalize scalar/list/null values into a flat list."""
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


def linked_signal_ids(card: dict[str, Any], stage: str) -> list[str]:
    return string_list(stage_chain(card, stage).get("signalIds"))


def stage_evidence_ids(card: dict[str, Any], stage: str) -> list[str]:
    stage_ids = string_list(stage_chain(card, stage).get("evidenceIds"))
    source_refs = string_list(card.get("sourceEvidenceRefs"))
    # Keep declaration order while deduplicating.
    seen: set[str] = set()
    result: list[str] = []
    for item in [*stage_ids, *source_refs]:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def supporting_evidence_ids(signal: dict[str, Any]) -> list[str]:
    return string_list(
        signal.get("supportingEvidenceIds")
        or signal.get("supportingEvidenceRefs")
        or signal.get("evidenceIds")
    )


def resolve_stage_signal(
    card: dict[str, Any],
    stage: str,
    signals: list[dict[str, Any]],
    id_field: str,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Resolve the signal for one card/stage without global fallbacks.

    Contract:
      1. If card.evidenceChain.<stage>.signalIds exists, only those IDs are eligible.
      2. If signalIds is absent, supportingEvidenceIds overlap may pick a signal.
      3. Otherwise the stage remains unresolved and materialGaps explain the gap.
    """
    expected_ids = linked_signal_ids(card, stage)
    stage_eids = stage_evidence_ids(card, stage)
    signal_by_id = {
        str(signal.get(id_field)): signal
        for signal in signals
        if isinstance(signal, dict) and signal.get(id_field)
    }

    resolution: dict[str, Any] = {
        "selectedId": None,
        "matchMode": "unresolved",
        "expectedIds": expected_ids,
        "evidenceOverlap": [],
        "unresolvedIds": [],
    }

    if expected_ids:
        for signal_id in expected_ids:
            match = signal_by_id.get(signal_id)
            if match:
                resolution["selectedId"] = signal_id
                resolution["matchMode"] = "signal_id"
                return match, resolution
        resolution["unresolvedIds"] = expected_ids
        return None, resolution

    stage_eid_set = set(stage_eids)
    if stage_eid_set:
        for signal in signals:
            signal_id = signal.get(id_field)
            overlap = sorted(stage_eid_set & set(supporting_evidence_ids(signal)))
            if signal_id and overlap:
                resolution["selectedId"] = str(signal_id)
                resolution["matchMode"] = "evidence_overlap"
                resolution["evidenceOverlap"] = overlap
                return signal, resolution

    return None, resolution


# ---------------------------------------------------------------------------
# Five-dimension trace helpers (P2-A1)
# ---------------------------------------------------------------------------

DIMENSION_FACT_KEYS = {
    "demand": "demandStrength",
    "trend": "trendStrength",
    "visual": "visualConsistency",
    "shelf": "shelfFit",
}

METRIC_GROUP_KEYS = (
    "contentEngagement",
    "marketCompetition",
    "ownProductPerformance",
    "dataQuality",
)


def quality_status(supported: bool, has_evidence: bool) -> str:
    if not supported:
        return "missing"
    return "supported" if has_evidence else "partial"


def resolve_metric_stage(card: dict, metric_matrix_data: dict) -> dict[str, Any]:
    """Compute metric resolution from card.metricSupport + sourceMetricRefs.

    Returns:
      { matchMode, sourceMetricRefs, metricGroups, warnings, unresolvedGroups }
    """
    refs = string_list(card.get("sourceMetricRefs"))
    metric_support = card.get("metricSupport") if isinstance(card.get("metricSupport"), dict) else {}
    matched_groups: list[str] = []
    for grp in METRIC_GROUP_KEYS:
        if grp in metric_support and metric_support.get(grp) is not None:
            matched_groups.append(grp)
        elif grp in (metric_matrix_data or {}) and metric_matrix_data.get(grp) is not None:
            matched_groups.append(grp)
    warnings_list = []
    dq = (metric_matrix_data or {}).get("dataQuality") or {}
    if isinstance(dq, dict):
        warnings_list = list(dq.get("warnings") or [])
    return {
        "matchMode": "metric_support" if matched_groups else "unresolved",
        "sourceMetricRefs": refs,
        "metricGroups": matched_groups,
        "warnings": warnings_list,
        "unresolvedGroups": [g for g in METRIC_GROUP_KEYS if g not in matched_groups],
    }


def build_five_dimension_trace(
    card: dict,
    signal_resolution: dict[str, dict[str, Any]],
    metric_resolution: dict[str, Any],
    visual_promise: dict | None,
    evaluation_matrix_data: dict | None,
) -> dict[str, Any]:
    """Build sourceTrace.fiveDimensionTrace for the given card.

    Per dimension fields (pointer-only; no inline values copied):
      demand   { signalIds, evidenceIds, dimensionFactRefs, qualityStatus }
      trend    { signalIds, evidenceIds, dimensionFactRefs, qualityStatus }
      visual   { promiseIds, evidenceIds, dimensionFactRefs, missingEvidenceRefs, qualityStatus }
      metric   { sourceMetricRefs, metricGroups, dimensionFactRefs, warnings, qualityStatus }
      shelf    { signalIds, evidenceIds, dimensionFactRefs, ownershipRefs, qualityStatus }
    """
    eval_block = None
    for entry in (evaluation_matrix_data or {}).get("opportunityEvaluations", []) or []:
        if isinstance(entry, dict) and entry.get("opportunityId") == card.get("opportunityId"):
            eval_block = entry
            break
    base_dim_facts = (eval_block or {}).get("baseDimensionFacts") or {}

    def dim_fact_ref(dim_key: str) -> list[str]:
        if not isinstance(base_dim_facts, dict) or dim_key not in base_dim_facts:
            return []
        return [
            f"insight/opportunity_evaluation_matrix.json#opportunityEvaluations/{card.get('opportunityId')}/baseDimensionFacts/{dim_key}"
        ]

    def stage_ids(stage: str, key: str) -> list[str]:
        chain = stage_chain(card, stage)
        return string_list(chain.get(key))

    trace: dict[str, Any] = {}
    for stage in ("demand", "trend"):
        sids = stage_ids(stage, "signalIds")
        eids = stage_ids(stage, "evidenceIds")
        resolved = (signal_resolution.get(stage) or {}).get("matchMode") not in (None, "unresolved")
        dim_refs = dim_fact_ref(DIMENSION_FACT_KEYS[stage])
        trace[stage] = {
            "signalIds": sids,
            "evidenceIds": eids,
            "dimensionFactRefs": dim_refs,
            "qualityStatus": quality_status(resolved or bool(sids), bool(eids) and bool(dim_refs)),
        }

    visual_chain = stage_chain(card, "visual")
    visual_promise_ids = string_list(visual_chain.get("signalIds")) or string_list(visual_chain.get("promiseIds"))
    visual_evidence_ids = string_list(visual_chain.get("evidenceIds"))
    missing_refs: list[str] = []
    if isinstance(visual_promise, dict):
        for idx, _ in enumerate(visual_promise.get("missingEvidence") or []):
            promise_id = visual_promise.get("promiseId")
            missing_refs.append(
                f"reasoning/visual_hypotheses.json#visualPromises/{promise_id}/missingEvidence/{idx}"
            )
    visual_resolved = (signal_resolution.get("visual") or {}).get("matchMode") not in (None, "unresolved")
    visual_dim_refs = dim_fact_ref(DIMENSION_FACT_KEYS["visual"])
    trace["visual"] = {
        "promiseIds": visual_promise_ids,
        "evidenceIds": visual_evidence_ids,
        "dimensionFactRefs": visual_dim_refs,
        "missingEvidenceRefs": missing_refs,
        "qualityStatus": quality_status(
            visual_resolved or bool(visual_promise_ids),
            bool(visual_evidence_ids) and bool(visual_dim_refs) and not missing_refs,
        ),
    }

    metric_groups = list(metric_resolution.get("metricGroups") or [])
    metric_dim_refs = []
    for dim in ("dataQuality", "contentPotential", "competitionGap", "executionFeasibility"):
        metric_dim_refs.extend(dim_fact_ref(dim))
    trace["metric"] = {
        "sourceMetricRefs": list(metric_resolution.get("sourceMetricRefs") or []),
        "metricGroups": metric_groups,
        "dimensionFactRefs": metric_dim_refs,
        "warnings": list(metric_resolution.get("warnings") or []),
        "qualityStatus": quality_status(
            bool(metric_groups),
            bool(metric_groups) and bool(metric_dim_refs) and not metric_resolution.get("warnings"),
        ),
    }

    shelf_chain = stage_chain(card, "shelf")
    shelf_signal_ids = string_list(shelf_chain.get("signalIds"))
    shelf_evidence_ids = string_list(shelf_chain.get("evidenceIds"))
    ownership_refs: list[str] = []
    metric_market = (card.get("metricSupport") or {}).get("marketCompetition") if isinstance(card.get("metricSupport"), dict) else None
    if isinstance(metric_market, dict) and "ownershipResolution" in metric_market:
        ownership_refs.append(
            f"insight/candidate_opportunity_cards.json#candidateOpportunityCards/{card.get('opportunityId')}/metricSupport/marketCompetition/ownershipResolution"
        )
    shelf_resolved = (signal_resolution.get("shelf") or {}).get("matchMode") not in (None, "unresolved")
    shelf_dim_refs = dim_fact_ref(DIMENSION_FACT_KEYS["shelf"])
    trace["shelf"] = {
        "signalIds": shelf_signal_ids,
        "evidenceIds": shelf_evidence_ids,
        "dimensionFactRefs": shelf_dim_refs,
        "ownershipRefs": ownership_refs,
        "qualityStatus": quality_status(
            shelf_resolved or bool(shelf_signal_ids),
            bool(shelf_evidence_ids) and bool(shelf_dim_refs),
        ),
    }
    return trace

# ---------------------------------------------------------------------------
# Scenario split logic
# ---------------------------------------------------------------------------

def decide_scenarios(card: dict, resolved_pack: dict | None) -> list[str]:
    """Return list of scenario identifiers for this opportunity card."""
    cross_stage = card.get("crossStagePatterns", [])
    scenarios = []

    # Shelf side is always generated if shelfFit evidence exists
    if any(p in cross_stage for p in ["demand_shelf_fit", "full_chain_thread",
                                       "trend_shelf_commercialization", "visual_shelf_consistency"]):
        scenarios.append("shelf_side")

    # Content side is generated if content potential exists
    if any(p in cross_stage for p in ["full_chain_thread", "demand_trend_alignment",
                                       "demand_visual_alignment"]):
        scenarios.append("content_side")

    # Fallback: always emit at least content_side
    if not scenarios:
        scenarios = ["content_side"]

    return scenarios


# ---------------------------------------------------------------------------
# Blueprint builders
# ---------------------------------------------------------------------------

def build_first_screen(demand_signal: dict | None, visual_promise: dict | None,
                        shelf_signal: dict | None, card: dict) -> dict:
    """Pointer struct for first-screen (hero image + headline) expression."""
    headline_ptr = None
    subline_ptr = None
    objection_hook_ptr = None

    if demand_signal:
        desired = demand_signal.get("desiredOutcome", "")
        pain = demand_signal.get("painOrJob", "")
        headline_ptr = {
            "sourceField": "demand_signals.desiredOutcome",
            "sourceRef": demand_signal.get("signalId"),
        }
        subline_ptr = {
            "sourceField": "demand_signals.painOrJob",
            "sourceRef": demand_signal.get("signalId"),
        }

    if demand_signal and demand_signal.get("topFear"):
        objection_hook_ptr = {
            "sourceField": "demand_signals.topFear",
            "sourceRef": demand_signal.get("signalId"),
        }

    proof_asset = None
    if visual_promise:
        proof_asset = {
            "sourceField": "visual_hypotheses.proofPattern",
            "sourceRef": visual_promise.get("promiseId"),
            "pattern": visual_promise.get("proofPattern"),
        }

    return {
        "headlinePtr": headline_ptr,
        "sublinePtr": subline_ptr,
        "objectionHookPtr": objection_hook_ptr,
        "proofAssetPtr": proof_asset,
        "keyTerms": card.get("keyTerms", []),
    }


def build_shot_list(visual_promise: dict | None, shelf_signal: dict | None,
                    vep_shelf: dict, scenario: str) -> list[dict]:
    """Ordered shot list as enum keys from render_map."""
    shots = []

    if scenario == "shelf_side":
        # Always include white background hero
        shots.append({"order": 1, "shotKey": "shot_white_background", "mandatory": True})
        # Close-up if we have material/structure evidence
        shots.append({"order": 2, "shotKey": "shot_close_up", "mandatory": True})
        if visual_promise and visual_promise.get("proofPattern") == "before-after try-on demonstration":
            shots.append({"order": 3, "shotKey": "shot_before_after", "mandatory": True})
        shots.append({"order": len(shots) + 1, "shotKey": "shot_proof_review", "mandatory": False})

        # Add mustShow from resolved vep if available
        must_show = vep_shelf.get("heroImage", {}).get("mustShow", [])
        for key in must_show:
            if not any(s["shotKey"] == key for s in shots):
                shots.append({"order": len(shots) + 1, "shotKey": key, "mandatory": False})

    else:  # content_side
        shots.append({"order": 1, "shotKey": "shot_real_use_scene", "mandatory": True})
        if visual_promise and visual_promise.get("proofPattern") == "before-after try-on demonstration":
            shots.append({"order": 2, "shotKey": "shot_before_after", "mandatory": True})
        shots.append({"order": len(shots) + 1, "shotKey": "shot_step_by_step", "mandatory": False})

    return shots


def build_detail_page_blocks(demand_signal: dict | None, visual_promise: dict | None,
                              shelf_signal: dict | None, card: dict) -> list[dict]:
    """Detail-page 4-block pointer structure."""
    blocks = [
        {
            "blockOrder": 1,
            "blockType": "selling_proof",
            "moduleKey": "detail_block_selling_proof",
            "contentPtr": {
                "sourceField": "demand_signals.desiredOutcome + visual_hypotheses.visualElements",
                "sourceRefs": [
                    demand_signal.get("signalId") if demand_signal else None,
                    visual_promise.get("promiseId") if visual_promise else None,
                ],
            },
            "requiredAssets": ["shot_before_after", "shot_close_up"],
        },
        {
            "blockOrder": 2,
            "blockType": "material_structure",
            "moduleKey": "detail_block_material_struct",
            "contentPtr": {
                "sourceField": "candidate_opportunity_cards.evidenceChain.shelf.keyFacts",
                "sourceRefs": [card.get("opportunityId")],
            },
            "requiredAssets": ["shot_material_macro", "shot_packaging_unbox"],
        },
        {
            "blockOrder": 3,
            "blockType": "objection_answer",
            "moduleKey": "detail_block_objection_q",
            "contentPtr": {
                "sourceField": "demand_signals.topFear + visual_hypotheses.missingEvidence",
                "sourceRefs": [
                    demand_signal.get("signalId") if demand_signal else None,
                    visual_promise.get("promiseId") if visual_promise else None,
                ],
            },
            "requiredAssets": ["shot_proof_review", "shot_failure_alternative"],
        },
        {
            "blockOrder": 4,
            "blockType": "review_proof",
            "moduleKey": "detail_block_review_proof",
            "contentPtr": {
                "sourceField": "candidate_opportunity_cards.evidenceChain.demand.summary",
                "sourceRefs": [card.get("opportunityId")],
            },
            "requiredAssets": ["shot_proof_review"],
        },
    ]
    return blocks


def build_shelf_repair(shelf_signal: dict | None, card: dict) -> dict:
    """Shelf-side gap repair directives."""
    if not shelf_signal:
        return {"repairNeeded": False, "directives": []}

    directives = []
    own_fit = shelf_signal.get("ownShelfFit", "")
    if own_fit == "medium":
        directives.append({
            "directiveType": "sku_differentiation",
            "priorityPtr": {
                "sourceField": "shelf_fit_report.competitorPattern",
                "sourceRef": shelf_signal.get("signalId"),
            },
        })
    if shelf_signal.get("priceBandFit") == "strong":
        directives.append({
            "directiveType": "price_band_hold",
        })

    return {"repairNeeded": bool(directives), "directives": directives}


def build_content_variants(demand_signal: dict | None, visual_promise: dict | None,
                           vep_content: dict, card: dict) -> list[dict]:
    """Content variant stubs for A/B testing.

    The before-after variant depends on a resolvable visual proof. When the
    visual evidence is missing (visual_proof_missing gap), we do NOT emit a
    placeholder pointer shell — we simply omit that variant. Emitting a
    {sourceField, sourceRef:null} shell on a ready slice is a lie the brief
    validator now rejects; an honest blueprint either binds a real ref or
    leaves the variant out for downstream gap handling.
    """
    variants = []
    scene_presets = vep_content.get("audienceFraming", {}).get("scenePresets", [])
    anchor_voices = vep_content.get("audienceFraming", {}).get("anchorVoices", [])

    # Primary variant: pain-resonance hook
    primary_hook = vep_content.get("script", {}).get("hookPattern", "hook_pain_resonance")
    primary_hook_key = primary_hook.split("|")[0].strip() if "|" in primary_hook else primary_hook
    variants.append({
        "variantId": "v_primary",
        "hookPatternKey": primary_hook_key,
        "sceneKey": scene_presets[0] if scene_presets else "scene_morning_rush",
        "voiceKey": anchor_voices[0] if anchor_voices else "voice_self_talk",
        "contentPtr": {
            "sourceField": "demand_signals.scenario",
            "sourceRef": demand_signal.get("signalId") if demand_signal else None,
        },
    })

    # Secondary variant: before-after hook — only when visual proof resolves.
    if visual_promise and visual_promise.get("promiseId"):
        variants.append({
            "variantId": "v_before_after",
            "hookPatternKey": "hook_before_after",
            "sceneKey": scene_presets[1] if len(scene_presets) > 1 else "scene_date_prep",
            "voiceKey": anchor_voices[1] if len(anchor_voices) > 1 else "voice_peer_talk",
            "contentPtr": {
                "sourceField": "visual_hypotheses.proofPattern",
                "sourceRef": visual_promise.get("promiseId"),
                "pattern": visual_promise.get("proofPattern"),
            },
        })

    return variants


def build_render_enums_for_scenario(
    scenario: str,
    vep_content: dict,
    scenario_policy: dict[str, Any] | None,
) -> dict[str, Any]:
    policy = (scenario_policy or {}).get(scenario) or {}
    if not isinstance(policy, dict):
        policy = {}

    hook_patterns = policy.get("hookPatterns")
    if not isinstance(hook_patterns, list) or not hook_patterns:
        fallback_hook = vep_content.get("script", {}).get("hookPattern", "hook_pain_resonance")
        hook_patterns = [fallback_hook]

    must_avoid = policy.get("mustAvoidPhrases")
    if not isinstance(must_avoid, list):
        must_avoid = vep_content.get("script", {}).get("mustAvoid", [])

    return {
        "languageRegister": policy.get(
            "languageRegister",
            vep_content.get("script", {}).get("languageRegister", "register_casual_zh_cn"),
        ),
        "hookPatterns": hook_patterns,
        "mustAvoidPhrases": must_avoid,
    }


def build_link_fission_hints(card: dict, resolved_pack: dict | None) -> dict:
    """Link-fission strategy hints from client opportunity policy."""
    cop = (resolved_pack or {}).get("clientOpportunityPolicy", {})
    lf_rule = next(
        (r for r in cop.get("policyRules", []) if r.get("ruleType") == "linkFission"),
        None,
    )

    def normalize_dimension_key(value: Any) -> str | None:
        key = str(value or "").strip()
        if not key:
            return None
        return key if key.startswith("dim_") else f"dim_{key}"

    dimensions = []
    dimension_source = []
    if isinstance(lf_rule, dict) and isinstance(lf_rule.get("dimensions"), list):
        dimension_source = lf_rule.get("dimensions") or []
    elif isinstance(cop.get("linkSplitMethod"), dict):
        dimension_source = cop.get("linkSplitMethod", {}).get("dimensions") or []

    if lf_rule:
        rule_id = lf_rule.get("ruleId")
        for dim in dimension_source:
            dimension_key = normalize_dimension_key(dim.get("key") if isinstance(dim, dict) else dim)
            if not dimension_key:
                continue
            dimensions.append({
                "dimensionKey": dimension_key,
                "splitExamplesPtr": {
                    "sourceField": "client_opportunity_policy.linkSplitMethod.splitPaths",
                    "sourceRef": rule_id,
                },
            })

    return {
        "fissionRuleRef": lf_rule.get("ruleId") if lf_rule else None,
        "recommendedDimensions": dimensions,
        "guardrailsPtr": {
            "sourceField": "client_opportunity_policy.linkSplitMethod.guardrails",
            "sourceRef": lf_rule.get("ruleId") if lf_rule else None,
        },
    }


def build_new_product_hypothesis(card: dict, demand_signal: dict | None,
                                  shelf_signal: dict | None) -> dict:
    """Hypothesis struct for new-product-validation skill."""
    demand_basis_ptr = None
    if demand_signal and demand_signal.get("signalId"):
        demand_basis_ptr = {
            "sourceField": "demand_signals.desiredOutcome",
            "sourceRef": demand_signal.get("signalId"),
        }

    shelf_gap_ptr = None
    if shelf_signal and shelf_signal.get("signalId"):
        shelf_gap_ptr = {
            "sourceField": "shelf_fit_report.competitorPattern",
            "sourceRef": shelf_signal.get("signalId"),
        }

    return {
        "hypothesisId": f"hyp_{card['opportunityId']}",
        "directionPtr": {
            "sourceField": "candidate_opportunity_cards.oneLineOpportunity",
            "sourceRef": card["opportunityId"],
        },
        "demandBasisPtr": demand_basis_ptr,
        "shelfGapPtr": shelf_gap_ptr,
        "validationNeeds": card.get("validationNeeds", []),
    }


def collect_material_gaps(
    card: dict,
    visual_promise: dict | None,
    shelf_signal: dict | None,
    signal_resolution: dict[str, dict[str, Any]] | None = None,
    demand_signals_data: dict | None = None,
    visual_hypotheses_data: dict | None = None,
    metric_resolution: dict[str, Any] | None = None,
    opportunity_id: str | None = None,
) -> list[dict]:
    """Emit neutral gap pointers across all upstream signals.

    Reasoning artifact contract: each gap carries gapId (deterministic
    join key), gapType (enum), sourceRef + missingFieldPath (pointers
    into upstream artifact), severity + severitySource. Validators
    reject any gap missing gapId or severitySource.
    """
    gaps: list[dict] = []
    oid = opportunity_id or str(card.get("opportunityId") or "")

    signal_resolution = signal_resolution or {}
    for stage in ("demand", "trend", "visual", "shelf"):
        resolution = signal_resolution.get(stage) or {}
        if resolution.get("matchMode") != "unresolved":
            continue
        expected_ids = resolution.get("expectedIds") or []
        stage_artifact = {
            "demand": "demand_signals.demandSignals",
            "trend": "trend_signals.trendSignals",
            "visual": "visual_hypotheses.visualPromises",
            "shelf": "shelf_fit_report.shelfFitSignals",
        }[stage]
        stage_severity = "medium" if stage == "trend" else "high"
        gaps.append({
            "gapId": derive_gap_id(oid, f"{stage}_signal_unresolved", stage_artifact, ",".join(map(str, expected_ids))),
            "gapType": f"{stage}_signal_unresolved",
            "sourceRef": None,
            "missingFieldPath": stage_artifact,
            "expectedSignalIds": expected_ids,
            "evidenceOverlap": resolution.get("evidenceOverlap") or [],
            "severity": stage_severity,
            "severitySource": (
                f"stage signal unresolved for {stage}: card cited expectedIds={expected_ids} "
                f"but no matching upstream signal; treated as {stage_severity} by contract"
            ),
        })

    if visual_promise:
        promise_id = visual_promise.get("promiseId")
        confidence = str(visual_promise.get("confidence") or "").lower()
        active_gates = visual_promise.get("activeGates") or []
        if not isinstance(active_gates, list):
            active_gates = []
        doc_active_gates = (visual_hypotheses_data or {}).get("activeGates") or []
        if not isinstance(doc_active_gates, list):
            doc_active_gates = []
        active_gate_set = {str(g) for g in (list(active_gates) + list(doc_active_gates))}
        promise_proof_active = "promiseProofGap" in active_gate_set
        if confidence in {"low", "medium"} and promise_proof_active:
            visual_severity = "high"
            visual_trace = (
                f"visual_promise[{promise_id}].confidence={confidence or 'unknown'} "
                f"and promiseProofGap gate active -> high"
            )
        elif confidence in {"low", "medium"}:
            visual_severity = "medium"
            visual_trace = (
                f"visual_promise[{promise_id}].confidence={confidence or 'unknown'} "
                "without promiseProofGap gate -> medium"
            )
        else:
            visual_severity = "medium"
            visual_trace = (
                f"visual_promise[{promise_id}].confidence={confidence or 'unknown'} "
                "with missingEvidence enumerated -> medium"
            )
        for idx, _ in enumerate(visual_promise.get("missingEvidence", []) or []):
            missing_path = (
                f"visual_hypotheses.visualPromises[{promise_id}]"
                f".missingEvidence[{idx}]"
            )
            gaps.append({
                "gapId": derive_gap_id(oid, "visual_proof_missing", promise_id, missing_path),
                "gapType": "visual_proof_missing",
                "sourceRef": promise_id,
                "missingFieldPath": missing_path,
                "severity": visual_severity,
                "severitySource": visual_trace,
            })

    if shelf_signal and shelf_signal.get("ownShelfFit") in ("weak", "missing"):
        signal_id = shelf_signal.get("signalId")
        own_fit = shelf_signal.get("ownShelfFit")
        shelf_missing_path = (
            f"shelf_fit_report.shelfFitSignals[{signal_id}].ownShelfFit"
        )
        gaps.append({
            "gapId": derive_gap_id(oid, "shelf_sku_missing", signal_id, shelf_missing_path),
            "gapType": "shelf_sku_missing",
            "sourceRef": signal_id,
            "missingFieldPath": shelf_missing_path,
            "severity": "high",
            "severitySource": (
                f"shelf_fit_signal[{signal_id}].ownShelfFit={own_fit} "
                "indicates own SKU absent or weak -> high"
            ),
        })

    demand_data = demand_signals_data or {}
    for entry in demand_data.get("demandGapReport") or []:
        if not isinstance(entry, dict):
            continue
        if entry.get("blocking") is True:
            continue
        sev = str(entry.get("severity") or "").lower()
        if sev not in {"medium", "high"}:
            continue
        gap_id = str(entry.get("gapId") or "")
        upstream_gap_type = str(entry.get("gapType") or "")
        gap_path = (
            f"demand_signals.demandGapReport[{gap_id}]" if gap_id
            else "demand_signals.demandGapReport"
        )
        gaps.append({
            "gapId": derive_gap_id(oid, "demand_evidence_coverage_gap", gap_id, gap_path),
            "gapType": "demand_evidence_coverage_gap",
            "sourceRef": gap_id or None,
            "missingFieldPath": gap_path,
            "severity": sev,
            "severitySource": (
                f"demand_signals.demandGapReport[{gap_id or '?'}]"
                f".severity={sev}, upstream gapType={upstream_gap_type or 'unknown'} "
                "(non-blocking) -> degrade-only"
            ),
            "upstreamGapType": upstream_gap_type or None,
        })

    for _ref in card.get("sourceEvidenceRefs", []):
        pass

    if metric_resolution and metric_resolution.get("matchMode") == "unresolved":
        unresolved_groups = metric_resolution.get("unresolvedGroups") or list(METRIC_GROUP_KEYS)
        gaps.append({
            "gapId": derive_gap_id(oid, "metric_trace_missing", "metric_matrix", ",".join(map(str, unresolved_groups))),
            "gapType": "metric_trace_missing",
            "sourceRef": None,
            "missingFieldPath": "metric_matrix",
            "expectedMetricGroups": unresolved_groups,
            "severity": "medium",
            "severitySource": (
                f"card.metricSupport / metric_matrix exposed no group from "
                f"{list(METRIC_GROUP_KEYS)}; degrade-only by contract"
            ),
        })

    return gaps


# ---------------------------------------------------------------------------
# P5-1: Slot-plan derivation (pure, no LLM)
# ---------------------------------------------------------------------------

DEFAULT_MAIN_IMAGE_SLOT_TEMPLATE = [
    "hero_proof",
    "before_after",
    "scene_use",
    "material_macro",
    "size_compatibility",
    "social_proof_review",
]
DEFAULT_DETAIL_PAGE_SLOT_TEMPLATE = [
    "selling_proof",
    "before_after",
    "material_structure",
    "scene_use",
    "size_compatibility",
    "objection_answer",
    "review_proof",
    "ops_promise",
]

PURPOSE_TO_ASSET_KEY = {
    "hero_proof": "shot_close_up",
    "before_after": "shot_before_after",
    "scene_use": "shot_real_use_scene",
    "material_macro": "shot_material_macro",
    "size_compatibility": "shot_close_up",
    "social_proof_review": "shot_proof_review",
}

# Loose mapping from slot purpose → gap-type keywords used to wire missing-evidence
# slots back to a materialGap when one already exists. The match is substring-based
# so multiple builder generations (visual_promise_only / proof_asset_missing / etc.)
# all wire correctly.
PURPOSE_TO_GAP_KEYWORDS = {
    "hero_proof": ("visual_promise", "promise_proof", "proof_asset"),
    "before_after": ("before_after", "proof_asset"),
    "scene_use": ("scene", "demand"),
    "material_macro": ("material", "proof_asset"),
    "size_compatibility": ("size", "scene"),
    "social_proof_review": ("review", "proof_asset"),
    "selling_proof": ("visual_promise", "promise_proof", "proof_asset"),
    "material_structure": ("material",),
    "objection_answer": ("review", "demand"),
    "review_proof": ("review", "proof_asset"),
    "ops_promise": ("shelf",),
}


def _slot_default_selling_point(
    purpose: str,
    primary_demand: dict | None,
    primary_vp: dict | None,
    full_card: dict,
) -> str:
    pd = primary_demand or {}
    vp = primary_vp or {}
    thesis = full_card.get("thesis") or full_card.get("title") or ""
    fallback = {
        "hero_proof": vp.get("promiseStatement") or thesis,
        "before_after": vp.get("proofPattern") or "对比前后差异",
        "scene_use": pd.get("painPoint") or "真实使用场景",
        "material_macro": "面料 / 材质细节展示",
        "size_compatibility": "尺寸 / 适配性展示",
        "social_proof_review": "用户评价证明",
        "selling_proof": vp.get("promiseStatement") or thesis,
        "material_structure": "结构与材料解析",
        "objection_answer": "高频疑问的明确解释",
        "review_proof": "真实评价数据汇总",
        "ops_promise": "服务 / 物流 / 售后承诺",
    }
    return fallback.get(purpose) or purpose


def _collect_slot_evidence_pool(
    primary_vp: dict | None,
    primary_demand: dict | None,
    primary_sf: dict | None,
) -> list[str]:
    pool: list[str] = []
    seen: set[str] = set()
    for sig in (primary_vp, primary_demand, primary_sf):
        if not sig:
            continue
        for key in ("evidenceRefs", "supportingEvidenceIds", "evidenceIds"):
            for ref in sig.get(key) or []:
                ref_str = str(ref)
                if ref_str and ref_str not in seen:
                    seen.add(ref_str)
                    pool.append(ref_str)
    return pool


def _match_gap_for_purpose(purpose: str, material_gaps: list[dict]) -> str | None:
    keywords = PURPOSE_TO_GAP_KEYWORDS.get(purpose) or ()
    for gap in material_gaps or []:
        gtype = (gap.get("gapType") or "").lower()
        for kw in keywords:
            if kw in gtype:
                gid = gap.get("gapId")
                if gid:
                    return gid
    return None


def project_target_items(
    full_card: dict,
    metric_matrix_data: dict | None,
    resolved_pack: dict | None,
    self_top_k: int = 3,
    competitor_top_k: int = 3,
) -> dict:
    """Project top-K self / competitor SKUs from metric_matrix, theme-anchor first."""
    metric = metric_matrix_data or {}
    market = (metric.get("marketCompetition") or {}) if isinstance(metric, dict) else {}
    own_items = ((market.get("ownMarketPerformance") or {}).get("topRevenueGoods")) or []
    comp_items = ((market.get("trueCompetitors") or {}).get("topRevenueGoods")) or []

    theme_anchors = ((resolved_pack or {}).get("opportunityThemeTaxonomy") or {}).get("themeAnchors") or []
    theme_key = (
        full_card.get("themeKey")
        or full_card.get("themeAnchor")
        or full_card.get("themeId")
        or (full_card.get("themeRef") or {}).get("themeKey")
        or ""
    )
    theme_terms: list[str] = []
    for ta in theme_anchors:
        if ta.get("themeKey") == theme_key or ta.get("themeId") == theme_key:
            theme_terms = list(ta.get("terms") or [])
            break
    # Card keyTerms always take precedence: candidate cards carry the theme's
    # actual hit vocabulary regardless of which themeKey/themeId scheme upstream
    # used. Falling back to anchor terms keeps tenant overrides usable.
    card_terms = list(full_card.get("keyTerms") or [])
    if card_terms:
        # de-dup while preserving order
        seen = set(theme_terms)
        for t in card_terms:
            if t and t not in seen:
                seen.add(t)
                theme_terms.append(t)

    def _hits(g: dict) -> bool:
        name = (g or {}).get("goodsName") or ""
        return any(t and (t in name) for t in theme_terms)

    def _project(items: list[dict], top_k: int) -> list[dict]:
        sortable: list[tuple[int, float, int, dict]] = []
        for idx, g in enumerate(items):
            if not isinstance(g, dict):
                continue
            hit_score = 1 if _hits(g) else 0
            rev = float(g.get("salesRevenue") or 0)
            sortable.append((-hit_score, -rev, idx, g))
        sortable.sort()
        chosen = [t[3] for t in sortable[:top_k]]
        return [
            {
                "goodsId": str(g.get("goodsId") or ""),
                "goodsName": g.get("goodsName") or "",
                "brandName": g.get("brandName") or "",
                "monthlyGmv": float(g.get("salesRevenue") or 0),
                "unitPrice": float(g.get("unitPrice") or 0),
                "scoreOnTheme": 1 if _hits(g) else 0,
                "why": ("命中主题锚词" if _hits(g) else "营业额排名"),
            }
            for g in chosen
        ]

    return {
        "themeKey": theme_key,
        "themeAnchorTerms": theme_terms,
        "selfTopK": _project(own_items, self_top_k),
        "competitorBenchmarks": _project(comp_items, competitor_top_k),
        "selectionRule": "themeAnchor match preferred, then monthlyGmv desc",
        "evidenceRefs": [
            "metrics/metric_matrix.json#marketCompetition.ownMarketPerformance.topRevenueGoods",
            "metrics/metric_matrix.json#marketCompetition.trueCompetitors.topRevenueGoods",
        ],
    }


def derive_main_image_slot_plan(
    full_card: dict,
    primary_demand: dict | None,
    primary_vp: dict | None,
    primary_sf: dict | None,
    material_gaps: list[dict],
    slot_template: list[str] | None = None,
) -> dict:
    template = list(slot_template or DEFAULT_MAIN_IMAGE_SLOT_TEMPLATE)
    ev_pool = _collect_slot_evidence_pool(primary_vp, primary_demand, primary_sf)
    slots: list[dict] = []
    for i, purpose in enumerate(template):
        evidence_refs: list[str] = [ev_pool[i]] if i < len(ev_pool) else []
        gap_refs: list[str] = []
        if not evidence_refs:
            matched = _match_gap_for_purpose(purpose, material_gaps)
            gap_refs = [matched] if matched else [f"missing_evidence__main_image__{purpose}"]
        slots.append({
            "slotIndex": i + 1,
            "slotPurpose": purpose,
            "sellingPoint": _slot_default_selling_point(purpose, primary_demand, primary_vp, full_card),
            "requiredAssetKey": PURPOSE_TO_ASSET_KEY.get(purpose, "shot_close_up"),
            "evidenceRefs": evidence_refs,
            "gapRefs": gap_refs,
        })
    return {
        "slotCount": len(template),
        "slots": slots,
        "templateSource": "industry_default.mainImageSlots.template",
    }


def derive_detail_page_slot_plan(
    full_card: dict,
    primary_demand: dict | None,
    primary_vp: dict | None,
    primary_sf: dict | None,
    material_gaps: list[dict],
    slot_template: list[str] | None = None,
) -> dict:
    template = list(slot_template or DEFAULT_DETAIL_PAGE_SLOT_TEMPLATE)
    ev_pool = _collect_slot_evidence_pool(primary_vp, primary_demand, primary_sf)
    slots: list[dict] = []
    for i, block_type in enumerate(template):
        evidence_refs: list[str] = [ev_pool[i]] if i < len(ev_pool) else []
        gap_refs: list[str] = []
        if not evidence_refs:
            matched = _match_gap_for_purpose(block_type, material_gaps)
            gap_refs = [matched] if matched else [f"missing_evidence__detail_page__{block_type}"]
        slots.append({
            "slotIndex": i + 1,
            "blockType": block_type,
            "contentRef": _slot_default_selling_point(block_type, primary_demand, primary_vp, full_card),
            "evidenceRefs": evidence_refs,
            "gapRefs": gap_refs,
        })
    return {
        "slotCount": len(template),
        "slots": slots,
        "templateSource": "industry_default.detailPageSlots.template",
    }


def _resolve_slot_templates(resolved_pack: dict | None) -> tuple[list[str], list[str]]:
    rp = resolved_pack or {}
    main_tpl = (((rp.get("mainImageSlots") or {}).get("template")) or DEFAULT_MAIN_IMAGE_SLOT_TEMPLATE)
    detail_tpl = (((rp.get("detailPageSlots") or {}).get("template")) or DEFAULT_DETAIL_PAGE_SLOT_TEMPLATE)
    return list(main_tpl), list(detail_tpl)


def _action_evidence_pool(action: dict[str, Any]) -> list[str]:
    bundle = action.get("actionEvidenceBundle") or {}
    refs: list[str] = []
    for key in (
        "actionSpecificEvidenceRefs",
        "opportunityEvidenceRefs",
        "targetObjectRefs",
        "benchmarkObjectRefs",
        "reverseEvidenceRefs",
    ):
        for ref in string_list(bundle.get(key)):
            if ref not in refs:
                refs.append(ref)
    return refs


def _action_slot_refs(
    evidence_pool: list[str],
    index: int,
    action_id: str,
    kind: str,
    slot_key: str,
) -> tuple[list[str], list[str]]:
    if evidence_pool:
        return [evidence_pool[index % len(evidence_pool)]], []
    return [], [f"{safe_id(action_id)}__missing_{kind}__{slot_key}"]


def build_action_main_image_slot_plan(action: dict[str, Any], slot_template: list[str] | None = None) -> dict[str, Any]:
    template = list(slot_template or DEFAULT_MAIN_IMAGE_SLOT_TEMPLATE)
    action_id = str(action.get("actionId") or "unknown_action")
    evidence_pool = _action_evidence_pool(action)
    slots: list[dict[str, Any]] = []
    for i, purpose in enumerate(template):
        evidence_refs, gap_refs = _action_slot_refs(evidence_pool, i, action_id, "main_image", purpose)
        slots.append({
            "slotIndex": i + 1,
            "slotPurpose": purpose,
            "sellingPoint": first_non_empty(action.get("reasonFromOpportunity"), action.get("actionType"), purpose),
            "requiredAssetKey": PURPOSE_TO_ASSET_KEY.get(purpose, "shot_close_up"),
            "evidenceRefs": evidence_refs,
            "gapRefs": gap_refs,
        })
    return {
        "slotCount": len(template),
        "slots": slots,
        "templateSource": "action_candidate_matrix.mainImageSlots.template",
    }


def build_action_detail_page_slot_plan(action: dict[str, Any], slot_template: list[str] | None = None) -> dict[str, Any]:
    template = list(slot_template or DEFAULT_DETAIL_PAGE_SLOT_TEMPLATE)
    action_id = str(action.get("actionId") or "unknown_action")
    evidence_pool = _action_evidence_pool(action)
    slots: list[dict[str, Any]] = []
    for i, block_type in enumerate(template):
        evidence_refs, gap_refs = _action_slot_refs(evidence_pool, i, action_id, "detail_page", block_type)
        slots.append({
            "slotIndex": i + 1,
            "blockType": block_type,
            "contentRef": first_non_empty(action.get("reasonFromOpportunity"), action.get("actionType"), block_type),
            "evidenceRefs": evidence_refs,
            "gapRefs": gap_refs,
        })
    return {
        "slotCount": len(template),
        "slots": slots,
        "templateSource": "action_candidate_matrix.detailPageSlots.template",
    }


def five_dimension_trace_from_action_candidates(actions: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    evidence_refs: list[str] = []
    for action in actions:
        for ref in _action_evidence_pool(action):
            if ref not in evidence_refs:
                evidence_refs.append(ref)
    status = "partial" if evidence_refs else "missing"
    return {
        "demand": {"qualityStatus": status, "signalIds": [], "evidenceIds": evidence_refs, "dimensionFactRefs": []},
        "trend": {"qualityStatus": "missing", "signalIds": [], "evidenceIds": [], "dimensionFactRefs": []},
        "visual": {"qualityStatus": status, "promiseIds": [], "evidenceIds": evidence_refs, "dimensionFactRefs": []},
        "metric": {"qualityStatus": status, "sourceMetricRefs": [], "metricGroups": [], "evidenceIds": evidence_refs, "dimensionFactRefs": []},
        "shelf": {"qualityStatus": status, "signalIds": [], "evidenceIds": evidence_refs, "dimensionFactRefs": []},
    }


def build_action_driven_scenario(
    action: dict[str, Any],
    action_quality: dict[str, Any] | None,
    scenario_index: int,
    resolved_pack: dict | None,
) -> dict[str, Any]:
    action_id = str(action.get("actionId") or f"action_{scenario_index}")
    action_type = str(action.get("actionType") or "unknown_action")
    scenario_type = ACTION_TYPE_TO_SCENARIO_TYPE.get(action_type, "shelf_side")
    scenario_id = f"{safe_id(action.get('opportunityId'))}_{safe_id(action_type)}_{scenario_index + 1}_{scenario_type}"
    _, detail_slot_template = _resolve_slot_templates(resolved_pack)
    main_slot_template, _ = _resolve_slot_templates(resolved_pack)
    scenario_policy = (resolved_pack or {}).get("scenarioPolicy", {})
    readiness = (action_quality or {}).get("readiness")
    action_matrix_index = action.get("_matrixIndex")
    quality_index = (action_quality or {}).get("_qualityIndex")
    action_candidate_ptr = (
        f"opportunity/action_candidate_matrix.json#actions/{action_matrix_index}"
        if isinstance(action_matrix_index, int)
        else f"opportunity/action_candidate_matrix.json#{action_id}"
    )
    action_quality_ptr = (
        f"opportunity/action_quality_report.json#actions/{quality_index}"
        if isinstance(quality_index, int)
        else f"opportunity/action_quality_report.json#{action_id}"
    )

    return {
        "scenarioId": scenario_id,
        "scenarioType": scenario_type,
        "scenarioSource": "action_candidate_matrix",
        "sourceActionId": action_id,
        "actionType": action_type,
        "actionReadiness": readiness,
        "actionSpecificityStatus": (action_quality or {}).get("actionSpecificityStatus"),
        "sourceAction": {
            "actionCandidatePtr": action_candidate_ptr,
            "actionQualityPtr": action_quality_ptr,
            "sourceActionIntentRef": action.get("sourceActionIntentRef"),
        },
        "firstScreen": {
            "headlinePtr": {
                "sourceField": "action_candidate_matrix.reasonFromOpportunity",
                "sourceRef": action_id,
            },
            "sublinePtr": {
                "sourceField": "action_candidate_matrix.targetObjectIntent",
                "sourceRef": action_id,
            },
            "objectionHookPtr": None,
            "proofAssetPtr": None,
            "keyTerms": string_list(action.get("requiredEvidenceRoles"))[:6],
        },
        "shotList": [],
        "detailPageBlocks": [],
        "shelfRepair": {"repairNeeded": False, "directives": []},
        "contentVariants": [
            {
                "variantKey": "action_candidate",
                "scriptFramePtr": {
                    "sourceField": "action_candidate_matrix.reasonFromOpportunity",
                    "sourceRef": action_id,
                },
            }
        ] if scenario_type == "content_side" else [],
        "renderEnums": build_render_enums_for_scenario(scenario_type, {}, scenario_policy),
        "targetItemSelection": {
            "source": "action_candidate_matrix",
            "targetObjects": action.get("targetObjects") or [],
            "benchmarkObjects": action.get("benchmarkObjects") or [],
        },
        "mainImageSlotPlan": build_action_main_image_slot_plan(action, main_slot_template),
        "detailPageSlotPlan": build_action_detail_page_slot_plan(action, detail_slot_template),
        "actionRequirements": {
            "dataRequirements": string_list(action.get("dataRequirements")),
            "analysisNeeded": string_list(action.get("analysisNeeded")),
            "validationMetric": action.get("validationMetric") or {},
            "exitCriteria": action.get("exitCriteria") or {},
            "readinessReasons": string_list((action_quality or {}).get("readinessReasons")),
        },
    }


def build_blueprint_from_action_candidates(
    opportunity_id: str,
    actions: list[dict[str, Any]],
    quality_by_action_id: dict[str, dict[str, Any]],
    ranked_card_meta: dict[str, Any],
    resolved_pack: dict | None,
    score_snapshot_index: int | None = None,
) -> dict[str, Any]:
    scenario_blueprints = [
        build_action_driven_scenario(
            action,
            quality_by_action_id.get(str(action.get("actionId") or "")),
            idx,
            resolved_pack,
        )
        for idx, action in enumerate(actions)
    ]
    if isinstance(score_snapshot_index, int) and score_snapshot_index >= 0:
        score_snapshot_ref = f"opportunity/score_gate_result.json#rankedOpportunityCards/{score_snapshot_index}"
    else:
        first_idx = actions[0].get("_matrixIndex") if actions else None
        score_snapshot_ref = (
            f"opportunity/action_candidate_matrix.json#actions/{first_idx}"
            if isinstance(first_idx, int)
            else "opportunity/action_candidate_matrix.json#actions"
        )
    source_trace = {
        "blueprintSource": "action_candidate_matrix",
        "scoreGateRef": f"opportunity/score_gate_result.json#{opportunity_id}",
        "scoreSnapshotRef": score_snapshot_ref,
        "actionCandidateMatrixRef": "opportunity/action_candidate_matrix.json",
        "actionQualityReportRef": "opportunity/action_quality_report.json",
        "primarySignals": {
            "demandSignalId": None,
            "visualPromiseId": None,
            "shelfFitSignalId": None,
        },
        "signalResolution": {
            "demand": {"selectedId": None, "matchMode": "action_candidate_matrix", "expectedIds": [], "evidenceOverlap": [], "unresolvedIds": []},
            "trend": {"selectedId": None, "matchMode": "action_candidate_matrix", "expectedIds": [], "evidenceOverlap": [], "unresolvedIds": []},
            "visual": {"selectedId": None, "matchMode": "action_candidate_matrix", "expectedIds": [], "evidenceOverlap": [], "unresolvedIds": []},
            "shelf": {"selectedId": None, "matchMode": "action_candidate_matrix", "expectedIds": [], "evidenceOverlap": [], "unresolvedIds": []},
        },
        "metricResolution": {"matchMode": "action_candidate_matrix"},
        "fiveDimensionTrace": five_dimension_trace_from_action_candidates(actions),
    }
    return {
        "blueprintId": f"blueprint_{opportunity_id}",
        "opportunityId": opportunity_id,
        "opportunityTitle": first_non_empty(
            ranked_card_meta.get("title"),
            actions[0].get("reasonFromOpportunity") if actions else "",
            opportunity_id,
        ),
        "scoreBand": ranked_card_meta.get("scoreBand") or "medium",
        "recommendedPath": ranked_card_meta.get("recommendedPath") or "action_candidate_matrix",
        "sideRouting": {
            "shelfSide": any(s.get("scenarioType") == "shelf_side" for s in scenario_blueprints),
            "contentSide": any(s.get("scenarioType") == "content_side" for s in scenario_blueprints),
        },
        "scenarios": scenario_blueprints,
        "linkFissionHints": {},
        "newProductHypothesis": {},
        "materialGaps": [],
        "sourceTrace": source_trace,
    }


# ---------------------------------------------------------------------------
# Main builder
# ---------------------------------------------------------------------------

def build_blueprint_for_opportunity(
    opportunity_id: str,
    ranked_card_meta: dict,
    full_card: dict,
    demand_signals_data: dict,
    visual_hypotheses_data: dict,
    shelf_fit_data: dict,
    resolved_pack: dict | None,
    trend_signals_data: dict | None = None,
    metric_matrix_data: dict | None = None,
    evaluation_matrix_data: dict | None = None,
    score_snapshot_index: int | None = None,
) -> dict:
    demand_signal_list = demand_signals_data.get("demandSignals", []) or []
    visual_promise_list = visual_hypotheses_data.get("visualPromises", []) or []
    shelf_signal_list = shelf_fit_data.get("shelfFitSignals", []) or []
    trend_signal_list = (trend_signals_data or {}).get("trendSignals", []) or []

    primary_demand, demand_resolution = resolve_stage_signal(
        full_card, "demand", demand_signal_list, "signalId"
    )
    primary_vp, visual_resolution = resolve_stage_signal(
        full_card, "visual", visual_promise_list, "promiseId"
    )
    primary_sf, shelf_resolution = resolve_stage_signal(
        full_card, "shelf", shelf_signal_list, "signalId"
    )
    primary_trend, trend_resolution = resolve_stage_signal(
        full_card, "trend", trend_signal_list, "signalId"
    )
    metric_resolution = resolve_metric_stage(full_card, metric_matrix_data or {})
    signal_resolution = {
        "demand": demand_resolution,
        "trend": trend_resolution,
        "visual": visual_resolution,
        "shelf": shelf_resolution,
    }

    # Resolve visualExpressionPolicy from resolved pack
    vep = (resolved_pack or {}).get("visualExpressionPolicy", {})
    vep_shelf = vep.get("shelfSide", {})
    vep_content = vep.get("contentSide", {})
    scenario_policy = (resolved_pack or {}).get("scenarioPolicy", {})

    scenarios = decide_scenarios(full_card, resolved_pack)

    # P5-1: pre-compute target items & resolve slot templates so each scenario can
    # share a deterministic projection. material_gaps must be available before slot
    # derivation so missing-evidence slots can wire back to existing gapIds.
    target_items = project_target_items(full_card, metric_matrix_data, resolved_pack)
    main_slot_template, detail_slot_template = _resolve_slot_templates(resolved_pack)
    material_gaps_pre = collect_material_gaps(
        full_card,
        primary_vp,
        primary_sf,
        signal_resolution,
        demand_signals_data=demand_signals_data,
        visual_hypotheses_data=visual_hypotheses_data,
        metric_resolution=metric_resolution,
        opportunity_id=opportunity_id,
    )

    scenario_blueprints = []
    for scenario in scenarios:
        first_screen = build_first_screen(primary_demand, primary_vp, primary_sf, full_card)
        shot_list = build_shot_list(primary_vp, primary_sf, vep_shelf, scenario)
        detail_blocks = build_detail_page_blocks(primary_demand, primary_vp, primary_sf, full_card) if scenario == "shelf_side" else []
        shelf_repair = build_shelf_repair(primary_sf, full_card) if scenario == "shelf_side" else {"repairNeeded": False, "directives": []}
        content_variants = build_content_variants(primary_demand, primary_vp, vep_content, full_card) if scenario == "content_side" else []

        main_image_slot_plan = derive_main_image_slot_plan(
            full_card, primary_demand, primary_vp, primary_sf,
            material_gaps_pre, slot_template=main_slot_template,
        )
        detail_page_slot_plan = derive_detail_page_slot_plan(
            full_card, primary_demand, primary_vp, primary_sf,
            material_gaps_pre, slot_template=detail_slot_template,
        )

        scenario_blueprints.append({
            "scenarioId": f"{opportunity_id}_{scenario}",
            "scenarioType": scenario,
            "firstScreen": first_screen,
            "shotList": shot_list,
            "detailPageBlocks": detail_blocks,
            "shelfRepair": shelf_repair,
            "contentVariants": content_variants,
            "renderEnums": build_render_enums_for_scenario(scenario, vep_content, scenario_policy),
            "targetItemSelection": target_items,
            "mainImageSlotPlan": main_image_slot_plan,
            "detailPageSlotPlan": detail_page_slot_plan,
        })

    link_fission_hints = build_link_fission_hints(full_card, resolved_pack)
    new_product_hypothesis = build_new_product_hypothesis(full_card, primary_demand, primary_sf)
    material_gaps = material_gaps_pre

    if isinstance(score_snapshot_index, int) and score_snapshot_index >= 0:
        score_snapshot_ref = f"opportunity/score_gate_result.json#rankedOpportunityCards/{score_snapshot_index}"
    elif isinstance(ranked_card_meta.get("rank"), int) and ranked_card_meta["rank"] >= 1:
        score_snapshot_ref = f"opportunity/score_gate_result.json#rankedOpportunityCards/{ranked_card_meta['rank'] - 1}"
    else:
        raise ValueError(f"cannot derive scoreSnapshotRef index for opportunityId={opportunity_id}")

    five_dimension_trace = build_five_dimension_trace(
        full_card,
        signal_resolution,
        metric_resolution,
        primary_vp,
        evaluation_matrix_data,
    )

    source_trace = {
        "scoreGateRef": f"opportunity/score_gate_result.json#{opportunity_id}",
        "scoreSnapshotRef": score_snapshot_ref,
        "candidateCardRef": f"insight/candidate_opportunity_cards.json#{opportunity_id}",
        "demandSignalsRef": f"reasoning/demand_signals.json",
        "visualHypothesesRef": f"reasoning/visual_hypotheses.json",
        "shelfFitRef": f"reasoning/shelf_fit_report.json",
        "trendSignalsRef": f"reasoning/trend_signals.json",
        "metricMatrixRef": f"metrics/metric_matrix.json",
        "opportunityEvaluationMatrixRef": f"insight/opportunity_evaluation_matrix.json",
        "resolvedPackRef": f"strategy/resolved_parameter_pack.json",
        "primarySignals": {
            "demandSignalId": primary_demand.get("signalId") if primary_demand else None,
            "visualPromiseId": primary_vp.get("promiseId") if primary_vp else None,
            "shelfFitSignalId": primary_sf.get("signalId") if primary_sf else None,
        },
        "signalResolution": signal_resolution,
        "metricResolution": metric_resolution,
        "fiveDimensionTrace": five_dimension_trace,
    }

    return {
        "blueprintId": f"blueprint_{opportunity_id}",
        "opportunityId": opportunity_id,
        "opportunityTitle": full_card.get("title", ""),
        "scoreBand": ranked_card_meta.get("scoreBand", "medium"),
        "recommendedPath": ranked_card_meta.get("recommendedPath",
                            ranked_card_meta.get("primaryActionPath", "")),
        "scenarios": scenario_blueprints,
        "linkFissionHints": link_fission_hints,
        "newProductHypothesis": new_product_hypothesis,
        "materialGaps": material_gaps,
        "sourceTrace": source_trace,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build execution blueprints from scored opportunity cards")
    p.add_argument("--artifact-root", required=True,
                   help="Relative or absolute path to the task artifact root")
    p.add_argument("--content-os-root", default=None,
                   help="Root of content_os/ repo (auto-detected if not given)")
    p.add_argument("--opportunity-id", default=None,
                   help="Single opportunity ID to process (default: all ranked)")
    p.add_argument("--opportunity-ids", default=None,
                   help="Comma-separated list of opportunity IDs to process (default: all ranked)")
    p.add_argument("--dry-run", action="store_true",
                   help="Print resolved paths and exit without writing")
    return p.parse_args()


def resolve_root(artifact_root_arg: str, content_os_root_arg: str | None) -> tuple[Path, Path]:
    artifact_root = Path(artifact_root_arg)
    if content_os_root_arg:
        content_os_root = Path(content_os_root_arg)
    else:
        # Auto-detect: walk up from cwd to find content_os/
        cwd = Path.cwd()
        for parent in [cwd, *cwd.parents]:
            candidate = parent / "content_os"
            if candidate.is_dir():
                content_os_root = candidate
                break
        else:
            content_os_root = cwd
    if not artifact_root.is_absolute():
        artifact_root = content_os_root / artifact_root
    return content_os_root, artifact_root


def main() -> None:
    args = parse_args()
    content_os_root, artifact_root = resolve_root(args.artifact_root, args.content_os_root)

    # Input paths
    score_gate_path = artifact_root / "opportunity" / "score_gate_result.json"
    cards_path = artifact_root / "insight" / "candidate_opportunity_cards.json"
    demand_path = artifact_root / "reasoning" / "demand_signals.json"
    visual_path = artifact_root / "reasoning" / "visual_hypotheses.json"
    shelf_path = artifact_root / "reasoning" / "shelf_fit_report.json"
    trend_path = artifact_root / "reasoning" / "trend_signals.json"
    metric_path = artifact_root / "metrics" / "metric_matrix.json"
    evaluation_matrix_path = artifact_root / "insight" / "opportunity_evaluation_matrix.json"
    resolved_pack_path = artifact_root / "strategy" / "resolved_parameter_pack.json"
    action_candidate_matrix_path = artifact_root / "opportunity" / "action_candidate_matrix.json"
    action_quality_report_path = artifact_root / "opportunity" / "action_quality_report.json"

    # Output path
    output_path = artifact_root / "blueprints" / "execution_blueprint.json"

    if args.dry_run:
        print("=== DRY RUN ===")
        for label, p in [
            ("score_gate", score_gate_path),
            ("cards", cards_path),
            ("demand_signals", demand_path),
            ("visual_hypotheses", visual_path),
            ("shelf_fit", shelf_path),
            ("trend_signals", trend_path),
            ("metric_matrix", metric_path),
            ("evaluation_matrix", evaluation_matrix_path),
            ("resolved_pack", resolved_pack_path),
            ("action_candidate_matrix", action_candidate_matrix_path),
            ("action_quality_report", action_quality_report_path),
            ("output", output_path),
        ]:
            status = "OK" if p.exists() else "MISSING"
            print(f"  {label:25s} {status:8s}  {p}")
        sys.exit(0)

    # Load required inputs
    score_gate = load_json(score_gate_path)
    cards_data = load_json(cards_path)
    demand_data = load_json(demand_path)
    visual_data = load_json(visual_path)
    shelf_data = load_json(shelf_path)
    trend_data = load_optional_json(trend_path) or {}
    metric_data = load_optional_json(metric_path) or {}
    evaluation_matrix_data = load_optional_json(evaluation_matrix_path) or {}
    resolved_pack = load_optional_json(resolved_pack_path)
    action_candidate_matrix = load_optional_json(action_candidate_matrix_path) or {}
    action_quality_report = load_optional_json(action_quality_report_path) or {}

    all_ranked_cards = score_gate.get("rankedOpportunityCards", [])
    ranked_position_by_id = {
        str(item.get("opportunityId")): idx
        for idx, item in enumerate(all_ranked_cards)
        if isinstance(item, dict) and item.get("opportunityId")
    }
    ranked_cards = list(all_ranked_cards)
    all_cards = cards_data.get("candidateOpportunityCards", [])

    # Filter by requested IDs
    requested_ids: set[str] = set()
    if args.opportunity_id:
        requested_ids.add(args.opportunity_id.strip())
    if args.opportunity_ids:
        requested_ids |= {i.strip() for i in args.opportunity_ids.split(",")}
    requested_ids = {i for i in requested_ids if i}
    if requested_ids:
        ranked_cards = [c for c in ranked_cards if c.get("opportunityId") in requested_ids]

    if not ranked_cards:
        print("ERROR: no ranked opportunity cards found (check score_gate_result.json)")
        sys.exit(1)

    blueprints = []
    warnings = []
    matrix_actions = [
        action
        for action in (action_candidate_matrix.get("actions") or [])
        if isinstance(action, dict) and action.get("actionId") and action.get("opportunityId")
    ]
    for idx, action in enumerate(matrix_actions):
        action["_matrixIndex"] = idx
    quality_actions = [
        action
        for action in (action_quality_report.get("actions") or [])
        if isinstance(action, dict) and action.get("actionId")
    ]
    for idx, action in enumerate(quality_actions):
        action["_qualityIndex"] = idx
    quality_by_action_id = action_quality_index({"actions": quality_actions})

    if matrix_actions:
        grouped_actions = group_actions_by_opportunity(matrix_actions)
        requested_or_ranked_ids = [str(item.get("opportunityId")) for item in ranked_cards if item.get("opportunityId")]
        ordered_oids = [oid for oid in requested_or_ranked_ids if oid in grouped_actions]
        ordered_oids.extend(oid for oid in grouped_actions if oid not in ordered_oids)
        for oid in ordered_oids:
            actions = grouped_actions.get(oid) or []
            if not actions:
                continue
            ranked_meta = next((item for item in ranked_cards if str(item.get("opportunityId")) == oid), {})
            blueprint = build_blueprint_from_action_candidates(
                opportunity_id=oid,
                actions=actions,
                quality_by_action_id=quality_by_action_id,
                ranked_card_meta=ranked_meta,
                resolved_pack=resolved_pack,
                score_snapshot_index=ranked_position_by_id.get(str(oid)),
            )
            blueprints.append(blueprint)
    else:
        for ranked_meta in ranked_cards:
            oid = ranked_meta["opportunityId"]
            full_card = find_card(all_cards, oid)
            if not full_card:
                warnings.append(f"WARNING: {oid} not found in candidate_opportunity_cards.json — skipped")
                continue

            blueprint = build_blueprint_for_opportunity(
                opportunity_id=oid,
                ranked_card_meta=ranked_meta,
                full_card=full_card,
                demand_signals_data=demand_data,
                visual_hypotheses_data=visual_data,
                shelf_fit_data=shelf_data,
                trend_signals_data=trend_data,
                metric_matrix_data=metric_data,
                evaluation_matrix_data=evaluation_matrix_data,
                resolved_pack=resolved_pack,
                score_snapshot_index=ranked_position_by_id.get(str(oid)),
            )
            blueprints.append(blueprint)

    gap_labels = load_gap_labels(content_os_root)
    impact_rules = load_gap_impact_rules(content_os_root)

    quality_issues: list[str] = []
    quality_warnings: list[str] = list(warnings)

    if not impact_rules:
        quality_issues.append(
            "shared/gap_impact_map.json missing or empty; "
            "blueprint qualityEval cannot derive issues from gap impact"
        )
    else:
        seen_issue: set[tuple[str, str]] = set()
        seen_warn: set[tuple[str, str]] = set()
        for bp in blueprints:
            oid = bp.get("opportunityId") or "<unknown>"
            for gap in (bp.get("materialGaps") or []):
                gtype = gap.get("gapType")
                if not gtype:
                    continue
                rule = impact_rules.get(gtype)
                if not rule:
                    quality_warnings.append(
                        f"materialGap[{oid}]: {gtype} has no entry in gap_impact_map.json"
                    )
                    continue
                sev = gap_severity(gap, gap_labels)
                blocks = bool(rule.get("blocks"))
                degrades = bool(rule.get("degrades"))
                key = (oid, gtype)
                if sev == "high" and blocks:
                    if key not in seen_warn:
                        seen_warn.add(key)
                        quality_warnings.append(
                            f"materialGap[{oid}]: high-severity {gtype} blocks "
                            f"executionSkills={rule.get('blocks')}"
                        )
                elif sev == "high" and degrades:
                    if key not in seen_warn:
                        seen_warn.add(key)
                        quality_warnings.append(
                            f"materialGap[{oid}]: high-severity {gtype} degrades "
                            f"executionSkills={rule.get('degrades')}"
                        )
                elif sev == "medium" and blocks:
                    if key not in seen_warn:
                        seen_warn.add(key)
                        quality_warnings.append(
                            f"materialGap[{oid}]: medium-severity {gtype} blocks "
                            f"executionSkills={rule.get('blocks')}"
                        )

    output = {
        "taskId": score_gate.get("taskId", ""),
        "skillName": "opportunity-execution-blueprint",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "scoreGateRef": str(score_gate_path),
            "candidateOpportunityCardsRef": str(cards_path),
            "demandSignalsRef": str(demand_path),
            "visualHypothesesRef": str(visual_path),
            "shelfFitRef": str(shelf_path),
            "trendSignalsRef": str(trend_path),
            "metricMatrixRef": str(metric_path),
            "opportunityEvaluationMatrixRef": str(evaluation_matrix_path),
            "resolvedParameterPackRef": str(resolved_pack_path),
            "actionCandidateMatrixRef": str(action_candidate_matrix_path) if action_candidate_matrix_path.exists() else "",
            "actionQualityReportRef": str(action_quality_report_path) if action_quality_report_path.exists() else "",
        },
        "blueprintCount": len(blueprints),
        "blueprints": blueprints,
        "warnings": warnings,
        "qualityEval": {
            "overallPass": not quality_issues,
            "score": max(0, 100 - len(quality_issues) * 25 - len(quality_warnings) * 5),
            "warningCount": len(quality_warnings),
            "issueCount": len(quality_issues),
            "issues": quality_issues,
            "warnings": quality_warnings,
            "metrics": {
                "blueprintFromCandidateMatrixRate": (
                    round(
                        sum(
                            1
                            for bp in blueprints
                            for sc in (bp.get("scenarios") or [])
                            if sc.get("sourceActionId")
                        )
                        / sum(len(bp.get("scenarios") or []) for bp in blueprints),
                        4,
                    )
                    if blueprints and sum(len(bp.get("scenarios") or []) for bp in blueprints)
                    else 0.0
                ),
                "actionCandidateScenarioCount": sum(
                    1
                    for bp in blueprints
                    for sc in (bp.get("scenarios") or [])
                    if sc.get("sourceActionId")
                ),
            },
        },
    }

    with_lineage(
        output,
        [
            score_gate_path,
            cards_path,
            demand_path,
            visual_path,
            shelf_path,
            trend_path,
            metric_path,
            evaluation_matrix_path,
            resolved_pack_path,
            action_candidate_matrix_path,
            action_quality_report_path,
            content_os_root / "skills/shared/gap_type_labels.json",
            content_os_root / "skills/shared/gap_impact_map.json",
        ],
        artifact_root=artifact_root,
    )
    write_json(output_path, output)
    print(f"OK  wrote {output_path}  ({len(blueprints)} blueprint(s), {len(warnings)} warning(s))")
    for w in warnings:
        print(f"    {w}")


if __name__ == "__main__":
    main()
