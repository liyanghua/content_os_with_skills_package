#!/usr/bin/env python3
"""Build business-ready opportunity action cards from translated directions."""

from __future__ import annotations

import argparse
import html
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


FORBIDDEN_SCORE_KEYS = {"opportunityScore", "weightedScore", "ranking", "rankedOpportunityCards", "priority"}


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


def first_non_empty(*values: Any) -> str:
    for value in values:
        text = str(value or "").strip()
        if text:
            return text
    return ""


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


def assert_per_card_thread_isolation(cards: list[dict[str, Any]], issues: list[str]) -> None:
    """When N>=2 opportunity cards exist, sourceInsightThreadIds must form
    pairwise-disjoint subsets so no thread is double-claimed across themes."""
    if len(cards) < 2:
        return
    seen: dict[str, str] = {}
    for card in cards:
        oid = str(card.get("opportunityId") or "")
        trace = card.get("traceRefs") if isinstance(card.get("traceRefs"), dict) else {}
        threads = [str(t) for t in as_list(trace.get("sourceInsightThreadIds")) if str(t).strip()]
        if not threads:
            issues.append(f"{oid}: missing source insight threads")
            continue
        for thread_id in threads:
            owner = seen.get(thread_id)
            if owner and owner != oid:
                issues.append(
                    f"insight thread '{thread_id}' claimed by both {owner} and {oid}"
                )
            else:
                seen[thread_id] = oid


def escape(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def action_display(action: dict[str, Any]) -> dict[str, Any]:
    own_goods = []
    for item in as_list(action.get("linkedOwnProductRefs")):
        if not isinstance(item, dict):
            continue
        own_goods.append(
            {
                "goodsName": str(item.get("goodsName") or ""),
                "performanceHint": first_non_empty(
                    f"成交金额 ¥{item.get('realAmount')}" if item.get("realAmount") not in (None, "") else "",
                    "已有关联自有商品",
                ),
            }
        )
    return {
        "title": str(action.get("businessRationale") or ""),
        "steps": [str(item) for item in as_list(action.get("executionSteps")) if str(item).strip()],
        "validationMetric": str(action.get("validationMetric") or ""),
        "validationWindow": str(action.get("validationWindow") or ""),
        "linkedOwnProducts": own_goods,
        "riskAndGap": [str(item) for item in as_list(action.get("riskAndGap")) if str(item).strip()],
    }


def section(actions: list[Any], empty_text: str) -> dict[str, Any]:
    items = [action_display(action) for action in actions if isinstance(action, dict)]
    return {"summary": first_non_empty(items[0]["title"] if items else "", empty_text), "actions": items}


def client_action_display(action: dict[str, Any]) -> dict[str, Any]:
    return {
        "productDecisionType": str(action.get("productDecisionType") or ""),
        "trigger": str(action.get("businessRationale") or "").replace("客户策略命中：", ""),
        "steps": [str(item) for item in as_list(action.get("executionSteps")) if str(item).strip()],
        "validationMetric": str(action.get("validationMetric") or ""),
    }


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


def section_from_theme(theme: dict[str, Any], key: str, empty_text: str) -> dict[str, Any]:
    paths = theme.get("actionPaths") if isinstance(theme.get("actionPaths"), dict) else {}
    return section(as_list(paths.get(key)), empty_text)


def do_not_do_from_theme(theme: dict[str, Any]) -> dict[str, Any]:
    paths = theme.get("actionPaths") if isinstance(theme.get("actionPaths"), dict) else {}
    return {
        "summary": "在证据和企业能力复核完成前，不建议跳过验证直接正式投入。",
        "items": [action_display(action) for action in as_list(paths.get("doNotDoYet")) if isinstance(action, dict)],
    }


def matched_actions_from_theme(theme: dict[str, Any], client_track: dict[str, Any]) -> list[dict[str, Any]]:
    paths = theme.get("actionPaths") if isinstance(theme.get("actionPaths"), dict) else {}
    source = as_list(paths.get("clientPolicyMatchedActions")) or as_list(client_track.get("clientPolicyMatchedActions"))
    return [client_action_display(action) for action in source if isinstance(action, dict)]


def build_opportunity_cards_from_candidates(*, artifact_root: Path) -> dict[str, Any]:
    candidate_path = artifact_root / "insight/candidate_opportunity_cards.json"
    if not candidate_path.exists():
        raise FileNotFoundError("missing candidate opportunity cards")
    candidate_doc = load_json(candidate_path)
    cards: list[dict[str, Any]] = []
    issues: list[str] = []
    for card in as_list(candidate_doc.get("candidateOpportunityCards")):
        if not isinstance(card, dict):
            continue
        action_paths = [str(path) for path in as_list(card.get("initialActionPaths")) if str(path).strip()]
        display_paths = [
            {
                "path": path,
                "label": path_label(path),
                "why": "用于低成本验证该候选机会，详细动作在 score-gate 后展开。",
                "validationMetric": "点击、咨询、收藏转化、成交和证明素材完成度",
            }
            for path in action_paths
        ]
        rendered = {
            "opportunityId": str(card.get("opportunityId") or ""),
            "themeId": str(card.get("themeId") or ""),
            "title": str(card.get("title") or card.get("oneLineOpportunity") or "候选机会验证主题"),
            "legacyTitle": str(card.get("legacyTitle") or ""),
            "themeProvenance": card.get("themeProvenance") if isinstance(card.get("themeProvenance"), dict) else {},
            "businessOpportunityThesis": card.get("businessOpportunityThesis") if isinstance(card.get("businessOpportunityThesis"), dict) else {},
            "primaryActionPath": action_paths[0] if action_paths else "observe",
            "primaryActionPathLabel": path_label(action_paths[0] if action_paths else "observe"),
            "recommendedPathOrder": action_paths,
            "recommendedPathLabels": [path_label(path) for path in action_paths],
            "displaySummary": {
                "oneLineOpportunity": str(card.get("oneLineOpportunity") or card.get("title") or ""),
                "businessMeaning": first_non_empty(
                    (card.get("businessOpportunityThesis") or {}).get("title") if isinstance(card.get("businessOpportunityThesis"), dict) else "",
                    card.get("businessMeaning"),
                ),
                "boundary": "候选机会卡用于进入评分和验证，不代表最终立项、放量或投放决策。",
            },
            "metricSupport": card.get("metricSupport") if isinstance(card.get("metricSupport"), dict) else {},
            "evidenceFactChain": card.get("evidenceChain") if isinstance(card.get("evidenceChain"), dict) else {},
            "actionPathDisplay": {"paths": display_paths},
            "riskAndDoNotDo": card.get("riskAndGapSummary") if isinstance(card.get("riskAndGapSummary"), dict) else {},
            "visualEvidenceAssets": as_list(card.get("visualEvidenceAssets")),
            "traceRefs": card.get("traceRefs") if isinstance(card.get("traceRefs"), dict) else {},
        }
        if not rendered["traceRefs"].get("sourceInsightThreadIds"):
            issues.append(f"{rendered['opportunityId']}: missing source insight threads")
        cards.append(rendered)
    assert_per_card_thread_isolation(cards, issues)
    quality = {
        "overallPass": not issues and candidate_doc.get("qualityEval", {}).get("overallPass") is True,
        "score": 100 if not issues else max(0, 100 - len(issues) * 25),
        "issues": issues,
        "warnings": as_list(candidate_doc.get("qualityEval", {}).get("warnings")),
    }
    result = {
        "taskId": artifact_root.name,
        "skillName": "opportunity-card",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json",
        },
        "preflight": {"status": "failed" if issues else "passed", "inputMode": "candidate_opportunity_cards", "issues": issues, "warnings": []},
        "opportunityCards": cards,
        "qualityEval": quality,
    }
    output_dir = artifact_root / "opportunity"
    write_json(output_dir / "opportunity_cards.json", result)
    (output_dir / "opportunity_cards.html").write_text(render_candidate_cards_html(result), encoding="utf-8")
    return result


def build_opportunity_cards(*, artifact_root: Path) -> dict[str, Any]:
    if (artifact_root / "insight/candidate_opportunity_cards.json").exists():
        return build_opportunity_cards_from_candidates(artifact_root=artifact_root)

    directions_path = artifact_root / "reasoning/opportunity_directions.json"
    report_path = artifact_root / "insight/insight_report.json"
    metric_path = artifact_root / "metrics/metric_matrix.json"
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    missing = [str(path.relative_to(artifact_root)) for path in (directions_path, report_path, metric_path, resolved_path) if not path.exists()]
    if missing:
        raise FileNotFoundError(f"missing required opportunity card input: {', '.join(missing)}")

    directions = load_json(directions_path)
    report = load_json(report_path)
    metric_matrix = load_json(metric_path)
    resolved = load_json(resolved_path)
    mix = directions.get("opportunityActionMix") if isinstance(directions.get("opportunityActionMix"), dict) else {}
    overlay_status = directions.get("clientOverlayStatus") if isinstance(directions.get("clientOverlayStatus"), dict) else {}
    if not overlay_status:
        overlay_status = resolved.get("clientOverlayStatus") if isinstance(resolved.get("clientOverlayStatus"), dict) else {}
    enterprise_data_status = directions.get("enterpriseDataStatus") if isinstance(directions.get("enterpriseDataStatus"), dict) else {}
    if not enterprise_data_status:
        enterprise_data_status = resolved.get("enterpriseDataStatus") if isinstance(resolved.get("enterpriseDataStatus"), dict) else {}
    client_track = directions.get("clientOverlayTrack") if isinstance(directions.get("clientOverlayTrack"), dict) else {}
    summary = report.get("coreSynthesis", {}).get("coreSummary", {})
    issues: list[str] = []
    warnings = [str(item) for item in as_list(directions.get("preflight", {}).get("warnings"))]
    if directions.get("qualityEval", {}).get("overallPass") is not True:
        issues.append("opportunity translation qualityEval.overallPass is not true")
    if collect_keys(directions) & FORBIDDEN_SCORE_KEYS:
        issues.append("opportunity directions must not contain score/ranking/priority keys")

    own_actions = as_list(mix.get("ownProductOptimizationActions"))
    new_actions = as_list(mix.get("newProductActions"))
    content_actions = as_list(mix.get("contentMarketingActions"))
    shelf_actions = as_list(mix.get("shelfRepairActions"))
    do_not_do_actions = as_list(mix.get("doNotDoYet"))
    source_metrics: list[str] = []
    for group in mix.values():
        for action in as_list(group):
            if isinstance(action, dict):
                source_metrics.extend(str(item) for item in as_list(action.get("sourceMetricRefs")))
    policy_available = bool(overlay_status.get("policyAvailable"))
    enterprise_data_available = bool(overlay_status.get("enterpriseDataAvailable"))
    themes = [theme for theme in as_list(directions.get("opportunityThemes")) if isinstance(theme, dict)]
    if not themes:
        themes = [
            {
                "themeId": "theme_001",
                "title": first_non_empty(summary.get("oneLineInsight"), "机会验证方向"),
                "businessMeaning": first_non_empty(summary.get("businessMeaning"), "洞察链路支持进入低成本验证。"),
                "linkedInsightThreadIds": directions.get("sourceInsightThreadIds", []),
                "sourceEvidenceRefs": directions.get("sourceEvidenceRefs", []),
                "sourceMetricRefs": list(dict.fromkeys(source_metrics)),
                "recommendedPathOrder": ["modify_existing_product" if own_actions else ("new_product_validation" if new_actions else "content_validation")],
                "primaryActionPath": "modify_existing_product" if own_actions else ("new_product_validation" if new_actions else "content_validation"),
                "actionPaths": {
                    "ownProductOptimizationActions": own_actions,
                    "newProductActions": new_actions,
                    "contentMarketingActions": content_actions,
                    "shelfRepairActions": shelf_actions,
                    "clientPolicyMatchedActions": as_list(client_track.get("clientPolicyMatchedActions")),
                    "doNotDoYet": do_not_do_actions,
                },
            }
        ]

    cards: list[dict[str, Any]] = []
    for index, theme in enumerate(themes, start=1):
        matched_actions = matched_actions_from_theme(theme, client_track)
        title = first_non_empty(theme.get("title"), summary.get("oneLineInsight"), "机会验证方向")
        meaning = first_non_empty(theme.get("businessMeaning"), summary.get("businessMeaning"), "洞察链路支持进入低成本验证。")
        path_order = [str(path) for path in as_list(theme.get("recommendedPathOrder")) if str(path).strip()]
        primary_path = first_non_empty(theme.get("primaryActionPath"), path_order[0] if path_order else "", "observe")
        cards.append(
            {
                "opportunityId": f"opportunity_{index:03d}",
                "themeId": str(theme.get("themeId") or f"theme_{index:03d}"),
                "title": title,
                "enterpriseActionMode": directions.get("enterpriseActionMode", "enterprise_unknown"),
                "primaryActionPath": primary_path,
                "primaryActionPathLabel": path_label(primary_path),
                "recommendedPathOrder": path_order,
                "recommendedPathLabels": [path_label(path) for path in path_order],
                "genericOpportunityJudgement": {
                    "status": "available",
                    "what": title,
                    "whyWorthTesting": meaning,
                    "businessBoundary": "这是通用品类机会判断，不依赖客户策略或企业自有数据。",
                },
                "clientAdaptationJudgement": {
                    "policyAvailable": policy_available,
                    "enterpriseDataAvailable": enterprise_data_available,
                    "status": "available" if policy_available or enterprise_data_available else "not_evaluated",
                    "policyMessage": "客户策略命中" if policy_available else "未提供客户策略，当前为通用品类机会判断。",
                    "enterpriseDataMessage": "已发现可用企业自有数据，可做企业适配判断。"
                    if enterprise_data_available
                    else "未提供可用企业自有数据，暂不判断该企业承接能力。",
                    "matchedActions": matched_actions,
                    "enterpriseDataStatus": enterprise_data_status.get("status", "missing_or_unavailable"),
                },
                "opportunityJudgement": {
                    "what": title,
                    "whyWorthTesting": meaning,
                    "evidenceStrength": summary.get("evidenceStrength", "unknown"),
                    "businessBoundary": "当前卡片用于机会验证，不代表正式立项、放量或最终优先级决策。",
                },
                "ownProductOptimization": section_from_theme(theme, "ownProductOptimizationActions", "现有商品承接不足，建议先做新品/内容验证。"),
                "newProductOrSku": section_from_theme(theme, "newProductActions", "当前优先优化现有商品；新品仅作为后续验证备选。"),
                "contentMarketingValidation": section_from_theme(theme, "contentMarketingActions", "暂无内容验证动作。"),
                "shelfRepair": section_from_theme(theme, "shelfRepairActions", "暂无货架修复动作，仍需复核主图、详情和评价证明。"),
                "doNotDoYet": do_not_do_from_theme(theme),
                "traceRefs": {
                    "sourceInsightThreadIds": theme.get("linkedInsightThreadIds", []),
                    "sourceEvidenceRefs": theme.get("sourceEvidenceRefs", []),
                    "sourceMetricRefs": theme.get("sourceMetricRefs", list(dict.fromkeys(source_metrics))),
                },
            }
        )
    assert_per_card_thread_isolation(cards, issues)
    quality = {
        "overallPass": not issues,
        "score": 100 if not issues else max(0, 100 - len(issues) * 25),
        "issues": issues,
        "warnings": warnings,
    }
    result = {
        "taskId": artifact_root.name,
        "skillName": "opportunity-card",
        "createdAt": now_iso(),
        "inputRefs": {
            "artifactRoot": str(artifact_root),
            "opportunityDirectionsRef": "reasoning/opportunity_directions.json",
            "insightReportRef": "insight/insight_report.json",
            "metricMatrixRef": "metrics/metric_matrix.json",
            "resolvedParameterPackRef": "strategy/resolved_parameter_pack.json",
        },
        "preflight": {"status": "failed" if issues else ("warning" if warnings else "passed"), "issues": issues, "warnings": warnings},
        "opportunityCards": cards,
        "qualityEval": quality,
    }
    output_dir = artifact_root / "opportunity"
    write_json(output_dir / "opportunity_cards.json", result)
    (output_dir / "opportunity_cards.html").write_text(render_html(result), encoding="utf-8")
    return result


def render_action_items(section_data: dict[str, Any]) -> str:
    actions = as_list(section_data.get("actions"))
    if not actions:
        return f'<p class="empty">{escape(section_data.get("summary"))}</p>'
    cards: list[str] = []
    for action in actions:
        if not isinstance(action, dict):
            continue
        goods = "".join(
            f'<div class="goods"><strong>{escape(item.get("goodsName"))}</strong><span>{escape(item.get("performanceHint"))}</span></div>'
            for item in as_list(action.get("linkedOwnProducts"))
            if isinstance(item, dict)
        )
        steps = "".join(f"<li>{escape(step)}</li>" for step in as_list(action.get("steps")))
        cards.append(
            '<article class="action">'
            f'<p class="rationale">{escape(action.get("title"))}</p>{goods}'
            f"<ol>{steps}</ol>"
            f'<div class="metric"><strong>验证指标</strong><span>{escape(action.get("validationMetric"))}</span>'
            f'<small>{escape(action.get("validationWindow"))}</small></div>'
            "</article>"
        )
    return "".join(cards)


def render_do_not_do(section_data: dict[str, Any]) -> str:
    items = as_list(section_data.get("items"))
    if not items:
        return f'<p class="empty">{escape(section_data.get("summary"))}</p>'
    values: list[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        values.extend(str(step) for step in as_list(item.get("steps")))
        values.extend(str(step) for step in as_list(item.get("riskAndGap")))
    return "<ul>" + "".join(f"<li>{escape(value)}</li>" for value in dict.fromkeys(values) if value) + "</ul>"


def render_client_adaptation(judgement: dict[str, Any]) -> str:
    matched = as_list(judgement.get("matchedActions"))
    messages = [
        f'<p>{escape(judgement.get("policyMessage"))}</p>',
        f'<p>{escape(judgement.get("enterpriseDataMessage"))}</p>',
    ]
    if matched:
        rows = []
        for action in matched:
            if not isinstance(action, dict):
                continue
            rows.append(
                '<div class="client-hit">'
                f'<strong>{escape(action.get("trigger"))}</strong>'
                f'<span>{escape(action.get("productDecisionType"))}</span>'
                f'<small>{escape(action.get("validationMetric"))}</small>'
                '</div>'
            )
        messages.append('<div class="client-hits">' + "".join(rows) + "</div>")
    return "".join(messages)


def render_path_order(card: dict[str, Any]) -> str:
    labels = [str(label) for label in as_list(card.get("recommendedPathLabels")) if str(label).strip()]
    if not labels:
        labels = [path_label(str(card.get("primaryActionPath") or "observe"))]
    return (
        '<div class="path-order">'
        '<strong>推荐动作路径</strong>'
        f'<span class="primary-path">{escape(card.get("primaryActionPathLabel"))}</span>'
        f'<p>{" → ".join(escape(label) for label in labels)}</p>'
        "</div>"
    )


def render_opportunity(card: dict[str, Any]) -> str:
    judgement = card["opportunityJudgement"]
    generic = card.get("genericOpportunityJudgement", {})
    client = card.get("clientAdaptationJudgement", {})
    return f"""
  <section class="opportunity">
    <article class="panel judgement">
      <h2>通用机会判断</h2>
      <h3>{escape(generic.get("what") or judgement.get("what"))}</h3>
      <p>{escape(generic.get("whyWorthTesting") or judgement.get("whyWorthTesting"))}</p>
      <p><strong>业务边界：</strong>{escape(generic.get("businessBoundary") or judgement.get("businessBoundary"))}</p>
      <span class="mode">企业动作模式：{escape(card.get("enterpriseActionMode"))}</span>
      {render_path_order(card)}
    </article>
    <article class="panel judgement">
      <h2>客户适配判断</h2>
      {render_client_adaptation(client)}
    </article>
    <article class="panel wide">
      <h2>现有自有商品怎么优化</h2>
      {render_action_items(card["ownProductOptimization"])}
    </article>
    <article class="panel">
      <h2>是否需要开新品 / 新 SKU</h2>
      {render_action_items(card["newProductOrSku"])}
    </article>
    <article class="panel">
      <h2>内容营销怎么验证</h2>
      {render_action_items(card["contentMarketingValidation"])}
    </article>
    <article class="panel">
      <h2>货架需要补什么</h2>
      {render_action_items(card["shelfRepair"])}
    </article>
    <article class="panel">
      <h2>不建议立即做什么</h2>
      {render_do_not_do(card["doNotDoYet"])}
    </article>
  </section>
"""


def render_html(result: dict[str, Any]) -> str:
    cards = "".join(render_opportunity(card) for card in as_list(result.get("opportunityCards")) if isinstance(card, dict))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>机会动作卡</title>
  <style>
    :root {{ --ink:#17221f; --muted:#65716d; --line:#dfe7e3; --paper:#f7faf8; --accent:#c94f38; --green:#285b4b; --gold:#e9c46a; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--paper); color:var(--ink); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif; line-height:1.65; }}
    main {{ max-width:1180px; margin:0 auto; padding:28px 20px 56px; }}
    header {{ padding:22px 4px 18px; border-bottom:1px solid var(--line); margin-bottom:18px; }}
    h1 {{ margin:0; font-size:34px; letter-spacing:0; }}
    header p {{ margin:6px 0 0; color:var(--muted); }}
    .opportunity {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:16px; padding:18px 0 28px; border-bottom:1px solid var(--line); }}
    .opportunity:last-child {{ border-bottom:0; }}
    .panel {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:20px; min-width:0; }}
    .panel.wide {{ grid-column:1 / -1; }}
    h2 {{ margin:0 0 12px; font-size:24px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:17px; letter-spacing:0; }}
    .judgement {{ border-left:5px solid var(--accent); }}
    .judgement strong {{ color:var(--green); }}
    .mode {{ display:inline-flex; margin-top:8px; padding:3px 9px; border-radius:999px; background:#eef5f1; color:var(--green); font-size:13px; }}
    .action {{ padding:14px 0; border-top:1px solid var(--line); }}
    .action:first-of-type {{ border-top:0; padding-top:0; }}
    .rationale {{ margin:0 0 8px; font-weight:700; }}
    ol, ul {{ margin:8px 0 0; padding-left:22px; }}
    li {{ margin:5px 0; }}
    .goods {{ display:flex; gap:8px; flex-wrap:wrap; padding:8px 10px; margin:8px 0; background:#f4f8f6; border-radius:6px; }}
    .goods span, .metric small {{ color:var(--muted); }}
    .metric {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; padding-top:8px; color:var(--green); }}
    .metric small {{ width:100%; }}
    .client-hit {{ display:grid; gap:4px; padding:10px 0; border-top:1px solid var(--line); }}
    .client-hit:first-child {{ border-top:0; }}
    .client-hit span {{ color:var(--green); font-size:13px; }}
    .client-hit small {{ color:var(--muted); }}
    .path-order {{ margin-top:14px; padding-top:12px; border-top:1px solid var(--line); }}
    .path-order strong, .path-order p {{ display:block; margin:0; }}
    .primary-path {{ display:inline-flex; margin:6px 0; padding:3px 9px; border-radius:999px; background:#fff2df; color:#8b5313; font-weight:700; font-size:13px; }}
    .empty {{ color:var(--muted); margin:0; }}
    @media (max-width:760px) {{ .opportunity {{ grid-template-columns:1fr; }} h1 {{ font-size:28px; }} }}
  </style>
</head>
<body>
<main>
  <header>
    <h1>机会动作卡</h1>
    <p>面向低成本验证的动作路径，不替代后续评分与 gate 决策。</p>
  </header>
  {cards}
</main>
</body>
</html>
"""


def render_candidate_metric_support(card: dict[str, Any]) -> str:
    support = card.get("metricSupport") if isinstance(card.get("metricSupport"), dict) else {}
    content = support.get("contentEngagement", {}) if isinstance(support.get("contentEngagement"), dict) else {}
    content_summary = content.get("summary", {}) if isinstance(content.get("summary"), dict) else {}
    market = support.get("marketCompetition", {}) if isinstance(support.get("marketCompetition"), dict) else {}
    competitors = market.get("trueCompetitors", {}) if isinstance(market.get("trueCompetitors"), dict) else {}
    own_market = market.get("ownMarketPerformance", {}) if isinstance(market.get("ownMarketPerformance"), dict) else {}
    own_product = support.get("ownProductPerformance", {}) if isinstance(support.get("ownProductPerformance"), dict) else {}
    own_summary = own_product.get("summary", {}) if isinstance(own_product.get("summary"), dict) else {}
    return (
        '<div class="metric-panels">'
        f'<div><b>内容互动</b><strong>{escape(content_summary.get("interactionCount", 0))}</strong><span>内容数 {escape(content_summary.get("contentCount", 0))}</span></div>'
        f'<div><b>市场与真实竞品</b><strong>{len(as_list(competitors.get("topRevenueGoods")))}</strong><span>自有市场商品 {len(as_list(own_market.get("topRevenueGoods")))}</span></div>'
        f'<div><b>自有商品</b><strong>{escape(own_summary.get("ownGoodsCount", 0))}</strong><span>成交金额 {escape(own_summary.get("realAmount", 0))}</span></div>'
        "</div>"
    )


def render_candidate_evidence_chain(card: dict[str, Any]) -> str:
    chain = card.get("evidenceFactChain") if isinstance(card.get("evidenceFactChain"), dict) else {}
    titles = {"demand": "需求事实", "trend": "趋势事实", "visual": "视觉事实", "shelf": "货架事实"}
    blocks: list[str] = []
    for stage in ("demand", "trend", "visual", "shelf"):
        fact = chain.get(stage) if isinstance(chain.get(stage), dict) else {}
        details: list[str] = []
        for item in as_list(fact.get("detailFacts"))[:4]:
            if isinstance(item, dict) and item.get("label") not in {"信号", "证据"}:
                details.append(f"<dt>{escape(item.get('label'))}</dt><dd>{escape(item.get('value'))}</dd>")
        blocks.append(
            f"""
            <div class="fact">
              <b>{escape(titles[stage])}</b>
              <p>{escape(fact.get('summary') or '待补')}</p>
              <dl>{''.join(details)}</dl>
            </div>
            """
        )
    return f"<div class=\"fact-chain\">{''.join(blocks)}</div>"


def render_candidate_media(card: dict[str, Any]) -> str:
    assets = [asset for asset in as_list(card.get("visualEvidenceAssets")) if isinstance(asset, dict) and asset.get("url")]
    if not assets:
        return ""
    figures = []
    for asset in assets[:3]:
        caption = first_non_empty(asset.get("caption"), "视觉证据图")
        figures.append(
            f'<figure><img src="{escape(asset.get("url"))}" alt="{escape(caption)}" loading="lazy" /><figcaption>{escape(caption)}</figcaption></figure>'
        )
    return f"<div class=\"media-grid\">{''.join(figures)}</div>"


def render_candidate_card(card: dict[str, Any]) -> str:
    summary = card.get("displaySummary") if isinstance(card.get("displaySummary"), dict) else {}
    action_display = card.get("actionPathDisplay") if isinstance(card.get("actionPathDisplay"), dict) else {}
    paths = as_list(action_display.get("paths"))
    path_items = "".join(
        f"<li><b>{escape(path.get('label'))}</b><p>{escape(path.get('why'))}</p><small>{escape(path.get('validationMetric'))}</small></li>"
        for path in paths
        if isinstance(path, dict)
    ) or "<li>观察</li>"
    risk = card.get("riskAndDoNotDo") if isinstance(card.get("riskAndDoNotDo"), dict) else {}
    risk_values = []
    for key in ("risks", "gaps", "nonUpgradeableClaims"):
        risk_values.extend(str(item) for item in as_list(risk.get(key)) if str(item).strip())
    risk_html = "".join(f"<li>{escape(item)}</li>" for item in dict.fromkeys(risk_values)) or "<li>暂无明确风险，仍需按验证流程推进。</li>"
    return f"""
      <article class="candidate">
        <section class="panel">
          <h2>候选机会总览</h2>
          <h3>{escape(card.get('title'))}</h3>
          <p>{escape(summary.get('businessMeaning'))}</p>
          <p><strong>边界：</strong>{escape(summary.get('boundary'))}</p>
        </section>
        <section class="panel">
          <h2>关键指标支撑</h2>
          {render_candidate_metric_support(card)}
        </section>
        <section class="panel wide">
          <h2>证据与事实链</h2>
          {render_candidate_media(card)}
          {render_candidate_evidence_chain(card)}
        </section>
        <section class="panel">
          <h2>初步验证路径</h2>
          <ul class="paths">{path_items}</ul>
        </section>
        <section class="panel">
          <h2>风险与缺口</h2>
          <ul>{risk_html}</ul>
        </section>
      </article>
    """


def render_candidate_cards_html(result: dict[str, Any]) -> str:
    cards = "".join(render_candidate_card(card) for card in as_list(result.get("opportunityCards")) if isinstance(card, dict))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>候选机会卡</title>
  <style>
    :root {{ --bg:#f6f3ef; --panel:#fffdf9; --ink:#20201d; --muted:#6f6b63; --line:rgba(40,36,30,.14); --accent:#b23a48; --blue:#2f5f78; --green:#23745b; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif; line-height:1.6; }}
    main {{ width:min(1180px, calc(100% - 28px)); margin:0 auto; padding:24px 0 56px; }}
    header {{ border:1px solid var(--line); background:var(--panel); border-radius:8px; padding:18px; margin-bottom:18px; }}
    h1 {{ margin:0 0 8px; font-size:32px; letter-spacing:0; }}
    header p {{ margin:0; color:var(--muted); }}
    .candidate {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:16px; margin-bottom:18px; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:18px; box-shadow:0 18px 42px rgba(60,45,35,.08); min-width:0; }}
    .panel.wide {{ grid-column:1 / -1; }}
    h2 {{ margin:0 0 10px; font-size:26px; line-height:1.16; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:19px; line-height:1.3; letter-spacing:0; }}
    p {{ margin:0 0 8px; color:var(--muted); }}
    ul {{ margin:0; padding-left:20px; }}
    li {{ margin:6px 0; }}
    .metric-panels {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; }}
    .metric-panels div {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:10px; }}
    .metric-panels b, .metric-panels span {{ display:block; color:var(--muted); font-size:12px; }}
    .metric-panels strong {{ display:block; margin:4px 0; font-size:22px; color:var(--green); }}
    .media-grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; margin-bottom:12px; }}
    .media-grid figure {{ margin:0; border:1px solid var(--line); border-radius:8px; overflow:hidden; background:#fff; }}
    .media-grid img {{ width:100%; height:164px; object-fit:cover; display:block; }}
    .media-grid figcaption {{ padding:7px 8px; color:var(--muted); font-size:12px; line-height:1.35; }}
    .fact-chain {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }}
    .fact {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:12px; }}
    .fact b {{ color:var(--blue); }}
    .fact p {{ margin:6px 0; font-size:13px; line-height:1.45; }}
    .fact dl {{ display:grid; grid-template-columns:80px minmax(0,1fr); gap:6px 8px; margin:8px 0 0; font-size:13px; }}
    .fact dt {{ color:var(--muted); font-weight:700; }}
    .fact dd {{ margin:0; overflow-wrap:anywhere; }}
    .paths b {{ color:var(--blue); }}
    .paths small {{ display:block; color:var(--muted); }}
    @media (max-width:820px) {{ main {{ width:min(100% - 18px, 480px); padding-top:12px; }} .candidate {{ grid-template-columns:1fr; }} .panel.wide {{ grid-column:auto; }} .metric-panels, .media-grid, .fact-chain {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<main>
  <header>
    <h1>候选机会卡</h1>
    <p>候选机会判断、指标支撑和事实链展示；评分与 gate 由下一步完成。</p>
  </header>
  {cards}
</main>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build business opportunity action cards.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    try:
        cards = build_opportunity_cards(artifact_root=args.artifact_root)
    except Exception as exc:
        print(f"ISSUE: {exc}")
        return 1
    print(f"opportunity cards generated: {args.artifact_root / 'opportunity/opportunity_cards.html'}")
    print(f"qualityPass={cards['qualityEval']['overallPass']} cardCount={len(cards['opportunityCards'])}")
    return 0 if cards["qualityEval"]["overallPass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
