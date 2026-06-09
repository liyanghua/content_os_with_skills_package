#!/usr/bin/env python3
"""Build opportunity action directions from validated insight and metric artifacts."""

from __future__ import annotations

import argparse
import copy
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


FORBIDDEN_SCORE_KEYS = {"opportunityScore", "weightedScore", "ranking", "rankedOpportunityCards", "priority"}
STRONG_EXECUTION_WORDS = ("直接上线", "正式推广", "正式投入", "立即量产", "立即立项", "必须推进")
THREAD_PATTERN_PRIORITY = {
    "full_chain_thread": 0,
    "demand_shelf_fit": 1,
    "trend_shelf_commercialization": 2,
    "demand_trend_alignment": 3,
    "demand_visual_alignment": 4,
    "visual_shelf_consistency": 5,
    "gap_or_contradiction": 6,
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def load_optional(path: Path) -> dict[str, Any] | None:
    return load_json(path) if path.exists() else None


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def first_non_empty(*values: Any) -> str:
    for value in values:
        text = str(value or "").strip()
        if text:
            return text
    return ""


def ordered_unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        text = str(item or "").strip()
        if not text or text in seen:
            continue
        seen.add(text)
        result.append(text)
    return result


def truncate_text(value: Any, limit: int = 80) -> str:
    text = " ".join(str(value or "").split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)] + "…"


def compact_number(value: Any) -> str:
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        return str(value or "")
    if abs(number) >= 10000:
        return f"{number / 10000:.1f}万"
    if number.is_integer():
        return f"{int(number):,}"
    return f"{number:,.2f}"


def collect_keys(value: Any) -> set[str]:
    keys: set[str] = set()
    if isinstance(value, dict):
        for key, child in value.items():
            keys.add(str(key))
            keys.update(collect_keys(child))
    elif isinstance(value, list):
        for child in value:
            keys.update(collect_keys(child))
    return keys


def recursive_text(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(recursive_text(child) for child in value.values())
    if isinstance(value, list):
        return " ".join(recursive_text(child) for child in value)
    if isinstance(value, (str, int, float)):
        return str(value)
    return ""


def opportunity_terms(*values: Any) -> set[str]:
    text = recursive_text(list(values))
    return set(re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z0-9]+", text))


def taxonomy_anchors(taxonomy: dict[str, Any]) -> list[dict[str, Any]]:
    source = taxonomy.get("seedThemes")
    if not isinstance(source, list):
        source = taxonomy.get("themeAnchors")
    return [anchor for anchor in as_list(source) if isinstance(anchor, dict)]


def taxonomy_stop_terms(taxonomy: dict[str, Any]) -> set[str]:
    return {str(item).strip() for item in as_list(taxonomy.get("genericStopTerms")) if str(item).strip()}


def theme_terms_from_text(taxonomy: dict[str, Any], *values: Any) -> list[str]:
    text = recursive_text(list(values))
    terms: list[str] = []
    stop_terms = taxonomy_stop_terms(taxonomy)
    for anchor in taxonomy_anchors(taxonomy):
        for term in as_list(anchor.get("terms")):
            term = str(term or "").strip()
            if term in text:
                terms.append(term)
    for token in re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z0-9]+", text):
        if token in stop_terms:
            continue
    return ordered_unique(terms)[:8]


def theme_signature(thread: dict[str, Any], taxonomy: dict[str, Any]) -> str:
    text = recursive_text(thread)
    headline = str(thread.get("headline") or "")
    best_signature = ""
    best_score = 0
    for anchor in taxonomy_anchors(taxonomy):
        terms = [str(term or "").strip() for term in as_list(anchor.get("terms")) if str(term or "").strip()]
        if not terms:
            continue
        headline_hits = sum(1 for term in terms if term in headline)
        text_hits = sum(1 for term in terms if term in text)
        score = headline_hits * 10 + text_hits
        if score > best_score:
            best_score = score
            best_signature = str(anchor.get("themeKey") or anchor.get("label") or "_".join(terms[:2]))
    if best_signature:
        return best_signature
    headline = str(thread.get("headline") or thread.get("businessMeaning") or "")
    terms = theme_terms_from_text(taxonomy, headline)
    if terms:
        return "_".join(terms[:2])
    return "general_opportunity"


def thread_priority(thread: dict[str, Any]) -> tuple[int, str]:
    pattern = str(thread.get("crossStagePattern") or "")
    return (THREAD_PATTERN_PRIORITY.get(pattern, 20), str(thread.get("threadId") or ""))


def theme_title_from_threads(threads: list[dict[str, Any]]) -> str:
    ordered = sorted(threads, key=thread_priority)
    for thread in ordered:
        headline = str(thread.get("headline") or "").strip()
        if headline:
            return truncate_text(headline, 48)
    return "机会验证主题"


def theme_meaning_from_threads(threads: list[dict[str, Any]]) -> str:
    ordered = sorted(threads, key=thread_priority)
    for thread in ordered:
        meaning = str(thread.get("businessMeaning") or "").strip()
        if meaning:
            return meaning
    return "该主题具备进入低成本验证的证据链。"


def evidence_refs(report: dict[str, Any]) -> list[str]:
    refs: list[str] = []
    summary = report.get("coreSynthesis", {}).get("coreSummary", {})
    refs.extend(str(item) for item in as_list(summary.get("supportingEvidenceIds")))
    for viewpoint in as_list(report.get("coreSynthesis", {}).get("coreViewpoints")):
        if isinstance(viewpoint, dict):
            refs.extend(str(item) for item in as_list(viewpoint.get("supportingEvidenceIds")))
    for thread in as_list(report.get("insightThreads")):
        if isinstance(thread, dict):
            refs.extend(str(item) for item in as_list(thread.get("supportingEvidenceIds")))
    return ordered_unique(refs)


def source_threads(report: dict[str, Any]) -> list[str]:
    refs: list[str] = []
    summary = report.get("coreSynthesis", {}).get("coreSummary", {})
    refs.extend(str(item) for item in as_list(summary.get("sourceThreadIds")))
    for viewpoint in as_list(report.get("coreSynthesis", {}).get("coreViewpoints")):
        if isinstance(viewpoint, dict):
            refs.extend(str(item) for item in as_list(viewpoint.get("sourceThreadIds")))
    for thread in as_list(report.get("insightThreads")):
        if isinstance(thread, dict):
            refs.append(str(thread.get("threadId") or ""))
    return ordered_unique(refs)


def build_opportunity_themes(
    *,
    report: dict[str, Any],
    evidence_pack: dict[str, Any],
    metric_matrix: dict[str, Any],
    resolved: dict[str, Any],
) -> list[dict[str, Any]]:
    threads = [thread for thread in as_list(report.get("insightThreads")) if isinstance(thread, dict)]
    taxonomy = resolved.get("opportunityThemeTaxonomy") if isinstance(resolved.get("opportunityThemeTaxonomy"), dict) else {}
    policy = resolved.get("themeClusteringPolicy") if isinstance(resolved.get("themeClusteringPolicy"), dict) else {}
    fallback_mode = str(policy.get("fallbackMode") or taxonomy.get("defaultThemeFallback") or "merge_to_primary")
    if not threads:
        title, meaning = primary_opportunity_text(report)
        terms = theme_terms_from_text(taxonomy, report, metric_matrix)
        refs = matching_evidence_refs(evidence_refs(report), evidence_pack, set(terms) or opportunity_terms(report, metric_matrix))
        return [
            {
                "themeId": "theme_001",
                "themeKey": "primary",
                "title": truncate_text(title, 48),
                "businessMeaning": meaning,
                "linkedInsightThreadIds": source_threads(report),
                "sourceEvidenceRefs": refs,
                "sourceMetricRefs": metric_refs(metric_matrix),
                "keyTerms": terms,
                "crossStagePatterns": [],
            }
        ]

    if not taxonomy_anchors(taxonomy) or fallback_mode == "merge_to_primary_without_taxonomy":
        title, meaning = primary_opportunity_text(report)
        refs = ordered_unique(
            [
                str(ref)
                for thread in threads
                for ref in as_list(thread.get("supportingEvidenceIds"))
                if str(ref).strip()
            ]
        )
        return [
            {
                "themeId": "theme_001",
                "themeKey": "primary",
                "title": truncate_text(title, 48),
                "businessMeaning": meaning or theme_meaning_from_threads(threads),
                "linkedInsightThreadIds": ordered_unique([str(thread.get("threadId") or "") for thread in threads]),
                "sourceEvidenceRefs": refs[:12],
                "sourceMetricRefs": metric_refs(metric_matrix),
                "keyTerms": [],
                "crossStagePatterns": ordered_unique([str(thread.get("crossStagePattern") or "") for thread in threads]),
            }
        ]

    grouped: dict[str, list[dict[str, Any]]] = {}
    for thread in sorted(threads, key=thread_priority):
        grouped.setdefault(theme_signature(thread, taxonomy), []).append(thread)
    if len(grouped) > 1 and "general_opportunity" in grouped:
        target = next((key for key in grouped if key != "general_opportunity"), "")
        if target:
            grouped[target].extend(grouped.pop("general_opportunity"))

    themes: list[dict[str, Any]] = []
    for index, (signature, group) in enumerate(grouped.items(), start=1):
        terms = theme_terms_from_text(taxonomy, group)
        refs = ordered_unique(
            [
                str(ref)
                for thread in group
                for ref in as_list(thread.get("supportingEvidenceIds"))
                if str(ref).strip()
            ]
        )
        if not refs:
            refs = matching_evidence_refs(evidence_refs(report), evidence_pack, set(terms))[:8]
        themes.append(
            {
                "themeId": f"theme_{index:03d}",
                "themeKey": signature,
                "title": theme_title_from_threads(group),
                "businessMeaning": theme_meaning_from_threads(group),
                "linkedInsightThreadIds": ordered_unique([str(thread.get("threadId") or "") for thread in group]),
                "sourceEvidenceRefs": refs[:12],
                "sourceMetricRefs": metric_refs(metric_matrix),
                "keyTerms": terms,
                "crossStagePatterns": ordered_unique([str(thread.get("crossStagePattern") or "") for thread in group]),
            }
        )
    return themes


def evidence_index(evidence_pack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(block.get("evidenceId")): block
        for block in as_list(evidence_pack.get("evidenceBlocks"))
        if isinstance(block, dict) and block.get("evidenceId")
    }


def matching_evidence_refs(refs: list[str], evidence_pack: dict[str, Any], terms: set[str]) -> list[str]:
    index = evidence_index(evidence_pack)
    if not terms:
        return refs[:8]
    matched: list[str] = []
    for ref in refs:
        block = index.get(ref)
        if not block:
            continue
        text = recursive_text(block)
        if any(term in text for term in terms):
            matched.append(ref)
    return ordered_unique(matched or refs)[:12]


def own_goods_from_metric_matrix(metric_matrix: dict[str, Any]) -> list[dict[str, Any]]:
    goods: list[dict[str, Any]] = []
    for item in as_list(metric_matrix.get("ownProductPerformance", {}).get("topGoods")):
        if not isinstance(item, dict):
            continue
        goods.append(
            {
                "goodsId": str(item.get("goodsId") or ""),
                "goodsName": str(item.get("goodsName") or item.get("name") or ""),
                "realAmount": item.get("realAmount", 0),
                "visitors": item.get("visitors", 0),
                "realBuyers": item.get("realBuyers", 0),
                "source": "metric_matrix.ownProductPerformance.topGoods",
            }
        )
    market = metric_matrix.get("marketCompetition", {}).get("ownMarketPerformance", {})
    for item in as_list(market.get("topRevenueGoods")) + as_list(market.get("topGrowthGoods")):
        if not isinstance(item, dict):
            continue
        goods.append(
            {
                "goodsId": str(item.get("goodsId") or ""),
                "goodsName": str(item.get("goodsName") or ""),
                "realAmount": item.get("salesRevenue", 0),
                "visitors": "",
                "realBuyers": "",
                "source": "metric_matrix.marketCompetition.ownMarketPerformance",
            }
        )
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for item in goods:
        key = item.get("goodsId") or item.get("goodsName")
        if not key or key in seen:
            continue
        seen.add(str(key))
        unique.append(item)
    return unique


def matching_own_goods(metric_matrix: dict[str, Any], terms: set[str]) -> list[dict[str, Any]]:
    goods = own_goods_from_metric_matrix(metric_matrix)
    if not terms:
        return goods[:3]
    matched = [item for item in goods if any(term in item.get("goodsName", "") for term in terms)]
    return (matched or goods)[:3]


def metric_refs(metric_matrix: dict[str, Any], *, include_own: bool = True) -> list[str]:
    refs = ["metrics/metric_matrix.json"]
    own_source = metric_matrix.get("ownProductPerformance", {}).get("metrics", [])
    for metric in as_list(own_source):
        if isinstance(metric, dict):
            refs.extend(str(item) for item in as_list(metric.get("sourceRefs")))
    if not include_own:
        return refs[:1]
    return ordered_unique(refs)[:8]


def primary_opportunity_text(report: dict[str, Any]) -> tuple[str, str]:
    summary = report.get("coreSynthesis", {}).get("coreSummary", {})
    title = first_non_empty(summary.get("oneLineInsight"), report.get("taskId"), "机会方向")
    meaning = first_non_empty(summary.get("businessMeaning"), recursive_text(report.get("coreSynthesis", {}).get("coreViewpoints", [])[:1]))
    return title, meaning


def has_enterprise_enhancement(artifact_root: Path) -> bool:
    for rel in (
        "strategy/enterprise_capability_profile.json",
        "strategy/enterprise_constraint_profile.json",
        "strategy/enterprise_evidence_pack.json",
        "strategy/enterprise_opportunity_strategy.json",
    ):
        if (artifact_root / rel).exists():
            return True
    return False


def resolved_overlay_status(resolved: dict[str, Any], metric_matrix: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    policy = resolved.get("clientOpportunityPolicy")
    policy_available = isinstance(policy, dict) and bool(policy)
    status = resolved.get("enterpriseDataStatus")
    if isinstance(status, dict):
        enterprise_data = dict(status)
    else:
        own_summary = metric_matrix.get("ownProductPerformance", {}).get("summary", {})
        available = bool(float(own_summary.get("ownGoodsCount") or 0))
        enterprise_data = {
            "available": available,
            "status": "available" if available else "missing_or_unavailable",
            "source": "metric_matrix.ownProductPerformance" if available else None,
            "availableRefs": ["metrics/metric_matrix.json"] if available else [],
        }
    enterprise_available = bool(enterprise_data.get("available"))
    overlay_status = {
        "policyAvailable": policy_available,
        "enterpriseDataAvailable": enterprise_available,
        "clientOverlayAvailable": policy_available or enterprise_available,
    }
    raw_status = resolved.get("clientOverlayStatus")
    if isinstance(raw_status, dict):
        overlay_status.update(
            {
                "policyAvailable": bool(raw_status.get("policyAvailable", overlay_status["policyAvailable"])),
                "enterpriseDataAvailable": bool(raw_status.get("enterpriseDataAvailable", overlay_status["enterpriseDataAvailable"])),
            }
        )
        overlay_status["clientOverlayAvailable"] = (
            overlay_status["policyAvailable"] or overlay_status["enterpriseDataAvailable"]
        )
    return overlay_status, enterprise_data


def client_policy_actions(
    *,
    client_policy: dict[str, Any],
    has_own_fit: bool,
    threads: list[str],
    metrics: list[str],
    refs: list[str],
    opportunity_name: str,
) -> list[dict[str, Any]]:
    if not client_policy:
        return []
    actions: list[dict[str, Any]] = []
    for idx, rule in enumerate(as_list(client_policy.get("policyRules")), start=1):
        if not isinstance(rule, dict):
            continue
        recommended = str(rule.get("recommendedActionType") or "").strip()
        trigger = first_non_empty(rule.get("trigger"), "客户策略建议先低成本验证")
        if recommended == "modify_existing_product" and not has_own_fit:
            recommended = "new_product_validation"
        if recommended == "new_product_validation" and has_own_fit and "现有" in trigger:
            recommended = "modify_existing_product"
        if recommended not in {"modify_existing_product", "new_product_validation", "link_fission_test", "content_validation"}:
            recommended = "content_validation"
        actions.append(
            {
                "actionId": f"client_policy_{idx:03d}",
                "actionType": "clientPolicyMatchedAction",
                "productDecisionType": recommended,
                "clientPolicyMatched": True,
                "clientPolicyRuleRefs": [str(rule.get("ruleId") or f"rule_{idx}")],
                "clientPolicySourceRefs": [str(item) for item in as_list(rule.get("sourceRefs"))],
                "sourceInsightThreadIds": threads[:3],
                "sourceMetricRefs": metrics[:3],
                "sourceEvidenceRefs": refs[:6],
                "businessRationale": f"客户策略命中：{trigger}",
                "executionSteps": [
                    f"围绕“{opportunity_name}”按客户打法做低成本验证。",
                    "保留通用品类机会判断，不把客户打法当作行业必然结论。",
                ],
                "validationMetric": "客户策略动作的点击、咨询、收藏转化和成交验证指标",
                "validationWindow": "7-14天",
                "assumptionLevel": "client_policy_overlay",
                "riskAndGap": ["客户策略只作为叠加判断，不影响通用机会成立与否。"],
            }
        )
    return actions[:3]


def action(
    *,
    action_id: str,
    action_type: str,
    threads: list[str],
    metrics: list[str],
    evidence: list[str],
    own_refs: list[dict[str, Any]] | None,
    rationale: str,
    steps: list[str],
    validation_metric: str,
    validation_window: str = "7-14天",
    assumption_level: str = "ka_default",
    risk_and_gap: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "actionId": action_id,
        "actionType": action_type,
        "sourceInsightThreadIds": threads,
        "sourceMetricRefs": metrics,
        "sourceEvidenceRefs": evidence,
        "linkedOwnProductRefs": own_refs or [],
        "businessRationale": rationale,
        "executionSteps": steps,
        "validationMetric": validation_metric,
        "validationWindow": validation_window,
        "assumptionLevel": assumption_level,
        "riskAndGap": risk_and_gap or [],
    }


def phrase_from_terms(terms: set[str], fallback: str) -> str:
    selected = ordered_unique([str(term) for term in terms if str(term).strip()])[:4]
    return "、".join(selected) if selected else fallback


def retarget_action(
    source: dict[str, Any],
    *,
    action_id: str,
    theme: dict[str, Any],
    opportunity_name: str,
) -> dict[str, Any]:
    item = copy.deepcopy(source)
    item["actionId"] = action_id
    item["sourceInsightThreadIds"] = theme.get("linkedInsightThreadIds", [])
    item["sourceEvidenceRefs"] = theme.get("sourceEvidenceRefs", [])
    item["sourceMetricRefs"] = theme.get("sourceMetricRefs", [])
    rationale = str(item.get("businessRationale") or "")
    if rationale:
        item["businessRationale"] = rationale
    steps = []
    for step in as_list(item.get("executionSteps")):
        steps.append(str(step))
    item["executionSteps"] = steps
    return item


def action_paths_for_theme(
    *,
    theme: dict[str, Any],
    action_mix: dict[str, list[dict[str, Any]]],
    client_actions: list[dict[str, Any]],
    has_own_fit: bool,
) -> dict[str, Any]:
    opportunity_name = truncate_text(theme.get("title"), 36)
    suffix = str(theme.get("themeId") or "theme").replace("theme_", "")
    paths = {
        "ownProductOptimizationActions": [],
        "newProductActions": [],
        "contentMarketingActions": [],
        "shelfRepairActions": [],
        "clientPolicyMatchedActions": [],
        "doNotDoYet": [],
    }
    if has_own_fit and action_mix.get("ownProductOptimizationActions"):
        paths["ownProductOptimizationActions"].append(
            retarget_action(
                action_mix["ownProductOptimizationActions"][0],
                action_id=f"own_product_opt_{suffix}",
                theme=theme,
                opportunity_name=opportunity_name,
            )
        )
    elif action_mix.get("newProductActions"):
        paths["newProductActions"].append(
            retarget_action(
                action_mix["newProductActions"][0],
                action_id=f"new_product_{suffix}",
                theme=theme,
                opportunity_name=opportunity_name,
            )
        )
    if action_mix.get("contentMarketingActions"):
        paths["contentMarketingActions"].append(
            retarget_action(
                action_mix["contentMarketingActions"][0],
                action_id=f"content_marketing_{suffix}",
                theme=theme,
                opportunity_name=opportunity_name,
            )
        )
    if has_own_fit and action_mix.get("shelfRepairActions"):
        paths["shelfRepairActions"].append(
            retarget_action(
                action_mix["shelfRepairActions"][0],
                action_id=f"shelf_repair_{suffix}",
                theme=theme,
                opportunity_name=opportunity_name,
            )
        )
    if action_mix.get("doNotDoYet"):
        paths["doNotDoYet"].append(
            retarget_action(
                action_mix["doNotDoYet"][0],
                action_id=f"do_not_do_{suffix}",
                theme=theme,
                opportunity_name=opportunity_name,
            )
        )
    for idx, client_action in enumerate(client_actions, start=1):
        paths["clientPolicyMatchedActions"].append(
            retarget_action(
                client_action,
                action_id=f"client_policy_{suffix}_{idx:03d}",
                theme=theme,
                opportunity_name=opportunity_name,
            )
        )
    order: list[str] = []
    if paths["ownProductOptimizationActions"]:
        order.append("modify_existing_product")
    if paths["newProductActions"]:
        order.append("new_product_validation")
    if paths["contentMarketingActions"]:
        order.append("content_validation")
    if paths["shelfRepairActions"]:
        order.append("shelf_repair")
    for action in paths["clientPolicyMatchedActions"]:
        path = str(action.get("productDecisionType") or "")
        if path:
            order.append(path)
    order = ordered_unique(order) or ["observe"]
    return {
        **paths,
        "recommendedPathOrder": order,
        "primaryActionPath": order[0],
    }


def build_opportunity_directions(*, artifact_root: Path) -> dict[str, Any]:
    insight_path = artifact_root / "insight/insight_report.json"
    metric_path = artifact_root / "metrics/metric_matrix.json"
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    evidence_path = artifact_root / "evidence/evidence_pack.json"
    missing = [str(path.relative_to(artifact_root)) for path in (insight_path, metric_path, resolved_path, evidence_path) if not path.exists()]
    if missing:
        raise FileNotFoundError(f"missing required opportunity translation input: {', '.join(missing)}")

    report = load_json(insight_path)
    metric_matrix = load_json(metric_path)
    resolved = load_json(resolved_path)
    evidence_pack = load_json(evidence_path)
    enterprise_enhanced = has_enterprise_enhancement(artifact_root)

    title, meaning = primary_opportunity_text(report)
    taxonomy = resolved.get("opportunityThemeTaxonomy") if isinstance(resolved.get("opportunityThemeTaxonomy"), dict) else {}
    terms = set(theme_terms_from_text(taxonomy, report, metric_matrix)) or opportunity_terms(report, metric_matrix)
    term_phrase = phrase_from_terms(terms, title)
    threads = source_threads(report)
    refs = matching_evidence_refs(evidence_refs(report), evidence_pack, terms)
    metrics = metric_refs(metric_matrix)
    own_matches = matching_own_goods(metric_matrix, terms)
    own_summary = metric_matrix.get("ownProductPerformance", {}).get("summary", {})
    own_goods_count = int(float(own_summary.get("ownGoodsCount") or 0))
    has_own_fit = bool(own_matches and own_goods_count > 0)
    insight_quality = report.get("qualityEval", {}).get("overallPass") is True
    metric_quality = metric_matrix.get("qualityEval", {}).get("overallPass") is True
    overlay_status, enterprise_data_status = resolved_overlay_status(resolved, metric_matrix)
    client_policy = resolved.get("clientOpportunityPolicy") if isinstance(resolved.get("clientOpportunityPolicy"), dict) else {}
    themes = build_opportunity_themes(report=report, evidence_pack=evidence_pack, metric_matrix=metric_matrix, resolved=resolved)

    warnings: list[str] = []
    issues: list[str] = []
    if not insight_quality:
        warnings.append("insight report quality is not fully passed; only validation actions are allowed")
    if not metric_quality:
        warnings.append("metric matrix quality is not fully passed; metric-backed actions need review")
    if resolved.get("fallbackFlags", {}).get("enterpriseStrategyMissing"):
        warnings.append("缺少企业机会策略，使用 KA 默认验证假设，不输出强执行结论。")
    if not overlay_status["policyAvailable"]:
        warnings.append("未提供客户策略，当前仅生成通用品类机会动作。")
    if not overlay_status["enterpriseDataAvailable"]:
        warnings.append("未提供可用企业自有数据，暂不判断该企业承接能力。")

    mode = "enterprise_evidence_enhanced" if enterprise_enhanced else "ka_default_validation"
    assumption = "enterprise_evidence" if enterprise_enhanced else "ka_default"
    execution_assumptions = [
        "KA 品牌默认具备基础商品、内容、货架和运营协同能力，可支持低成本验证。",
        "该默认能力不能替代具体 SKU、素材、价格带和历史实验数据，不能直接升级为正式上线动作。",
    ]
    enterprise_gaps = [
        "缺少企业机会策略，动作保持验证导向。",
        "缺少企业能力画像，无法证明具体团队、素材和供应链能力。",
    ]
    if enterprise_enhanced:
        execution_assumptions = ["已发现企业能力或策略增强输入，可在引用对应证据时生成更具体动作。"]
        enterprise_gaps = ["仍需在正式执行前复核 SKU、素材、价格带、供应链和合规约束。"]

    action_mix = {
        "ownProductOptimizationActions": [],
        "newProductActions": [],
        "contentMarketingActions": [],
        "shelfRepairActions": [],
        "capabilityBuildActions": [],
        "doNotDoYet": [],
    }

    opportunity_name = truncate_text(title, 36)
    if has_own_fit:
        primary_goods = own_matches[0]
        action_mix["ownProductOptimizationActions"].append(
            action(
                action_id="own_product_opt_001",
                action_type="ownProductOptimizationAction",
                threads=threads[:3],
                metrics=metrics,
                evidence=refs[:8],
                own_refs=own_matches,
                rationale=(
                    f"现有自有商品已覆盖“{opportunity_name}”相关词，且自有商品指标显示有成交基础；"
                    "优先用现有商品做低成本优化验证，而不是直接开新品。"
                ),
                steps=[
                    f"围绕“{primary_goods.get('goodsName')}”重写首屏卖点，突出“{term_phrase}”对应的用户利益。",
                    f"补一组主图/短视频封面，明确展示“{term_phrase}”的前后对比或使用证明。",
                    f"在标题和详情页增加“{term_phrase}”等关键词承接。",
                    "补充评价/问大家/买家秀证明，优先回答用户对效果、稳定性、舒适度或材质的顾虑。",
                    "保留当前价格带，先用素材与表达修复验证转化，不先做大幅改价。",
                ],
                validation_metric="商品点击率、搜索访客、加购率、成交转化率、退款率",
                assumption_level=assumption,
                risk_and_gap=["当前动作基于 KA 默认验证能力；正式放量前仍需企业素材和客服/评价证明。"],
            )
        )
        action_mix["shelfRepairActions"].append(
            action(
                action_id="shelf_repair_001",
                action_type="shelfRepairAction",
                threads=threads[:3],
                metrics=metrics,
                evidence=refs[:8],
                own_refs=own_matches[:2],
                rationale="洞察显示货架承接方向成立，但自有商品仍需要把视觉承诺转成可审核的货架证明。",
                steps=[
                    f"主图增加“{term_phrase}”相关的近景细节、使用场景和前后对比。",
                    f"详情页拆出“{term_phrase}”对应的证明模块。",
                    "将评价证明按核心顾虑和购买理由分组沉淀。",
                    f"链接结构上单独承接“{term_phrase}”相关词，避免与泛品类词混在一起。",
                ],
                validation_metric="主图点击率、详情停留、咨询率、转化率、评价关键词命中率",
                assumption_level=assumption,
                risk_and_gap=["缺少真实近景证明时，不要把视觉承诺写成确定效果。"],
            )
        )
    else:
        action_mix["newProductActions"].append(
            action(
                action_id="new_product_001",
                action_type="newProductAction",
                threads=threads[:3],
                metrics=metrics[:3],
                evidence=refs[:8],
                own_refs=[],
                rationale=(
                    f"“{opportunity_name}”具备需求/趋势信号，但本轮未发现可用于企业适配判断的自有商品数据；"
                    "建议以新品验证或新 SKU 假设推进，先停留在小样/概念验证阶段。"
                ),
                steps=[
                    f"定义一款“{opportunity_name}”新 SKU 假设，核心卖点围绕“{term_phrase}”并要求可证明。",
                    "先做商品概念页或测试链接，暂不进入批量生产。",
                    "建议价格带先对齐市场主流区间，再根据材质、功能或证明资产验证溢价空间。",
                    "差异化优先从材质、结构、场景、证明资产和用户顾虑解决中选择。",
                ],
                validation_metric="预约/收藏/咨询、内容评论购买意图、测试链接点击率",
                assumption_level=assumption,
                risk_and_gap=["新品方向仍是验证假设，需要 SKU 成本、供应链和素材能力进一步确认。"],
            )
        )
        action_mix["capabilityBuildActions"].append(
            action(
                action_id="capability_build_001",
                action_type="capabilityBuildAction",
                threads=threads[:3],
                metrics=metrics[:3],
                evidence=refs[:6],
                own_refs=[],
                rationale="缺少可用自有商品与能力证据时，先补齐商品、素材和货架证明资料，再判断该企业是否适合开发新品。",
                steps=[
                    "补采自有商品目录与 SKU 能力，确认是否已有可轻改商品。",
                    f"补采主图、短视频、详情页素材能力，确认能否证明“{term_phrase}”。",
                    "补采价格带和供应链约束，确认是否能覆盖主流价格带。",
                ],
                validation_metric="能力缺口清单完成度、可验证 SKU 数、可用证明素材数",
                assumption_level=assumption,
                risk_and_gap=["缺企业能力证据时，不输出企业可直接承接结论。"],
            )
        )

    action_mix["contentMarketingActions"].append(
        action(
            action_id="content_marketing_001",
            action_type="contentMarketingAction",
            threads=threads[:3],
            metrics=metrics[:3],
            evidence=refs[:8],
            own_refs=own_matches[:1] if has_own_fit else [],
            rationale="该方向有内容互动和视觉承诺信号，适合先用内容验证用户语言和卖点表达。",
            steps=[
                f"做 3 条内容脚本：围绕“{term_phrase}”分别测试前后对比、近景证明和真实使用场景。",
                "评论区引导用户反馈最在意的是自然度、遮盖力、闷热感还是稳定性。",
                "用同一视觉素材测试不同标题钩子，区分内容热度和真实购买意图。",
                "只把评论购买意图、咨询和测试链接点击作为需求验证，不把点赞收藏直接当需求。",
            ],
            validation_metric="评论购买意图、咨询量、测试链接点击率、收藏转咨询比例",
            assumption_level=assumption,
            risk_and_gap=["视觉和互动只能支持内容验证，不能单独证明真实需求。"],
        )
    )

    action_mix["doNotDoYet"].append(
        action(
            action_id="do_not_do_001",
            action_type="doNotDoYet",
            threads=threads[:3],
            metrics=metrics[:3],
            evidence=refs[:6],
            own_refs=own_matches[:1] if has_own_fit else [],
            rationale="证据链支持进入机会验证，但还不足以跳过验证直接进入正式执行。",
            steps=[
                "不建议直接大规模投放。",
                "不建议仅凭视觉内容热度开新品量产。",
                f"不建议在缺少近景证明和评价证明时放大“{term_phrase}”等强承诺表达。",
            ],
            validation_metric="完成需求、货架、素材和企业能力复核后再进入评分 gate",
            validation_window="验证完成前",
            assumption_level=assumption,
            risk_and_gap=report.get("coreSynthesis", {}).get("riskAndGapSummary", {}).get("gaps", [])[:3]
            + report.get("coreSynthesis", {}).get("riskAndGapSummary", {}).get("risks", [])[:3],
        )
    )

    generic_track = {
        "genericProductActions": action_mix["newProductActions"] or action_mix["ownProductOptimizationActions"][:1],
        "genericContentActions": action_mix["contentMarketingActions"],
        "genericShelfActions": action_mix["shelfRepairActions"],
        "genericValidationActions": action_mix["doNotDoYet"],
    }
    matched_client_actions = client_policy_actions(
        client_policy=client_policy,
        has_own_fit=has_own_fit,
        threads=threads,
        metrics=metrics,
        refs=refs,
        opportunity_name=opportunity_name,
    )
    for theme in themes:
        theme_paths = action_paths_for_theme(
            theme=theme,
            action_mix=action_mix,
            client_actions=matched_client_actions,
            has_own_fit=has_own_fit,
        )
        theme["actionPaths"] = {
            key: value
            for key, value in theme_paths.items()
            if key
            in {
                "ownProductOptimizationActions",
                "newProductActions",
                "contentMarketingActions",
                "shelfRepairActions",
                "clientPolicyMatchedActions",
                "doNotDoYet",
            }
        }
        theme["recommendedPathOrder"] = theme_paths["recommendedPathOrder"]
        theme["primaryActionPath"] = theme_paths["primaryActionPath"]
    client_overlay_track = {
        "clientPolicyMatchedActions": matched_client_actions,
        "clientSpecificContentValidationActions": [
            action for action in matched_client_actions if action.get("productDecisionType") in {"content_validation", "link_fission_test"}
        ],
        "ownProductOptimizationActions": action_mix["ownProductOptimizationActions"] if overlay_status["enterpriseDataAvailable"] else [],
    }

    if collect_keys({"mix": action_mix}) & FORBIDDEN_SCORE_KEYS:
        issues.append("opportunity translation must not emit score/ranking/priority keys")

    all_actions = [item for group in action_mix.values() for item in as_list(group)]
    if not all_actions:
        issues.append("no opportunity action generated")

    quality = {
        "overallPass": not issues,
        "score": 100 if not issues else max(0, 100 - len(issues) * 25),
        "issues": issues,
        "warnings": warnings,
    }
    result = {
        "taskId": artifact_root.name,
        "skillName": "opportunity-translation",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "insightReportRef": "insight/insight_report.json",
            "metricMatrixRef": "metrics/metric_matrix.json",
            "resolvedParameterPackRef": "strategy/resolved_parameter_pack.json",
            "evidencePackRef": "evidence/evidence_pack.json",
            "enterpriseCapabilityProfileRef": "strategy/enterprise_capability_profile.json"
            if (artifact_root / "strategy/enterprise_capability_profile.json").exists()
            else None,
            "enterpriseConstraintProfileRef": "strategy/enterprise_constraint_profile.json"
            if (artifact_root / "strategy/enterprise_constraint_profile.json").exists()
            else None,
            "enterpriseEvidencePackRef": "strategy/enterprise_evidence_pack.json"
            if (artifact_root / "strategy/enterprise_evidence_pack.json").exists()
            else None,
            "enterpriseOpportunityStrategyRef": "strategy/enterprise_opportunity_strategy.json"
            if (artifact_root / "strategy/enterprise_opportunity_strategy.json").exists()
            else None,
        },
        "preflight": {"status": "failed" if issues else ("warning" if warnings else "passed"), "issues": issues, "warnings": warnings},
        "enterpriseActionMode": mode,
        "clientOverlayStatus": overlay_status,
        "enterpriseDataStatus": enterprise_data_status,
        "executionAssumptions": execution_assumptions,
        "enterpriseGaps": enterprise_gaps,
        "recommendedValidationMode": "own_product_optimization_probe" if has_own_fit else "new_product_content_probe",
        "sourceInsightThreadIds": threads,
        "sourceEvidenceRefs": refs,
        "opportunityThemes": themes,
        "genericTrack": generic_track,
        "clientOverlayTrack": client_overlay_track,
        "opportunityActionMix": action_mix,
        "qualityEval": quality,
    }
    output_dir = artifact_root / "reasoning"
    write_json(output_dir / "opportunity_directions.json", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Build opportunity action directions.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    try:
        directions = build_opportunity_directions(artifact_root=args.artifact_root)
    except Exception as exc:
        print(f"ISSUE: {exc}")
        return 1
    print(f"opportunity directions generated: {args.artifact_root / 'reasoning/opportunity_directions.json'}")
    print(f"qualityPass={directions['qualityEval']['overallPass']} mode={directions['enterpriseActionMode']}")
    return 0 if directions["qualityEval"]["overallPass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
