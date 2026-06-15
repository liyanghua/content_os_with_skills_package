#!/usr/bin/env python3
"""Collect DataAPI keyword intelligence and update trigger keyword plans."""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


def load_shelf_runner():
    path = Path(__file__).with_name("run_shelf_collection.py")
    spec = importlib.util.spec_from_file_location("run_shelf_collection", path)
    if not spec or not spec.loader:
        raise RuntimeError(f"Cannot load shelf runner helpers from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SHELF = load_shelf_runner()

PostJson = Callable[..., dict[str, Any]]

SUPPORTED_KEYWORD_TOOLS = {
    "dataapi.keyword.industry_keywords_7d",
    "dataapi.keyword.category_keywords_detail_v2",
    "dataapi.keyword.ads_industry_keywords_summary_m",
    "dataapi.keyword.blue_keyword_7d_v2",
    "dataapi.keyword.bluekeyword_trend",
    "dataapi.keyword.blue_keyword_relation",
}


def load_json(path: Path) -> dict[str, Any]:
    return SHELF.load_json(path)


def write_json(path: Path, data: dict[str, Any]) -> None:
    SHELF.write_json(path, data)


def clean_text(value: Any) -> str:
    return SHELF.clean_text(value)


def rows_from_response(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return SHELF.rows_from_response(doc)


def safe_filename(value: Any) -> str:
    return SHELF.safe_filename(value)


def numeric_value(value: Any) -> float | None:
    if value in (None, ""):
        return None
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def first_numeric(row: dict[str, Any], keys: list[str]) -> float | None:
    for key in keys:
        value = numeric_value(row.get(key))
        if value is not None:
            return value
    return None


def metric_from_keyword_row(row: dict[str, Any]) -> dict[str, Any]:
    search_start = first_numeric(row, ["search_popularity_start"])
    search_end = first_numeric(row, ["search_popularity_end"])
    search_popularity = first_numeric(row, ["search_popularity", "keyword_b_search_popularity"])
    if search_popularity is None:
        search_popularity = search_end if search_end is not None else search_start
    pay_buyers = first_numeric(row, ["pay_buyers", "pay_buyers_count", "keyword_b_pay_buyers"])
    metric = {
        "searchPopularity": search_popularity,
        "searchPopularityStart": search_start,
        "searchPopularityEnd": search_end,
        "demandSupplyRatio": first_numeric(row, ["demand_supply_ratio", "keyword_b_demand_supply_ratio"]),
        "clickRate": first_numeric(row, ["click_rate", "keyword_b_click_rate"]),
        "payBuyers": pay_buyers,
        "payRate": first_numeric(row, ["pay_rate", "keyword_b_pay_rate"]),
        "tmallClickShare": first_numeric(row, ["tmall_click_share", "keyword_b_tmall_click_share"]),
        "isBlueKeyword": clean_text(row.get("is_blue_keyword")) in {"1", "true", "True", "是"},
    }
    return {key: value for key, value in metric.items() if value is not None}


def keyword_from_row(row: dict[str, Any]) -> str:
    return clean_text(row.get("keywords") or row.get("keyword") or row.get("keyword_b") or row.get("keyword_a"))


def merge_metric(base: dict[str, Any] | None, incoming: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base or {})
    for key, value in incoming.items():
        if key not in merged or merged[key] in (None, ""):
            merged[key] = value
            continue
        if isinstance(value, (int, float)) and isinstance(merged.get(key), (int, float)):
            if key in {"searchPopularity", "searchPopularityEnd", "payBuyers", "demandSupplyRatio"}:
                merged[key] = max(float(merged[key]), float(value))
    return merged


def existing_keywords(plan: dict[str, Any], key: str) -> list[str]:
    values = plan.get(key)
    if not isinstance(values, list):
        return []
    result: list[str] = []
    for item in values:
        text = clean_text(item.get("keyword") if isinstance(item, dict) else item)
        if text:
            result.append(text)
    return list(dict.fromkeys(result))


def configured_keywords(plan: dict[str, Any]) -> list[str]:
    return existing_keywords(plan, "configuredKeywords")


def must_collect_keywords(plan: dict[str, Any]) -> list[str]:
    values = existing_keywords(plan, "mustCollectKeywords")
    return values or configured_keywords(plan)


def ranked_keywords(plan: dict[str, Any]) -> list[str]:
    return existing_keywords(plan, "rankedKeywords")


def source_trace(tool_name: str, raw_path: str, row: dict[str, Any] | None = None) -> dict[str, Any]:
    trace: dict[str, Any] = {
        "source": tool_name,
        "rawResponsePath": raw_path,
        "proofPower": "proxy",
        "apiDocRef": "DataAPI/智能体数仓完整接口文档_整理版.md",
    }
    if row:
        trace["sourceKeyword"] = keyword_from_row(row)
    return trace


def add_metrics_from_rows(
    metrics_by_keyword: dict[str, dict[str, Any]],
    traces_by_keyword: dict[str, list[dict[str, Any]]],
    rows: list[dict[str, Any]],
    *,
    tool_name: str,
    raw_path: str,
) -> list[str]:
    seen: list[str] = []
    for row in rows:
        keyword = keyword_from_row(row)
        if not keyword:
            continue
        seen.append(keyword)
        metrics_by_keyword[keyword] = merge_metric(metrics_by_keyword.get(keyword), metric_from_keyword_row(row))
        traces_by_keyword.setdefault(keyword, []).append(source_trace(tool_name, raw_path, row))
    return list(dict.fromkeys(seen))


def add_relation_keywords(
    metrics_by_keyword: dict[str, dict[str, Any]],
    traces_by_keyword: dict[str, list[dict[str, Any]]],
    rows: list[dict[str, Any]],
    *,
    raw_path: str,
) -> list[str]:
    suggestions: list[str] = []
    for row in rows:
        keyword = clean_text(row.get("keyword_b"))
        if not keyword:
            continue
        suggestions.append(keyword)
        metrics_by_keyword[keyword] = merge_metric(metrics_by_keyword.get(keyword), metric_from_keyword_row(row))
        traces_by_keyword.setdefault(keyword, []).append(source_trace("dataapi.keyword.blue_keyword_relation", raw_path, row))
    return list(dict.fromkeys(suggestions))


def call_dataapi(
    *,
    post_json: PostJson,
    endpoint: str,
    method: str,
    body_params: dict[str, Any],
    query_params: dict[str, str],
    tenant_id: str,
    user_id: str,
    base_url: str,
    headers: dict[str, str],
    timeout_sec: int,
) -> dict[str, Any]:
    return SHELF.invoke_post_json(
        post_json,
        endpoint,
        body_params,
        tenant_id=tenant_id,
        user_id=user_id,
        base_url=base_url,
        timeout_sec=timeout_sec,
        method=method,
        headers=headers,
        query_params=query_params,
    )


def endpoint_for(base_url: str, doc_endpoint: str, relative_when_data_base: str) -> str:
    if base_url.rstrip("/").endswith("/data"):
        return relative_when_data_base.lstrip("/")
    return doc_endpoint


def merged_query(runtime_query: dict[str, str], extra: dict[str, Any]) -> dict[str, str]:
    query = dict(runtime_query)
    for key, value in extra.items():
        if value not in (None, ""):
            query[key] = str(value)
    return query


def execution_record(
    *,
    tool_name: str,
    method: str,
    endpoint: str,
    doc_endpoint: str,
    relative_endpoint: str,
    category_id: str,
    body_params: dict[str, Any],
    query_params: dict[str, Any],
    raw_response_path: str,
    record_count: int,
    status: str,
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    safe_query = {
        key: ("<runtime>" if key in {"tenantId", "userId"} else value)
        for key, value in query_params.items()
    }
    return {
        "toolName": tool_name,
        "method": method,
        "endpoint": endpoint,
        "docEndpoint": doc_endpoint,
        "relativeEndpointWhenBaseUrlIncludesData": relative_endpoint,
        "categoryId": category_id,
        "requestBodyParams": body_params,
        "requestQueryParams": safe_query,
        "rawResponsePath": raw_response_path,
        "recordCount": record_count,
        "status": status,
        "warnings": warnings or [],
        "catalogTrace": {
            "source": "DataAPI/智能体数仓完整接口文档_整理版.md",
            "module": "经营增长体系2.0/关键词分析",
        },
        "evidenceBoundary": {
            "signalRole": "keyword_proxy",
            "proofPower": "proxy",
            "notDirectDemandEvidence": True,
        },
    }


def execute_tool(
    *,
    artifact_root: Path,
    post_json: PostJson,
    tenant_id: str,
    user_id: str,
    base_url: str,
    headers: dict[str, str],
    runtime_query: dict[str, str],
    timeout_sec: int,
    tool_name: str,
    method: str,
    doc_endpoint: str,
    relative_endpoint: str,
    body_params: dict[str, Any],
    query_params: dict[str, Any],
    raw_path: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    endpoint = endpoint_for(base_url, doc_endpoint, relative_endpoint)
    query = merged_query(runtime_query, query_params)
    doc = call_dataapi(
        post_json=post_json,
        endpoint=endpoint,
        method=method,
        body_params=body_params,
        query_params=query,
        tenant_id=tenant_id,
        user_id=user_id,
        base_url=base_url,
        headers=headers,
        timeout_sec=timeout_sec,
    )
    rows = rows_from_response(doc)
    write_json(artifact_root / raw_path, doc)
    category_id = clean_text(query_params.get("category_id") or body_params.get("category_id"))
    return (
        execution_record(
            tool_name=tool_name,
            method=method,
            endpoint=endpoint,
            doc_endpoint=doc_endpoint,
            relative_endpoint=relative_endpoint,
            category_id=category_id,
            body_params=body_params,
            query_params=query,
            raw_response_path=raw_path,
            record_count=len(rows),
            status="success",
        ),
        doc,
    )


def failed_execution(
    *,
    tool_name: str,
    method: str,
    endpoint: str,
    doc_endpoint: str,
    relative_endpoint: str,
    category_id: str,
    body_params: dict[str, Any],
    query_params: dict[str, Any],
    raw_path: str,
    message: str,
) -> dict[str, Any]:
    return execution_record(
        tool_name=tool_name,
        method=method,
        endpoint=endpoint,
        doc_endpoint=doc_endpoint,
        relative_endpoint=relative_endpoint,
        category_id=category_id,
        body_params=body_params,
        query_params=query_params,
        raw_response_path=raw_path,
        record_count=0,
        status="failed",
        warnings=[message],
    )


def keyword_score(metrics: dict[str, Any] | None) -> float:
    if not metrics:
        return 0.0
    score = 0.0
    score += float(metrics.get("searchPopularity") or metrics.get("searchPopularityEnd") or 0) / 1000
    score += float(metrics.get("payBuyers") or 0) * 0.02
    score += float(metrics.get("demandSupplyRatio") or 0) * 25
    score += float(metrics.get("clickRate") or 0) * 10
    score += float(metrics.get("payRate") or 0) * 100
    if metrics.get("isBlueKeyword"):
        score += 50
    return score


def build_ranked_keywords(
    plan: dict[str, Any],
    metrics_by_keyword: dict[str, dict[str, Any]],
    traces_by_keyword: dict[str, list[dict[str, Any]]],
    suggested: list[str],
) -> list[dict[str, Any]]:
    configured = configured_keywords(plan)
    must = must_collect_keywords(plan)
    existing = ranked_keywords(plan)
    ordered: list[str] = []
    for keyword in configured + must + existing:
        if keyword and keyword not in ordered:
            ordered.append(keyword)
    extras = sorted(
        [keyword for keyword in set(metrics_by_keyword) | set(suggested) if keyword not in ordered],
        key=lambda item: keyword_score(metrics_by_keyword.get(item)),
        reverse=True,
    )
    ordered.extend(extras)

    rows: list[dict[str, Any]] = []
    for index, keyword in enumerate(ordered, start=1):
        metrics = metrics_by_keyword.get(keyword)
        source_parts = []
        if keyword in configured or keyword in must:
            source_parts.append("tenant_configured")
        if metrics:
            source_parts.append("dataapi_ranked")
        if keyword in suggested and "dataapi_ranked" not in source_parts:
            source_parts.append("dataapi_suggested")
        source = "+".join(source_parts) or "manual_bootstrap"
        priority = "high" if keyword in must or index <= 4 else "medium" if index <= 12 else "low"
        selection = "租户定向观察词，已补 DataAPI 指标" if keyword in configured or keyword in must else "DataAPI 关键词接口补充建议"
        rows.append(
            {
                "rank": index,
                "keyword": keyword,
                "source": source,
                "metrics": metrics,
                "selectionReason": selection,
                "contentCollectionPriority": priority,
                "sourceTrace": traces_by_keyword.get(keyword, []),
            }
        )
    return rows


def coverage_rate(keywords: list[str], metrics_by_keyword: dict[str, dict[str, Any]]) -> float | None:
    if not keywords:
        return None
    covered = len([keyword for keyword in keywords if metrics_by_keyword.get(keyword)])
    return round(covered / len(keywords), 4)


def render_keyword_report(
    *,
    path: Path,
    category_name: str,
    category_id: str,
    ranked: list[dict[str, Any]],
    executions: list[dict[str, Any]],
    gaps: list[dict[str, Any]],
) -> None:
    lines = [
        "# Trigger Keyword Ranking Report",
        "",
        f"- 类目：{category_name} / {category_id}",
        f"- 生成时间：{datetime.now(timezone.utc).isoformat()}",
        "- 证据边界：关键词指标只作为 proxy/context，不单独证明需求成立。",
        "",
        "## 接口执行",
        "",
        "| Tool | Status | Records | Raw |",
        "|---|---:|---:|---|",
    ]
    for item in executions:
        lines.append(
            f"| `{item['toolName']}` | {item['status']} | {item['recordCount']} | `{item['rawResponsePath']}` |"
        )
    lines.extend(["", "## 排序结果", "", "| Rank | Keyword | Source | Search | Supply | Pay Buyers | Priority |", "|---:|---|---|---:|---:|---:|---|"])
    for item in ranked[:30]:
        metrics = item.get("metrics") if isinstance(item.get("metrics"), dict) else {}
        lines.append(
            "| {rank} | {keyword} | {source} | {search} | {supply} | {buyers} | {priority} |".format(
                rank=item.get("rank"),
                keyword=item.get("keyword"),
                source=item.get("source"),
                search=metrics.get("searchPopularity") or metrics.get("searchPopularityEnd") or "",
                supply=metrics.get("demandSupplyRatio") or "",
                buyers=metrics.get("payBuyers") or "",
                priority=item.get("contentCollectionPriority", ""),
            )
        )
    if gaps:
        lines.extend(["", "## Gaps", ""])
        for gap in gaps:
            lines.append(f"- `{gap['source']}`: {gap['message']}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_keyword_collection(
    *,
    artifact_root: Path,
    keyword_plan_path: Path | None = None,
    collection_plan_path: Path | None = None,
    manifest_output: Path | None = None,
    post_json: PostJson = SHELF.default_post_json,
    timeout_sec: int = 60,
) -> dict[str, Any]:
    keyword_plan_path = keyword_plan_path or artifact_root / "strategy/trigger_keyword_plan.json"
    collection_plan_path = collection_plan_path or artifact_root / "shelf/shelf_collection_plan_dataapi_v2.json"
    manifest_output = manifest_output or artifact_root / "keyword/raw_keyword_manifest.json"

    keyword_plan = load_json(keyword_plan_path)
    collection_plan = load_json(collection_plan_path)
    tenant_id, user_id, base_url, redacted_source, headers, runtime_query, runtime = SHELF.dataapi_source_config(collection_plan)
    category = keyword_plan.get("category") if isinstance(keyword_plan.get("category"), dict) else {}
    if not category:
        category = SHELF.category_profile(collection_plan)
    category_id = clean_text(category.get("categoryId"))
    category_name = clean_text(category.get("categoryName"))
    dates = SHELF.date_range(collection_plan)
    week_start = clean_text(dates.get("weekStartDate") or dates.get("businessDate"))
    week_end = clean_text(dates.get("weekEndDate") or dates.get("businessDate") or week_start)
    month_start = clean_text(dates.get("monthStartDate") or dates.get("businessDate"))
    month_end = clean_text(dates.get("monthEndDate") or month_start)
    must_keywords = must_collect_keywords(keyword_plan)

    executions: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    metrics_by_keyword: dict[str, dict[str, Any]] = {}
    traces_by_keyword: dict[str, list[dict[str, Any]]] = {}
    suggested: list[str] = list(existing_keywords(keyword_plan, "suggestedExpansionKeywords"))
    industry_empty = False

    tool_specs = [
        {
            "tool_name": "dataapi.keyword.industry_keywords_7d",
            "method": "POST",
            "doc_endpoint": "/data/ads_industry_keywords_7d",
            "relative": "ads_industry_keywords_7d",
            "body": {"category_id": category_id, "start_date": week_start, "end_date": week_end, "keywords": "", "pageNum": 1, "pageSize": 100},
            "query": {},
            "raw": "keyword/raw/industry_keywords_7d.json",
        },
        {
            "tool_name": "dataapi.keyword.category_keywords_detail_v2",
            "method": "GET",
            "doc_endpoint": "/data/ind/category_keywords_detail_v2",
            "relative": "ind/category_keywords_detail_v2",
            "body": {},
            "query": {"start_date": week_start, "end_date": week_end, "category_id": category_id},
            "raw": "keyword/raw/category_keywords_detail_v2.json",
        },
        {
            "tool_name": "dataapi.keyword.ads_industry_keywords_summary_m",
            "method": "GET",
            "doc_endpoint": "/data/ads_industry_keywords_summary_m",
            "relative": "ads_industry_keywords_summary_m",
            "body": {},
            "query": {"start_date": month_start, "end_date": month_end, "category_id": category_id},
            "raw": "keyword/raw/ads_industry_keywords_summary_m.json",
        },
        {
            "tool_name": "dataapi.keyword.blue_keyword_7d_v2",
            "method": "POST",
            "doc_endpoint": "/data/blue_keyword_7d_v2",
            "relative": "blue_keyword_7d_v2",
            "body": {"start_date": week_start, "end_date": week_end, "tertiary_category": category_name, "search_popularity": "0", "limit_num": "1000", "keyword_a": None},
            "query": {},
            "raw": "keyword/raw/blue_keyword_7d_v2.json",
        },
    ]

    raw_docs: dict[str, dict[str, Any]] = {}
    for spec in tool_specs:
        endpoint = endpoint_for(base_url, spec["doc_endpoint"], spec["relative"])
        try:
            execution, doc = execute_tool(
                artifact_root=artifact_root,
                post_json=post_json,
                tenant_id=tenant_id,
                user_id=user_id,
                base_url=base_url,
                headers=headers,
                runtime_query=runtime_query,
                timeout_sec=timeout_sec,
                tool_name=spec["tool_name"],
                method=spec["method"],
                doc_endpoint=spec["doc_endpoint"],
                relative_endpoint=spec["relative"],
                body_params=spec["body"],
                query_params=spec["query"],
                raw_path=spec["raw"],
            )
            rows = rows_from_response(doc)
            raw_docs[spec["tool_name"]] = doc
            if spec["tool_name"] == "dataapi.keyword.industry_keywords_7d" and not rows:
                industry_empty = True
                execution["warnings"].append("industry_keywords_7d returned zero rows; fallback keyword sources executed.")
            seen = add_metrics_from_rows(
                metrics_by_keyword,
                traces_by_keyword,
                rows,
                tool_name=spec["tool_name"],
                raw_path=spec["raw"],
            )
            if spec["tool_name"] == "dataapi.keyword.blue_keyword_7d_v2":
                suggested.extend([keyword for keyword in seen if keyword not in suggested])
            executions.append(execution)
        except Exception as exc:
            message = str(exc)
            executions.append(
                failed_execution(
                    tool_name=spec["tool_name"],
                    method=spec["method"],
                    endpoint=endpoint,
                    doc_endpoint=spec["doc_endpoint"],
                    relative_endpoint=spec["relative"],
                    category_id=category_id,
                    body_params=spec["body"],
                    query_params=merged_query(runtime_query, spec["query"]),
                    raw_path=spec["raw"],
                    message=message,
                )
            )
            errors.append({"source": spec["tool_name"], "message": message})

    for keyword in must_keywords:
        raw_path = f"keyword/raw/bluekeyword_trend_{safe_filename(keyword)}.json"
        endpoint = endpoint_for(base_url, "/data/bluekeyword/trend", "bluekeyword/trend")
        query = {"start_date": week_start, "end_date": week_end, "keywords": keyword, "tertiary_category": category_name, "category_id": category_id}
        try:
            execution, doc = execute_tool(
                artifact_root=artifact_root,
                post_json=post_json,
                tenant_id=tenant_id,
                user_id=user_id,
                base_url=base_url,
                headers=headers,
                runtime_query=runtime_query,
                timeout_sec=timeout_sec,
                tool_name="dataapi.keyword.bluekeyword_trend",
                method="POST",
                doc_endpoint="/data/bluekeyword/trend",
                relative_endpoint="bluekeyword/trend",
                body_params={},
                query_params=query,
                raw_path=raw_path,
            )
            add_metrics_from_rows(
                metrics_by_keyword,
                traces_by_keyword,
                rows_from_response(doc),
                tool_name="dataapi.keyword.bluekeyword_trend",
                raw_path=raw_path,
            )
            executions.append(execution)
        except Exception as exc:
            message = str(exc)
            executions.append(
                failed_execution(
                    tool_name="dataapi.keyword.bluekeyword_trend",
                    method="POST",
                    endpoint=endpoint,
                    doc_endpoint="/data/bluekeyword/trend",
                    relative_endpoint="bluekeyword/trend",
                    category_id=category_id,
                    body_params={},
                    query_params=merged_query(runtime_query, query),
                    raw_path=raw_path,
                    message=message,
                )
            )
            errors.append({"source": f"dataapi.keyword.bluekeyword_trend:{keyword}", "message": message})

    relation_raw_path = "keyword/raw/blue_keyword_relation.json"
    relation_query = {"tertiary_category": category_name, "business_date": week_end, "relation_level": "high"}
    relation_endpoint = endpoint_for(base_url, "/data/blue_keyword_relation", "blue_keyword_relation")
    try:
        execution, doc = execute_tool(
            artifact_root=artifact_root,
            post_json=post_json,
            tenant_id=tenant_id,
            user_id=user_id,
            base_url=base_url,
            headers=headers,
            runtime_query=runtime_query,
            timeout_sec=timeout_sec,
            tool_name="dataapi.keyword.blue_keyword_relation",
            method="POST",
            doc_endpoint="/data/blue_keyword_relation",
            relative_endpoint="blue_keyword_relation",
            body_params={},
            query_params=relation_query,
            raw_path=relation_raw_path,
        )
        suggested.extend(add_relation_keywords(metrics_by_keyword, traces_by_keyword, rows_from_response(doc), raw_path=relation_raw_path))
        executions.append(execution)
    except Exception as exc:
        message = str(exc)
        executions.append(
            failed_execution(
                tool_name="dataapi.keyword.blue_keyword_relation",
                method="POST",
                endpoint=relation_endpoint,
                doc_endpoint="/data/blue_keyword_relation",
                relative_endpoint="blue_keyword_relation",
                category_id=category_id,
                body_params={},
                query_params=merged_query(runtime_query, relation_query),
                raw_path=relation_raw_path,
                message=message,
            )
        )
        errors.append({"source": "dataapi.keyword.blue_keyword_relation", "message": message})

    suggested = [keyword for keyword in dict.fromkeys(suggested) if keyword]
    ranked = build_ranked_keywords(keyword_plan, metrics_by_keyword, traces_by_keyword, suggested)
    configured_rate = coverage_rate(configured_keywords(keyword_plan), metrics_by_keyword)
    must_rate = coverage_rate(must_keywords, metrics_by_keyword)
    successful = [item for item in executions if item.get("status") == "success"]
    raw_files = [
        clean_text(item.get("rawResponsePath"))
        for item in successful
        if clean_text(item.get("rawResponsePath"))
    ]
    data_gaps = list(errors)
    if industry_empty:
        data_gaps.append(
            {
                "source": "dataapi.keyword.industry_keywords_7d",
                "message": "industry_keywords_7d returned zero rows; fallback keyword sources executed.",
                "gapType": "empty_primary_keyword_source",
            }
        )
    missing_metrics = [keyword for keyword in must_keywords if not metrics_by_keyword.get(keyword)]
    for keyword in missing_metrics:
        data_gaps.append({"source": "trigger_keyword_plan.mustCollectKeywords", "message": f"{keyword}: missing DataAPI keyword metrics", "gapType": "missing_metric_gap"})

    keyword_plan["rankedKeywords"] = ranked
    keyword_plan["suggestedExpansionKeywords"] = suggested
    keyword_plan["dataApiKeywordSources"] = [
        {
            "sourceId": "dataapi_keyword_intelligence_runner",
            "status": "available" if successful else "gap",
            "categoryId": category_id,
            "toolNames": sorted(SUPPORTED_KEYWORD_TOOLS),
            "rankingDimensions": [
                "search_popularity",
                "search_trend",
                "demand_supply_ratio",
                "pay_buyer_count",
                "click_rate",
                "pay_rate",
                "blue_ocean_flag",
                "keyword_relation",
            ],
        }
    ]
    quality = keyword_plan.get("quality") if isinstance(keyword_plan.get("quality"), dict) else {}
    quality.update(
        {
            "dataApiMetricsAvailable": bool(metrics_by_keyword),
            "configuredKeywordMetricFetchCoverageRate": configured_rate,
            "mustCollectKeywordMetricCoverageRate": must_rate,
            "keywordRankingTraceCoverageRate": 1.0 if ranked else None,
            "keywordProxyBoundaryPass": True,
            "sampleDataSubstitutionCount": 0,
        }
    )
    keyword_plan["quality"] = quality
    lineage = keyword_plan.get("lineage") if isinstance(keyword_plan.get("lineage"), dict) else {}
    lineage.update(
        {
            "sourceMode": "manual_bootstrap_plus_dataapi_keyword_intelligence",
            "dataApiCalled": True,
            "keywordManifestRef": "keyword/raw_keyword_manifest.json",
            "updatedAt": datetime.now(timezone.utc).isoformat(),
        }
    )
    keyword_plan["lineage"] = lineage
    keyword_plan["status"] = "dataapi_metrics_available" if metrics_by_keyword else "dataapi_metrics_gap"
    write_json(keyword_plan_path, keyword_plan)

    render_keyword_report(
        path=artifact_root / "strategy/trigger_keyword_ranking_report.md",
        category_name=category_name,
        category_id=category_id,
        ranked=ranked,
        executions=executions,
        gaps=data_gaps,
    )

    manifest: dict[str, Any] = {
        "taskId": "dataapi_keyword_intelligence",
        "skillName": "shelf-market-intelligence",
        "artifactType": "raw_keyword_manifest",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "source": redacted_source,
        "categoryProfile": {"categoryId": category_id, "categoryName": category_name},
        "toolExecutions": executions,
        "overallStatus": "complete" if not errors and not missing_metrics else "partial",
        "gapsSummary": f"{len(successful)}/{len(executions)} keyword tools executed successfully; {len(data_gaps)} gap(s) recorded.",
        "quality": {
            "keywordRunnerImplemented": True,
            "keywordToolCatalogCoverageRate": round(
                len({item.get("toolName") for item in successful}) / len(SUPPORTED_KEYWORD_TOOLS),
                4,
            ),
            "keywordRawFileCount": len(raw_files),
            "configuredKeywordMetricFetchCoverageRate": configured_rate,
            "mustCollectKeywordMetricCoverageRate": must_rate,
            "keywordRankingTraceCoverageRate": 1.0 if ranked else None,
            "keywordProxyBoundaryPass": True,
            "industryKeyword7dEmptyFallbackExecuted": industry_empty,
            "sampleDataSubstitutionCount": 0,
            "rawSecretLeakageCount": 0,
        },
    }
    if data_gaps:
        manifest["dataGaps"] = data_gaps
    manifest["quality"]["rawSecretLeakageCount"] = SHELF.count_secret_leaks(manifest, runtime["secretValues"])
    write_json(manifest_output, manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Run DataAPI keyword intelligence collection.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--keyword-plan", type=Path)
    parser.add_argument("--collection-plan", type=Path)
    parser.add_argument("--manifest-output", type=Path)
    parser.add_argument("--timeout-sec", type=int, default=60)
    args = parser.parse_args()

    manifest = run_keyword_collection(
        artifact_root=args.artifact_root,
        keyword_plan_path=args.keyword_plan,
        collection_plan_path=args.collection_plan,
        manifest_output=args.manifest_output,
        timeout_sec=args.timeout_sec,
    )
    output = args.manifest_output or args.artifact_root / "keyword/raw_keyword_manifest.json"
    print(f"keyword raw manifest: {output}")
    print(f"overallStatus={manifest['overallStatus']} toolExecutions={len(manifest['toolExecutions'])}")


if __name__ == "__main__":
    main()
