#!/usr/bin/env python3
"""Build action-evaluation status and action candidate matrix."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "0.1.0"
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
CONTENT_OS_ROOT = SKILL_DIR.parents[2]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage

READINESS_VALUES = ("action_ready", "proof_ready", "data_needed", "blocked")
ACTION_TYPE_ROLE_ALIASES: dict[str, list[str]] = {
    "title_optimizer": ["verifiedDemand", "trendProxy", "ownCoverage", "competitorBenchmark", "metricEvidence"],
    "main_image_spec": ["visualProof", "purchaseBarrier", "ownCoverage", "competitorBenchmark"],
    "detail_page_builder": ["purchaseBarrier", "visualProof", "ownCoverage", "competitorBenchmark", "metricEvidence"],
    "content_script": ["verifiedDemand", "scenarioPreference", "contentExpressionPreference", "visualProof"],
    "link_fission": ["trendProxy", "verifiedDemand", "ownCoverage", "metricEvidence", "reverseEvidence"],
    "new_product_validation": ["demandConcentration", "shelfGap", "competitionGap", "priceBandGap", "reverseEvidence"],
    "modify_product": ["ownCoverageWeakness", "purchaseBarrier", "metricEvidence", "competitorBenchmark"],
}
ACTION_SPECIFIC_ROLE_PRIORITY: dict[str, list[str]] = {
    "title_optimizer": ["ownCoverage", "competitorBenchmark", "reverseEvidence", "trendProxy", "metricEvidence"],
    "main_image_spec": ["visualProof", "purchaseBarrier", "ownCoverage", "competitorBenchmark", "reverseEvidence"],
    "detail_page_builder": ["purchaseBarrier", "visualProof", "ownCoverage", "competitorBenchmark", "reverseEvidence", "metricEvidence"],
    "content_script": ["scenarioPreference", "contentExpressionPreference", "visualProof", "purchaseBarrier", "metricEvidence"],
    "link_fission": ["ownCoverage", "trendProxy", "metricEvidence", "reverseEvidence", "competitorBenchmark"],
    "new_product_validation": ["shelfGap", "competitionGap", "priceBandGap", "reverseEvidence", "trendProxy"],
    "modify_product": ["ownCoverageWeakness", "purchaseBarrier", "metricEvidence", "competitorBenchmark", "reverseEvidence"],
}
OPPORTUNITY_LEVEL_ROLES = {"verifiedDemand", "demandConcentration", "demandStrength"}
ROLE_ALIASES: dict[str, set[str]] = {
    "verifiedDemand": {"verifiedDemand", "demand_direct", "demandStrength", "commentEvidence"},
    "trendProxy": {"trendProxy", "trend_proxy", "keywordDemand", "keyword_price_demand_proxy", "industry_keyword_7d"},
    "ownCoverage": {"ownCoverage", "own_coverage", "ownProductFit", "enterpriseEvidence"},
    "ownCoverageWeakness": {"ownCoverageWeakness", "reverseEvidence", "own_coverage", "enterpriseEvidence"},
    "competitorBenchmark": {"competitorBenchmark", "competitive_reference", "competitiveReference", "shelfEvidence"},
    "metricEvidence": {"metricEvidence", "MetricEvidence", "metric", "salesMetric", "conversionMetric"},
    "visualProof": {"visualProof", "visual_proof", "visualConsistency", "contentEvidence"},
    "purchaseBarrier": {"purchaseBarrier", "negativeExpressionFinding", "reverseEvidence", "commentEvidence"},
    "scenarioPreference": {"scenarioPreference", "scenario_support", "audienceLaneSupport"},
    "contentExpressionPreference": {"contentExpressionPreference", "audienceLaneSupport", "scenarioPreference"},
    "reverseEvidence": {"reverseEvidence", "reverse_evidence", "counterSignal"},
    "demandConcentration": {"demandConcentration", "verifiedDemand", "demand_direct"},
    "shelfGap": {"shelfGap", "shelf_proxy", "shelfCoveragePattern", "shelfEvidence"},
    "competitionGap": {"competitionGap", "competitorBenchmark", "competitive_reference"},
    "priceBandGap": {"priceBandGap", "priceBand", "price_gap"},
}
DATA_REQUIREMENTS_BY_ACTION: dict[str, list[str]] = {
    "title_optimizer": ["自有商品标题、主图、价格、点击、加购、成交数据", "竞品标题、搜索词和价格带参照"],
    "main_image_spec": ["自有主图/素材", "竞品主图/买家秀/前后对比样本", "视觉相关咨询和评价"],
    "detail_page_builder": ["自有详情页 9 图拆解", "竞品详情页 9 图/9 模块拆解", "评价、退款、客服咨询原因"],
    "content_script": ["用户原话和评论场景", "镜头素材", "购买入口/CTA 证据", "互动指标"],
    "link_fission": ["SKU/货号/链接列表", "标题变量、主图变量、价格变量", "点击、加购、成交、退款指标"],
    "new_product_validation": ["样品或可建 SKU 假设", "竞品结构和价格带", "成本、评价、买家秀和退款原因"],
    "modify_product": ["可改自有 SKU", "评价、退款、客服咨询原因", "竞品结构和自有高销款参照"],
}
ANALYSIS_BY_ACTION: dict[str, list[str]] = {
    "title_optimizer": ["对比需求词与现有标题/首屏承接差异", "按点击、加购、成交拆分标题表达效果"],
    "main_image_spec": ["拆解假发感/厚重/自然度顾虑对应的视觉证明", "对比自有和竞品主图证明强度"],
    "detail_page_builder": ["拆解自有/竞品详情页证明顺序", "定位购买顾虑在详情页中的缺口"],
    "content_script": ["提取用户原话、场景和镜头证明", "区分内容互动与购买入口转化"],
    "link_fission": ["按词/价/图/人/场/性设计链接分组", "对比链接点击、加购、成交和退款差异"],
    "new_product_validation": ["判断货架空白是否真实", "对比价格带、竞品结构和样品可行性"],
    "modify_product": ["定位自有承接弱项", "对比改前改后退款、差评、咨询原因"],
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_optional(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def ordered_unique(values: list[Any]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        text = clean_text(value)
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return out


def recursive_text(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(recursive_text(child) for child in value.values())
    if isinstance(value, list):
        return " ".join(recursive_text(child) for child in value)
    if isinstance(value, (str, int, float)):
        return str(value)
    return ""


def fact_rows(matrix: dict[str, Any]) -> list[dict[str, Any]]:
    return [row for row in as_list(matrix.get("factRows")) if isinstance(row, dict)]


def evidence_blocks(pack: dict[str, Any]) -> list[dict[str, Any]]:
    return [block for block in as_list(pack.get("evidenceBlocks")) if isinstance(block, dict)]


def role_text(item: dict[str, Any]) -> str:
    return clean_text(" ".join([
        str(item.get("signalRole") or ""),
        str(item.get("proofPower") or ""),
        str(item.get("factType") or ""),
        str(item.get("type") or ""),
        str(item.get("subType") or ""),
        str(item.get("entityType") or ""),
        recursive_text(item.get("usableFor")),
        recursive_text(item.get("candidateLaneTags")),
        recursive_text(item.get("factPayload")),
        recursive_text(item.get("facts")),
        str(item.get("claim") or ""),
    ]))


def item_matches_role(item: dict[str, Any], role: str) -> bool:
    aliases = ROLE_ALIASES.get(role, {role})
    text = role_text(item)
    return any(alias and alias in text for alias in aliases)


def refs_for_roles(
    roles: list[str],
    rows: list[dict[str, Any]],
    blocks: list[dict[str, Any]],
    *,
    limit: int = 20,
) -> list[str]:
    refs: list[str] = []
    for role in roles:
        for row in rows:
            if item_matches_role(row, role):
                refs.append(row.get("evidenceId") or row.get("factId"))
        for block in blocks:
            if item_matches_role(block, role):
                refs.append(block.get("evidenceId"))
    return ordered_unique(refs)[:limit]


def object_from_ref(ref: str, rows: list[dict[str, Any]], blocks: list[dict[str, Any]], kind: str) -> dict[str, Any]:
    for row in rows:
        if ref in {str(row.get("evidenceId") or ""), str(row.get("factId") or "")}:
            join_keys = as_dict(row.get("joinKeys"))
            return {
                "objectRef": ref,
                "objectType": clean_text(row.get("entityType")) or kind,
                "joinKeys": join_keys,
                "label": clean_text(join_keys.get("goodsId") or join_keys.get("contentId") or row.get("textTerms") or ref),
                "source": "normalized_fact_matrix",
            }
    for block in blocks:
        if ref == str(block.get("evidenceId") or ""):
            join_keys = as_dict(block.get("joinKeys"))
            return {
                "objectRef": ref,
                "objectType": clean_text(block.get("entityType") or block.get("type")) or kind,
                "joinKeys": join_keys,
                "label": clean_text(join_keys.get("goodsId") or join_keys.get("contentId") or block.get("claim") or ref)[:80],
                "source": "evidence_pack",
            }
    return {"objectRef": ref, "objectType": kind, "joinKeys": {}, "label": ref, "source": "derived"}


def objects_from_refs(refs: list[str], rows: list[dict[str, Any]], blocks: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    return [object_from_ref(ref, rows, blocks, kind) for ref in ordered_unique(refs)]


def object_type(obj: dict[str, Any]) -> str:
    return clean_text(obj.get("objectType")).lower()


def is_gap_object(obj: dict[str, Any]) -> bool:
    join_keys = as_dict(obj.get("joinKeys"))
    return object_type(obj) == "gap" or bool(join_keys.get("gapType") or join_keys.get("proofKey"))


def is_product_object(obj: dict[str, Any]) -> bool:
    join_keys = as_dict(obj.get("joinKeys"))
    return not is_gap_object(obj) and (
        object_type(obj) in {"product", "goods", "own_goods", "own_product"}
        or bool(join_keys.get("goodsId"))
    )


def is_content_object(obj: dict[str, Any]) -> bool:
    join_keys = as_dict(obj.get("joinKeys"))
    return not is_gap_object(obj) and (
        object_type(obj) in {"content", "comment", "note", "media"}
        or bool(join_keys.get("contentId") or join_keys.get("commentId"))
    )


def labels_from_objects(objects: list[dict[str, Any]], *, limit: int = 2) -> list[str]:
    return ordered_unique([obj.get("label") or obj.get("objectRef") for obj in objects])[:limit]


def hint_object(hint: str, action_type: str) -> dict[str, Any]:
    return {
        "objectRef": f"hint::{action_type}",
        "objectType": "target_hint",
        "label": clean_text(hint) or f"{action_type} target hint",
        "source": "verifiableActionCandidate.targetObjectHint",
    }


def score_band_for(opportunity_id: str, score_gate: dict[str, Any]) -> str:
    for item in as_list(score_gate.get("rankedOpportunityCards")):
        if isinstance(item, dict) and str(item.get("opportunityId") or "") == opportunity_id:
            return clean_text(item.get("scoreBand"))
    return ""


def ratio(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return round(numerator / denominator, 4)


def has_validation_metric(action: dict[str, Any]) -> bool:
    metric = as_dict(action.get("validationMetric"))
    return bool(clean_text(metric.get("intent") or action.get("validationMetric")))


def has_exit_criteria(action: dict[str, Any]) -> bool:
    criteria = as_dict(action.get("exitCriteria"))
    return bool(clean_text(criteria.get("intent") or action.get("exitCriteria")))


def action_bundle(action: dict[str, Any]) -> dict[str, Any]:
    return as_dict(action.get("actionEvidenceBundle"))


def action_overlap_refs(action: dict[str, Any]) -> list[str]:
    bundle = action_bundle(action)
    opportunity_refs = set(as_list(bundle.get("opportunityEvidenceRefs")))
    return ordered_unique([
        ref for ref in as_list(bundle.get("actionSpecificEvidenceRefs"))
        if ref in opportunity_refs
    ])


def action_specificity_status(action: dict[str, Any]) -> str:
    specific_refs = as_list(action_bundle(action).get("actionSpecificEvidenceRefs"))
    if not specific_refs:
        return "missing_action_specific_evidence"
    if action_overlap_refs(action):
        return "needs_action_specific_proof"
    return "action_specific"


def is_standalone_action(action: dict[str, Any]) -> bool:
    return not clean_text(action.get("opportunityId"))


def opportunity_key_for_action(action: dict[str, Any]) -> str:
    return clean_text(action.get("opportunityIdentityKey")) or clean_text(action.get("opportunityId"))


def action_rationale_text(action: dict[str, Any]) -> str:
    text = clean_text(action.get("actionRationale"))
    if text:
        return text
    text = clean_text(action.get("reasonFromOpportunity"))
    if text:
        return text
    return clean_text(" ".join([
        str(action.get("actionType") or ""),
        str(action.get("expectedBusinessEffect") or ""),
        recursive_text(action.get("dataRequirements")),
        recursive_text(action.get("analysisNeeded")),
    ]))


def action_rationale_hash(action: dict[str, Any]) -> str:
    text = action_rationale_text(action).lower()
    return hashlib.sha256(text.encode("utf-8")).hexdigest() if text else ""


def evaluate_action_readiness(action: dict[str, Any]) -> dict[str, Any]:
    bundle = action_bundle(action)
    specific_refs = as_list(bundle.get("actionSpecificEvidenceRefs"))
    target_objects = as_list(action.get("targetObjects"))
    missing_tasks = as_list(bundle.get("missingProofTasks"))
    reasons: list[str] = []
    hidden_reason = ""

    if is_standalone_action(action):
        readiness = "blocked"
        hidden_reason = "standalone_action"
        reasons.append("未绑定有效机会，不能作为机会行动卡展示")
    elif not specific_refs:
        readiness = "data_needed"
        hidden_reason = "missing_action_specific_evidence"
        reasons.append("缺少动作专属证据")
    elif not target_objects:
        readiness = "data_needed"
        hidden_reason = "missing_target_objects"
        reasons.append("缺少明确目标对象")
    elif not has_validation_metric(action) or not has_exit_criteria(action):
        readiness = "data_needed"
        hidden_reason = "missing_validation_boundary"
        reasons.append("缺少验证指标或退出条件")
    elif missing_tasks:
        readiness = "proof_ready"
        hidden_reason = "missing_proof_tasks"
        reasons.append("可先做小样本验证，但放大前需补齐缺失证明")
    else:
        readiness = "action_ready"
        reasons.append("目标对象、动作证据、验证指标和退出条件齐备")

    overlap_refs = action_overlap_refs(action)
    if overlap_refs:
        reasons.append("动作专属证据与机会依据存在重叠，需要补动作专属证明")

    return {
        "readiness": readiness,
        "hiddenReason": hidden_reason,
        "readinessReasons": reasons,
        "actionSpecificityStatus": action_specificity_status(action),
        "actionEvidenceOverlapRefs": overlap_refs,
        "actionRationaleHash": action_rationale_hash(action),
    }


def action_specific_refs(
    intent: dict[str, Any],
    rows: list[dict[str, Any]],
    blocks: list[dict[str, Any]],
    *,
    exclude_refs: list[str] | None = None,
) -> list[str]:
    action_type = clean_text(intent.get("actionType"))
    preferred_roles = ACTION_SPECIFIC_ROLE_PRIORITY.get(action_type)
    roles = preferred_roles or ordered_unique([
        role for role in as_list(intent.get("requiredEvidenceRoles")) + ACTION_TYPE_ROLE_ALIASES.get(action_type, [])
        if role not in OPPORTUNITY_LEVEL_ROLES
    ])
    excluded = set(exclude_refs or [])
    refs = [ref for ref in refs_for_roles(roles, rows, blocks) if ref not in excluded]
    if refs:
        return refs
    fallback = refs_for_roles(["metricEvidence", "visualProof", "ownCoverage", "competitorBenchmark", "reverseEvidence"], rows, blocks)
    return [ref for ref in fallback if ref not in excluded]


def opportunity_refs(opportunity: dict[str, Any], rows: list[dict[str, Any]], blocks: list[dict[str, Any]]) -> list[str]:
    refs: list[Any] = []
    refs.extend(as_list(opportunity.get("sourceEvidenceRefs")))
    refs.extend(refs_for_roles(["verifiedDemand", "demandConcentration"], rows, blocks, limit=8))
    return ordered_unique(refs)[:20]


def missing_tasks(intent: dict[str, Any], bundle: dict[str, Any]) -> list[str]:
    tasks: list[str] = []
    if not as_list(bundle.get("actionSpecificEvidenceRefs")):
        tasks.append("补动作专属证据")
    if not as_list(bundle.get("targetObjectRefs")):
        tasks.append("补目标对象")
    if not clean_text(intent.get("validationMetricIntent")):
        tasks.append("补验证指标")
    if not clean_text(intent.get("exitCriteriaIntent")):
        tasks.append("补退出条件")
    for role in as_list(intent.get("requiredEvidenceRoles")):
        if not role:
            continue
        role_refs = set(as_list(bundle.get("actionSpecificEvidenceRefs")))
        if not role_refs:
            tasks.append(f"补 {role} 证据")
    return ordered_unique(tasks)


def action_rationale(
    action_type: str,
    *,
    target_objects: list[dict[str, Any]],
    benchmark_objects: list[dict[str, Any]],
    reference_evidence: list[dict[str, Any]],
    content_assets: list[dict[str, Any]],
    intent: dict[str, Any],
) -> str:
    targets = "、".join(labels_from_objects(target_objects)) or clean_text(intent.get("targetObjectHint") or intent.get("targetObjectIntent")) or "目标对象"
    benchmarks = "、".join(labels_from_objects(benchmark_objects)) or "竞品/标杆"
    references = "、".join(labels_from_objects(reference_evidence)) or "证明缺口"
    content = "、".join(labels_from_objects(content_assets)) or "内容场景与评论表达"
    if action_type == "title_optimizer":
        return f"标题/首屏优化的原因：{targets} 需要把自有表达与 {benchmarks} 和 {references} 对齐，先验证关键词、证明词和首屏卖点是否提升点击与加购。"
    if action_type == "content_script":
        return f"内容脚本的原因：{content} 指向用户需要在场景里看见证明镜头，脚本应围绕 {references} 展示，并用互动、评论购买询问和链接点击验证。"
    if action_type == "link_fission":
        return f"链接分流的原因：{targets} 需要按关键词、价格、主图、人群和场景拆组，结合 {references} 观察点击、加购、成交和退款差异。"
    if action_type == "detail_page_builder":
        return f"详情页动作的原因：{targets} 需要补齐 {references}，并对照 {benchmarks} 的证明顺序验证停留、咨询和成交变化。"
    if action_type == "main_image_spec":
        return f"主图动作的原因：{targets} 需要把视觉首屏与 {benchmarks} 对齐，并用 {references} 指定必须展示的证明素材。"
    return clean_text(intent.get("reasonFromOpportunity")) or f"{action_type} 需要基于动作对象和专属证据做小样本验证。"


def build_action_candidate(
    opportunity: dict[str, Any],
    intent: dict[str, Any],
    index: int,
    *,
    rows: list[dict[str, Any]],
    blocks: list[dict[str, Any]],
    score_gate: dict[str, Any],
) -> dict[str, Any]:
    opportunity_id = clean_text(opportunity.get("opportunityId")) or f"opportunity_{index:03d}"
    action_type = clean_text(intent.get("actionType")) or "unknown_action"
    action_id = clean_text(intent.get("actionIntentId")) or f"{opportunity_id}::{action_type}::{index:03d}"
    opportunity_evidence_refs = opportunity_refs(opportunity, rows, blocks)
    action_refs = action_specific_refs(intent, rows, blocks, exclude_refs=opportunity_evidence_refs)
    own_target_refs = refs_for_roles(["ownCoverage"], rows, blocks, limit=8)
    benchmark_refs = refs_for_roles(["competitorBenchmark", "competitionGap", "shelfGap"], rows, blocks, limit=8)
    reverse_refs = refs_for_roles(["reverseEvidence", "ownCoverageWeakness"], rows, blocks, limit=8)
    own_product_targets = [
        obj for obj in objects_from_refs(own_target_refs, rows, blocks, "target")
        if is_product_object(obj)
    ]
    benchmark_objects = [
        obj for obj in objects_from_refs(benchmark_refs, rows, blocks, "benchmark")
        if is_product_object(obj)
    ]
    reference_evidence = [
        obj for obj in objects_from_refs(reverse_refs, rows, blocks, "reference")
        if is_gap_object(obj)
    ]
    content_asset_targets = [
        obj for obj in objects_from_refs(action_refs, rows, blocks, "content")
        if is_content_object(obj)
    ]
    if action_type == "content_script" and content_asset_targets:
        target_objects = content_asset_targets
    else:
        target_objects = own_product_targets
    if not target_objects:
        target_objects = [hint_object(clean_text(intent.get("targetObjectHint") or intent.get("targetObjectIntent")), action_type)]
    bundle = {
        "opportunityEvidenceRefs": opportunity_evidence_refs,
        "actionSpecificEvidenceRefs": action_refs,
        "targetObjectRefs": [obj["objectRef"] for obj in target_objects],
        "benchmarkObjectRefs": benchmark_refs,
        "reverseEvidenceRefs": reverse_refs,
        "missingProofTasks": [],
    }
    bundle["missingProofTasks"] = missing_tasks(intent, bundle)
    rationale = action_rationale(
        action_type,
        target_objects=target_objects,
        benchmark_objects=benchmark_objects,
        reference_evidence=reference_evidence,
        content_assets=content_asset_targets,
        intent=intent,
    )
    return {
        "actionId": action_id,
        "opportunityId": opportunity_id,
        "opportunityIdentityKey": opportunity.get("opportunityIdentityKey"),
        "actionType": action_type,
        "sourceActionIntentRef": clean_text(intent.get("actionIntentId")) or action_id,
        "sourceOpportunityRef": f"insight/opportunity_optimization_result.json#{opportunity_id}",
        "reasonFromOpportunity": clean_text(intent.get("reasonFromOpportunity")),
        "actionRationale": rationale,
        "targetObjectIntent": clean_text(intent.get("targetObjectIntent") or intent.get("targetObjectHint")),
        "targetObjects": target_objects,
        "ownProductTargets": own_product_targets,
        "contentAssetTargets": content_asset_targets,
        "benchmarkObjects": benchmark_objects,
        "benchmarkTargets": benchmark_objects,
        "referenceEvidence": reference_evidence,
        "actionEvidenceBundle": bundle,
        "dataRequirements": DATA_REQUIREMENTS_BY_ACTION.get(action_type, ["补动作所需数据"]),
        "analysisNeeded": ANALYSIS_BY_ACTION.get(action_type, ["补动作专属分析"]),
        "executionBoundary": {
            "scope": "action_candidate_matrix_only",
            "businessBoundary": "本产物只绑定动作候选所需对象、证据和验证意图；最终 readiness 由 TP-P2-3 计算。",
            "scoreBand": score_band_for(opportunity_id, score_gate),
        },
        "validationMetric": {
            "intent": clean_text(intent.get("validationMetricIntent")),
            "source": "verifiableActionCandidate.validationMetricIntent",
        },
        "exitCriteria": {
            "intent": clean_text(intent.get("exitCriteriaIntent")),
            "source": "verifiableActionCandidate.exitCriteriaIntent",
        },
        "readinessSeed": clean_text(intent.get("readinessSeed")) or "needs_proof",
        "requiredEvidenceRoles": ordered_unique(as_list(intent.get("requiredEvidenceRoles"))),
        "expectedBusinessEffect": clean_text(intent.get("expectedBusinessEffect")),
    }


def iter_validated_opportunities(optimization: dict[str, Any]) -> list[dict[str, Any]]:
    opportunities = [
        item for item in as_list(optimization.get("validatedOpportunities"))
        if isinstance(item, dict)
    ]
    if opportunities:
        return opportunities
    return [
        item for item in as_list(optimization.get("opportunities"))
        if isinstance(item, dict) and item.get("status") == "validated"
    ]


def build_action_candidate_matrix(artifact_root: Path) -> dict[str, Any]:
    optimization = load_optional(artifact_root / "insight/opportunity_optimization_result.json")
    evidence_pack = load_optional(artifact_root / "evidence/evidence_pack.json")
    normalized = load_optional(artifact_root / "insight/normalized_fact_matrix.json")
    score_gate = load_optional(artifact_root / "opportunity/score_gate_result.json")
    rows = fact_rows(normalized)
    blocks = evidence_blocks(evidence_pack)
    actions: list[dict[str, Any]] = []
    missing_intents: list[str] = []
    for opportunity in iter_validated_opportunities(optimization):
        intents = [
            intent for intent in as_list(opportunity.get("verifiableActionCandidates"))
            if isinstance(intent, dict)
        ]
        if not intents:
            missing_intents.append(clean_text(opportunity.get("opportunityId")))
            continue
        for intent in intents:
            actions.append(build_action_candidate(
                opportunity,
                intent,
                len(actions) + 1,
                rows=rows,
                blocks=blocks,
                score_gate=score_gate,
            ))
    complete = sum(
        1 for action in actions
        if as_list(as_dict(action.get("actionEvidenceBundle")).get("opportunityEvidenceRefs"))
        and as_list(as_dict(action.get("actionEvidenceBundle")).get("actionSpecificEvidenceRefs"))
    )
    rate = round(complete / len(actions), 4) if actions else 0.0
    issues: list[str] = []
    if not optimization:
        issues.append("missing insight/opportunity_optimization_result.json")
    if missing_intents:
        issues.append(f"validated opportunities missing action intents: {', '.join(missing_intents)}")
    if actions and rate < 0.9:
        issues.append(f"actionEvidenceBundleCompleteRate={rate}<0.90")
    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "action-evaluation",
        "createdAt": now_iso(),
        "phase": "TP-P2-2-action-candidate-matrix",
        "inputRefs": {
            "opportunityOptimizationResultRef": "insight/opportunity_optimization_result.json",
            "evidencePackRef": "evidence/evidence_pack.json",
            "normalizedFactMatrixRef": "insight/normalized_fact_matrix.json",
            "scoreGateResultRef": "opportunity/score_gate_result.json",
        },
        "summary": {
            "validatedOpportunityCount": len(iter_validated_opportunities(optimization)),
            "actionIntentCount": sum(len(as_list(item.get("verifiableActionCandidates"))) for item in iter_validated_opportunities(optimization)),
            "actionCandidateCount": len(actions),
        },
        "actions": actions,
        "quality": {
            "overallPass": not issues,
            "issues": issues,
            "warnings": ["Final action readiness is deferred to TP-P2-3."],
            "actionEvidenceBundleCompleteRate": rate,
            "readinessFinalized": False,
            "missingActionIntentOpportunityIds": ordered_unique(missing_intents),
        },
    }


def evaluated_actions(matrix: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for action in as_list(matrix.get("actions")):
        if not isinstance(action, dict):
            continue
        evaluation = evaluate_action_readiness(action)
        out.append({
            "actionId": clean_text(action.get("actionId")),
            "opportunityId": clean_text(action.get("opportunityId")),
            "opportunityIdentityKey": clean_text(action.get("opportunityIdentityKey")),
            "actionType": clean_text(action.get("actionType")),
            "sourceActionIntentRef": clean_text(action.get("sourceActionIntentRef")),
            "readiness": evaluation["readiness"],
            "hiddenReason": evaluation["hiddenReason"],
            "readinessReasons": evaluation["readinessReasons"],
            "actionSpecificityStatus": evaluation["actionSpecificityStatus"],
            "actionEvidenceOverlapRefs": evaluation["actionEvidenceOverlapRefs"],
            "actionRationaleHash": evaluation["actionRationaleHash"],
            "targetObjectCount": len(as_list(action.get("targetObjects"))),
            "benchmarkObjectCount": len(as_list(action.get("benchmarkObjects"))),
            "actionSpecificEvidenceCount": len(as_list(action_bundle(action).get("actionSpecificEvidenceRefs"))),
            "opportunityEvidenceCount": len(as_list(action_bundle(action).get("opportunityEvidenceRefs"))),
            "missingProofTasks": as_list(action_bundle(action).get("missingProofTasks")),
            "dataRequirements": as_list(action.get("dataRequirements")),
            "analysisNeeded": as_list(action.get("analysisNeeded")),
            "validationMetric": as_dict(action.get("validationMetric")),
            "exitCriteria": as_dict(action.get("exitCriteria")),
        })
    return out


def readiness_distribution(actions: list[dict[str, Any]]) -> dict[str, int]:
    return {
        value: sum(1 for action in actions if action.get("readiness") == value)
        for value in READINESS_VALUES
    }


def metric_details(value: float | int, numerator: int, denominator: int | None = None) -> dict[str, Any]:
    details: dict[str, Any] = {"value": value, "numerator": numerator}
    if denominator is not None:
        details["denominator"] = denominator
    return details


def build_action_quality_report(matrix: dict[str, Any], artifact_root: Path) -> dict[str, Any]:
    actions = evaluated_actions(matrix)
    valid_actions = [action for action in actions if not is_standalone_action(action)]
    valid_action_count = len(valid_actions)
    opportunity_keys = ordered_unique([opportunity_key_for_action(action) for action in valid_actions])
    ready_opportunity_keys = ordered_unique([
        opportunity_key_for_action(action)
        for action in valid_actions
        if action.get("readiness") in {"action_ready", "proof_ready"}
    ])
    specific_actions = [
        action for action in valid_actions
        if action.get("actionSpecificityStatus") == "action_specific"
    ]
    target_specific_actions = [
        action for action in valid_actions
        if int(action.get("targetObjectCount") or 0) > 0
    ]
    validation_covered_actions = [
        action for action in valid_actions
        if has_validation_metric(action) and has_exit_criteria(action)
    ]
    need_data_actions = [
        action for action in actions
        if action.get("readiness") in {"proof_ready", "data_needed", "blocked"}
    ]
    need_data_with_requirements = [
        action for action in need_data_actions
        if as_list(action.get("dataRequirements")) or as_list(action.get("missingProofTasks"))
    ]
    standalone_actions = [action for action in actions if is_standalone_action(action)]
    overlap_actions = [
        action for action in valid_actions
        if as_list(action.get("actionEvidenceOverlapRefs"))
    ]
    rationale_hashes = [
        clean_text(action.get("actionRationaleHash"))
        for action in valid_actions
        if clean_text(action.get("actionRationaleHash"))
    ]
    distinct_rationale_hashes = set(rationale_hashes)
    reused_rationale_groups: list[dict[str, Any]] = []
    for rationale_hash in sorted(distinct_rationale_hashes):
        grouped = [action for action in valid_actions if action.get("actionRationaleHash") == rationale_hash]
        if len(grouped) > 1:
            reused_rationale_groups.append({
                "actionRationaleHash": rationale_hash,
                "count": len(grouped),
                "actionIds": [action.get("actionId") for action in grouped],
                "sampleRationale": action_rationale_text(next(
                    item for item in as_list(matrix.get("actions"))
                    if isinstance(item, dict) and item.get("actionId") == grouped[0].get("actionId")
                )),
            })

    metrics = {
        "actionReadyOpportunityRate": ratio(len(ready_opportunity_keys), len(opportunity_keys)),
        "actionSpecificityRate": ratio(len(specific_actions), valid_action_count),
        "targetObjectSpecificityRate": ratio(len(target_specific_actions), valid_action_count),
        "validationMetricCoverageRate": ratio(len(validation_covered_actions), valid_action_count),
        "missingDataExplicitRate": ratio(len(need_data_with_requirements), len(need_data_actions)),
        "reusedRationaleRate": ratio(valid_action_count - len(distinct_rationale_hashes), valid_action_count),
        "standaloneActionLeakageCount": len(standalone_actions),
        "actionEvidenceOverlapRate": ratio(len(overlap_actions), valid_action_count),
    }
    metric_breakdown = {
        "actionReadyOpportunityRate": metric_details(metrics["actionReadyOpportunityRate"], len(ready_opportunity_keys), len(opportunity_keys)),
        "actionSpecificityRate": metric_details(metrics["actionSpecificityRate"], len(specific_actions), valid_action_count),
        "targetObjectSpecificityRate": metric_details(metrics["targetObjectSpecificityRate"], len(target_specific_actions), valid_action_count),
        "validationMetricCoverageRate": metric_details(metrics["validationMetricCoverageRate"], len(validation_covered_actions), valid_action_count),
        "missingDataExplicitRate": metric_details(metrics["missingDataExplicitRate"], len(need_data_with_requirements), len(need_data_actions)),
        "reusedRationaleRate": metric_details(metrics["reusedRationaleRate"], valid_action_count - len(distinct_rationale_hashes), valid_action_count),
        "standaloneActionLeakageCount": metric_details(metrics["standaloneActionLeakageCount"], len(standalone_actions), None),
        "actionEvidenceOverlapRate": metric_details(metrics["actionEvidenceOverlapRate"], len(overlap_actions), valid_action_count),
    }
    threshold_issues: list[str] = []
    if metrics["actionReadyOpportunityRate"] < 0.7:
        threshold_issues.append("actionReadyOpportunityRate below 0.70")
    if metrics["actionSpecificityRate"] < 0.7:
        threshold_issues.append("actionSpecificityRate below 0.70")
    if metrics["standaloneActionLeakageCount"] != 0:
        threshold_issues.append("standaloneActionLeakageCount must be 0")
    if metrics["reusedRationaleRate"] > 0.3:
        threshold_issues.append("reusedRationaleRate above 0.30")

    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "action-evaluation",
        "createdAt": now_iso(),
        "phase": "TP-P2-3-action-quality-report",
        "inputRefs": {
            "actionCandidateMatrixRef": "opportunity/action_candidate_matrix.json",
        },
        "summary": {
            "actionCandidateCount": len(actions),
            "visibleActionCardCount": valid_action_count,
            "distinctOpportunityCount": len(opportunity_keys),
            "actionReadyOpportunityCount": len(ready_opportunity_keys),
            "readinessFinalized": True,
        },
        "metrics": metrics,
        "metricBreakdown": metric_breakdown,
        "readinessDistribution": readiness_distribution(actions),
        "actions": actions,
        "diagnostics": {
            "overlapActions": [
                {
                    "actionId": action.get("actionId"),
                    "actionType": action.get("actionType"),
                    "overlapRefs": action.get("actionEvidenceOverlapRefs"),
                    "recommendedFix": "补动作专属证据，避免用机会依据替代动作依据",
                }
                for action in overlap_actions
            ],
            "reusedRationaleGroups": reused_rationale_groups,
            "standaloneActions": [
                {
                    "actionId": action.get("actionId"),
                    "actionType": action.get("actionType"),
                    "hiddenReason": action.get("hiddenReason"),
                }
                for action in standalone_actions
            ],
            "dataNeededActions": [
                {
                    "actionId": action.get("actionId"),
                    "actionType": action.get("actionType"),
                    "readiness": action.get("readiness"),
                    "missingProofTasks": action.get("missingProofTasks"),
                    "dataRequirements": action.get("dataRequirements"),
                }
                for action in actions
                if action.get("readiness") in {"proof_ready", "data_needed", "blocked"}
            ],
        },
        "quality": {
            "overallPass": not threshold_issues,
            "issues": threshold_issues,
            "warnings": [
                "Business brief consumption is deferred to TP-P2-5.",
            ],
        },
    }


def render_action_quality_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = [
        "# Action Quality Report",
        "",
        "## Summary",
        "",
        f"- phase: `{report.get('phase')}`",
        f"- actionCandidateCount: `{as_dict(report.get('summary')).get('actionCandidateCount')}`",
        f"- visibleActionCardCount: `{as_dict(report.get('summary')).get('visibleActionCardCount')}`",
        f"- distinctOpportunityCount: `{as_dict(report.get('summary')).get('distinctOpportunityCount')}`",
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "|---|---:|",
    ]
    for key, value in as_dict(report.get("metrics")).items():
        lines.append(f"| `{key}` | `{value}` |")
    lines.extend([
        "",
        "## Readiness Distribution",
        "",
        "| Readiness | Count |",
        "|---|---:|",
    ])
    for key, value in as_dict(report.get("readinessDistribution")).items():
        lines.append(f"| `{key}` | `{value}` |")
    lines.extend([
        "",
        "## Actions",
        "",
        "| Action | Type | Readiness | Specificity | Hidden Reason |",
        "|---|---|---|---|---|",
    ])
    for action in as_list(report.get("actions")):
        if not isinstance(action, dict):
            continue
        lines.append(
            f"| `{action.get('actionId')}` | `{action.get('actionType')}` | "
            f"`{action.get('readiness')}` | `{action.get('actionSpecificityStatus')}` | "
            f"`{action.get('hiddenReason') or ''}` |"
        )
    overlap_actions = as_list(as_dict(report.get("diagnostics")).get("overlapActions"))
    if overlap_actions:
        lines.extend([
            "",
            "## Evidence Overlap Diagnostics",
            "",
            "| Action | Type | Overlap Refs | Recommended Fix |",
            "|---|---|---|---|",
        ])
        for item in overlap_actions:
            if not isinstance(item, dict):
                continue
            refs = ", ".join(str(ref) for ref in as_list(item.get("overlapRefs")))
            lines.append(
                f"| `{item.get('actionId')}` | `{item.get('actionType')}` | `{refs}` | {item.get('recommendedFix')} |"
            )
    return "\n".join(lines) + "\n"


def build_status(artifact_root: Path) -> dict[str, Any]:
    input_refs = {
        "opportunityOptimizationResultRef": "insight/opportunity_optimization_result.json",
        "evidencePackRef": "evidence/evidence_pack.json",
        "normalizedFactMatrixRef": "insight/normalized_fact_matrix.json",
        "scoreGateResultRef": "opportunity/score_gate_result.json",
    }
    input_presence = {
        key: (artifact_root / rel).exists()
        for key, rel in input_refs.items()
    }
    matrix_available = (artifact_root / "opportunity/action_candidate_matrix.json").exists()
    quality_available = (artifact_root / "opportunity/action_quality_report.json").exists()
    warnings = (
        ["Action quality report is available; business brief consumption is deferred to TP-P2-5."]
        if quality_available
        else ["Action candidate matrix is available; final action readiness is deferred to TP-P2-3."]
        if matrix_available
        else ["TP-P2-1 skeleton only; action candidate matrix and action quality report are not generated yet."]
    )
    phase = "TP-P2-1-skeleton"
    if quality_available:
        phase = "TP-P2-3-action-quality-report"
    elif matrix_available:
        phase = "TP-P2-2-action-candidate-matrix"
    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "action-evaluation",
        "createdAt": now_iso(),
        "phase": phase,
        "skeletonReady": True,
        "inputRefs": input_refs,
        "inputPresence": input_presence,
        "expectedInputsForNextPhase": [
            "OpportunityOptimizationResult.verifiableActionCandidates[]",
            "EvidencePack 2.0",
            "NormalizedFactMatrix",
            "ScoreGateResult",
        ],
        "nextExpectedOutputs": [
            "opportunity/action_candidate_matrix.json",
            "opportunity/action_quality_report.json",
            "opportunity/action_quality_report.md",
        ],
        "outputsAvailable": {
            "actionCandidateMatrix": matrix_available,
            "actionQualityReport": quality_available,
        },
        "qualityEval": {
            "overallPass": True,
            "score": 100,
            "issues": [],
            "warnings": warnings,
        },
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", required=True, type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    artifact_root = args.artifact_root.resolve()
    optimization_path = artifact_root / "insight/opportunity_optimization_result.json"
    if optimization_path.exists():
        matrix = build_action_candidate_matrix(artifact_root)
        with_lineage(
            matrix,
            [
                optimization_path,
                artifact_root / "evidence/evidence_pack.json",
                artifact_root / "insight/normalized_fact_matrix.json",
                artifact_root / "opportunity/score_gate_result.json",
            ],
            artifact_root=artifact_root,
        )
        write_json(artifact_root / "opportunity/action_candidate_matrix.json", matrix)
    matrix_path = artifact_root / "opportunity/action_candidate_matrix.json"
    if matrix_path.exists():
        matrix = load_optional(matrix_path)
        report = build_action_quality_report(matrix, artifact_root)
        with_lineage(
            report,
            [matrix_path],
            artifact_root=artifact_root,
        )
        write_json(artifact_root / "opportunity/action_quality_report.json", report)
        (artifact_root / "opportunity/action_quality_report.md").write_text(
            render_action_quality_markdown(report),
            encoding="utf-8",
        )
    status = build_status(artifact_root)
    out_path = artifact_root / "opportunity/action_evaluation_status.json"
    write_json(out_path, status)
    print(f"OK  wrote {out_path}")
    if optimization_path.exists():
        print(f"OK  wrote {artifact_root / 'opportunity/action_candidate_matrix.json'}")
        print(f"actionEvidenceBundleCompleteRate={matrix['quality']['actionEvidenceBundleCompleteRate']}")
    if matrix_path.exists():
        print(f"OK  wrote {artifact_root / 'opportunity/action_quality_report.json'}")
        print(f"OK  wrote {artifact_root / 'opportunity/action_quality_report.md'}")
        print(f"actionReadyOpportunityRate={report['metrics']['actionReadyOpportunityRate']}")
    print(f"phase={status['phase']} skeletonReady=True")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
