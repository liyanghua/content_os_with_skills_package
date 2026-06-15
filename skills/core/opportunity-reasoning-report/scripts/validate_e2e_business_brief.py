#!/usr/bin/env python3
"""Validate E2E direct P1/P2 business brief outputs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


OLD_CATEGORY_TERMS = ["发量", "发缝", "网底", "试戴", "假发", "高颅顶", "遮白发"]
VAGUE_VISIBLE_TERMS = ["待确认人群", "关键词代理", "待补人群", "待补人群画像"]
OPPORTUNITY_DIMENSIONS = ["已验证需求", "趋势/增长信号", "当前供给承接缺口", "我方可执行性", "可验证动作"]
TREND_SOURCE_CLASSES = {"social_media_signal", "shelf_growth_signal", "keyword_trend_signal"}
TREND_STATUSES = {"available", "data_gap"}
GENERIC_MARKET_TREND_WORDING = "搜索和货架代理显示入户地垫有承接潜力"


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    return ""


def is_formal_group(item: dict[str, Any]) -> bool:
    if item.get("formalOpportunityEligible") is True:
        return True
    if item.get("visibleInBusinessBrief") is True and not as_text(item.get("hiddenReason")):
        return True
    status = as_text(item.get("businessReadiness") or item.get("gateStatus") or item.get("status"))
    return status in {"formal_opportunity", "validated", "validated_opportunity", "opportunity_ready"}


def compact_rationale(value: str) -> str:
    return "".join(ch for ch in value if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")


def compact_payload(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def validate(artifact_root: Path) -> list[str]:
    issues: list[str] = []
    json_path = artifact_root / "opportunity/business_brief.json"
    md_path = artifact_root / "opportunity/business_brief.md"
    html_path = artifact_root / "opportunity/business_brief.html"
    for path in (json_path, md_path, html_path):
        if not path.exists():
            issues.append(f"missing output: {path.relative_to(artifact_root)}")
    if issues:
        return issues
    try:
        doc = json.loads(json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid json: {exc}"]
    md = md_path.read_text(encoding="utf-8")
    html = html_path.read_text(encoding="utf-8")
    json_text = json.dumps(doc, ensure_ascii=False)
    visible = md + "\n" + html
    combined = json_text + "\n" + visible
    if doc.get("schemaVersion") != "1.0.0":
        issues.append("schemaVersion must be 1.0.0")
    if doc.get("briefMode") != "e2e_direct_p1_p2":
        issues.append("briefMode must be e2e_direct_p1_p2")
    for term in OLD_CATEGORY_TERMS:
        if term in combined:
            issues.append(f"old category term leaked: {term}")
    for forbidden in ("变量值", "正式机会 1", "链接变量表"):
        if forbidden in combined:
            issues.append(f"forbidden visible wording leaked: {forbidden}")
    for forbidden in ("sourceRef", "handoffId", "gapId"):
        if forbidden in visible:
            issues.append(f"forbidden visible wording leaked: {forbidden}")
    if GENERIC_MARKET_TREND_WORDING in combined:
        issues.append("generic market trend wording leaked")
    trend_cards = [as_dict(item) for item in as_list(doc.get("marketTrendBrief"))]
    if not trend_cards:
        issues.append("marketTrendBrief missing")
    trend_classes = {as_text(card.get("sourceClass")) for card in trend_cards if as_text(card.get("sourceClass"))}
    for source_class in sorted(TREND_SOURCE_CLASSES - trend_classes):
        issues.append(f"marketTrendBrief missing source class: {source_class}")
    for card in trend_cards:
        source_class = as_text(card.get("sourceClass"))
        if not source_class:
            issues.append("marketTrendBrief card missing sourceClass")
        if not as_text(card.get("title")):
            issues.append(f"marketTrendBrief card title missing: {source_class or 'unknown'}")
        if not as_text(card.get("summary")):
            issues.append(f"marketTrendBrief card summary missing: {source_class or 'unknown'}")
        status = as_text(card.get("evidenceStatus"))
        if status not in TREND_STATUSES:
            issues.append(f"marketTrendBrief card evidenceStatus invalid: {source_class or 'unknown'}")
        if not as_list(card.get("sourceRefs")) and not as_text(card.get("dataGap")):
            issues.append(f"marketTrendBrief card must include sourceRefs or dataGap: {source_class or 'unknown'}")
    groups = as_dict(doc.get("opportunityGroups"))
    validated = as_list(groups.get("validatedOpportunities"))
    candidates = as_list(groups.get("candidateOpportunities"))
    if not validated and not candidates:
        issues.append("opportunityGroups must contain validatedOpportunities or candidateOpportunities")
    if not as_list(doc.get("actionCards")):
        issues.append("actionCards missing")
    has_opportunity_section = "正式机会" in md or "待补证机会候选" in md
    if not has_opportunity_section or "动作卡系列" not in md:
        issues.append("markdown missing opportunity/action sections")
    action_text = json.dumps(doc.get("actionCards"), ensure_ascii=False)
    if "链接分流测试" in action_text:
        for text in ("裂变依据", "做法", "词", "价", "图", "人", "场", "性"):
            if text not in action_text:
                issues.append(f"link fission section missing: {text}")
    for card in as_list(doc.get("actionCards")):
        item = as_dict(card)
        if item.get("actionReadiness") not in {"action_ready", "proof_ready"}:
            issues.append(f"unready action leaked: {item.get('actionId')}")
        if not as_list(item.get("dataRequirements")):
            issues.append(f"action dataRequirements missing: {item.get('actionId')}")
        if not item.get("validationMetric"):
            issues.append(f"action validationMetric missing: {item.get('actionId')}")
    formal_groups = [as_dict(item) for item in validated if is_formal_group(as_dict(item))]
    if formal_groups:
        formal_payload = json.dumps(
            {
                "oneLineConclusions": doc.get("oneLineConclusions"),
                "validatedOpportunities": formal_groups,
                "opportunityDetails": doc.get("opportunityDetails"),
            },
            ensure_ascii=False,
        ) + "\n" + visible
        for term in VAGUE_VISIBLE_TERMS:
            if term in formal_payload:
                issues.append(f"vague formal opportunity wording leaked: {term}")
        detail_text = json.dumps(doc.get("opportunityDetails"), ensure_ascii=False)
        for label in OPPORTUNITY_DIMENSIONS:
            if label not in detail_text:
                issues.append(f"opportunity detail missing judgment dimension: {label}")
        conclusion_text = json.dumps(doc.get("oneLineConclusions"), ensure_ascii=False)
        for label in OPPORTUNITY_DIMENSIONS:
            if label not in conclusion_text:
                issues.append(f"opportunity score contributors missing: {label}")
        for conclusion in as_list(doc.get("oneLineConclusions")):
            item = as_dict(conclusion)
            scene_definition = as_dict(item.get("sceneDefinition"))
            audience_role = as_text(scene_definition.get("audienceRole"))
            usage_context = as_text(scene_definition.get("usageContext"))
            if not any(token in audience_role for token in ("位 XHS", "作者", "典型角色", "女", "男")):
                issues.append("formal scene audience missing concrete persona evidence")
            if "搜索趋势信号" in usage_context or not any(token in usage_context for token in ("入户门", "玄关", "雨雪", "湿鞋", "泥沙")):
                issues.append("formal scene usageContext is not concrete enough")
            for row in as_list(item.get("opportunityStrengthScoreContributors")):
                score_row = as_dict(row)
                scoring_basis = as_text(score_row.get("scoringBasis") or score_row.get("text"))
                if not all(token in scoring_basis for token in ("分值：", "证据力：", "依据：", "来源：")):
                    issues.append(f"opportunity scoring basis missing business-readable evidence: {score_row.get('dimension')}")
    action_cards = [as_dict(card) for card in as_list(doc.get("actionCards"))]
    visible_action_cards = [card for card in action_cards if card.get("actionReadiness") in {"action_ready", "proof_ready"}]
    for card in visible_action_cards:
        operations = as_list(card.get("concreteOperations"))
        if not operations:
            issues.append(f"action concreteOperations missing: {card.get('actionId')}")
        if not as_list(card.get("targetProducts")) and not any("目标" in compact_payload(operation) for operation in operations):
            issues.append(f"action target product/object missing: {card.get('actionId')}")
        if as_text(card.get("actionType")) == "title_optimizer":
            operation_text = compact_payload(operations)
            for token in ("目标商品", "标题改法", "首屏改法"):
                if token not in operation_text:
                    issues.append(f"title optimizer concrete operation missing {token}: {card.get('actionId')}")
    if len(visible_action_cards) >= 3:
        rationales = [as_text(card.get("actionRationale")).strip() for card in visible_action_cards]
        compact = [compact_rationale(item) for item in rationales if item]
        if len(compact) < len(visible_action_cards) or len(set(compact)) < len(compact):
            issues.append("action rationales are not distinct enough")
        joined = "\n".join(rationales)
        action_keywords = {
            "link_fission": ["链接", "词", "价", "图", "人", "场", "性"],
            "title_optimizer": ["标题", "首屏", "搜索"],
            "content_script": ["脚本", "内容", "评论"],
        }
        for card in visible_action_cards:
            action_type = as_text(card.get("actionType"))
            if action_type in action_keywords:
                rationale = as_text(card.get("actionRationale"))
                if not any(keyword in rationale for keyword in action_keywords[action_type]):
                    issues.append(f"action rationale missing action-specific terms: {card.get('actionId')}")
        if joined.count("同一段泛化行动依据") >= 2:
            issues.append("action rationales are not distinct enough")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate E2E business brief.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    issues = validate(Path(args.artifact_root))
    if issues:
        for issue in issues:
            print(f"[error] {issue}")
        return 2
    print("ok: e2e business brief valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
