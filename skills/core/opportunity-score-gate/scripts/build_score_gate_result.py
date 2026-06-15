#!/usr/bin/env python3
"""Build dual-track score gate results and customer-visible score lists."""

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


BASE_DIMENSIONS = (
    "demandStrength",
    "trendStrength",
    "contentPotential",
    "shelfFit",
    "competitionGap",
    "visualConsistency",
    "dataQuality",
    "executionFeasibility",
)

CLIENT_OVERLAY_DIMENSIONS = ("ownProductFit", "clientPolicyFit", "enterpriseCapabilityFit", "constraintRisk")
CLIENT_DIMENSIONS = BASE_DIMENSIONS + CLIENT_OVERLAY_DIMENSIONS
FORBIDDEN_BASE_GATES = {"noEnterpriseFit"}
STRONG_CLIENT_GATES = {"noEnterpriseFit", "visualOnlyClaim", "promiseProofGap"}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def escape(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def first_non_empty(*values: Any) -> str:
    for value in values:
        text = str(value or "").strip()
        if text:
            return text
    return ""


def unique_text(values: list[Any], *, limit: int | None = None) -> list[str]:
    seen: dict[str, None] = {}
    for value in values:
        text = str(value or "").strip()
        if text:
            seen.setdefault(text, None)
    items = list(seen)
    return items[:limit] if limit else items


def recursive_text(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(recursive_text(child) for child in value.values())
    if isinstance(value, list):
        return " ".join(recursive_text(child) for child in value)
    if isinstance(value, (str, int, float)):
        return str(value)
    return ""


def weights_for(resolved: dict[str, Any], dimensions: tuple[str, ...]) -> dict[str, float]:
    raw = as_dict(resolved.get("resolvedDimensionWeights"))
    weights: dict[str, float] = {}
    for key in dimensions:
        try:
            weights[key] = float(raw.get(key, 0.1))
        except (TypeError, ValueError):
            weights[key] = 0.1
    total = sum(value for value in weights.values() if value > 0) or 1.0
    return {key: value / total for key, value in weights.items()}


def overlay_status(resolved: dict[str, Any], directions: dict[str, Any]) -> dict[str, bool]:
    raw = as_dict(directions.get("clientOverlayStatus")) or as_dict(resolved.get("clientOverlayStatus"))
    policy = bool(raw.get("policyAvailable"))
    enterprise = bool(raw.get("enterpriseDataAvailable"))
    return {
        "policyAvailable": policy,
        "enterpriseDataAvailable": enterprise,
        "clientOverlayAvailable": policy or enterprise,
    }


def overlay_status_from_resolved(resolved: dict[str, Any]) -> dict[str, bool]:
    raw = as_dict(resolved.get("clientOverlayStatus"))
    policy = bool(raw.get("policyAvailable")) or bool(as_dict(resolved.get("clientOpportunityPolicy")))
    enterprise = bool(raw.get("enterpriseDataAvailable")) or bool(as_dict(resolved.get("enterpriseDataStatus")).get("available"))
    return {
        "policyAvailable": policy,
        "enterpriseDataAvailable": enterprise,
        "clientOverlayAvailable": policy or enterprise,
    }


def card_title(card: dict[str, Any]) -> str:
    generic = as_dict(card.get("genericOpportunityJudgement"))
    judgement = as_dict(card.get("opportunityJudgement"))
    return first_non_empty(card.get("title"), generic.get("what"), judgement.get("what"), "机会验证方向")


def candidate_card_title(card: dict[str, Any]) -> str:
    return first_non_empty(card.get("title"), card.get("oneLineOpportunity"), "候选机会验证方向")


def card_trace(card: dict[str, Any]) -> dict[str, list[str]]:
    trace = as_dict(card.get("traceRefs"))
    return {
        "sourceInsightThreadIds": unique_text(as_list(trace.get("sourceInsightThreadIds"))),
        "sourceEvidenceRefs": unique_text(as_list(trace.get("sourceEvidenceRefs"))),
        "sourceMetricRefs": unique_text(as_list(trace.get("sourceMetricRefs"))),
    }


def candidate_card_trace(card: dict[str, Any], evaluation: dict[str, Any] | None = None) -> dict[str, Any]:
    trace = as_dict(card.get("traceRefs"))
    return {
        "sourceInsightThreadIds": unique_text(as_list(trace.get("sourceInsightThreadIds")) or as_list(card.get("linkedInsightThreadIds"))),
        "sourceEvidenceRefs": unique_text(as_list(trace.get("sourceEvidenceRefs")) or as_list(card.get("sourceEvidenceRefs"))),
        "sourceMetricRefs": unique_text(as_list(trace.get("sourceMetricRefs")) or as_list(card.get("sourceMetricRefs"))),
        "sourceDimensionFacts": sorted(as_dict(evaluation.get("baseDimensionFacts") if evaluation else {}).keys()),
    }


def card_evidence_count(card: dict[str, Any]) -> int:
    return len(card_trace(card)["sourceEvidenceRefs"])


def section_items(card: dict[str, Any], key: str) -> list[dict[str, Any]]:
    section = as_dict(card.get(key))
    primary = as_list(section.get("actions"))
    if key == "doNotDoYet":
        primary = as_list(section.get("items"))
    return [item for item in primary if isinstance(item, dict)]


def card_action_counts(card: dict[str, Any]) -> dict[str, int]:
    return {
        "own": len(section_items(card, "ownProductOptimization")),
        "new": len(section_items(card, "newProductOrSku")),
        "content": len(section_items(card, "contentMarketingValidation")),
        "shelf": len(section_items(card, "shelfRepair")),
        "doNotDo": len(section_items(card, "doNotDoYet")),
    }


def opportunity_action_counts(directions: dict[str, Any]) -> dict[str, int]:
    mix = as_dict(directions.get("opportunityActionMix"))
    return {
        "own": len(as_list(mix.get("ownProductOptimizationActions"))),
        "new": len(as_list(mix.get("newProductActions"))),
        "content": len(as_list(mix.get("contentMarketingActions"))),
        "shelf": len(as_list(mix.get("shelfRepairActions"))),
        "doNotDo": len(as_list(mix.get("doNotDoYet"))),
    }


def content_interaction_count(metric_matrix: dict[str, Any]) -> float:
    summary = as_dict(as_dict(metric_matrix.get("contentEngagement")).get("summary"))
    try:
        return float(summary.get("interactionCount") or 0)
    except (TypeError, ValueError):
        return 0.0


def quality_score(doc: dict[str, Any]) -> float:
    quality = as_dict(doc.get("qualityEval"))
    return 1.0 if quality.get("overallPass") is True else 0.55


def base_dimension_scores_for_card(
    *,
    card: dict[str, Any],
    report: dict[str, Any],
    metric_matrix: dict[str, Any],
    directions: dict[str, Any],
) -> dict[str, float]:
    counts = card_action_counts(card)
    global_counts = opportunity_action_counts(directions)
    refs = card_evidence_count(card)
    ref_bonus = min(refs, 12) * 0.012
    action_bonus = min(counts["own"] + counts["new"] + counts["content"] + counts["shelf"], 4) * 0.025
    core = as_dict(as_dict(report.get("coreSynthesis")).get("coreSummary"))
    evidence_strength = str(as_dict(card.get("opportunityJudgement")).get("evidenceStrength") or core.get("evidenceStrength") or "")
    strong_demand = 0.78 if evidence_strength in {"validated", "strong"} else 0.62
    interactions = content_interaction_count(metric_matrix)
    do_not_penalty = 0.08 if counts["doNotDo"] else 0.0

    return {
        "demandStrength": clamp(strong_demand + ref_bonus),
        "trendStrength": clamp(0.62 + ref_bonus + (0.04 if refs >= 4 else 0)),
        "contentPotential": clamp(0.50 + min(interactions, 1000) / 2500 + (0.08 if counts["content"] else 0)),
        "shelfFit": clamp(0.54 + (0.10 if counts["shelf"] else 0) + (0.08 if counts["own"] else 0) + ref_bonus / 2),
        "competitionGap": clamp(0.58 + (0.04 if global_counts["new"] or counts["new"] else 0)),
        "visualConsistency": clamp(0.54 + (0.08 if counts["content"] else 0) + ref_bonus / 2),
        "dataQuality": clamp((quality_score(report) + quality_score(metric_matrix)) / 2),
        "executionFeasibility": clamp(0.58 + action_bonus - do_not_penalty),
    }


def score_card(
    *,
    opportunity_id: str,
    dimensions: dict[str, float],
    weights: dict[str, float],
    reasons: list[str],
) -> dict[str, Any]:
    weighted = sum(dimensions.get(key, 0) * weight for key, weight in weights.items())
    return {
        "opportunityId": opportunity_id,
        "dimensionScores": {key: round(dimensions.get(key, 0), 4) for key in weights},
        "dimensionWeights": {key: round(weight, 4) for key, weight in weights.items()},
        "weightedScore": round(weighted, 4),
        "scoreReasons": reasons,
    }


def numeric_hints_from_facts(facts: dict[str, Any], dimensions: tuple[str, ...]) -> dict[str, float]:
    scores: dict[str, float] = {}
    for dimension in dimensions:
        fact = as_dict(facts.get(dimension))
        try:
            scores[dimension] = clamp(float(fact.get("numericHint") or 0))
        except (TypeError, ValueError):
            scores[dimension] = 0.0
    return scores


def active_triggered_gates_from_eval(evaluation: dict[str, Any], active_gates: list[str], *, client_track: bool = False, overlay: dict[str, bool] | None = None) -> list[str]:
    active = set(active_gates)
    triggered: list[str] = []
    for gate_fact in as_list(evaluation.get("candidateTriggeredGateFacts")):
        if not isinstance(gate_fact, dict):
            continue
        gate = str(gate_fact.get("gate") or "")
        if gate in active and gate_fact.get("triggerCandidate") is True:
            triggered.append(gate)
    if client_track and "noEnterpriseFit" in active and overlay and not overlay.get("enterpriseDataAvailable"):
        triggered.append("noEnterpriseFit")
    if not client_track:
        triggered = [gate for gate in triggered if gate not in FORBIDDEN_BASE_GATES]
    return unique_text(triggered)


def required_evidence_from_eval(evaluation: dict[str, Any], gates: list[str]) -> list[str]:
    values: list[str] = []
    for facts_group in (as_dict(evaluation.get("baseDimensionFacts")), as_dict(evaluation.get("clientOverlayDimensionFacts"))):
        for fact in facts_group.values():
            if isinstance(fact, dict):
                values.extend(str(item) for item in as_list(fact.get("gaps")))
    for gate_fact in as_list(evaluation.get("candidateTriggeredGateFacts")):
        if isinstance(gate_fact, dict) and gate_fact.get("gate") in gates:
            values.append(str(gate_fact.get("businessReason") or "补齐 gate 触发证据。"))
    return unique_text(values, limit=6)


def dimension_highlights_from_facts(facts: dict[str, Any], overlay: dict[str, bool]) -> list[dict[str, str]]:
    labels = {
        "demandStrength": "需求",
        "trendStrength": "趋势",
        "contentPotential": "内容",
        "shelfFit": "货架",
        "ownProductFit": "自有商品",
        "competitionGap": "竞争差异",
        "visualConsistency": "视觉",
        "dataQuality": "数据质量",
        "executionFeasibility": "执行可行性",
        "clientPolicyFit": "客户策略",
        "enterpriseCapabilityFit": "企业能力",
        "constraintRisk": "约束风险",
    }
    sorted_items = sorted(
        [(key, as_dict(value)) for key, value in facts.items()],
        key=lambda item: float(item[1].get("numericHint") or 0),
        reverse=True,
    )
    result: list[dict[str, str]] = []
    for key, fact in sorted_items:
        if key in {"ownProductFit", "clientPolicyFit", "enterpriseCapabilityFit", "constraintRisk"} and not overlay.get("clientOverlayAvailable"):
            continue
        level = str(fact.get("level") or "")
        result.append(
            {
                "dimension": key,
                "label": labels.get(key, key),
                "level": {"strong": "强", "medium": "中", "weak": "弱", "unknown": "待补", "unavailable": "未提供"}.get(level, level or "待补"),
                "reason": str(fact.get("businessReason") or ""),
            }
        )
        if len(result) >= 7:
            break
    return result or [{"dimension": "dataQuality", "label": "数据质量", "level": "待补", "reason": "需要补齐来源和指标。"}]


def client_policy_hits_from_candidate(card: dict[str, Any], resolved: dict[str, Any]) -> list[str]:
    policy = as_dict(resolved.get("clientOpportunityPolicy"))
    hits = []
    for rule in as_list(policy.get("policyRules")):
        if isinstance(rule, dict):
            hits.append(first_non_empty(rule.get("trigger"), rule.get("recommendedActionType")))
    return unique_text(hits, limit=4)


def primary_action_path_from_candidate(card: dict[str, Any]) -> str:
    paths = [str(item) for item in as_list(card.get("initialActionPaths")) if str(item).strip()]
    return paths[0] if paths else "observe"


def ranking_reason_from_eval(card: dict[str, Any], score_item: dict[str, Any], gates: list[str], overlay: dict[str, bool]) -> str:
    title = candidate_card_title(card)
    if gates:
        return f"{title} 已有候选机会证据链，但当前触发 {', '.join(gates)}，需要先补齐关键证明。"
    if overlay.get("clientOverlayAvailable"):
        return f"{title} 同时具备通用品类维度事实和客户适配维度，默认按客户适配排序。"
    return f"{title} 按评估矩阵中的通用品类维度事实排序。"


def decision_from_score(score: float, *, triggered_gates: list[str]) -> str:
    if {"visualOnlyClaim", "promiseProofGap", "noEnterpriseFit"} & set(triggered_gates):
        return "evaluate"
    if score >= 0.74:
        return "initiate"
    if score >= 0.50:
        return "evaluate"
    return "observe"


def base_triggered_gates_for_card(
    *,
    card: dict[str, Any],
    active_gates: list[str],
    report: dict[str, Any],
    metric_matrix: dict[str, Any],
) -> list[str]:
    triggered: list[str] = []
    active = set(active_gates)
    core = as_dict(as_dict(report.get("coreSynthesis")).get("coreSummary"))
    evidence_strength = str(as_dict(card.get("opportunityJudgement")).get("evidenceStrength") or core.get("evidenceStrength") or "")
    text = recursive_text({"card": card, "reportGaps": as_dict(as_dict(report.get("coreSynthesis")).get("riskAndGapSummary"))})
    if "noDemandEvidence" in active and evidence_strength in {"", "visual_only", "weak"}:
        triggered.append("noDemandEvidence")
    if "weakDataQuality" in active and not (quality_score(report) == 1.0 and quality_score(metric_matrix) == 1.0):
        triggered.append("weakDataQuality")
    if "visualOnlyClaim" in active and evidence_strength == "visual_only":
        triggered.append("visualOnlyClaim")
    if "noShelfFit" in active and not (section_items(card, "shelfRepair") or section_items(card, "ownProductOptimization")):
        triggered.append("noShelfFit")
    if "complianceRisk" in active and any(word in text for word in ("合规", "医疗", "药效", "绝对", "保证")):
        triggered.append("complianceRisk")
    if "promiseProofGap" in active and any(word in text for word in ("证明缺口", "待补", "缺少", "仍需")):
        triggered.append("promiseProofGap")
    return [gate for gate in unique_text(triggered) if gate not in FORBIDDEN_BASE_GATES]


def client_triggered_gates_for_card(card: dict[str, Any], active_gates: list[str], overlay: dict[str, bool]) -> list[str]:
    triggered: list[str] = []
    active = set(active_gates)
    text = recursive_text(card)
    evidence_strength = str(as_dict(card.get("opportunityJudgement")).get("evidenceStrength") or "")
    has_fit_action = bool(section_items(card, "ownProductOptimization") or section_items(card, "shelfRepair"))
    if "noEnterpriseFit" in active and not overlay.get("enterpriseDataAvailable") and not has_fit_action:
        triggered.append("noEnterpriseFit")
    if "visualOnlyClaim" in active and evidence_strength == "visual_only":
        triggered.append("visualOnlyClaim")
    if "promiseProofGap" in active and any(word in text for word in ("证明缺口", "待补", "缺少", "仍需")):
        triggered.append("promiseProofGap")
    return [gate for gate in unique_text(triggered) if gate in STRONG_CLIENT_GATES]


def client_policy_hits(card: dict[str, Any]) -> list[str]:
    judgement = as_dict(card.get("clientAdaptationJudgement"))
    hits: list[str] = []
    for action in as_list(judgement.get("matchedActions")):
        if not isinstance(action, dict):
            continue
        hits.append(first_non_empty(action.get("trigger"), action.get("productDecisionType")))
    return unique_text(hits, limit=4)


def primary_action_path(card: dict[str, Any], directions: dict[str, Any], overlay: dict[str, bool]) -> str:
    if card.get("primaryActionPath"):
        return str(card.get("primaryActionPath"))
    for action in as_list(as_dict(card.get("clientAdaptationJudgement")).get("matchedActions")):
        if isinstance(action, dict) and action.get("productDecisionType"):
            return str(action.get("productDecisionType"))
    if section_items(card, "ownProductOptimization") and overlay.get("enterpriseDataAvailable"):
        return "modify_existing_product"
    if section_items(card, "newProductOrSku"):
        return "new_product_validation"
    if section_items(card, "contentMarketingValidation"):
        return "content_validation"
    if section_items(card, "shelfRepair"):
        return "shelf_repair"
    track = as_dict(directions.get("clientOverlayTrack"))
    for action in as_list(track.get("clientPolicyMatchedActions")):
        if isinstance(action, dict) and action.get("productDecisionType"):
            return str(action.get("productDecisionType"))
    return "observe"


def path_label(path: str) -> str:
    return {
        "modify_existing_product": "改品优化",
        "new_product_validation": "新品 / 新 SKU 验证",
        "content_validation": "内容验证",
        "client_specific_content_validation": "客户内容验证",
        "link_fission_test": "链接裂变测试",
        "shelf_repair": "货架修复",
        "observe": "观察",
    }.get(path, path or "观察")


def score_band(score: float, gates: list[str]) -> str:
    if {"complianceRisk", "visualOnlyClaim", "noDemandEvidence"} & set(gates):
        return "blocked"
    if score >= 0.74 and not gates:
        return "high"
    if score >= 0.58:
        return "medium"
    return "low"


def recommendation_label(band: str, gates: list[str]) -> str:
    if band == "blocked":
        return "暂停，先排除阻断风险"
    if "promiseProofGap" in gates:
        return "补证明后验证"
    if band == "high":
        return "优先验证"
    if band == "medium":
        return "补证据后验证"
    return "观察"


def required_evidence(card: dict[str, Any], gates: list[str]) -> list[str]:
    values: list[str] = []
    for item in section_items(card, "doNotDoYet"):
        values.extend(as_list(item.get("riskAndGap")))
    if "promiseProofGap" in gates:
        values.append("补齐主图、详情页、评价或问答里的可审核证明。")
    if "visualOnlyClaim" in gates:
        values.append("补充真实需求或成交证据，不能只凭视觉热度推进。")
    if "weakDataQuality" in gates:
        values.append("补齐指标口径、观察窗口和来源质量说明。")
    return unique_text(values, limit=6)


def dimension_highlights(dimensions: dict[str, float], card: dict[str, Any], overlay: dict[str, bool]) -> list[dict[str, str]]:
    labels = {
        "demandStrength": "需求",
        "trendStrength": "趋势",
        "contentPotential": "内容",
        "shelfFit": "货架",
        "ownProductFit": "自有商品",
        "competitionGap": "竞争差异",
        "visualConsistency": "视觉",
        "dataQuality": "数据质量",
        "executionFeasibility": "执行可行性",
    }
    hints = {
        "demandStrength": "需求链路已进入机会验证。",
        "trendStrength": "趋势和市场变化提供辅助支撑。",
        "contentPotential": "内容互动适合做低成本验证。",
        "shelfFit": "货架动作可承接，需要补可审核证明。",
        "ownProductFit": "有自有商品数据时才参与客户适配判断。",
        "competitionGap": "竞争差异需要保留真实竞品和自有品牌分离。",
        "visualConsistency": "视觉只能证明表达和承诺，不能单独证明需求。",
        "dataQuality": "报告和指标矩阵质量会影响可验证程度。",
        "executionFeasibility": "动作越明确，越适合进入验证。",
    }
    ordered = sorted(dimensions.items(), key=lambda item: item[1], reverse=True)
    result: list[dict[str, str]] = []
    for key, value in ordered:
        if key == "ownProductFit" and not overlay.get("enterpriseDataAvailable"):
            continue
        result.append(
            {
                "dimension": key,
                "label": labels.get(key, key),
                "level": "强" if value >= 0.74 else ("中" if value >= 0.58 else "弱"),
                "reason": hints.get(key, ""),
            }
        )
        if len(result) >= 7:
            break
    if not result:
        result.append({"dimension": "dataQuality", "label": "数据质量", "level": "待补", "reason": "需要补齐来源和指标。"})
    return result


def ranking_reason(card: dict[str, Any], score_item: dict[str, Any], gates: list[str], overlay: dict[str, bool]) -> str:
    title = card_title(card)
    if gates:
        return f"{title} 已有动作和证据链，但当前仍触发 {', '.join(gates)}，因此需要先补证明再推进。"
    if overlay.get("clientOverlayAvailable"):
        return f"{title} 同时有通用机会判断和客户适配动作，默认按客户适配结果排序。"
    return f"{title} 按通用品类证据、指标质量和动作可验证性排序。"


def client_dimension_scores_for_card(
    *,
    base_dimensions: dict[str, float],
    card: dict[str, Any],
    overlay: dict[str, bool],
) -> dict[str, float]:
    dimensions = dict(base_dimensions)
    counts = card_action_counts(card)
    if overlay.get("enterpriseDataAvailable"):
        dimensions["ownProductFit"] = clamp(0.54 + (0.18 if counts["own"] else 0) + (0.06 if counts["shelf"] else 0) + min(card_evidence_count(card), 8) * 0.008)
    else:
        dimensions["ownProductFit"] = 0.50
    if overlay.get("policyAvailable") and client_policy_hits(card):
        dimensions["executionFeasibility"] = clamp(dimensions.get("executionFeasibility", 0.5) + 0.05)
    return dimensions


def build_gate_decision_for_top(
    *,
    opportunity_id: str,
    decision: str,
    triggered_gates: list[str],
    reasons: list[str],
    required: list[str],
    recommended_path: str | None = None,
) -> dict[str, Any]:
    result = {
        "opportunityId": opportunity_id,
        "decision": decision,
        "triggeredGates": triggered_gates,
        "decisionReasons": reasons,
        "requiredEvidence": required,
        "humanReviewRequired": bool({"complianceRisk"} & set(triggered_gates)),
    }
    if recommended_path is not None:
        result["recommendedPath"] = recommended_path
    return result


def score_list_summary(items: list[dict[str, Any]], score_profile: dict[str, Any], overlay: dict[str, bool]) -> dict[str, Any]:
    bands: dict[str, int] = {}
    for item in items:
        bands[item["scoreBand"]] = bands.get(item["scoreBand"], 0) + 1
    return {
        "opportunityCount": len(items),
        "rankingBasis": score_profile["defaultRankingBasis"],
        "rankingLabel": score_profile["rankingLabel"],
        "clientPolicyStatus": "available" if overlay.get("policyAvailable") else "missing",
        "enterpriseDataStatus": "available" if overlay.get("enterpriseDataAvailable") else "missing_or_unavailable",
        "scoreBands": bands,
    }


def render_trace_details(item: dict[str, Any]) -> str:
    base = as_dict(item.get("baseScoreTrace"))
    client = as_dict(item.get("clientAdjustedScoreTrace"))
    trace = as_dict(item.get("traceRefs"))
    score_rows = [
        f"<li>通用精确分：{escape(base.get('weightedScore'))}</li>",
    ]
    if client:
        score_rows.append(f"<li>客户适配精确分：{escape(client.get('weightedScore'))}</li>")
    weights = as_dict(base.get("dimensionWeights"))
    weight_text = "、".join(f"{key}:{value}" for key, value in weights.items())
    refs = as_list(trace.get("sourceEvidenceRefs"))
    ref_text = "、".join(str(ref) for ref in refs[:12]) if refs else "暂无"
    return (
        "<details class=\"trace\"><summary>查看评分追溯</summary>"
        f"<ul>{''.join(score_rows)}<li>维度权重：{escape(weight_text)}</li><li>证据引用：{escape(ref_text)}</li></ul>"
        "</details>"
    )


def render_score_list_html(list_doc: dict[str, Any]) -> str:
    items = as_list(list_doc.get("items"))
    profile = as_dict(list_doc.get("scoreProfile"))
    summary = as_dict(list_doc.get("summary"))
    cards: list[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        highlights = "".join(
            '<div class="dim">'
            f'<strong>{escape(highlight.get("label"))}</strong>'
            f'<span>{escape(highlight.get("level"))}</span>'
            f'<p>{escape(highlight.get("reason"))}</p>'
            "</div>"
            for highlight in as_list(item.get("dimensionHighlights"))
            if isinstance(highlight, dict)
        )
        gates = as_list(item.get("triggeredGates"))
        gate_text = "、".join(str(gate) for gate in gates) if gates else "当前无强阻断，仍按验证推进。"
        required = as_list(item.get("requiredEvidence"))
        required_html = "".join(f"<li>{escape(value)}</li>" for value in required) or "<li>按验证窗口继续补指标和素材证据。</li>"
        policy_hits = "".join(f"<li>{escape(value)}</li>" for value in as_list(item.get("clientPolicyHits"))) or "<li>未命中客户策略，按通用品类机会判断。</li>"
        cards.append(
            '<article class="score-card">'
            f'<div class="rank">#{escape(item.get("rank"))}</div>'
            f'<h2>{escape(item.get("title"))}</h2>'
            '<div class="status-row">'
            f'<span class="band {escape(item.get("scoreBand"))}">{escape(item.get("scoreBandLabel"))}</span>'
            f'<span class="recommendation">{escape(item.get("recommendationLabel"))}</span>'
            "</div>"
            f'<section><h3>为什么排在这里</h3><p>{escape(item.get("rankingReason"))}</p></section>'
            f'<section><h3>关键维度</h3><div class="dimensions">{highlights}</div></section>'
            f'<section><h3>Gate 提示</h3><p>{escape(gate_text)}</p></section>'
            f'<section><h3>需要补什么证据</h3><ul>{required_html}</ul></section>'
            f'<section><h3>推荐动作</h3><h3 class="path-title">推荐动作路径</h3><p>{escape(item.get("primaryActionPathLabel"))}</p></section>'
            f'<section><h3>客户策略命中</h3><ul>{policy_hits}</ul></section>'
            f"{render_trace_details(item)}"
            "</article>"
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>机会评分列表</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f6f7f9;
      --card: #ffffff;
      --text: #172026;
      --muted: #63707c;
      --line: #dfe5ea;
      --green: #0f7a4f;
      --amber: #946200;
      --red: #b42318;
      --blue: #2454a6;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.55;
    }}
    main {{
      width: min(1180px, calc(100vw - 40px));
      margin: 0 auto;
      padding: 32px 0 48px;
    }}
    header {{
      margin-bottom: 20px;
      border-bottom: 1px solid var(--line);
      padding-bottom: 18px;
    }}
    h1 {{
      margin: 0 0 10px;
      font-size: 34px;
      line-height: 1.16;
      letter-spacing: 0;
    }}
    .meta {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px;
    }}
    .meta div, .score-card {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: 0 1px 3px rgba(16, 24, 40, 0.06);
    }}
    .meta div {{
      padding: 12px;
    }}
    .meta span {{
      display: block;
      color: var(--muted);
      font-size: 13px;
    }}
    .meta strong {{
      display: block;
      margin-top: 3px;
      font-size: 16px;
    }}
    .list {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
      align-items: start;
    }}
    .score-card {{
      position: relative;
      padding: 22px;
      min-width: 0;
    }}
    .rank {{
      color: var(--blue);
      font-weight: 800;
      font-size: 15px;
      margin-bottom: 6px;
    }}
    h2 {{
      margin: 0 0 14px;
      font-size: 24px;
      line-height: 1.25;
      letter-spacing: 0;
    }}
    h3 {{
      margin: 18px 0 8px;
      font-size: 15px;
      letter-spacing: 0;
    }}
    .path-title {{
      margin-top: 4px;
      color: var(--muted);
      font-size: 13px;
    }}
    p, ul {{
      margin: 0;
      color: #2d3943;
    }}
    ul {{
      padding-left: 20px;
    }}
    .status-row {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 4px;
    }}
    .band, .recommendation {{
      display: inline-flex;
      align-items: center;
      min-height: 30px;
      border-radius: 999px;
      padding: 4px 10px;
      font-weight: 700;
      font-size: 13px;
      background: #eef2f6;
    }}
    .band.high {{ color: var(--green); background: #e8f5ef; }}
    .band.medium {{ color: var(--amber); background: #fff4d8; }}
    .band.low {{ color: #5b6270; background: #edf0f3; }}
    .band.blocked {{ color: var(--red); background: #fdeceb; }}
    .dimensions {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
    }}
    .dim {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px;
      min-width: 0;
      background: #fbfcfd;
    }}
    .dim strong, .dim span {{
      display: inline-block;
      margin-right: 8px;
    }}
    .dim span {{
      color: var(--blue);
      font-weight: 700;
    }}
    .dim p {{
      margin-top: 4px;
      color: var(--muted);
      font-size: 13px;
    }}
    details {{
      margin-top: 16px;
      border-top: 1px solid var(--line);
      padding-top: 12px;
      color: var(--muted);
    }}
    summary {{
      cursor: pointer;
      font-weight: 700;
      color: #394552;
    }}
    @media (max-width: 820px) {{
      main {{ width: min(100vw - 24px, 720px); padding-top: 22px; }}
      h1 {{ font-size: 28px; }}
      .meta, .list, .dimensions {{ grid-template-columns: 1fr; }}
      .score-card {{ padding: 18px; }}
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>机会评分列表</h1>
      <div class="meta">
        <div><span>默认排序口径</span><strong>{escape(profile.get("rankingLabel"))}</strong></div>
        <div><span>机会数量</span><strong>{escape(summary.get("opportunityCount"))}</strong></div>
        <div><span>客户策略状态</span><strong>{escape(summary.get("clientPolicyStatus"))}</strong></div>
        <div><span>企业数据状态</span><strong>{escape(summary.get("enterpriseDataStatus"))}</strong></div>
      </div>
    </header>
    <section class="list">
      {''.join(cards)}
    </section>
  </main>
</body>
</html>
"""


def build_score_gate_result_from_evaluation_matrix(*, artifact_root: Path) -> dict[str, Any]:
    candidate_path = artifact_root / "insight/candidate_opportunity_cards.json"
    matrix_path = artifact_root / "insight/opportunity_evaluation_matrix.json"
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    report_path = artifact_root / "insight/insight_report.json"
    missing = [
        str(path.relative_to(artifact_root))
        for path in (candidate_path, matrix_path, resolved_path)
        if not path.exists()
    ]
    if missing:
        raise FileNotFoundError(f"missing required score-gate input: {', '.join(missing)}")
    candidates_doc = load_json(candidate_path)
    matrix = load_json(matrix_path)
    resolved = load_json(resolved_path)
    cards = [card for card in as_list(candidates_doc.get("candidateOpportunityCards")) if isinstance(card, dict)]
    evaluations = {
        str(item.get("opportunityId")): item
        for item in as_list(matrix.get("opportunityEvaluations"))
        if isinstance(item, dict) and item.get("opportunityId")
    }
    if not cards:
        raise ValueError("candidate_opportunity_cards.json must contain at least one candidateOpportunityCards item")
    overlay = overlay_status_from_resolved(resolved)
    active_gates = [str(item) for item in as_list(resolved.get("activeGates"))]
    default_basis = "client_adjusted" if overlay["clientOverlayAvailable"] else "base"
    score_profile = {
        "defaultRankingBasis": default_basis,
        "rankingLabel": "客户适配排序" if default_basis == "client_adjusted" else "通用品类排序",
        "scoreDisplayMode": "band_with_explanation",
        "exactScoreVisibility": "trace_only",
        "inputMode": "evaluation_matrix",
        "legacyInputMode": False,
    }
    base_weights = weights_for(resolved, BASE_DIMENSIONS)
    client_weights = weights_for(resolved, CLIENT_DIMENSIONS)
    base_scores: list[dict[str, Any]] = []
    client_scores: list[dict[str, Any]] = []
    ranked: list[dict[str, Any]] = []
    issues: list[str] = []
    for index, card in enumerate(cards, start=1):
        opportunity_id = str(card.get("opportunityId") or f"opportunity_{index:03d}")
        evaluation = evaluations.get(opportunity_id)
        if not evaluation:
            issues.append(f"missing evaluation for {opportunity_id}")
            continue
        base_facts = as_dict(evaluation.get("baseDimensionFacts"))
        client_facts = as_dict(evaluation.get("clientOverlayDimensionFacts"))
        base_dimensions = numeric_hints_from_facts(base_facts, BASE_DIMENSIONS)
        base_gates = active_triggered_gates_from_eval(evaluation, active_gates)
        base_score = score_card(
            opportunity_id=opportunity_id,
            dimensions=base_dimensions,
            weights=base_weights,
            reasons=[
                "baseTrack uses opportunity evaluation matrix dimension facts",
                "score-gate applies weights and gates without re-inferring facts from card text",
            ],
        )
        base_scores.append(base_score)
        client_score: dict[str, Any] | None = None
        client_gates: list[str] = []
        if overlay["clientOverlayAvailable"]:
            client_dimensions = dict(base_dimensions)
            client_dimensions.update(numeric_hints_from_facts(client_facts, CLIENT_OVERLAY_DIMENSIONS))
            client_gates = active_triggered_gates_from_eval(evaluation, active_gates, client_track=True, overlay=overlay)
            client_score = score_card(
                opportunity_id=opportunity_id,
                dimensions=client_dimensions,
                weights=client_weights,
                reasons=[
                    "clientTrack uses client overlay dimension facts from evaluation matrix",
                    "enterprise and client policy facts do not mutate the base decision",
                ],
            )
            client_scores.append(client_score)
        ranking_score = float((client_score or base_score).get("weightedScore") or 0)
        ranking_gates = client_gates if client_score else base_gates
        band = score_band(ranking_score, ranking_gates)
        path = primary_action_path_from_candidate(card)
        facts_for_highlights = {**base_facts, **(client_facts if client_score else {})}
        ranked.append(
            {
                "opportunityId": opportunity_id,
                "rank": 0,
                "title": candidate_card_title(card),
                "scoreBand": band,
                "scoreBandLabel": {"high": "高", "medium": "中", "low": "低", "blocked": "阻断"}.get(band, band),
                "recommendationLabel": recommendation_label(band, ranking_gates),
                "defaultRankingBasis": default_basis,
                "baseWeightedScore": base_score["weightedScore"],
                "clientAdjustedWeightedScore": client_score["weightedScore"] if client_score else None,
                "baseScoreTrace": {
                    "weightedScore": base_score["weightedScore"],
                    "dimensionScores": base_score["dimensionScores"],
                    "dimensionWeights": base_score["dimensionWeights"],
                    "decision": decision_from_score(base_score["weightedScore"], triggered_gates=base_gates),
                },
                "clientAdjustedScoreTrace": {
                    "weightedScore": client_score["weightedScore"],
                    "dimensionScores": client_score["dimensionScores"],
                    "dimensionWeights": client_score["dimensionWeights"],
                    "decision": decision_from_score(client_score["weightedScore"], triggered_gates=client_gates),
                }
                if client_score
                else None,
                "dimensionHighlights": dimension_highlights_from_facts(facts_for_highlights, overlay),
                "triggeredGates": ranking_gates,
                "requiredEvidence": required_evidence_from_eval(evaluation, ranking_gates),
                "primaryActionPath": path,
                "primaryActionPathLabel": path_label(path),
                "clientPolicyHits": client_policy_hits_from_candidate(card, resolved),
                "rankingReason": ranking_reason_from_eval(card, client_score or base_score, ranking_gates, overlay),
                "traceRefs": candidate_card_trace(card, evaluation),
            }
        )
    score_key = "clientAdjustedWeightedScore" if default_basis == "client_adjusted" else "baseWeightedScore"
    ranked.sort(key=lambda item: float(item.get(score_key) or item.get("baseWeightedScore") or 0), reverse=True)
    for rank, item in enumerate(ranked, start=1):
        item["rank"] = rank
    if not ranked:
        raise ValueError("no ranked opportunity cards generated")
    top = ranked[0]
    top_eval = evaluations.get(str(top["opportunityId"]), {})
    top_base_gates = active_triggered_gates_from_eval(top_eval, active_gates)
    top_base = as_dict(top.get("baseScoreTrace"))
    base_decision = build_gate_decision_for_top(
        opportunity_id=str(top["opportunityId"]),
        decision=str(top_base.get("decision") or "evaluate"),
        triggered_gates=top_base_gates,
        reasons=[
            "通用评分只消费 evaluation matrix 中的行业/品类维度事实。",
            "客户策略、自有商品和 noEnterpriseFit 不参与 baseGateDecision。",
        ],
        required=required_evidence_from_eval(top_eval, top_base_gates),
    )
    if "noEnterpriseFit" in base_decision["triggeredGates"]:
        issues.append("noEnterpriseFit must not affect baseGateDecision")
    client_decision: dict[str, Any] | None = None
    if overlay["clientOverlayAvailable"]:
        top_client = as_dict(top.get("clientAdjustedScoreTrace"))
        client_decision = build_gate_decision_for_top(
            opportunity_id=str(top["opportunityId"]),
            decision=str(top_client.get("decision") or "evaluate"),
            triggered_gates=as_list(top.get("triggeredGates")),
            reasons=[
                "clientPolicy overlay available; client-adjusted decision can reflect customer打法和企业适配。"
                if overlay.get("policyAvailable")
                else "enterpriseData overlay available; client-adjusted decision can reflect enterprise自有商品和承接状态。",
                "企业自有数据只影响 clientAdjustedGateDecision，不影响通用机会判断。",
            ],
            required=as_list(top.get("requiredEvidence")),
            recommended_path=str(top.get("primaryActionPath") or "observe"),
        )
    display_list_ref = "opportunity/opportunity_score_list.html"
    result = {
        "taskId": artifact_root.name,
        "skillName": "opportunity-score-gate",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json",
            "opportunityEvaluationMatrixRef": "insight/opportunity_evaluation_matrix.json",
            "insightReportRef": "insight/insight_report.json" if report_path.exists() else None,
            "resolvedParameterPackRef": "strategy/resolved_parameter_pack.json",
        },
        "overlayStatus": overlay,
        "scoreProfile": score_profile,
        "baseScores": base_scores,
        "baseGateDecision": base_decision,
        "clientAdjustedScores": client_scores,
        "clientAdjustedGateDecision": client_decision,
        "rankedOpportunityCards": ranked,
        "displayListRef": display_list_ref,
        "scoreExplainability": {
            "customerDisplay": "主视图展示等级、推荐状态和业务解释，精确分只放追溯区。",
            "rankingBasis": score_profile["rankingLabel"],
            "baseTrackRule": "base track reads opportunity evaluation matrix and excludes client policy, enterprise fit and noEnterpriseFit.",
            "clientTrackRule": "client-adjusted track is generated only when client policy or enterprise data exists.",
            "gateRule": "triggered gates come from candidateTriggeredGateFacts filtered by activeGates.",
        },
        "qualityEval": {
            "overallPass": not issues,
            "score": 100 if not issues else 75,
            "issues": issues,
            "warnings": [],
        },
    }
    upstreams = [
        candidate_path,
        matrix_path,
        report_path if report_path.exists() else None,
        resolved_path,
    ]
    with_lineage(result, upstreams, artifact_root=artifact_root)
    output_dir = artifact_root / "opportunity"
    write_json(output_dir / "score_gate_result.json", result)
    list_doc = {
        "taskId": artifact_root.name,
        "skillName": "opportunity-score-gate-display",
        "createdAt": result["createdAt"],
        "scoreProfile": score_profile,
        "summary": score_list_summary(ranked, score_profile, overlay),
        "items": ranked,
        "qualityEval": result["qualityEval"],
    }
    with_lineage(list_doc, upstreams, artifact_root=artifact_root)
    write_json(output_dir / "opportunity_score_list.json", list_doc)
    (output_dir / "opportunity_score_list.html").write_text(render_score_list_html(list_doc), encoding="utf-8")
    report_lines = [
        "# Opportunity Score List",
        "",
        f"- ranking basis: {score_profile['defaultRankingBasis']}",
        f"- opportunity count: {len(ranked)}",
        "",
    ]
    for item in ranked:
        report_lines.append(
            f"- #{item['rank']} {item['title']}: {item['scoreBand']} / {item['recommendationLabel']} / {item['primaryActionPathLabel']}"
        )
    (output_dir / "opportunity_score_report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    (output_dir / "score_gate_report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    return result


def build_score_gate_result_from_optimizer_gap(*, artifact_root: Path) -> dict[str, Any]:
    optimizer_path = artifact_root / "insight/opportunity_optimization_result.json"
    optimization = load_json(optimizer_path)
    quality = as_dict(optimization.get("quality"))
    issues = unique_text(as_list(quality.get("issues")) or ["no validated opportunity after optimization"])
    overlay = {
        "policyAvailable": False,
        "enterpriseDataAvailable": False,
        "clientOverlayAvailable": False,
    }
    score_profile = {
        "inputMode": "optimizer_gap",
        "legacyInputMode": False,
        "defaultRankingBasis": "no_validated_opportunity",
        "rankingLabel": "暂无正式评分机会",
        "scoreScale": "0-100",
        "scoreBandPolicy": "gap-only: no ranked opportunities are emitted until validated opportunities exist",
    }
    base_decision = build_gate_decision_for_top(
        opportunity_id="",
        decision="needs_more_evidence",
        triggered_gates=["noValidatedOpportunity"],
        reasons=issues,
        required=["补用户原话需求证据", "补自有/竞品证明素材", "补转化/评价/退款数据"],
        recommended_path="data_gap_repair",
    )
    result = {
        "taskId": artifact_root.name,
        "skillName": "opportunity-score-gate",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "opportunityOptimizationResultRef": "insight/opportunity_optimization_result.json",
            "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json" if (artifact_root / "insight/candidate_opportunity_cards.json").exists() else None,
            "opportunityEvaluationMatrixRef": "insight/opportunity_evaluation_matrix.json" if (artifact_root / "insight/opportunity_evaluation_matrix.json").exists() else None,
            "resolvedParameterPackRef": None,
        },
        "overlayStatus": overlay,
        "scoreProfile": score_profile,
        "baseScores": [],
        "baseGateDecision": base_decision,
        "clientAdjustedScores": [],
        "clientAdjustedGateDecision": dict(base_decision),
        "rankedOpportunityCards": [],
        "displayListRef": "opportunity/opportunity_score_list.html",
        "scoreExplainability": {
            "customerDisplay": "当前没有 validated opportunity，评分列表只展示缺口，不展示正式机会排序。",
            "rankingBasis": score_profile["rankingLabel"],
            "baseTrackRule": "optimizer gap fallback only reads opportunity_optimization_result quality and does not infer facts from card text.",
            "clientTrackRule": "client-adjusted track is disabled until scored opportunities exist.",
            "gateRule": "noValidatedOpportunity blocks formal scoring and downstream formal action cards.",
        },
        "qualityEval": {
            "overallPass": False,
            "score": 0,
            "issues": issues,
            "warnings": ["score gate degraded to optimizer_gap because legacy resolved_parameter_pack is missing or no validated opportunity exists"],
        },
    }
    upstreams = [
        optimizer_path,
        artifact_root / "insight/candidate_opportunity_cards.json",
        artifact_root / "insight/opportunity_evaluation_matrix.json",
    ]
    with_lineage(result, upstreams, artifact_root=artifact_root)
    output_dir = artifact_root / "opportunity"
    write_json(output_dir / "score_gate_result.json", result)
    list_doc = {
        "taskId": artifact_root.name,
        "skillName": "opportunity-score-gate-display",
        "createdAt": result["createdAt"],
        "scoreProfile": score_profile,
        "summary": score_list_summary([], score_profile, overlay),
        "items": [],
        "qualityEval": result["qualityEval"],
    }
    with_lineage(list_doc, upstreams, artifact_root=artifact_root)
    write_json(output_dir / "opportunity_score_list.json", list_doc)
    (output_dir / "opportunity_score_list.html").write_text(render_score_list_html(list_doc), encoding="utf-8")
    report_lines = [
        "# Opportunity Score List",
        "",
        "- ranking basis: no_validated_opportunity",
        "- opportunity count: 0",
        f"- issues: {'；'.join(issues)}",
        "",
    ]
    (output_dir / "opportunity_score_report.md").write_text("\n".join(report_lines), encoding="utf-8")
    (output_dir / "score_gate_report.md").write_text("\n".join(report_lines), encoding="utf-8")
    return result


def optimizer_validated_opportunities(optimization: dict[str, Any]) -> list[dict[str, Any]]:
    explicit = [
        item for item in as_list(optimization.get("validatedOpportunities"))
        if isinstance(item, dict)
    ]
    if explicit:
        return explicit
    return [
        item for item in as_list(optimization.get("opportunities"))
        if isinstance(item, dict) and str(item.get("status") or item.get("businessReadiness") or "") == "validated"
    ]


def optimizer_opportunity_score(opportunity: dict[str, Any]) -> float:
    for key in ("optimizationScore", "score", "businessScore"):
        try:
            value = float(opportunity.get(key))
        except (TypeError, ValueError):
            continue
        if value > 1:
            value = value / 100
        return clamp(value)
    return 0.70


def optimizer_required_evidence(opportunity: dict[str, Any]) -> list[str]:
    values: list[str] = []
    for item in as_list(opportunity.get("missingProofTasks")):
        if isinstance(item, dict):
            values.append(first_non_empty(item.get("title"), item.get("task"), item.get("description")))
        else:
            values.append(str(item))
    values.extend(str(item) for item in as_list(opportunity.get("dataRequirements")) if str(item).strip())
    values.extend(str(item) for item in as_list(opportunity.get("reverseEvidence")) if str(item).strip())
    return unique_text(values, limit=6)


def optimizer_primary_action_path(opportunity: dict[str, Any]) -> str:
    action_type_to_path = {
        "title_optimizer": "content_validation",
        "main_image_spec": "content_validation",
        "detail_page_builder": "content_validation",
        "content_script": "content_validation",
        "link_fission": "link_fission_test",
        "new_product_validation": "new_product_validation",
        "modify_product": "modify_existing_product",
    }
    for intent in as_list(opportunity.get("verifiableActionCandidates")):
        if not isinstance(intent, dict):
            continue
        action_type = str(intent.get("actionType") or "")
        if action_type in action_type_to_path:
            return action_type_to_path[action_type]
    return "observe"


def optimizer_dimension_scores(score: float, opportunity: dict[str, Any]) -> dict[str, float]:
    action_count = len(as_list(opportunity.get("verifiableActionCandidates")))
    has_reverse = bool(as_list(opportunity.get("reverseEvidence")))
    has_missing = bool(as_list(opportunity.get("missingProofTasks")))
    return {
        "demandStrength": clamp(score),
        "trendStrength": clamp(0.58 + min(action_count, 3) * 0.03),
        "contentPotential": clamp(0.60 + min(action_count, 3) * 0.04),
        "shelfFit": clamp(0.56 + (0.04 if action_count else 0)),
        "competitionGap": clamp(0.54 + (0.04 if has_reverse else 0)),
        "visualConsistency": clamp(0.56 + (0.04 if action_count else 0)),
        "dataQuality": clamp(0.70 - (0.06 if has_missing else 0)),
        "executionFeasibility": clamp(0.62 + min(action_count, 3) * 0.04),
    }


def optimizer_dimension_highlights(dimensions: dict[str, float], opportunity: dict[str, Any]) -> list[dict[str, str]]:
    labels = {
        "demandStrength": "需求",
        "contentPotential": "内容",
        "executionFeasibility": "执行可行性",
        "dataQuality": "数据质量",
        "shelfFit": "货架",
        "competitionGap": "竞争差异",
        "visualConsistency": "视觉",
        "trendStrength": "趋势",
    }
    reason = first_non_empty(opportunity.get("reason"), opportunity.get("businessMeaning"), "来自 opportunity optimizer 的 validated opportunity。")
    result: list[dict[str, str]] = []
    for key, value in sorted(dimensions.items(), key=lambda item: item[1], reverse=True):
        result.append(
            {
                "dimension": key,
                "label": labels.get(key, key),
                "level": "强" if value >= 0.74 else ("中" if value >= 0.58 else "弱"),
                "reason": reason if key == "demandStrength" else "optimizer validated fallback：正式评分模型缺 legacy resolved pack，先保留可追溯排序。",
            }
        )
        if len(result) >= 7:
            break
    return result


def build_score_gate_result_from_optimizer_validated(*, artifact_root: Path) -> dict[str, Any]:
    optimizer_path = artifact_root / "insight/opportunity_optimization_result.json"
    optimization = load_json(optimizer_path)
    opportunities = optimizer_validated_opportunities(optimization)
    if not opportunities:
        return build_score_gate_result_from_optimizer_gap(artifact_root=artifact_root)

    overlay = {
        "policyAvailable": False,
        "enterpriseDataAvailable": False,
        "clientOverlayAvailable": False,
    }
    score_profile = {
        "inputMode": "optimizer_validated",
        "legacyInputMode": False,
        "defaultRankingBasis": "optimizer_validated",
        "rankingLabel": "新链路正式机会排序",
        "scoreScale": "0-100",
        "scoreBandPolicy": "validated optimizer opportunities are ranked by optimizationScore when available; otherwise use the minimum visible validated fallback score.",
    }
    ranked: list[dict[str, Any]] = []
    base_scores: list[dict[str, Any]] = []
    for index, opportunity in enumerate(opportunities, start=1):
        opportunity_id = str(opportunity.get("opportunityId") or f"optimizer_validated_{index:03d}")
        score = optimizer_opportunity_score(opportunity)
        gates: list[str] = []
        band = score_band(score, gates)
        path = optimizer_primary_action_path(opportunity)
        dimensions = optimizer_dimension_scores(score, opportunity)
        base_score = {
            "opportunityId": opportunity_id,
            "dimensionScores": {key: round(value, 4) for key, value in dimensions.items()},
            "dimensionWeights": {key: round(1 / len(dimensions), 4) for key in dimensions},
            "weightedScore": round(score, 4),
            "scoreReasons": [
                "optimizer_validated fallback ranks only opportunities already validated by opportunity-vector-optimizer.",
                "No legacy resolved_parameter_pack is available; score gate does not re-infer facts from text.",
            ],
        }
        base_scores.append(base_score)
        title = first_non_empty(
            opportunity.get("opportunityThemeDescription"),
            opportunity.get("title"),
            opportunity.get("oneLineOpportunity"),
            "正式机会验证方向",
        )
        ranked.append(
            {
                "opportunityId": opportunity_id,
                "rank": 0,
                "title": title,
                "scoreBand": band,
                "scoreBandLabel": {"high": "高", "medium": "中", "low": "低", "blocked": "阻断"}.get(band, band),
                "recommendationLabel": recommendation_label(band, gates),
                "defaultRankingBasis": score_profile["defaultRankingBasis"],
                "baseWeightedScore": base_score["weightedScore"],
                "clientAdjustedWeightedScore": None,
                "baseScoreTrace": {
                    "weightedScore": base_score["weightedScore"],
                    "dimensionScores": base_score["dimensionScores"],
                    "dimensionWeights": base_score["dimensionWeights"],
                    "decision": decision_from_score(base_score["weightedScore"], triggered_gates=gates),
                },
                "clientAdjustedScoreTrace": None,
                "dimensionHighlights": optimizer_dimension_highlights(dimensions, opportunity),
                "triggeredGates": gates,
                "requiredEvidence": optimizer_required_evidence(opportunity),
                "primaryActionPath": path,
                "primaryActionPathLabel": path_label(path),
                "clientPolicyHits": [],
                "rankingReason": first_non_empty(
                    opportunity.get("reason"),
                    f"{title} 已由 opportunity-vector-optimizer 标记为 validated，本分支只负责可见排序和追溯。",
                ),
                "traceRefs": {
                    "opportunityOptimizationResultRef": "insight/opportunity_optimization_result.json",
                    "sourceOpportunityId": opportunity_id,
                    "sourceEvidenceRefs": unique_text(as_list(opportunity.get("sourceEvidenceRefs"))),
                    "sourceMetricRefs": unique_text(as_list(opportunity.get("sourceMetricRefs"))),
                    "sourceDimensionFacts": [],
                },
            }
        )

    ranked.sort(key=lambda item: float(item.get("baseWeightedScore") or 0), reverse=True)
    for rank, item in enumerate(ranked, start=1):
        item["rank"] = rank

    top = ranked[0]
    base_decision = build_gate_decision_for_top(
        opportunity_id=str(top["opportunityId"]),
        decision=str(as_dict(top.get("baseScoreTrace")).get("decision") or "evaluate"),
        triggered_gates=as_list(top.get("triggeredGates")),
        reasons=[
            "机会已经由 opportunity-vector-optimizer 验证，本 score gate 分支只做排序和可见层交接。",
            "缺少 legacy resolved_parameter_pack，客户适配评分暂不启用。",
        ],
        required=as_list(top.get("requiredEvidence")),
        recommended_path=str(top.get("primaryActionPath") or "observe"),
    )
    result = {
        "taskId": artifact_root.name,
        "skillName": "opportunity-score-gate",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "opportunityOptimizationResultRef": "insight/opportunity_optimization_result.json",
            "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json" if (artifact_root / "insight/candidate_opportunity_cards.json").exists() else None,
            "opportunityEvaluationMatrixRef": "insight/opportunity_evaluation_matrix.json" if (artifact_root / "insight/opportunity_evaluation_matrix.json").exists() else None,
            "resolvedParameterPackRef": None,
        },
        "overlayStatus": overlay,
        "scoreProfile": score_profile,
        "baseScores": base_scores,
        "baseGateDecision": base_decision,
        "clientAdjustedScores": [],
        "clientAdjustedGateDecision": None,
        "rankedOpportunityCards": ranked,
        "displayListRef": "opportunity/opportunity_score_list.html",
        "scoreExplainability": {
            "customerDisplay": "当前展示 optimizer validated opportunity 的可见排序；精确客户适配评分待 resolved parameter pack 接入。",
            "rankingBasis": score_profile["rankingLabel"],
            "baseTrackRule": "optimizer_validated fallback consumes only opportunity_optimization_result validated opportunities.",
            "clientTrackRule": "client-adjusted track is disabled until resolved parameter pack or client overlay is available.",
            "gateRule": "proxy-only candidates remain outside ranked opportunities.",
        },
        "qualityEval": {
            "overallPass": True,
            "score": 80,
            "issues": [],
            "warnings": ["score gate used optimizer_validated fallback because legacy resolved_parameter_pack is missing"],
        },
    }
    upstreams = [
        optimizer_path,
        artifact_root / "insight/candidate_opportunity_cards.json",
        artifact_root / "insight/opportunity_evaluation_matrix.json",
    ]
    with_lineage(result, upstreams, artifact_root=artifact_root)
    output_dir = artifact_root / "opportunity"
    write_json(output_dir / "score_gate_result.json", result)
    list_doc = {
        "taskId": artifact_root.name,
        "skillName": "opportunity-score-gate-display",
        "createdAt": result["createdAt"],
        "scoreProfile": score_profile,
        "summary": score_list_summary(ranked, score_profile, overlay),
        "items": ranked,
        "qualityEval": result["qualityEval"],
    }
    with_lineage(list_doc, upstreams, artifact_root=artifact_root)
    write_json(output_dir / "opportunity_score_list.json", list_doc)
    (output_dir / "opportunity_score_list.html").write_text(render_score_list_html(list_doc), encoding="utf-8")
    report_lines = [
        "# Opportunity Score List",
        "",
        f"- ranking basis: {score_profile['defaultRankingBasis']}",
        f"- opportunity count: {len(ranked)}",
        f"- base decision: {base_decision['decision']}",
        "",
        "## Ranked Opportunities",
    ]
    for item in ranked:
        report_lines.append(
            f"- #{item['rank']} {item['title']}: {item['scoreBand']} / {item['recommendationLabel']} / {item['primaryActionPathLabel']}"
        )
    report_text = "\n".join(report_lines) + "\n"
    (output_dir / "opportunity_score_report.md").write_text(report_text, encoding="utf-8")
    (output_dir / "score_gate_report.md").write_text(report_text, encoding="utf-8")
    return result


def build_score_gate_result(*, artifact_root: Path) -> dict[str, Any]:
    if (artifact_root / "insight/candidate_opportunity_cards.json").exists() and (artifact_root / "insight/opportunity_evaluation_matrix.json").exists():
        if not (artifact_root / "strategy/resolved_parameter_pack.json").exists() and (artifact_root / "insight/opportunity_optimization_result.json").exists():
            optimization = load_json(artifact_root / "insight/opportunity_optimization_result.json")
            if optimizer_validated_opportunities(optimization):
                return build_score_gate_result_from_optimizer_validated(artifact_root=artifact_root)
            return build_score_gate_result_from_optimizer_gap(artifact_root=artifact_root)
        return build_score_gate_result_from_evaluation_matrix(artifact_root=artifact_root)

    cards_path = artifact_root / "opportunity/opportunity_cards.json"
    directions_path = artifact_root / "reasoning/opportunity_directions.json"
    report_path = artifact_root / "insight/insight_report.json"
    metric_path = artifact_root / "metrics/metric_matrix.json"
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    missing = [
        str(path.relative_to(artifact_root))
        for path in (cards_path, directions_path, report_path, metric_path, resolved_path)
        if not path.exists()
    ]
    if missing:
        raise FileNotFoundError(f"missing required score-gate input: {', '.join(missing)}")

    cards_doc = load_json(cards_path)
    directions = load_json(directions_path)
    report = load_json(report_path)
    metric_matrix = load_json(metric_path)
    resolved = load_json(resolved_path)
    cards = [card for card in as_list(cards_doc.get("opportunityCards")) if isinstance(card, dict)]
    if not cards:
        raise ValueError("opportunity_cards.json must contain at least one opportunityCards item")

    overlay = overlay_status(resolved, directions)
    active_gates = [str(item) for item in as_list(resolved.get("activeGates"))]
    default_basis = "client_adjusted" if overlay["clientOverlayAvailable"] else "base"
    score_profile = {
        "defaultRankingBasis": default_basis,
        "rankingLabel": "客户适配排序" if default_basis == "client_adjusted" else "通用品类排序",
        "scoreDisplayMode": "band_with_explanation",
        "exactScoreVisibility": "trace_only",
        "inputMode": "legacy_opportunity_cards",
        "legacyInputMode": True,
    }
    base_weights = weights_for(resolved, BASE_DIMENSIONS)
    client_weights = weights_for(resolved, CLIENT_DIMENSIONS)

    base_scores: list[dict[str, Any]] = []
    client_scores: list[dict[str, Any]] = []
    ranked: list[dict[str, Any]] = []
    issues: list[str] = []

    for index, card in enumerate(cards, start=1):
        opportunity_id = str(card.get("opportunityId") or f"opportunity_{index:03d}")
        base_gates = base_triggered_gates_for_card(
            card=card,
            active_gates=active_gates,
            report=report,
            metric_matrix=metric_matrix,
        )
        base_dimensions = base_dimension_scores_for_card(
            card=card,
            report=report,
            metric_matrix=metric_matrix,
            directions=directions,
        )
        base_score = score_card(
            opportunity_id=opportunity_id,
            dimensions=base_dimensions,
            weights=base_weights,
            reasons=[
                "baseTrack uses generic category evidence and excludes client/enterprise fit gates",
                "missing client policy or enterprise data does not downgrade base decision",
            ],
        )
        base_scores.append(base_score)

        client_score: dict[str, Any] | None = None
        client_gates: list[str] = []
        if overlay["clientOverlayAvailable"]:
            client_gates = client_triggered_gates_for_card(card, active_gates, overlay)
            client_dimensions = client_dimension_scores_for_card(
                base_dimensions=base_dimensions,
                card=card,
                overlay=overlay,
            )
            client_score = score_card(
                opportunity_id=opportunity_id,
                dimensions=client_dimensions,
                weights=client_weights,
                reasons=[
                    "clientPolicy overlay and enterprise data are applied only to client-adjusted track",
                    "enterprise fit and client guardrails do not mutate the base decision",
                ],
            )
            client_scores.append(client_score)

        ranking_score = float((client_score or base_score).get("weightedScore") or 0)
        ranking_gates = client_gates if client_score else base_gates
        band = score_band(ranking_score, ranking_gates)
        path = primary_action_path(card, directions, overlay)
        highlights_source = as_dict(client_score.get("dimensionScores")) if client_score else as_dict(base_score.get("dimensionScores"))
        ranked.append(
            {
                "opportunityId": opportunity_id,
                "rank": 0,
                "title": card_title(card),
                "scoreBand": band,
                "scoreBandLabel": {"high": "高", "medium": "中", "low": "低", "blocked": "阻断"}.get(band, band),
                "recommendationLabel": recommendation_label(band, ranking_gates),
                "defaultRankingBasis": default_basis,
                "baseWeightedScore": base_score["weightedScore"],
                "clientAdjustedWeightedScore": client_score["weightedScore"] if client_score else None,
                "baseScoreTrace": {
                    "weightedScore": base_score["weightedScore"],
                    "dimensionScores": base_score["dimensionScores"],
                    "dimensionWeights": base_score["dimensionWeights"],
                    "decision": decision_from_score(base_score["weightedScore"], triggered_gates=base_gates),
                },
                "clientAdjustedScoreTrace": {
                    "weightedScore": client_score["weightedScore"],
                    "dimensionScores": client_score["dimensionScores"],
                    "dimensionWeights": client_score["dimensionWeights"],
                    "decision": decision_from_score(client_score["weightedScore"], triggered_gates=client_gates),
                }
                if client_score
                else None,
                "dimensionHighlights": dimension_highlights(highlights_source, card, overlay),
                "triggeredGates": ranking_gates,
                "requiredEvidence": required_evidence(card, ranking_gates),
                "primaryActionPath": path,
                "primaryActionPathLabel": path_label(path),
                "clientPolicyHits": client_policy_hits(card),
                "rankingReason": ranking_reason(card, client_score or base_score, ranking_gates, overlay),
                "traceRefs": card_trace(card),
            }
        )

    score_key = "clientAdjustedWeightedScore" if default_basis == "client_adjusted" else "baseWeightedScore"
    ranked.sort(key=lambda item: float(item.get(score_key) or item.get("baseWeightedScore") or 0), reverse=True)
    for rank, item in enumerate(ranked, start=1):
        item["rank"] = rank

    top = ranked[0]
    top_card = next((card for card in cards if str(card.get("opportunityId")) == str(top["opportunityId"])), cards[0])
    top_base = as_dict(top.get("baseScoreTrace"))
    top_base_gates = base_triggered_gates_for_card(
        card=top_card,
        active_gates=active_gates,
        report=report,
        metric_matrix=metric_matrix,
    )
    base_decision = build_gate_decision_for_top(
        opportunity_id=str(top["opportunityId"]),
        decision=str(top_base.get("decision") or "evaluate"),
        triggered_gates=top_base_gates,
        reasons=[
            "通用评分只消费行业/品类证据质量、需求、趋势、视觉和货架信号。",
            "客户策略、自有商品和 noEnterpriseFit 不参与 baseGateDecision。",
        ],
        required=required_evidence(top_card, top_base_gates),
    )
    if "noEnterpriseFit" in base_decision["triggeredGates"]:
        issues.append("noEnterpriseFit must not affect baseGateDecision")

    client_decision: dict[str, Any] | None = None
    if overlay["clientOverlayAvailable"]:
        top_client = as_dict(top.get("clientAdjustedScoreTrace"))
        client_decision = build_gate_decision_for_top(
            opportunity_id=str(top["opportunityId"]),
            decision=str(top_client.get("decision") or "evaluate"),
            triggered_gates=as_list(top.get("triggeredGates")),
            reasons=[
                "clientPolicy overlay available; client-adjusted decision can reflect customer打法和企业适配。"
                if overlay.get("policyAvailable")
                else "enterpriseData overlay available; client-adjusted decision can reflect enterprise自有商品和承接状态。",
                "企业自有数据只影响 clientAdjustedGateDecision，不影响通用机会判断。",
            ],
            required=as_list(top.get("requiredEvidence")),
            recommended_path=str(top.get("primaryActionPath") or "observe"),
        )

    display_list_ref = "opportunity/opportunity_score_list.html"
    result = {
        "taskId": artifact_root.name,
        "skillName": "opportunity-score-gate",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "opportunityCardsRef": "opportunity/opportunity_cards.json",
            "opportunityDirectionsRef": "reasoning/opportunity_directions.json",
            "insightReportRef": "insight/insight_report.json",
            "metricMatrixRef": "metrics/metric_matrix.json",
            "resolvedParameterPackRef": "strategy/resolved_parameter_pack.json",
        },
        "overlayStatus": overlay,
        "scoreProfile": score_profile,
        "baseScores": base_scores,
        "baseGateDecision": base_decision,
        "clientAdjustedScores": client_scores,
        "clientAdjustedGateDecision": client_decision,
        "rankedOpportunityCards": ranked,
        "displayListRef": display_list_ref,
        "scoreExplainability": {
            "customerDisplay": "主视图展示等级、推荐状态和业务解释，精确分只放追溯区。",
            "rankingBasis": score_profile["rankingLabel"],
            "baseTrackRule": "base track excludes client policy, enterprise fit and noEnterpriseFit.",
            "clientTrackRule": "client-adjusted track is generated only when client policy or enterprise data exists.",
            "gateRule": "active gates are not treated as triggered gates unless evidence conditions match.",
        },
        "qualityEval": {
            "overallPass": not issues,
            "score": 100 if not issues else 75,
            "issues": issues,
            "warnings": [],
        },
    }
    upstreams = [
        cards_path,
        directions_path,
        report_path,
        metric_path,
        resolved_path,
    ]
    with_lineage(result, upstreams, artifact_root=artifact_root)
    output_dir = artifact_root / "opportunity"
    write_json(output_dir / "score_gate_result.json", result)

    list_doc = {
        "taskId": artifact_root.name,
        "skillName": "opportunity-score-gate-display",
        "createdAt": result["createdAt"],
        "scoreProfile": score_profile,
        "summary": score_list_summary(ranked, score_profile, overlay),
        "items": ranked,
        "qualityEval": result["qualityEval"],
    }
    with_lineage(list_doc, upstreams, artifact_root=artifact_root)
    write_json(output_dir / "opportunity_score_list.json", list_doc)
    (output_dir / "opportunity_score_list.html").write_text(render_score_list_html(list_doc), encoding="utf-8")

    report_lines = [
        "# Opportunity Score List",
        "",
        f"- ranking basis: {score_profile['defaultRankingBasis']}",
        f"- opportunity count: {len(ranked)}",
        f"- base decision: {base_decision['decision']}",
        f"- client adjusted decision: {client_decision['decision'] if client_decision else 'null'}",
        "",
        "## Ranked Opportunities",
    ]
    for item in ranked:
        report_lines.append(
            f"- #{item['rank']} {item['title']}: {item['scoreBand']} / {item['recommendationLabel']} / {item['primaryActionPathLabel']}"
        )
    report_text = "\n".join(report_lines) + "\n"
    (output_dir / "opportunity_score_report.md").write_text(report_text, encoding="utf-8")
    (output_dir / "score_gate_report.md").write_text(report_text, encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Build opportunity score-gate result.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = build_score_gate_result(artifact_root=args.artifact_root)
    except Exception as exc:
        print(f"ISSUE: {exc}")
        return 1
    print(f"score gate generated: {args.artifact_root / 'opportunity/score_gate_result.json'}")
    print(f"score list generated: {args.artifact_root / 'opportunity/opportunity_score_list.html'}")
    print(
        "overallPass="
        f"{result['qualityEval']['overallPass']} baseDecision={result['baseGateDecision']['decision']} "
        f"rankingBasis={result['scoreProfile']['defaultRankingBasis']} "
        f"opportunityCount={len(result['rankedOpportunityCards'])}"
    )
    return 0 if result["qualityEval"]["overallPass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
