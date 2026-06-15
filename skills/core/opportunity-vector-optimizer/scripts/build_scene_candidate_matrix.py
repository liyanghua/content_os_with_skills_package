#!/usr/bin/env python3
"""Assemble six-dimensional scene candidates from emergent lane atoms.

This builder implements the scene definition from
`docs/opportunity-reasoning-machine-v2.md`. It does not evaluate opportunity
quality and does not promote lanes into the stable taxonomy.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


CONTENT_OS_ROOT = Path(__file__).resolve().parents[4]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage


SCHEMA_VERSION = "0.1.0"
SOURCE_MODE = "assembled_from_emergent_lanes"
REVIEW_STATUS = "needs_human_review"
SCENE_DIMENSION_KEYS = (
    "audienceRole",
    "taskTrigger",
    "usageContext",
    "constraints",
    "desiredOutcome",
    "concernsProofStandard",
)
PROOF_KEYS = ("direct", "proxy", "context", "reverse")
DEFAULT_OLD_CATEGORY_TERMS = [
    "刘海",
    "假发",
    "高颅顶",
    "遮白发",
    "发量",
    "发缝",
    "发际线",
    "头顶",
    "试戴",
    "网底",
]
INPUT_REFS = {
    "emergentLaneCandidatesRef": "strategy/emergent_lane_candidates.json",
    "laneTaxonomyMergeSuggestionsRef": "strategy/lane_taxonomy_merge_suggestions.json",
    "audiencePersonaGroupsRef": "insight/audience_persona_groups.json",
    "insightFindingsRef": "insight/insight_findings.json",
    "normalizedFactMatrixRef": "insight/normalized_fact_matrix.json",
    "categoryProfileRef": "strategy/category_profile.json",
    "laneTaxonomyRef": "strategy/lane_taxonomy_resolved.json",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float, bool)):
        return str(value)
    return ""


def unique_texts(values: list[Any], *, limit: int | None = None) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = as_text(value)
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if limit is not None and len(out) >= limit:
            break
    return out


def old_terms_from_profile(category_profile: dict[str, Any]) -> list[str]:
    terms = list(DEFAULT_OLD_CATEGORY_TERMS)
    risk = as_dict(category_profile.get("riskBoundaries"))
    for value in as_list(risk.get("oldCategoryForbiddenTerms")):
        text = as_text(value)
        if text and text not in terms:
            terms.append(text)
    return terms


def contains_any(text: str, terms: list[str]) -> bool:
    return any(term and term in text for term in terms)


def count_occurrences(payload: Any, terms: list[str]) -> int:
    text = json.dumps(payload, ensure_ascii=False)
    return sum(text.count(term) for term in terms if term)


def clean_terms(values: list[Any], old_terms: list[str], *, limit: int = 8) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = as_text(value)
        if not text or contains_any(text, old_terms) or text == "demandStrength":
            continue
        if text in seen:
            continue
        seen.add(text)
        out.append(text)
        if len(out) >= limit:
            break
    return out


def proof_mix(raw: Any) -> dict[str, int]:
    source = as_dict(raw)
    out: dict[str, int] = {}
    for key in PROOF_KEYS:
        try:
            out[key] = int(float(source.get(key) or 0))
        except (TypeError, ValueError):
            out[key] = 0
    return out


def add_mix(left: dict[str, int], right: dict[str, int]) -> dict[str, int]:
    return {key: int(left.get(key, 0)) + int(right.get(key, 0)) for key in PROOF_KEYS}


def add_stats(left: dict[str, int], right: dict[str, Any]) -> dict[str, int]:
    keys = ("userCount", "historyNoteCount", "commentCount", "contentCount", "keywordCount", "productCount", "interactionTotal")
    out: dict[str, int] = {}
    for key in keys:
        try:
            out[key] = int(left.get(key, 0)) + int(float(right.get(key) or 0))
        except (TypeError, ValueError):
            out[key] = int(left.get(key, 0))
    return out


def trace_ref(ref_type: str, ref_id: str, source: str) -> dict[str, str]:
    return {"type": ref_type, "ref": ref_id, "source": source}


def merge_trace(*groups: list[dict[str, str]], limit: int = 50) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for group in groups:
        for item in group:
            key = (item.get("type", ""), item.get("ref", ""), item.get("source", ""))
            if not key[1] or key in seen:
                continue
            seen.add(key)
            out.append(item)
            if len(out) >= limit:
                return out
    return out


def lane_trace(candidate: dict[str, Any]) -> list[dict[str, str]]:
    refs: list[dict[str, str]] = []
    lane_id = as_text(candidate.get("laneCandidateId"))
    if lane_id:
        refs.append(trace_ref("laneCandidate", lane_id, "strategy/emergent_lane_candidates.json"))
    for ref in as_list(candidate.get("supportingEvidenceRefs")):
        refs.append(trace_ref("evidence", as_text(ref), "evidence/evidence_pack.json"))
    for ref in as_list(candidate.get("supportingFactRefs")):
        refs.append(trace_ref("fact", as_text(ref), "insight/normalized_fact_matrix.json"))
    for ref in as_list(candidate.get("supportingFindingRefs")):
        refs.append(trace_ref("finding", as_text(ref), "insight/insight_findings.json"))
    for ref in as_list(candidate.get("supportingPersonaRefs")):
        refs.append(trace_ref("personaGroup", as_text(ref), "insight/audience_persona_groups.json"))
    return [ref for ref in refs if ref.get("ref")]


def group_trace(group: dict[str, Any]) -> list[dict[str, str]]:
    refs: list[dict[str, str]] = []
    group_id = as_text(group.get("groupId"))
    if group_id:
        refs.append(trace_ref("personaGroup", group_id, "insight/audience_persona_groups.json"))
    for note_id in as_list(group.get("supportingNoteRefs"))[:10]:
        refs.append(trace_ref("historyNote", as_text(note_id), "insight/audience_persona_groups.json"))
    return [ref for ref in refs if ref.get("ref")]


def find_lanes(
    candidates: list[dict[str, Any]],
    *,
    lane_type: str | None = None,
    label_contains: str | None = None,
    persona_ref: str | None = None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for candidate in candidates:
        if lane_type and candidate.get("laneType") != lane_type:
            continue
        if label_contains:
            label = as_text(candidate.get("label"))
            terms = " ".join(clean_terms([label, *as_list(candidate.get("tfIdfTerms"))], []))
            if label_contains not in label and label_contains not in terms and label not in label_contains:
                continue
        if persona_ref and persona_ref not in [as_text(ref) for ref in as_list(candidate.get("supportingPersonaRefs"))]:
            continue
        out.append(candidate)
    return out


def problem_lanes_for_group(
    candidates: list[dict[str, Any]],
    group: dict[str, Any],
    old_terms: list[str],
) -> list[dict[str, Any]]:
    barriers = clean_terms(as_list(group.get("purchaseBarriers")) + as_list(group.get("coreNeeds")), old_terms, limit=20)
    matched: list[dict[str, Any]] = []
    for lane in candidates:
        if lane.get("laneType") != "problemLane":
            continue
        label = as_text(lane.get("label"))
        terms = clean_terms([label, *as_list(lane.get("tfIdfTerms"))], old_terms, limit=20)
        if any(term and (term in label or label in term or any(term in lane_term or lane_term in term for lane_term in terms)) for term in barriers):
            matched.append(lane)
    direct = [lane for lane in candidates if lane.get("laneType") == "problemLane" and proof_mix(lane.get("proofPowerMix")).get("direct", 0) > 0]
    for lane in direct:
        if lane not in matched:
            matched.append(lane)
    return matched[:5]


def keyword_proxy_lanes(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [lane for lane in candidates if as_text(lane.get("dataBoundary")) == "proxy_only"][:5]


def choose_scenes(group: dict[str, Any], old_terms: list[str], max_scenes: int = 2) -> list[str]:
    scenes = clean_terms(as_list(group.get("scenes")), old_terms, limit=8)
    preferred: list[str] = []
    for marker in ("入户门/玄关", "雨雪湿鞋", "泥沙", "浴室"):
        for scene in scenes:
            if marker in scene and scene not in preferred:
                preferred.append(scene)
    for scene in scenes:
        if scene not in preferred:
            preferred.append(scene)
    return preferred[:max_scenes]


def derive_task_trigger(scene: str, group: dict[str, Any]) -> str:
    if "雨" in scene or "湿鞋" in scene:
        return "雨雪天或湿鞋进门时，需要在入户处快速吸水、防滑并减少地面水渍"
    if "泥" in scene or "除尘" in scene:
        return "鞋底带泥沙进门时，需要先刮泥除尘，减少室内清洁负担"
    if "浴室" in scene or "厨房" in scene:
        return "湿区出入或厨房操作后，需要脚下吸水防滑，避免湿滑风险"
    if "入户" in scene or "玄关" in scene or "门" in scene:
        return "进门、出门或玄关换鞋时，需要地垫承接灰尘、水渍和第一眼软装效果"
    label = as_text(group.get("label"))
    return f"{label}在{scene}中出现地垫承接需求"


def derive_constraints(group: dict[str, Any], scene: str, old_terms: list[str]) -> str:
    constraints = clean_terms(as_list(group.get("purchaseBarriers")) + as_list(group.get("coreNeeds")), old_terms, limit=4)
    if constraints:
        return "、".join(constraints)
    if "入户" in scene or "门" in scene:
        return "门缝高度、不卡门、防滑不移位、易清洁"
    return "防滑、吸水、耐脏、易清洁"


def derive_desired_outcome(group: dict[str, Any], scene: str, old_terms: list[str]) -> str:
    needs = clean_terms(as_list(group.get("coreNeeds")), old_terms, limit=3)
    if "雨" in scene or "湿鞋" in scene:
        return "进门后地面更干爽，鞋底水渍被承接，同时降低滑倒风险"
    if "泥" in scene or "除尘" in scene:
        return "把泥沙和灰尘挡在入户处，减少后续清洁成本"
    if "浴室" in scene or "厨房" in scene:
        return "湿区脚下更稳、更干爽，减少水渍扩散"
    if needs:
        return "满足" + "、".join(needs[:3])
    return "让入户动线更干净、安全且符合家居审美"


def derive_proof_standard(
    group: dict[str, Any],
    problem_lanes: list[dict[str, Any]],
    old_terms: list[str],
) -> str:
    terms = clean_terms(as_list(group.get("purchaseBarriers")), old_terms, limit=4)
    for lane in problem_lanes:
        label = as_text(lane.get("label"))
        if label and not contains_any(label, old_terms):
            normalized = label.replace("问题/顾虑", "").replace("关键词代理：", "")
            if any(noise in normalized for noise in ("购买入口", "链接询问", "链接")):
                continue
            terms.append(normalized)
    terms = unique_texts(terms, limit=5)
    if terms:
        return "需要证明：" + "、".join(terms)
    return "需要证明防滑、吸水、厚度不卡门、清洁便利和实物一致性"


def dimension(value: str, trace_refs: list[dict[str, str]], *, missing_reason: str = "") -> dict[str, Any]:
    supported = bool(as_text(value)) and bool(trace_refs)
    return {
        "value": as_text(value),
        "status": "supported" if supported else "missing",
        "traceRefs": trace_refs if supported else [],
        "missingReason": "" if supported else missing_reason or "缺少可追溯输入",
    }


def build_candidate(
    *,
    idx: int,
    group: dict[str, Any],
    scene: str,
    audience_lanes: list[dict[str, Any]],
    scenario_lanes: list[dict[str, Any]],
    problem_lanes: list[dict[str, Any]],
    keyword_lanes: list[dict[str, Any]],
    old_terms: list[str],
) -> dict[str, Any]:
    group_id = as_text(group.get("groupId"))
    audience_label = as_text(as_dict(group.get("dominantPersonaGroup")).get("label")) or as_text(group.get("label"))
    task_trigger = derive_task_trigger(scene, group)
    constraints = derive_constraints(group, scene, old_terms)
    desired_outcome = derive_desired_outcome(group, scene, old_terms)
    proof_standard = derive_proof_standard(group, problem_lanes, old_terms)

    group_refs = group_trace(group)
    audience_refs = merge_trace(*(lane_trace(lane) for lane in audience_lanes), group_refs)
    scenario_refs = merge_trace(*(lane_trace(lane) for lane in scenario_lanes), group_refs)
    problem_refs = merge_trace(*(lane_trace(lane) for lane in problem_lanes), group_refs)
    keyword_refs = merge_trace(*(lane_trace(lane) for lane in keyword_lanes))
    task_refs = merge_trace(scenario_refs, keyword_refs, group_refs)
    constraint_refs = merge_trace(problem_refs, group_refs)
    outcome_refs = merge_trace(problem_refs, scenario_refs, group_refs)
    proof_refs = merge_trace(problem_refs, group_refs)

    source_lane_refs = unique_texts(
        [
            *[lane.get("laneCandidateId") for lane in audience_lanes],
            *[lane.get("laneCandidateId") for lane in scenario_lanes],
            *[lane.get("laneCandidateId") for lane in problem_lanes],
            *[lane.get("laneCandidateId") for lane in keyword_lanes],
        ],
        limit=30,
    )
    mix = {"direct": 0, "proxy": 0, "context": 0, "reverse": 0}
    sample_stats = {
        "userCount": 0,
        "historyNoteCount": 0,
        "commentCount": 0,
        "contentCount": 0,
        "keywordCount": 0,
        "productCount": 0,
        "interactionTotal": 0,
    }
    for lane in [*audience_lanes, *scenario_lanes, *problem_lanes, *keyword_lanes]:
        mix = add_mix(mix, proof_mix(lane.get("proofPowerMix")))
        sample_stats = add_stats(sample_stats, as_dict(lane.get("sampleStats")))
    try:
        sample_stats["userCount"] = max(sample_stats.get("userCount", 0), int(float(group.get("userCount") or 0)))
        sample_stats["historyNoteCount"] = max(sample_stats.get("historyNoteCount", 0), int(float(group.get("historyNoteCount") or 0)))
    except (TypeError, ValueError):
        pass

    dimensions = {
        "audienceRole": dimension(audience_label, audience_refs, missing_reason="缺少人群/角色画像"),
        "taskTrigger": dimension(task_trigger, task_refs, missing_reason="缺少任务/触发时刻"),
        "usageContext": dimension(scene, scenario_refs, missing_reason="缺少使用情境"),
        "constraints": dimension(constraints, constraint_refs, missing_reason="缺少约束条件"),
        "desiredOutcome": dimension(desired_outcome, outcome_refs, missing_reason="缺少期望结果"),
        "concernsProofStandard": dimension(proof_standard, proof_refs, missing_reason="缺少顾虑/证明标准"),
    }
    supported_dims = sum(1 for item in dimensions.values() if item.get("status") == "supported")
    direct_supported = mix.get("direct", 0) > 0
    if supported_dims == len(SCENE_DIMENSION_KEYS) and direct_supported:
        scene_status = "scene_supported"
    elif supported_dims >= 5:
        scene_status = "scene_partial"
    else:
        scene_status = "scene_hypothesis"
    return {
        "sceneCandidateId": f"scene_candidate_{idx:03d}",
        "title": f"{as_text(group.get('label'))} × {scene}",
        "sourceMode": SOURCE_MODE,
        "reviewStatus": REVIEW_STATUS,
        "sceneStatus": scene_status,
        "opportunityGateStatus": "not_evaluated_in_this_task",
        "sceneDimensions": dimensions,
        "sceneCompleteness": {
            "dimensionCount": len(SCENE_DIMENSION_KEYS),
            "completeDimensionCount": supported_dims,
            "missingDimensions": [key for key, item in dimensions.items() if item.get("status") != "supported"],
            "completenessRate": round(supported_dims / len(SCENE_DIMENSION_KEYS), 4),
        },
        "sourceLaneCandidateRefs": source_lane_refs,
        "sourcePersonaGroupRefs": [group_id] if group_id else [],
        "evidenceBoundary": {
            "directDemandSupportCount": mix.get("direct", 0),
            "proxySupportCount": mix.get("proxy", 0),
            "contextSupportCount": mix.get("context", 0),
            "personaContextOnly": True,
            "keywordProxyOnly": bool(keyword_lanes),
            "directDemandIsRequiredForOpportunity": True,
        },
        "proofPowerMix": mix,
        "sampleStats": sample_stats,
        "missingForOpportunityGate": [
            "趋势/增长信号需要在 TP-E2E-3a-4 中独立校验",
            "当前供给承接缺口需要在 TP-E2E-3a-4 中独立校验",
            "我方可执行性需要在 TP-E2E-3a-4 中独立校验",
            "可验证动作需要在 TP-E2E-3a-4 中独立校验",
        ],
    }


def fallback_group_from_lanes(candidates: list[dict[str, Any]], old_terms: list[str]) -> dict[str, Any]:
    audience = next((lane for lane in candidates if lane.get("laneType") == "audienceLane"), {})
    return {
        "groupId": as_text(as_list(audience.get("supportingPersonaRefs"))[0]) if as_list(audience.get("supportingPersonaRefs")) else "fallback_audience_group",
        "label": as_text(audience.get("label")) or "待确认人群",
        "dominantPersonaGroup": {"label": as_text(audience.get("label")) or "待确认人群"},
        "coreNeeds": clean_terms(as_list(audience.get("tfIdfTerms")), old_terms),
        "scenes": clean_terms([lane.get("label") for lane in candidates if lane.get("laneType") == "scenarioLane"], old_terms, limit=4),
        "purchaseBarriers": clean_terms([lane.get("label") for lane in candidates if lane.get("laneType") == "problemLane"], old_terms, limit=4),
    }


def build_scene_candidates(
    emergent_lanes_doc: dict[str, Any],
    audience_groups_doc: dict[str, Any],
    old_terms: list[str],
) -> list[dict[str, Any]]:
    lanes = [as_dict(item) for item in as_list(emergent_lanes_doc.get("emergentLaneCandidates"))]
    groups = [as_dict(item) for item in as_list(audience_groups_doc.get("groups"))]
    if not groups:
        groups = [fallback_group_from_lanes(lanes, old_terms)]
    keyword_lanes = keyword_proxy_lanes(lanes)
    scene_candidates: list[dict[str, Any]] = []
    for group in groups:
        group_id = as_text(group.get("groupId"))
        audience_lanes = find_lanes(lanes, lane_type="audienceLane", persona_ref=group_id) or find_lanes(
            lanes, lane_type="audienceLane", label_contains=as_text(group.get("label"))
        )
        group_problem_lanes = problem_lanes_for_group(lanes, group, old_terms)
        for scene in choose_scenes(group, old_terms):
            scenario_lanes = find_lanes(lanes, lane_type="scenarioLane", label_contains=scene, persona_ref=group_id)
            if not scenario_lanes:
                scenario_lanes = find_lanes(lanes, lane_type="scenarioLane", label_contains=scene)
            scene_candidates.append(
                build_candidate(
                    idx=len(scene_candidates) + 1,
                    group=group,
                    scene=scene,
                    audience_lanes=audience_lanes[:3],
                    scenario_lanes=scenario_lanes[:3],
                    problem_lanes=group_problem_lanes[:5],
                    keyword_lanes=keyword_lanes[:3],
                    old_terms=old_terms,
                )
            )
    return scene_candidates


def quality_for(candidates: list[dict[str, Any]], old_terms: list[str]) -> dict[str, Any]:
    count = len(candidates)
    dimension_total = count * len(SCENE_DIMENSION_KEYS)
    complete_dims = sum(int(as_dict(candidate.get("sceneCompleteness")).get("completeDimensionCount") or 0) for candidate in candidates)
    supported_dimensions = 0
    traced_supported_dimensions = 0
    single_lane_violations = 0
    opportunity_gate_leakage = 0
    for candidate in candidates:
        if len(as_list(candidate.get("sourceLaneCandidateRefs"))) < 2:
            single_lane_violations += 1
        payload = json.dumps(candidate, ensure_ascii=False)
        if any(token in payload for token in ("opportunityScore", "opportunityFactors", "scoreBand")):
            opportunity_gate_leakage += 1
        for dim in as_dict(candidate.get("sceneDimensions")).values():
            dim_obj = as_dict(dim)
            if dim_obj.get("status") == "supported":
                supported_dimensions += 1
                if as_list(dim_obj.get("traceRefs")):
                    traced_supported_dimensions += 1
    return {
        "sceneCandidateCount": count,
        "sixDimensionCompletenessRate": round(complete_dims / dimension_total, 4) if dimension_total else 0.0,
        "sceneDimensionTraceCoverageRate": round(traced_supported_dimensions / supported_dimensions, 4) if supported_dimensions else 0.0,
        "completeSceneCandidateCount": sum(
            1 for candidate in candidates if as_dict(candidate.get("sceneCompleteness")).get("completeDimensionCount") == len(SCENE_DIMENSION_KEYS)
        ),
        "partialSceneCandidateCount": sum(1 for candidate in candidates if candidate.get("sceneStatus") == "scene_partial"),
        "hypothesisSceneCandidateCount": sum(1 for candidate in candidates if candidate.get("sceneStatus") == "scene_hypothesis"),
        "singleLaneAsCompleteSceneViolationCount": single_lane_violations,
        "opportunityGateLeakageCount": opportunity_gate_leakage,
        "oldCategorySceneLeakageCount": count_occurrences(candidates, old_terms),
        "directDemandLinkedSceneCandidateCount": sum(
            1 for candidate in candidates if as_dict(candidate.get("evidenceBoundary")).get("directDemandSupportCount", 0) > 0
        ),
        "contextOnlySceneCandidateCount": sum(
            1
            for candidate in candidates
            if as_dict(candidate.get("proofPowerMix")).get("direct", 0) == 0 and as_dict(candidate.get("proofPowerMix")).get("context", 0) > 0
        ),
        "dataGaps": [] if count else ["no_scene_candidates_from_emergent_lanes"],
    }


def render_report(doc: dict[str, Any]) -> str:
    quality = as_dict(doc.get("quality"))
    lines = [
        "# Scene Candidate Review Report",
        "",
        "本报告只做六维场景组装，不做机会五因子 gate，也不生成正式机会。",
        "",
        "## 六维场景定义",
        "",
        "场景 = 人群/角色 × 任务/触发时刻 × 使用情境 × 约束条件 × 期望结果 × 顾虑/证明标准",
        "",
        "## Quality",
        "",
        f"- 场景候选数：{quality.get('sceneCandidateCount', 0)}",
        f"- 六维完整度：{quality.get('sixDimensionCompletenessRate', 0)}",
        f"- 维度 trace 覆盖：{quality.get('sceneDimensionTraceCoverageRate', 0)}",
        f"- 单 lane 冒充完整场景违规：{quality.get('singleLaneAsCompleteSceneViolationCount', 0)}",
        f"- opportunity gate 泄露：{quality.get('opportunityGateLeakageCount', 0)}",
        "",
        "## Candidates",
        "",
        "| ID | Title | Status | Complete | Direct Support |",
        "|---|---|---|---:|---:|",
    ]
    for candidate in as_list(doc.get("sceneCandidates")):
        completeness = as_dict(candidate.get("sceneCompleteness"))
        boundary = as_dict(candidate.get("evidenceBoundary"))
        lines.append(
            "| {id} | {title} | {status} | {complete}/6 | {direct} |".format(
                id=candidate.get("sceneCandidateId"),
                title=candidate.get("title"),
                status=candidate.get("sceneStatus"),
                complete=completeness.get("completeDimensionCount"),
                direct=boundary.get("directDemandSupportCount"),
            )
        )
    return "\n".join(lines) + "\n"


def build_doc(artifact_root: Path) -> dict[str, Any]:
    category_profile = load_json(artifact_root / INPUT_REFS["categoryProfileRef"])
    category = as_dict(category_profile.get("category"))
    old_terms = old_terms_from_profile(category_profile)
    emergent_lanes = load_json(artifact_root / INPUT_REFS["emergentLaneCandidatesRef"])
    audience_groups = load_json(artifact_root / INPUT_REFS["audiencePersonaGroupsRef"])
    candidates = build_scene_candidates(emergent_lanes, audience_groups, old_terms)
    doc = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "opportunity-vector-optimizer",
        "artifactType": "scene_candidate_matrix",
        "createdAt": now_iso(),
        "sourceMode": SOURCE_MODE,
        "category": {
            "categoryName": category.get("categoryName", ""),
            "categoryId": category.get("categoryId", ""),
            "industryName": category.get("industryName", ""),
            "industryId": category.get("industryId", ""),
        },
        "inputRefs": dict(INPUT_REFS),
        "sceneDefinition": {
            "source": "docs/opportunity-reasoning-machine-v2.md",
            "formula": "人群/角色 × 任务/触发时刻 × 使用情境 × 约束条件 × 期望结果 × 顾虑/证明标准",
            "dimensions": list(SCENE_DIMENSION_KEYS),
            "opportunityGateBoundary": "not evaluated in TP-E2E-3a-3",
        },
        "sceneCandidates": candidates,
        "quality": quality_for(candidates, old_terms),
    }
    upstreams = [artifact_root / rel for rel in INPUT_REFS.values()]
    with_lineage(doc, upstreams, artifact_root=artifact_root)
    return doc


def build(artifact_root: Path) -> tuple[Path, Path]:
    doc = build_doc(artifact_root)
    matrix_path = artifact_root / "strategy/scene_candidate_matrix.json"
    report_path = artifact_root / "strategy/scene_candidate_review_report.md"
    write_json(matrix_path, doc)
    write_text(report_path, render_report(doc))
    return matrix_path, report_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assemble six-dimensional scene candidates from emergent lanes.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    paths = build(Path(args.artifact_root))
    for path in paths:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
