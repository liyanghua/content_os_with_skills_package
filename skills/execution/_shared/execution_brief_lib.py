"""Shared library for execution/* brief skills (七剑客).

Each `execution/<skill>` is a thin shell that:
  1. declares its skillId and scope ("scenario" or "opportunity")
  2. calls build_brief() / validate_brief() from this module

The lib does no inference and no copy generation. It only:
  - reads execution_blueprint.json + opportunity_action_plan.json
  - filters action_plan handoffs by skillId
  - extracts the scoped slice from each blueprint scenario or opportunity
  - emits execution/<skillId>_brief.json keyed by status (ready/blocked/skipped)
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

# ---------------------------------------------------------------------------
# Skill scope registry
# ---------------------------------------------------------------------------

SKILL_REGISTRY: dict[str, dict[str, Any]] = {
    "title-optimizer": {
        "scope": "scenario",
        "stage": "both",
        "scenarioFilter": lambda sc: True,
    },
    "main-image-spec": {
        "scope": "scenario",
        "stage": "shelf",
        "scenarioFilter": lambda sc: sc.get("scenarioType") == "shelf_side",
    },
    "detail-page-builder": {
        "scope": "scenario",
        "stage": "shelf",
        "scenarioFilter": lambda sc: sc.get("scenarioType") == "shelf_side",
    },
    "video-storyboard": {
        "scope": "scenario",
        "stage": "both",
        "scenarioFilter": lambda sc: True,
    },
    "content-script": {
        "scope": "scenario",
        "stage": "content",
        "scenarioFilter": lambda sc: sc.get("scenarioType") == "content_side",
    },
    "link-fission-planner": {
        "scope": "opportunity",
        "stage": "shelf",
    },
    "new-product-validation": {
        "scope": "opportunity",
        "stage": "both",
    },
}

# ---------------------------------------------------------------------------
# Slicers — return a dict containing only the fields the executor needs.
# Every value is taken verbatim from the blueprint; nothing is inferred.
# ---------------------------------------------------------------------------


def _slice_title(scenario: dict[str, Any], _: dict[str, Any]) -> dict[str, Any]:
    fs = scenario.get("firstScreen") or {}
    return {
        "headlinePtr": fs.get("headlinePtr"),
        "sublinePtr": fs.get("sublinePtr"),
        "objectionHookPtr": fs.get("objectionHookPtr"),
        "keyTerms": fs.get("keyTerms") or [],
        "renderEnums": scenario.get("renderEnums") or {},
    }


def _slice_main_image(scenario: dict[str, Any], _: dict[str, Any]) -> dict[str, Any]:
    fs = scenario.get("firstScreen") or {}
    return {
        "shotList": scenario.get("shotList") or [],
        "proofAssetPtr": fs.get("proofAssetPtr"),
        "keyTerms": fs.get("keyTerms") or [],
        "headlinePtr": fs.get("headlinePtr"),
        "mainImageSlotPlan": scenario.get("mainImageSlotPlan") or {"slots": []},
        "targetItemSelection": scenario.get("targetItemSelection") or {},
    }


def _slice_detail_page(scenario: dict[str, Any], _: dict[str, Any]) -> dict[str, Any]:
    return {
        "detailPageBlocks": scenario.get("detailPageBlocks") or [],
        "shelfRepair": scenario.get("shelfRepair") or {},
        "detailPageSlotPlan": scenario.get("detailPageSlotPlan") or {"slots": []},
        "targetItemSelection": scenario.get("targetItemSelection") or {},
    }


def _slice_video(scenario: dict[str, Any], _: dict[str, Any]) -> dict[str, Any]:
    return {
        "shotList": scenario.get("shotList") or [],
        "firstScreen": scenario.get("firstScreen") or {},
        "renderEnums": scenario.get("renderEnums") or {},
        "contentVariants": scenario.get("contentVariants") or [],
    }


def _slice_content_script(scenario: dict[str, Any], _: dict[str, Any]) -> dict[str, Any]:
    return {
        "contentVariants": scenario.get("contentVariants") or [],
        "firstScreen": scenario.get("firstScreen") or {},
        "renderEnums": scenario.get("renderEnums") or {},
    }


def _slice_link_fission(_: dict[str, Any], blueprint: dict[str, Any]) -> dict[str, Any]:
    return {
        "linkFissionHints": blueprint.get("linkFissionHints") or {},
    }


def _slice_new_product(_: dict[str, Any], blueprint: dict[str, Any]) -> dict[str, Any]:
    return {
        "newProductHypothesis": blueprint.get("newProductHypothesis") or {},
        "recommendedPath": blueprint.get("recommendedPath"),
    }


SLICERS: dict[str, Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]] = {
    "title-optimizer": _slice_title,
    "main-image-spec": _slice_main_image,
    "detail-page-builder": _slice_detail_page,
    "video-storyboard": _slice_video,
    "content-script": _slice_content_script,
    "link-fission-planner": _slice_link_fission,
    "new-product-validation": _slice_new_product,
}


# ---------------------------------------------------------------------------
# Pointer normalization
# ---------------------------------------------------------------------------
#
# Reasoning artifacts (execution_blueprint) sometimes ship a composite
# pointer whose `sourceField` is a "+"-joined expression like
#   "demand_signals.desiredOutcome + visual_hypotheses.visualElements"
# paired with a parallel `sourceRefs` array. Downstream skills can not
# parse the expression mechanically and the placeholder validator only
# inspects atomic (sourceField, sourceRef|sourceRefs) shells, so a half
# resolved composite slips through.
#
# `normalize_pointer` rewrites a composite pointer into:
#   {
#     "sourceField": <original composite expression>,    # kept for trace
#     "sourceRefs":  [<refs from upstream>],             # kept for trace
#     "compositePtrs": [
#       {"sourceField": "demand_signals.desiredOutcome", "sourceRef": "ds_001"},
#       {"sourceField": "visual_hypotheses.visualElements", "sourceRef": "vp_001"},
#     ],
#   }
# Atomic pointers pass through unchanged. The placeholder walker then
# recurses into compositePtrs and flags any sub-pointer with no sourceRef.

_COMPOSITE_SEP = "+"


def _split_composite_fields(source_field: str) -> list[str]:
    parts = [seg.strip() for seg in source_field.split(_COMPOSITE_SEP)]
    return [p for p in parts if p]


def _is_pointer_dict(node: Any) -> bool:
    return (
        isinstance(node, dict)
        and "sourceField" in node
        and isinstance(node.get("sourceField"), str)
    )


def normalize_pointer(node: Any) -> Any:
    """Rewrite a single pointer dict so composite sourceField is exploded into
    `compositePtrs[]`. Non-pointer values pass through. Atomic pointers are
    returned unchanged.
    """
    if not _is_pointer_dict(node):
        return node
    source_field = node.get("sourceField") or ""
    if _COMPOSITE_SEP not in source_field:
        return node
    fields = _split_composite_fields(source_field)
    if len(fields) <= 1:
        return node
    refs = node.get("sourceRefs")
    if not isinstance(refs, list):
        single = node.get("sourceRef")
        refs = [single] if single is not None else []
    paired: list[dict[str, Any]] = []
    for idx, fld in enumerate(fields):
        ref = refs[idx] if idx < len(refs) else None
        paired.append({
            "sourceField": fld,
            "sourceRef": ref,
        })
    out = dict(node)
    out["compositePtrs"] = paired
    return out


def _normalize_slice(node: Any) -> Any:
    """Recursively walk a brief slice and apply normalize_pointer to every
    pointer-shaped dict, including those nested inside lists.
    """
    if isinstance(node, dict):
        if _is_pointer_dict(node):
            normalized = normalize_pointer(node)
            if isinstance(normalized, dict):
                return {k: _normalize_slice(v) for k, v in normalized.items()}
            return normalized
        return {k: _normalize_slice(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_normalize_slice(item) for item in node]
    return node


# ---------------------------------------------------------------------------
# IO helpers
# ---------------------------------------------------------------------------


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------


def _index_blueprints(blueprint_doc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {bp["opportunityId"]: bp for bp in blueprint_doc.get("blueprints") or []}


def _index_blueprints_by_id(blueprint_doc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        bp["blueprintId"]: bp
        for bp in blueprint_doc.get("blueprints") or []
        if isinstance(bp, dict) and bp.get("blueprintId")
    }


def _index_scenarios(blueprint: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {sc["scenarioId"]: sc for sc in blueprint.get("scenarios") or []}


def _scenario_id_from_ref(scenario_ref: str | None) -> str | None:
    """Parse scenarioRef like 'blueprints/...json#<blueprintId>/<scenarioId>'.

    Returns None when the ref points at the opportunity-level blueprint
    (no '/<scenarioId>' suffix).
    """
    if not scenario_ref or "#" not in scenario_ref:
        return None
    fragment = scenario_ref.split("#", 1)[1]
    if "/" not in fragment:
        return None
    return fragment.split("/", 1)[1]


def _build_active_path_summary(
    blueprint: dict[str, Any], scenario: dict[str, Any] | None
) -> str:
    """从 blueprint.sourceTrace 和 scenario.targetItemSelection 派生推理链摘要。
    
    返回格式：'机会卡 <oppId> ← 需求卡 <dsId> ← 趋势卡 <tsId> ← 视觉承诺 <vpId> ← 我方事实 (<brand> #<goodsId> 月销 ¥<N>万)'
    """
    st = blueprint.get("sourceTrace") or {}
    sig = st.get("signalResolution") or {}
    primary = st.get("primarySignals") or {}
    parts = []
    
    # 机会卡
    opp_id = blueprint.get("opportunityId") or ""
    parts.append(f"机会卡 {opp_id}")
    
    # 需求卡
    demand_id = (sig.get("demand") or {}).get("selectedId") or primary.get("demandSignalId")
    if demand_id:
        parts.append(f"需求卡 {demand_id}")
    
    # 趋势卡
    trend_id = (sig.get("trend") or {}).get("selectedId")
    if trend_id:
        parts.append(f"趋势卡 {trend_id}")
    
    # 视觉承诺
    visual_id = (sig.get("visual") or {}).get("selectedId") or primary.get("visualPromiseId")
    if visual_id:
        parts.append(f"视觉承诺 {visual_id}")
    
    # 货架适配
    shelf_id = (sig.get("shelf") or {}).get("selectedId") or primary.get("shelfFitSignalId")
    if shelf_id:
        parts.append(f"货架适配 {shelf_id}")
    
    # 我方事实（从 targetItemSelection.selfTopK[0] 取）
    if scenario:
        tis = scenario.get("targetItemSelection") or {}
        topk = tis.get("selfTopK") or []
        if topk:
            it = topk[0]
            brand = it.get("brandName") or ""
            gid = it.get("goodsId") or ""
            mg = it.get("monthlyGmv")
            if mg:
                wan = round(mg / 10000)
                fact = f"{brand} #{gid} 月销 ¥{wan}万".strip()
            else:
                fact = f"{brand} #{gid}".strip()
            parts.append(f"我方事实 ({fact})")
    
    return " ← ".join(parts)


def _inject_p5_refs(
    entry: dict[str, Any],
    skill_id: str,
    blueprint: dict[str, Any],
    scenario: dict[str, Any] | None,
) -> None:
    """按 P5-3 计划向 entry 注入透传 ref + activePathSummary。
    
    按 skill 类型注入：
    - title-optimizer: targetItemRef
    - main-image-spec: mainImageSlotPlanRef + targetItemRef
    - detail-page-builder: detailPageSlotPlanRef + targetItemRef
    - video-storyboard: mainImageSlotPlanRef + targetItemRef
    - content-script: targetItemRef
    - link-fission-planner: targetItemRef (回落 scenarios[0])
    - new-product-validation: targetItemRef + detailPageSlotPlanRef (回落 scenarios[0])
    
    所有 skill 都加 activePathSummary。
    """
    blueprint_id = blueprint.get("blueprintId") or ""
    
    # 如果没有 scenario（opportunity 级 或 blocked），回落到第一个 scenario
    fallback_scenario = None
    if not scenario:
        scenarios = blueprint.get("scenarios") or []
        fallback_scenario = scenarios[0] if scenarios else None
    
    target_scenario = scenario or fallback_scenario
    scenario_id = target_scenario.get("scenarioId") if target_scenario else None
    
    # 构建 ref 路径
    if scenario_id:
        target_item_ref = f"blueprints/execution_blueprint.json#{blueprint_id}/scenarios/{scenario_id}/targetItemSelection"
        main_image_slot_plan_ref = f"blueprints/execution_blueprint.json#{blueprint_id}/scenarios/{scenario_id}/mainImageSlotPlan"
        detail_page_slot_plan_ref = f"blueprints/execution_blueprint.json#{blueprint_id}/scenarios/{scenario_id}/detailPageSlotPlan"
    else:
        target_item_ref = None
        main_image_slot_plan_ref = None
        detail_page_slot_plan_ref = None
    
    # 按 skill 注入
    if skill_id == "title-optimizer":
        if target_item_ref:
            entry["targetItemRef"] = target_item_ref
    
    elif skill_id == "main-image-spec":
        if main_image_slot_plan_ref:
            entry["mainImageSlotPlanRef"] = main_image_slot_plan_ref
        if target_item_ref:
            entry["targetItemRef"] = target_item_ref
    
    elif skill_id == "detail-page-builder":
        if detail_page_slot_plan_ref:
            entry["detailPageSlotPlanRef"] = detail_page_slot_plan_ref
        if target_item_ref:
            entry["targetItemRef"] = target_item_ref
    
    elif skill_id == "video-storyboard":
        if main_image_slot_plan_ref:
            entry["mainImageSlotPlanRef"] = main_image_slot_plan_ref
        if target_item_ref:
            entry["targetItemRef"] = target_item_ref
    
    elif skill_id == "content-script":
        if target_item_ref:
            entry["targetItemRef"] = target_item_ref
    
    elif skill_id == "link-fission-planner":
        if target_item_ref:
            entry["targetItemRef"] = target_item_ref
    
    elif skill_id == "new-product-validation":
        if target_item_ref:
            entry["targetItemRef"] = target_item_ref
        if detail_page_slot_plan_ref:
            entry["detailPageSlotPlanRef"] = detail_page_slot_plan_ref
    
    # 所有 skill 都加 activePathSummary
    entry["activePathSummary"] = _build_active_path_summary(blueprint, target_scenario)


def build_brief(skill_id: str, artifact_root: Path) -> dict[str, Any]:
    if skill_id not in SKILL_REGISTRY:
        raise ValueError(f"unknown skillId: {skill_id}")

    spec = SKILL_REGISTRY[skill_id]
    slicer = SLICERS[skill_id]

    blueprint_doc = load_json(artifact_root / "blueprints" / "execution_blueprint.json")
    plan = load_json(artifact_root / "opportunity" / "opportunity_action_plan.json")

    bp_index = _index_blueprints(blueprint_doc)

    items: list[dict[str, Any]] = []
    ready = blocked = skipped = 0

    decision_context_root: dict[str, dict[str, Any]] = {}

    for opp in plan.get("opportunityHandoffs") or []:
        oid = opp.get("opportunityId")
        bp = bp_index.get(oid) or {}
        sc_index = _index_scenarios(bp)

        decision_context_root[oid] = {
            "scoreSnapshotRef": opp.get("scoreSnapshotRef"),
            "fiveDimensionTraceRef": opp.get("fiveDimensionTraceRef"),
        }

        for ho in opp.get("executionHandoffs") or []:
            if ho.get("executionSkill") != skill_id:
                continue

            status = ho.get("status")
            entry: dict[str, Any] = {
                "handoffId": ho.get("handoffId"),
                "opportunityId": oid,
                "blueprintId": bp.get("blueprintId"),
                "scenarioRef": ho.get("scenarioRef"),
                "status": status,
                "priorityHint": ho.get("priorityHint"),
                "blockedReasons": ho.get("blockedReasons") or [],
                "stage": ho.get("executionStage"),
                "traceCoverage": ho.get("traceCoverage") or {"requiredDimensions": [], "contextDimensions": []},
                "materialGapRefs": list(ho.get("materialGapRefs") or []),
                "decisionContextRef": f"execution/{skill_id}_brief.json#decisionContextRoot/{oid}",
            }

            if spec["scope"] == "scenario":
                scenario_id = _scenario_id_from_ref(ho.get("scenarioRef"))
                scenario = sc_index.get(scenario_id) if scenario_id else None
                entry["scenarioId"] = scenario_id
                if status == "ready" and scenario is not None:
                    entry["slice"] = _normalize_slice(slicer(scenario, bp))
                else:
                    entry["slice"] = {}
                    if status == "ready" and scenario is None:
                        entry["status"] = "blocked"
                        entry["blockedReasons"] = (entry.get("blockedReasons") or []) + [
                            f"scenarioRef does not resolve: {ho.get('scenarioRef')}"
                        ]
                        status = "blocked"
                # P5-3: 注入透传 ref + activePathSummary
                _inject_p5_refs(entry, skill_id, bp, scenario)
            else:
                entry["slice"] = _normalize_slice(slicer({}, bp)) if status == "ready" else {}
                # P5-3: opportunity 级也注入（会回落到 scenarios[0]）
                _inject_p5_refs(entry, skill_id, bp, None)

            items.append(entry)
            if status == "ready":
                ready += 1
            elif status == "blocked":
                blocked += 1
            elif status == "skipped":
                skipped += 1

    opportunity_slices: list[dict[str, Any]] = []
    for oid, context in decision_context_root.items():
        slice_items = [item for item in items if item.get("opportunityId") == oid]
        slice_ready = sum(1 for item in slice_items if item.get("status") == "ready")
        slice_blocked = sum(1 for item in slice_items if item.get("status") == "blocked")
        slice_skipped = sum(1 for item in slice_items if item.get("status") == "skipped")
        opportunity_slices.append({
            "opportunityId": oid,
            "decisionContext": context,
            "stats": {
                "ready": slice_ready,
                "blocked": slice_blocked,
                "skipped": slice_skipped,
                "total": len(slice_items),
            },
            "items": slice_items,
        })

    return {
        "taskId": plan.get("taskId", ""),
        "skillName": skill_id,
        "skillScope": spec["scope"],
        "executionStage": spec["stage"],
        "createdAt": now_iso(),
        "sourceRefs": {
            "blueprintRef": str(artifact_root / "blueprints" / "execution_blueprint.json"),
            "actionPlanRef": str(artifact_root / "opportunity" / "opportunity_action_plan.json"),
        },
        "stats": {"ready": ready, "blocked": blocked, "skipped": skipped, "total": len(items)},
        "decisionContextRoot": decision_context_root,
        "opportunitySlices": opportunity_slices,
        "items": items,
    }


def write_brief(skill_id: str, artifact_root: Path) -> Path:
    brief = build_brief(skill_id, artifact_root)
    out = artifact_root / "execution" / f"{skill_id}_brief.json"
    write_json(out, brief)
    return out


# ---------------------------------------------------------------------------
# Validate
# ---------------------------------------------------------------------------


def _walk_pointer_placeholders(node: Any, path: str, issues: list[str]) -> None:
    """Recursively flag placeholder pointers inside a ready entry's slice.

    A pointer is a dict that declares `sourceField` (string) and provides a
    target via `sourceRef` or `sourceRefs`. A *placeholder* pointer is one
    that declares an intent (sourceField) but cannot be resolved (both
    sourceRef and sourceRefs are missing/empty). Optional pointers that the
    upstream chose not to fill must be the literal value `null` at their
    parent key, not a shell with sourceRef=null. This is what keeps execution
    skills from receiving "I should fetch X but don't know which X" inputs.
    """
    if isinstance(node, dict):
        if "sourceField" in node and isinstance(node.get("sourceField"), str):
            ref = node.get("sourceRef")
            refs = node.get("sourceRefs")
            ref_empty = ref in (None, "")
            refs_empty = refs in (None, [])
            if ref_empty and refs_empty:
                issues.append(
                    f"{path}: placeholder pointer (sourceField={node.get('sourceField')!r}) "
                    f"has no sourceRef/sourceRefs; ready entry must not carry unresolved pointers"
                )
        for k, v in node.items():
            _walk_pointer_placeholders(v, f"{path}.{k}", issues)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            _walk_pointer_placeholders(item, f"{path}[{i}]", issues)


def _load_context_json(path: Path, label: str, issues: list[str]) -> dict[str, Any]:
    if not path.exists():
        issues.append(f"missing {label}: {path}")
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        issues.append(f"{label} is not valid JSON: {path}: {exc}")
        return {}
    if not isinstance(data, dict):
        issues.append(f"{label} root must be an object: {path}")
        return {}
    return data


def _index_action_plan(plan: dict[str, Any]) -> tuple[
    dict[str, dict[str, Any]],
    dict[str, dict[str, Any]],
    set[str],
    dict[str, set[str]],
    dict[str, set[str]],
]:
    opp_by_id: dict[str, dict[str, Any]] = {}
    handoff_by_id: dict[str, dict[str, Any]] = {}
    rollup_gap_ids: set[str] = set()
    impact_gap_ids_by_handoff: dict[str, set[str]] = {}
    blocking_gap_ids_by_handoff: dict[str, set[str]] = {}

    for opp in plan.get("opportunityHandoffs") or []:
        if not isinstance(opp, dict):
            continue
        oid = opp.get("opportunityId")
        if isinstance(oid, str) and oid:
            opp_by_id[oid] = opp
        for ho in opp.get("executionHandoffs") or []:
            if isinstance(ho, dict) and isinstance(ho.get("handoffId"), str):
                handoff_by_id[ho["handoffId"]] = ho

    for gap in plan.get("materialGapsRollup") or []:
        if isinstance(gap, dict) and isinstance(gap.get("gapId"), str):
            rollup_gap_ids.add(gap["gapId"])

    for edge in plan.get("gapImpactGraph") or []:
        if not isinstance(edge, dict):
            continue
        hid = edge.get("handoffId")
        gid = edge.get("gapId")
        if isinstance(hid, str) and isinstance(gid, str):
            impact_gap_ids_by_handoff.setdefault(hid, set()).add(gid)
            if edge.get("mode") == "blocks":
                blocking_gap_ids_by_handoff.setdefault(hid, set()).add(gid)

    return opp_by_id, handoff_by_id, rollup_gap_ids, impact_gap_ids_by_handoff, blocking_gap_ids_by_handoff


def _resolve_five_dimension_trace_ref(
    ref: str | None,
    blueprints_by_id: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any] | None, str | None]:
    prefix = "blueprints/execution_blueprint.json#blueprints/"
    suffix = "/sourceTrace/fiveDimensionTrace"
    if not isinstance(ref, str) or not ref.startswith(prefix) or not ref.endswith(suffix):
        return None, None
    blueprint_id = ref[len(prefix):-len(suffix)]
    bp = blueprints_by_id.get(blueprint_id)
    if not isinstance(bp, dict):
        return None, blueprint_id
    fdt = ((bp.get("sourceTrace") or {}).get("fiveDimensionTrace"))
    return (fdt if isinstance(fdt, dict) else None), blueprint_id


def _dimension_has_source(dim: str, node: dict[str, Any]) -> bool:
    fields_by_dim = {
        "demand": ("signalIds", "evidenceIds", "dimensionFactRefs"),
        "trend": ("signalIds", "evidenceIds", "dimensionFactRefs"),
        "visual": ("promiseIds", "evidenceIds", "dimensionFactRefs"),
        "metric": ("sourceMetricRefs", "metricGroups", "dimensionFactRefs"),
        "shelf": ("signalIds", "evidenceIds", "dimensionFactRefs"),
    }
    for field in fields_by_dim.get(dim, ()):
        value = node.get(field)
        if isinstance(value, list) and value:
            return True
        if isinstance(value, str) and value.strip():
            return True
    return False


def _validate_required_dimensions(
    hid: str,
    required_dimensions: list[Any],
    five_dimension_trace: dict[str, Any] | None,
    issues: list[str],
) -> None:
    if not isinstance(five_dimension_trace, dict):
        issues.append(
            f"[{hid}] ready entry cannot resolve decisionContextRoot.fiveDimensionTraceRef"
        )
        return
    for dim in required_dimensions:
        if not isinstance(dim, str) or not dim:
            issues.append(f"[{hid}] traceCoverage.requiredDimensions contains invalid dimension: {dim!r}")
            continue
        node = five_dimension_trace.get(dim)
        if not isinstance(node, dict):
            issues.append(
                f"[{hid}] requiredDimensions.{dim} missing in fiveDimensionTrace"
            )
            continue
        if node.get("qualityStatus") == "missing":
            issues.append(
                f"[{hid}] requiredDimensions.{dim} resolves to qualityStatus=missing"
            )
        if not _dimension_has_source(dim, node):
            issues.append(
                f"[{hid}] requiredDimensions.{dim} has no source ids/refs in fiveDimensionTrace"
            )


def validate_brief(skill_id: str, artifact_root: Path,
                   strict: bool = False) -> tuple[bool, list[str], list[str]]:
    if skill_id not in SKILL_REGISTRY:
        return False, [f"unknown skillId: {skill_id}"], []

    spec = SKILL_REGISTRY[skill_id]
    brief_path = artifact_root / "execution" / f"{skill_id}_brief.json"
    if not brief_path.exists():
        return False, [f"missing brief: {brief_path}"], []

    brief = load_json(brief_path)
    issues: list[str] = []
    warnings: list[str] = []

    blueprint_doc = _load_context_json(
        artifact_root / "blueprints" / "execution_blueprint.json",
        "execution blueprint",
        issues,
    )
    action_plan = _load_context_json(
        artifact_root / "opportunity" / "opportunity_action_plan.json",
        "opportunity action plan",
        issues,
    )
    bp_by_opp = _index_blueprints(blueprint_doc) if blueprint_doc else {}
    bp_by_id = _index_blueprints_by_id(blueprint_doc) if blueprint_doc else {}
    (
        action_opp_by_id,
        action_handoff_by_id,
        rollup_gap_ids,
        impact_gap_ids_by_handoff,
        blocking_gap_ids_by_handoff,
    ) = _index_action_plan(action_plan) if action_plan else ({}, {}, set(), {}, {})
    five_dim_trace_by_opp: dict[str, dict[str, Any] | None] = {}

    for key in ("taskId", "skillName", "skillScope", "executionStage",
                "createdAt", "sourceRefs", "stats", "items", "decisionContextRoot",
                "opportunitySlices"):
        if key not in brief:
            issues.append(f"missing top-level key: {key}")

    dcr = brief.get("decisionContextRoot")
    if dcr is not None and not isinstance(dcr, dict):
        issues.append("decisionContextRoot must be an object keyed by opportunityId")
    else:
        for oid, ctx in (dcr or {}).items():
            if not isinstance(ctx, dict):
                issues.append(f"decisionContextRoot[{oid}] must be object")
                continue
            if not ctx.get("scoreSnapshotRef"):
                issues.append(f"decisionContextRoot[{oid}].scoreSnapshotRef missing")
            if not ctx.get("fiveDimensionTraceRef"):
                issues.append(f"decisionContextRoot[{oid}].fiveDimensionTraceRef missing")
            action_opp = action_opp_by_id.get(str(oid))
            if not action_opp:
                issues.append(f"decisionContextRoot[{oid}] not found in opportunity_action_plan")
            else:
                if ctx.get("scoreSnapshotRef") != action_opp.get("scoreSnapshotRef"):
                    issues.append(
                        f"decisionContextRoot[{oid}].scoreSnapshotRef mismatch with action-plan"
                    )
                if ctx.get("fiveDimensionTraceRef") != action_opp.get("fiveDimensionTraceRef"):
                    issues.append(
                        f"decisionContextRoot[{oid}].fiveDimensionTraceRef mismatch with action-plan"
                    )
            bp = bp_by_opp.get(str(oid))
            if not bp:
                issues.append(f"decisionContextRoot[{oid}] not found in execution_blueprint")
            else:
                bp_score_ref = ((bp.get("sourceTrace") or {}).get("scoreSnapshotRef"))
                if ctx.get("scoreSnapshotRef") != bp_score_ref:
                    issues.append(
                        f"decisionContextRoot[{oid}].scoreSnapshotRef mismatch with blueprint"
                    )
            fdt, bp_id = _resolve_five_dimension_trace_ref(
                ctx.get("fiveDimensionTraceRef"), bp_by_id
            )
            if fdt is None:
                issues.append(
                    f"decisionContextRoot[{oid}].fiveDimensionTraceRef does not resolve: "
                    f"{ctx.get('fiveDimensionTraceRef')!r}"
                )
            elif bp and bp_id != bp.get("blueprintId"):
                issues.append(
                    f"decisionContextRoot[{oid}].fiveDimensionTraceRef points at {bp_id}, "
                    f"expected {bp.get('blueprintId')}"
                )
            five_dim_trace_by_opp[str(oid)] = fdt

    if brief.get("skillName") != skill_id:
        issues.append(f"skillName mismatch: declared={brief.get('skillName')} expected={skill_id}")
    if brief.get("skillScope") != spec["scope"]:
        issues.append(f"skillScope mismatch: declared={brief.get('skillScope')} expected={spec['scope']}")

    slices = brief.get("opportunitySlices")
    if not isinstance(slices, list):
        issues.append("opportunitySlices must be a list")
    else:
        slice_oids: set[str] = set()
        expected_oids = set((dcr or {}).keys()) if isinstance(dcr, dict) else set()
        for idx, opportunity_slice in enumerate(slices):
            if not isinstance(opportunity_slice, dict):
                issues.append(f"opportunitySlices[{idx}] must be object")
                continue
            oid = opportunity_slice.get("opportunityId")
            if not isinstance(oid, str) or not oid:
                issues.append(f"opportunitySlices[{idx}].opportunityId missing")
                continue
            if oid in slice_oids:
                issues.append(f"duplicate opportunitySlices opportunityId: {oid}")
            slice_oids.add(oid)
            if opportunity_slice.get("decisionContext") != (dcr or {}).get(oid):
                issues.append(f"opportunitySlices[{oid}].decisionContext mismatch")
            slice_items = opportunity_slice.get("items")
            if not isinstance(slice_items, list):
                issues.append(f"opportunitySlices[{oid}].items must be list")
                continue
            for item in slice_items:
                if isinstance(item, dict) and item.get("opportunityId") != oid:
                    issues.append(
                        f"opportunitySlices[{oid}] contains item for {item.get('opportunityId')}"
                    )
            slice_stats = opportunity_slice.get("stats") or {}
            actual_ready = sum(1 for item in slice_items if isinstance(item, dict) and item.get("status") == "ready")
            actual_blocked = sum(1 for item in slice_items if isinstance(item, dict) and item.get("status") == "blocked")
            actual_skipped = sum(1 for item in slice_items if isinstance(item, dict) and item.get("status") == "skipped")
            if slice_stats.get("ready") != actual_ready:
                issues.append(f"opportunitySlices[{oid}].stats.ready mismatch")
            if slice_stats.get("blocked") != actual_blocked:
                issues.append(f"opportunitySlices[{oid}].stats.blocked mismatch")
            if slice_stats.get("skipped") != actual_skipped:
                issues.append(f"opportunitySlices[{oid}].stats.skipped mismatch")
            if slice_stats.get("total") != len(slice_items):
                issues.append(f"opportunitySlices[{oid}].stats.total mismatch")
        if slice_oids != expected_oids:
            issues.append(
                f"opportunitySlices opportunityIds mismatch: declared={sorted(slice_oids)} "
                f"expected={sorted(expected_oids)}"
            )

    seen_handoff_ids: set[str] = set()
    ready_count = blocked_count = skipped_count = 0

    for entry in brief.get("items") or []:
        hid = entry.get("handoffId")
        if not hid:
            issues.append("item missing handoffId")
            continue
        if hid in seen_handoff_ids:
            issues.append(f"duplicate handoffId in brief: {hid}")
        seen_handoff_ids.add(hid)

        status = entry.get("status")
        if status not in {"ready", "blocked", "skipped"}:
            issues.append(f"[{hid}] invalid status: {status}")

        oid = entry.get("opportunityId")
        if not isinstance(oid, str) or not oid:
            issues.append(f"[{hid}] opportunityId missing")
            oid = ""
        action_handoff = action_handoff_by_id.get(hid)
        if not action_handoff:
            issues.append(f"[{hid}] handoffId not found in opportunity_action_plan")

        sl = entry.get("slice")
        if status == "ready":
            ready_count += 1
            if not sl:
                issues.append(f"[{hid}] ready entry has empty slice")
            else:
                _walk_pointer_placeholders(sl, f"items[{hid}].slice", issues)
        elif status == "blocked":
            blocked_count += 1
            if not entry.get("blockedReasons"):
                issues.append(f"[{hid}] blocked entry has empty blockedReasons")
            for gi, ref in enumerate(entry.get("materialGapRefs") or []):
                if not (isinstance(ref, dict)
                        and isinstance(ref.get("gapId"), str)
                        and ref["gapId"].strip()):
                    issues.append(
                        f"[{hid}] blocked entry materialGapRefs[{gi}].gapId must be non-empty"
                    )
        elif status == "skipped":
            skipped_count += 1

        tc = entry.get("traceCoverage")
        if not isinstance(tc, dict):
            issues.append(f"[{hid}] traceCoverage missing or not an object")
        elif status == "ready":
            req = tc.get("requiredDimensions") or []
            if not isinstance(req, list) or not req:
                issues.append(
                    f"[{hid}] ready entry traceCoverage.requiredDimensions must be non-empty"
                )
            else:
                _validate_required_dimensions(
                    hid,
                    req,
                    five_dim_trace_by_opp.get(oid),
                    issues,
                )

        dcr_ref = entry.get("decisionContextRef")
        expected_dcr_ref = f"execution/{skill_id}_brief.json#decisionContextRoot/{oid}"
        if not (isinstance(dcr_ref, str) and dcr_ref.strip()):
            issues.append(f"[{hid}] decisionContextRef missing")
        elif dcr_ref != expected_dcr_ref:
            issues.append(
                f"[{hid}] decisionContextRef mismatch: declared={dcr_ref!r} "
                f"expected={expected_dcr_ref!r}"
            )
        elif oid and oid not in (dcr or {}):
            issues.append(f"[{hid}] decisionContextRef points at missing decisionContextRoot[{oid}]")

        for gi, ref in enumerate(entry.get("materialGapRefs") or []):
            if not isinstance(ref, dict):
                issues.append(f"[{hid}] materialGapRefs[{gi}] must be object")
                continue
            gid = ref.get("gapId")
            if not (isinstance(gid, str) and gid.strip()):
                issues.append(f"[{hid}] materialGapRefs[{gi}].gapId must be non-empty")
                continue
            if gid not in rollup_gap_ids:
                issues.append(
                    f"[{hid}] materialGapRefs[{gi}].gapId {gid!r} not found in action-plan rollup"
                )
            if gid not in impact_gap_ids_by_handoff.get(hid, set()):
                issues.append(
                    f"[{hid}] materialGapRefs[{gi}].gapId {gid!r} "
                    "has no gapImpactGraph edge for this handoff"
                )
        if status == "blocked":
            ref_ids = {
                ref.get("gapId")
                for ref in (entry.get("materialGapRefs") or [])
                if isinstance(ref, dict) and isinstance(ref.get("gapId"), str)
            }
            if not ref_ids:
                issues.append(f"[{hid}] blocked entry must carry at least one materialGapRef")
            elif not (ref_ids & blocking_gap_ids_by_handoff.get(hid, set())):
                issues.append(
                    f"[{hid}] blocked entry has no materialGapRef with a gapImpactGraph mode=blocks edge"
                )

        if spec["scope"] == "scenario" and status == "ready":
            if not entry.get("scenarioId"):
                issues.append(f"[{hid}] scenario-scoped entry missing scenarioId")

    stats = brief.get("stats") or {}
    if stats.get("ready") != ready_count:
        issues.append(f"stats.ready mismatch: declared={stats.get('ready')} actual={ready_count}")
    if stats.get("blocked") != blocked_count:
        issues.append(f"stats.blocked mismatch: declared={stats.get('blocked')} actual={blocked_count}")
    if stats.get("skipped") != skipped_count:
        issues.append(f"stats.skipped mismatch: declared={stats.get('skipped')} actual={skipped_count}")

    refs = brief.get("sourceRefs") or {}
    for label, ref in refs.items():
        if ref and not Path(ref).exists():
            (issues if strict else warnings).append(f"sourceRefs.{label} not found: {ref}")

    overall_pass = len(issues) == 0 and (not strict or len(warnings) == 0)
    return overall_pass, issues, warnings


def print_validate_result(skill_id: str, artifact_root: Path, strict: bool) -> int:
    overall, issues, warnings = validate_brief(skill_id, artifact_root, strict=strict)
    print("=" * 60)
    print(f"{skill_id} brief validator   strict={strict}   artifactRoot={artifact_root}")
    print(f"issues:   {len(issues)}")
    for i in issues:
        print(f"  ISSUE   {i}")
    print(f"warnings: {len(warnings)}")
    for w in warnings:
        print(f"  WARN    {w}")
    print(f"overallPass: {overall}")
    return 0 if overall else 1
