#!/usr/bin/env python3
"""Validate the standalone business-facing opportunity brief contract."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0.0"
MIN_VISIBLE_OPPORTUNITY_SCORE = 70
REQUIRED_SECTIONS = (
    "一句话结论",
    "市场趋势",
    "机会卡详情",
    "可立即行动",
    "待补充材料",
)
REQUIRED_SOURCE_REFS = (
    "scoreGateRef",
    "reasoningCardReportRef",
    "actionPlanRef",
    "blueprintRef",
    "canvasViewRef",
    "resolvedParameterPackRef",
)
FORBIDDEN_VISIBLE_RE = re.compile(
    r"handoffId|gapId|sourceRef|scenarioRef|signalIds|scoreBand=|qualityStatus=|"
    r"materialGapRefs|fiveDimensionTrace|hook_|shot_|detail_block_|"
    r"\b(?:ds|vp|ts|sf)_\d+\b|\bdim_[A-Za-z0-9_]+\b|\*\*|动作溯源导图|这张动作卡怎么来的|"
    r"traceGraph|traceSteps|businessSteps|Own product goods_id|refund_rate|信号未能绑定到候选机会卡证据链|"
    r"反向证据与优化方向|链接列表变量表|变量值"
)
LEGACY_PROOF_TERMS = (
    "真人试戴前后对比",
    "发缝/网底近景",
    "厚薄/透气孔",
    "真实评价/买家秀",
)
NON_WIG_LEGACY_LEAKAGE_TERMS = (
    "真人试戴",
    "发缝",
    "网底",
)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def issue(condition: bool, issues: list[str], message: str) -> None:
    if not condition:
        issues.append(message)


def load_category_profile(artifact_root: Path) -> dict[str, Any]:
    path = artifact_root / "strategy/category_profile.json"
    if not path.exists():
        return {}
    try:
        payload = load_json(path)
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def unique_texts(values: list[Any]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        text = str(value or "").strip()
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return out


def category_name(category_profile: dict[str, Any]) -> str:
    category = category_profile.get("category") if isinstance(category_profile.get("category"), dict) else {}
    return str(category.get("categoryName") or category_profile.get("categoryName") or "").strip()


def category_old_forbidden_terms(category_profile: dict[str, Any]) -> list[str]:
    if not category_profile:
        return []
    boundaries = category_profile.get("riskBoundaries") if isinstance(category_profile.get("riskBoundaries"), dict) else {}
    terms = unique_texts(as_list(boundaries.get("oldCategoryForbiddenTerms")))
    name = category_name(category_profile)
    if name and not any(token in name for token in ("假发", "刘海", "发片", "补发")):
        terms = unique_texts([*terms, *NON_WIG_LEGACY_LEAKAGE_TERMS])
    return terms


def category_expected_proof_terms(category_profile: dict[str, Any]) -> list[str]:
    standards = [item for item in as_list(category_profile.get("proofStandards")) if isinstance(item, dict)]
    if not standards:
        return list(LEGACY_PROOF_TERMS)
    terms: list[str] = []
    for standard in standards:
        terms.append(standard.get("label"))
        terms.extend(as_list(standard.get("requiredEvidence")))
    return unique_texts(terms)[:4]


def validate_old_category_leakage(
    doc: dict[str, Any],
    md: str,
    html: str,
    category_profile: dict[str, Any],
    issues: list[str],
) -> None:
    terms = category_old_forbidden_terms(category_profile)
    if not terms:
        return
    combined = json.dumps(doc, ensure_ascii=False) + "\n" + md + "\n" + html
    for term in terms:
        if term and term in combined:
            issues.append(f"old category term leaked: {term}")


def current_optimizer_or_p2_mode(doc: dict[str, Any]) -> bool:
    source_refs = doc.get("sourceRefs") if isinstance(doc.get("sourceRefs"), dict) else {}
    return any(
        bool(source_refs.get(key))
        for key in ("opportunityOptimizationResultRef", "actionQualityReportRef", "actionCandidateMatrixRef")
    )


def low_score_hidden_only(doc: dict[str, Any]) -> bool:
    conclusions = as_list(doc.get("oneLineConclusions"))
    if not conclusions:
        return False
    for item in conclusions:
        if not isinstance(item, dict):
            return False
        score = item.get("score")
        if not (isinstance(score, int) and score < MIN_VISIBLE_OPPORTUNITY_SCORE):
            return False
        if item.get("visibleInBusinessBrief") is not False:
            return False
        if item.get("hiddenReason") != "score_below_threshold":
            return False
    return True


def load_source_ref(doc: dict[str, Any], artifact_root: Path, key: str) -> Any:
    source_refs = doc.get("sourceRefs") if isinstance(doc.get("sourceRefs"), dict) else {}
    ref = source_refs.get(key)
    if not isinstance(ref, str) or not ref:
        return {}
    path = artifact_root / ref
    if not path.exists():
        return {}
    try:
        return load_json(path)
    except (OSError, json.JSONDecodeError):
        return {}


def is_optimizer_gap_only_brief(doc: dict[str, Any], artifact_root: Path) -> bool:
    score_gate = load_source_ref(doc, artifact_root, "scoreGateRef")
    score_profile = score_gate.get("scoreProfile") if isinstance(score_gate, dict) else {}
    if isinstance(score_profile, dict) and score_profile.get("inputMode") == "optimizer_gap":
        return True

    optimizer = load_source_ref(doc, artifact_root, "opportunityOptimizationResultRef")
    if isinstance(optimizer, dict):
        validated = as_list(optimizer.get("validatedOpportunities"))
        quality = optimizer.get("quality") if isinstance(optimizer.get("quality"), dict) else {}
        has_formal_brief = bool(as_list(doc.get("oneLineConclusions")) or as_list(doc.get("actionCards")))
        if not validated and quality.get("overallPass") is False and not has_formal_brief:
            return True
    return False


def validate_gap_only_json(doc: dict[str, Any], artifact_root: Path, issues: list[str]) -> None:
    source_refs = doc.get("sourceRefs") if isinstance(doc.get("sourceRefs"), dict) else {}
    score_ref = source_refs.get("scoreGateRef")
    issue(isinstance(score_ref, str) and bool(score_ref), issues, "sourceRefs.scoreGateRef missing")
    if isinstance(score_ref, str) and score_ref:
        issue((artifact_root / score_ref).exists(), issues, f"sourceRefs.scoreGateRef target missing: {score_ref}")
    for key in ("actionQualityReportRef", "actionCandidateMatrixRef", "opportunityOptimizationResultRef"):
        ref = source_refs.get(key)
        if isinstance(ref, str) and ref:
            issue((artifact_root / ref).exists(), issues, f"sourceRefs.{key} target missing: {ref}")

    issue(not as_list(doc.get("oneLineConclusions")), issues, "optimizer_gap brief must not fabricate oneLineConclusions")
    issue(not as_list(doc.get("opportunityDetails")), issues, "optimizer_gap brief must not fabricate opportunityDetails")
    issue(not as_list(doc.get("actionCards")), issues, "optimizer_gap brief must not fabricate actionCards")
    issue(not as_list(doc.get("ratingBasis")), issues, "optimizer_gap brief must not fabricate ratingBasis")
    groups = doc.get("opportunityGroups") if isinstance(doc.get("opportunityGroups"), dict) else {}
    issue(isinstance(groups, dict), issues, "opportunityGroups missing")
    issue(not as_list(groups.get("validatedOpportunities")), issues, "optimizer_gap brief must not expose validatedOpportunities")
    ready = doc.get("readyTodos") if isinstance(doc.get("readyTodos"), dict) else {}
    issue(isinstance(ready.get("shelfSide"), list), issues, "readyTodos.shelfSide missing")
    issue(isinstance(ready.get("contentSide"), list), issues, "readyTodos.contentSide missing")


def validate_json(
    doc: dict[str, Any],
    artifact_root: Path,
    issues: list[str],
    *,
    gap_only: bool = False,
    low_score_hidden: bool = False,
    category_profile: dict[str, Any] | None = None,
) -> None:
    issue(doc.get("schemaVersion") == SCHEMA_VERSION, issues, "schemaVersion mismatch")
    visibility_policy = doc.get("visibilityPolicy") if isinstance(doc.get("visibilityPolicy"), dict) else {}
    issue(
        visibility_policy.get("minVisibleOpportunityScore") == MIN_VISIBLE_OPPORTUNITY_SCORE,
        issues,
        "visibilityPolicy.minVisibleOpportunityScore must be 70",
    )
    source_refs = doc.get("sourceRefs") if isinstance(doc.get("sourceRefs"), dict) else {}
    if gap_only:
        validate_gap_only_json(doc, artifact_root, issues)
        return
    source_mode_is_current = current_optimizer_or_p2_mode(doc)
    for key in REQUIRED_SOURCE_REFS:
        ref = source_refs.get(key)
        if source_mode_is_current and key != "scoreGateRef":
            continue
        issue(isinstance(ref, str) and bool(ref), issues, f"sourceRefs.{key} missing")
        if isinstance(ref, str) and ref:
            issue((artifact_root / ref).exists(), issues, f"sourceRefs.{key} target missing: {ref}")
    if source_refs.get("opportunityOptimizationResultRef"):
        for key in ("opportunityVectorMatrixRef", "laneEvidenceMatrixRef", "laneOpportunityCandidatesRef", "opportunityQualityReportRef"):
            ref = source_refs.get(key)
            if isinstance(ref, str) and ref:
                issue((artifact_root / ref).exists(), issues, f"sourceRefs.{key} target missing: {ref}")

    conclusions = as_list(doc.get("oneLineConclusions"))
    issue(bool(conclusions), issues, "oneLineConclusions must not be empty")
    for idx, item in enumerate(conclusions, start=1):
        if not isinstance(item, dict):
            issues.append(f"oneLineConclusions[{idx}] is not object")
            continue
        text = str(item.get("text") or "")
        issue("·" in text and "等级机会" in text, issues, f"oneLineConclusions[{idx}].text is not business conclusion")
        issue(item.get("scoreBandLabel") in {"高", "中", "低"}, issues, f"oneLineConclusions[{idx}].scoreBandLabel invalid")
        issue(bool(str(item.get("scenarioDescription") or "").strip()), issues, f"oneLineConclusions[{idx}].scenarioDescription missing")
        issue(bool(str(item.get("personaDescription") or "").strip()), issues, f"oneLineConclusions[{idx}].personaDescription missing")
        issue(bool(str(item.get("opportunityThemeDescription") or "").strip()), issues, f"oneLineConclusions[{idx}].opportunityThemeDescription missing")
        issue(bool(str(item.get("personaSegment") or "").strip()), issues, f"oneLineConclusions[{idx}].personaSegment missing")
        issue(bool(str(item.get("painStatement") or "").strip()), issues, f"oneLineConclusions[{idx}].painStatement missing")
        issue("担心厚重不自然" not in str(item.get("personaSegment") or ""), issues, f"oneLineConclusions[{idx}].personaSegment mixes pain")
        issue(bool(str(item.get("opportunityStrength") or "").strip()), issues, f"oneLineConclusions[{idx}].opportunityStrength missing")
        issue(bool(str(item.get("opportunityDescription") or "").strip()), issues, f"oneLineConclusions[{idx}].opportunityDescription missing")
        framework = as_list(item.get("opportunityFramework"))
        issue(bool(framework), issues, f"oneLineConclusions[{idx}].opportunityFramework missing")
        framework_labels = {row.get("label") for row in framework if isinstance(row, dict)}
        if not low_score_hidden:
            for label in ("痛点陈述", "需求证据", "趋势信号", "竞争空白", "我方承接现状", "优化后承接", "先验证什么"):
                issue(label in framework_labels, issues, f"oneLineConclusions[{idx}].opportunityFramework missing {label}")
        summary = as_list(item.get("ratingBasisSummary"))
        issue(bool(summary), issues, f"oneLineConclusions[{idx}].ratingBasisSummary missing")
        summary_dims = {dim.get("dimension") for dim in summary if isinstance(dim, dict)}
        for dim in ("需求强度", "趋势确定性", "视觉吸引", "货架承接", "我方适配"):
            issue(dim in summary_dims, issues, f"oneLineConclusions[{idx}].ratingBasisSummary missing {dim}")
        lane_summary = item.get("laneSummary")
        if source_refs.get("opportunityOptimizationResultRef") and not low_score_hidden:
            issue(isinstance(lane_summary, dict) and bool(lane_summary), issues, f"oneLineConclusions[{idx}].laneSummary missing")
            rows = as_list(lane_summary.get("displayRows")) if isinstance(lane_summary, dict) else []
            row_labels = {row.get("label") for row in rows if isinstance(row, dict)}
            for label in ("人群", "场景", "问题", "工艺", "风格"):
                issue(label in row_labels, issues, f"oneLineConclusions[{idx}].laneSummary missing {label}")
        optimization_direction = str(item.get("optimizationDirection") or "")
        if optimization_direction:
            issue("自有货架转化弱项：自有商品存在货架转化弱项" not in optimization_direction, issues, f"oneLineConclusions[{idx}].optimizationDirection too abstract")
            for phrase in ("低销售自有款", "自有高销款", "竞品参照", "退款", "评价", "购买决策原因"):
                issue(phrase in optimization_direction, issues, f"oneLineConclusions[{idx}].optimizationDirection missing concrete phrase: {phrase}")
        score = item.get("score")
        if isinstance(score, int) and score < MIN_VISIBLE_OPPORTUNITY_SCORE:
            issue(item.get("visibleInBusinessBrief") is False, issues, f"oneLineConclusions[{idx}] below threshold must be hidden")
            issue(item.get("hiddenReason") == "score_below_threshold", issues, f"oneLineConclusions[{idx}] hiddenReason invalid")
        elif isinstance(score, int):
            issue(item.get("visibleInBusinessBrief") is True, issues, f"oneLineConclusions[{idx}] visible flag invalid")

    groups = doc.get("opportunityGroups") if isinstance(doc.get("opportunityGroups"), dict) else {}
    issue(isinstance(groups, dict) and bool(groups), issues, "opportunityGroups missing")
    validated_groups = as_list(groups.get("validatedOpportunities"))
    candidate_groups = as_list(groups.get("candidateOpportunities"))
    duplicate_groups = as_list(groups.get("duplicateVariants"))
    rejected_groups = as_list(groups.get("rejectedOpportunities"))
    grouped_ids = {
        str(item.get("opportunityId") or "")
        for item in [*validated_groups, *candidate_groups, *duplicate_groups, *rejected_groups]
        if isinstance(item, dict)
    }
    conclusion_ids = {
        str(item.get("opportunityId") or "")
        for item in conclusions
        if isinstance(item, dict) and item.get("opportunityId")
    }
    issue(grouped_ids == conclusion_ids, issues, "opportunityGroups must cover all oneLineConclusions")
    for idx, item in enumerate(validated_groups, start=1):
        if not isinstance(item, dict):
            issues.append(f"validatedOpportunities[{idx}] is not object")
            continue
        issue(item.get("businessReadiness") == "validated", issues, f"validatedOpportunities[{idx}].businessReadiness invalid")
        issue(isinstance(item.get("conclusion"), dict), issues, f"validatedOpportunities[{idx}].conclusion missing")
        issue(item.get("visibleInBusinessBrief") is True, issues, f"validatedOpportunities[{idx}].visibleInBusinessBrief invalid")
        if source_refs.get("opportunityOptimizationResultRef"):
            issue(isinstance(item.get("laneSummary"), dict), issues, f"validatedOpportunities[{idx}].laneSummary missing")
        issue(bool(as_list(item.get("actionCards"))), issues, f"validatedOpportunities[{idx}].actionCards missing")
    for idx, item in enumerate(candidate_groups, start=1):
        if not isinstance(item, dict):
            issues.append(f"candidateOpportunities[{idx}] is not object")
            continue
        issue(item.get("businessReadiness") == "candidate_needs_proof", issues, f"candidateOpportunities[{idx}].businessReadiness invalid")
        issue(isinstance(item.get("conclusion"), dict), issues, f"candidateOpportunities[{idx}].conclusion missing")
        if isinstance(item.get("score"), int) and item.get("score") < MIN_VISIBLE_OPPORTUNITY_SCORE:
            issue(item.get("visibleInBusinessBrief") is False, issues, f"candidateOpportunities[{idx}] below threshold must be hidden")
            issue(item.get("hiddenReason") == "score_below_threshold", issues, f"candidateOpportunities[{idx}] hiddenReason invalid")
        issue(bool(as_list(item.get("missingProofTasks"))), issues, f"candidateOpportunities[{idx}].missingProofTasks missing")
        issue(
            bool(as_list(item.get("missingIndependentLanes")))
            or isinstance(item.get("laneSummary"), dict)
            or bool(as_list(item.get("readinessReasons")))
            or bool(as_list(item.get("missingProofTasks"))),
            issues,
            f"candidateOpportunities[{idx}] missing lane proof gap",
        )
        issue(not as_list(item.get("actionCards")), issues, f"candidateOpportunities[{idx}] must not duplicate full actionCards")
    for idx, item in enumerate(duplicate_groups, start=1):
        if not isinstance(item, dict):
            issues.append(f"duplicateVariants[{idx}] is not object")
            continue
        issue(item.get("businessReadiness") == "duplicate_variant", issues, f"duplicateVariants[{idx}].businessReadiness invalid")
        issue(isinstance(item.get("conclusion"), dict), issues, f"duplicateVariants[{idx}].conclusion missing")
        if isinstance(item.get("score"), int) and item.get("score") < MIN_VISIBLE_OPPORTUNITY_SCORE:
            issue(item.get("visibleInBusinessBrief") is False, issues, f"duplicateVariants[{idx}] below threshold must be hidden")
            issue(item.get("hiddenReason") == "score_below_threshold", issues, f"duplicateVariants[{idx}] hiddenReason invalid")
        issue(bool(as_list(item.get("overlapLanes"))), issues, f"duplicateVariants[{idx}].overlapLanes missing")
        issue(bool(as_list(item.get("missingIndependentLanes"))), issues, f"duplicateVariants[{idx}].missingIndependentLanes missing")
        issue(bool(as_list(item.get("missingProofTasks"))), issues, f"duplicateVariants[{idx}].missingProofTasks missing")
        issue(not as_list(item.get("actionCards")), issues, f"duplicateVariants[{idx}] must not duplicate full actionCards")
    for idx, item in enumerate(rejected_groups, start=1):
        if not isinstance(item, dict):
            issues.append(f"rejectedOpportunities[{idx}] is not object")
            continue
        issue(item.get("businessReadiness") == "rejected", issues, f"rejectedOpportunities[{idx}].businessReadiness invalid")
        issue(not as_list(item.get("actionCards")), issues, f"rejectedOpportunities[{idx}] must not duplicate full actionCards")

    for idx, item in enumerate(as_list(doc.get("marketTrendBrief")), start=1):
        if not isinstance(item, dict):
            issues.append(f"marketTrendBrief[{idx}] is not object")
            continue
        issue(str(item.get("trend") or "").startswith("趋势："), issues, f"marketTrendBrief[{idx}].trend missing prefix")
        issue(str(item.get("scenarioDemand") or "").startswith("场景："), issues, f"marketTrendBrief[{idx}].scenarioDemand missing prefix")

    opportunity_details = as_list(doc.get("opportunityDetails"))
    if low_score_hidden:
        opportunity_details = [item for item in opportunity_details if isinstance(item, dict)]
    else:
        issue(bool(opportunity_details), issues, "opportunityDetails must not be empty")
    opportunity_text = json.dumps(opportunity_details, ensure_ascii=False)
    if not low_score_hidden:
        for label in ("一句话决策", "5 维业务进度", "补证待办"):
            issue(label in opportunity_text, issues, f"opportunityDetails missing business label: {label}")
    if opportunity_details and not low_score_hidden:
        for concrete in category_expected_proof_terms(category_profile or {}):
            issue(concrete in opportunity_text, issues, f"opportunityDetails missing concrete proof task: {concrete}")
    for idx, detail in enumerate(opportunity_details, start=1):
        if not isinstance(detail, dict):
            continue
        for section in as_list(detail.get("sections")):
            if not isinstance(section, dict) or section.get("title") != "一句话决策":
                continue
            labels = [row.get("label") for row in as_list(section.get("rows")) if isinstance(row, dict)]
            issue("结论" in labels, issues, f"opportunityDetails[{idx}] decision section missing merged conclusion")
            issue(not ("判断" in labels and "建议动作" in labels), issues, f"opportunityDetails[{idx}] decision section repeats judgment/action")

    ready = doc.get("readyTodos") if isinstance(doc.get("readyTodos"), dict) else {}
    issue(isinstance(ready.get("shelfSide"), list), issues, "readyTodos.shelfSide missing")
    issue(isinstance(ready.get("contentSide"), list), issues, "readyTodos.contentSide missing")

    action_cards = as_list(doc.get("actionCards"))
    if not low_score_hidden:
        issue(bool(action_cards), issues, "actionCards must not be empty")
    action_text = json.dumps(action_cards, ensure_ascii=False)
    if action_cards:
        for label in ("针对对象", "行动依据", "现在怎么做", "先补什么", "做完看什么"):
            issue(label in action_text, issues, f"actionCards missing business field: {label}")
        for label in ("解决痛点", "竞争空白", "我方承接现状", "优化后承接"):
            issue(label in action_text, issues, f"actionCards missing action rationale: {label}")
        for label in ("需补数据", "需要分析", "执行边界"):
            issue(label in action_text, issues, f"actionCards missing usability field: {label}")
    target_signatures: set[tuple[str, ...]] = set()
    has_benchmarks = False
    for idx, item in enumerate(action_cards, start=1):
        if not isinstance(item, dict):
            issues.append(f"actionCards[{idx}] is not object")
            continue
        products = as_list(item.get("targetProducts"))
        issue(bool(products), issues, f"actionCards[{idx}].targetProducts missing")
        issue(bool(as_list(item.get("dataRequirements"))), issues, f"actionCards[{idx}].dataRequirements missing")
        issue(bool(as_list(item.get("analysisNeeded"))), issues, f"actionCards[{idx}].analysisNeeded missing")
        issue(bool(str(item.get("executionBoundary") or "").strip()), issues, f"actionCards[{idx}].executionBoundary missing")
        target_signatures.add(tuple(str(product.get("goodsId") or product.get("title") or "") for product in products if isinstance(product, dict)))
        benchmarks = as_list(item.get("benchmarkProducts"))
        has_benchmarks = has_benchmarks or bool(benchmarks)
        issue(bool(str(item.get("targetScopeLabel") or "").strip()), issues, f"actionCards[{idx}].targetScopeLabel missing")
        for product in products:
            if not isinstance(product, dict):
                continue
            issue(bool(str(product.get("title") or "").strip()), issues, f"actionCards[{idx}].targetProducts title missing")
            issue("imageUrl" in product, issues, f"actionCards[{idx}].targetProducts imageUrl key missing")
            issue(bool(str(product.get("roleLabel") or "").strip()), issues, f"actionCards[{idx}].targetProducts roleLabel missing")
            issue("竞品" not in str(product.get("roleLabel") or ""), issues, f"actionCards[{idx}].targetProducts must not use competitor as execution target")
        for product in benchmarks:
            if not isinstance(product, dict):
                continue
            issue(bool(str(product.get("title") or "").strip()), issues, f"actionCards[{idx}].benchmarkProducts title missing")
            issue("imageUrl" in product, issues, f"actionCards[{idx}].benchmarkProducts imageUrl key missing")
        for forbidden_key in ("traceGraph", "traceSteps", "businessSteps"):
            issue(forbidden_key not in item, issues, f"actionCards[{idx}] must not copy {forbidden_key}")
        status = str(item.get("status") or "")
        issue(status not in {"可执行", ""} or "暂时做不了" not in json.dumps(item, ensure_ascii=False), issues, f"actionCards[{idx}] ready card contains blocked wording")
        title = str(item.get("title") or "")
        rationale_rows = [
            row
            for section in as_list(item.get("sections"))
            if isinstance(section, dict) and section.get("title") == "行动依据"
            for row in as_list(section.get("rows"))
            if isinstance(row, dict)
        ]
        rationale_labels = {str(row.get("label") or "") for row in rationale_rows}
        for title_fragment, required_label in (
            ("标题与首屏", "标题表达依据"),
            ("补视觉证明素材", "视觉证明依据"),
            ("详情页", "详情页顺序依据"),
            ("内容种草", "脚本结构依据"),
            ("链接分流", "裂变测试依据"),
            ("新品/改品", "验证假设依据"),
        ):
            if title_fragment in title:
                issue(required_label in rationale_labels, issues, f"actionCards[{idx}] missing action-specific rationale: {required_label}")
                first_label = str(rationale_rows[0].get("label") or "") if rationale_rows else ""
                issue(first_label == required_label, issues, f"actionCards[{idx}] action-specific rationale must be first: {required_label}")
    if action_cards:
        issue(len(target_signatures) > 1, issues, "actionCards must not all share identical targetProducts")
        issue(has_benchmarks, issues, "actionCards.benchmarkProducts missing")
    if "链接分流测试" in action_text:
        for label in ("链接裂变方案", "本机会推荐拆分维度", "词：", "价：", "图：", "人：", "场：", "性：", "裂变依据", "做法"):
            issue(label in action_text, issues, f"link fission action missing {label}")
        for forbidden in ("链接变量表", "链接列表变量表", "变量值"):
            issue(forbidden not in action_text, issues, f"link fission action must not show old variable wording: {forbidden}")
        for guardrail in ("标题至少 2 个关键词不同", "主图/详情错开", "SKU 命名不同", "真实货号分开", "上架错峰"):
            issue(guardrail in action_text, issues, f"link fission action missing guardrail: {guardrail}")
        link_cards = [item for item in action_cards if isinstance(item, dict) and "链接分流测试" in str(item.get("title") or "")]
        issue(any(as_list(item.get("linkVariantPlan")) for item in link_cards), issues, "link fission action missing linkVariantPlan")

    for idx, item in enumerate(as_list(doc.get("blockedTodos")), start=1):
        if not isinstance(item, dict):
            issues.append(f"blockedTodos[{idx}] is not object")
            continue
        text = str(item.get("text") or "")
        issue("等待：" in text, issues, f"blockedTodos[{idx}].text missing waiting phrase")
        for gap in as_list(item.get("waitingOn")):
            if isinstance(gap, dict):
                issue(isinstance(gap.get("count"), int), issues, f"blockedTodos[{idx}].waitingOn count invalid")

    material_todos = as_list(doc.get("materialTodos"))
    if not low_score_hidden:
        issue(bool(material_todos), issues, "materialTodos must not be empty")
    material_text = json.dumps(material_todos, ensure_ascii=False)
    if material_todos and not low_score_hidden:
        for concrete in category_expected_proof_terms(category_profile or {})[:3]:
            issue(concrete in material_text, issues, f"materialTodos missing concrete material: {concrete}")

    for idx, item in enumerate(as_list(doc.get("ratingBasis")), start=1):
        if not isinstance(item, dict):
            issues.append(f"ratingBasis[{idx}] is not object")
            continue
        issue(item.get("overallLabel") in {"高", "中", "低"}, issues, f"ratingBasis[{idx}].overallLabel invalid")
        issue(isinstance(item.get("score"), int), issues, f"ratingBasis[{idx}].score must be integer")
        dims = {dim.get("dimension"): dim for dim in as_list(item.get("dimensions")) if isinstance(dim, dict)}
        for dim in ("需求强度", "趋势确定性", "视觉吸引", "货架承接", "我方适配"):
            issue(dim in dims, issues, f"ratingBasis[{idx}] missing dimension {dim}")
            if dim in dims:
                issue(dims[dim].get("status") in {"强", "中", "弱"}, issues, f"ratingBasis[{idx}].{dim} status invalid")
                issue(isinstance(dims[dim].get("evidenceCount"), int), issues, f"ratingBasis[{idx}].{dim} evidenceCount invalid")
    ratings_by_opp = {
        str(item.get("opportunityId")): item
        for item in as_list(doc.get("ratingBasis"))
        if isinstance(item, dict) and item.get("opportunityId")
    }
    for idx, item in enumerate(conclusions, start=1):
        if not isinstance(item, dict):
            continue
        rating = ratings_by_opp.get(str(item.get("opportunityId") or ""))
        if not isinstance(rating, dict):
            issues.append(f"oneLineConclusions[{idx}] ratingBasis link missing")
            continue
        summary = [dim for dim in as_list(item.get("ratingBasisSummary")) if isinstance(dim, dict)]
        rating_dims = [dim for dim in as_list(rating.get("dimensions")) if isinstance(dim, dict)]
        issue(len(summary) == len(rating_dims), issues, f"oneLineConclusions[{idx}].ratingBasisSummary length mismatch")
        for s_dim, r_dim in zip(summary, rating_dims):
            issue(s_dim.get("dimension") == r_dim.get("dimension"), issues, f"oneLineConclusions[{idx}] rating dimension mismatch")
            issue(s_dim.get("status") == r_dim.get("status"), issues, f"oneLineConclusions[{idx}] rating status mismatch")
            issue(s_dim.get("evidenceCount") == r_dim.get("evidenceCount"), issues, f"oneLineConclusions[{idx}] rating evidenceCount mismatch")


def validate_visible_text(
    md: str,
    html: str,
    issues: list[str],
    *,
    gap_only: bool = False,
    low_score_hidden: bool = False,
) -> None:
    visible = md + "\n" + html
    for section in REQUIRED_SECTIONS:
        issue(section in md, issues, f"markdown missing section: {section}")
        issue(section in html, issues, f"html missing section: {section}")
    issue("## 机会等级评级依据" not in md, issues, "markdown must not render standalone rating basis section")
    issue("<h2>机会等级评级依据</h2>" not in html, issues, "html must not render standalone rating basis section")
    match = FORBIDDEN_VISIBLE_RE.search(visible)
    if match:
        issues.append(f"visible business brief leaked engineering token: {match.group(0)}")
    if gap_only or low_score_hidden:
        return
    for label in ("机会主题", "品类", "适用场景", "人群", "痛点陈述", "机会强度", "机会框架"):
        issue(label in visible, issues, f"visible business brief missing structured conclusion label: {label}")
    for label in ("标准赛道命中", "场景", "问题", "工艺", "风格"):
        issue(label in visible, issues, f"visible business brief missing lane-aware label: {label}")
    for label in ("机会框架", "行动依据", "解决痛点", "竞争空白", "我方承接现状", "优化后承接"):
        issue(label in visible, issues, f"visible business brief missing business label: {label}")
    issue("正式机会 1" not in visible and "<h3>正式机会" not in html, issues, "visible business brief must use opportunity theme heading")
    for dim in ("需求强度", "趋势确定性", "视觉吸引", "货架承接", "我方适配"):
        issue(dim in visible, issues, f"visible business brief missing rating dimension: {dim}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", required=True, type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    artifact_root = args.artifact_root.resolve()
    json_path = artifact_root / "opportunity/business_brief.json"
    md_path = artifact_root / "opportunity/business_brief.md"
    html_path = artifact_root / "opportunity/business_brief.html"

    issues: list[str] = []
    for path in (json_path, md_path, html_path):
        issue(path.exists(), issues, f"missing output: {path}")
    if issues:
        print(f"FAIL  business brief contract violated ({len(issues)} issue(s)):")
        for item in issues:
            print(f"  - {item}")
        return 1

    doc = load_json(json_path)
    if not isinstance(doc, dict):
        print("FAIL  business_brief.json root must be object")
        return 1
    gap_only = is_optimizer_gap_only_brief(doc, artifact_root)
    category_profile = load_category_profile(artifact_root)
    md_text = md_path.read_text(encoding="utf-8")
    html_text = html_path.read_text(encoding="utf-8")
    low_score_hidden = low_score_hidden_only(doc)
    validate_old_category_leakage(doc, md_text, html_text, category_profile, issues)
    validate_json(
        doc,
        artifact_root,
        issues,
        gap_only=gap_only,
        low_score_hidden=low_score_hidden,
        category_profile=category_profile,
    )
    validate_visible_text(
        md_text,
        html_text,
        issues,
        gap_only=gap_only,
        low_score_hidden=low_score_hidden,
    )

    if issues:
        print(f"FAIL  business brief contract violated ({len(issues)} issue(s)):")
        for item in issues:
            print(f"  - {item}")
        return 1

    print(f"OK  business brief contract valid: {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
