#!/usr/bin/env python3
"""Execute a shelf collection plan and write raw shelf manifest outputs."""

from __future__ import annotations

import argparse
import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode


ENDPOINTS = {
    "sky_tree.market.monthly_top_goods": "/ind-api/data/ads_ind_trade_category_goods_m",
    "sky_tree.market.monthly_speed_goods": "/ind-api/data/ads_ind_sycm_speed_category_goods_m",
    "sky_tree.market.weekly_top_goods": "/ind-api/data/ads_ind_trade_category_goods_w",
    "sky_tree.market.weekly_speed_goods": "/ind-api/data/ads_ind_category_speed_goods_w",
    "sky_tree.market.price_band_summary": "/ind-api/data/ads_price_range_rank_m",
    "sky_tree.market.price_band_goods": "/ind-api/data/ads_goods_price_range_rank_m_cust_price",
    "sky_tree.market.industry_keywords_7d": "/ind-api/data/ads_industry_keywords_7d",
    "sky_tree.self.goods_list": "/self-api/data/goods/get_goods",
    "sky_tree.self.goods_metrics_nd": "/self-api/data/goods/ads_fact_item_summary_nd",
}


PHASE1_TOOLS = {
    "sky_tree.market.monthly_top_goods",
    "sky_tree.market.monthly_speed_goods",
    "sky_tree.market.weekly_top_goods",
    "sky_tree.market.weekly_speed_goods",
    "sky_tree.market.price_band_summary",
    "sky_tree.market.industry_keywords_7d",
    "sky_tree.self.goods_list",
}


PostJson = Callable[..., dict[str, Any]]


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be a JSON object")
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def clean_text(value: Any) -> str:
    if value in (None, ""):
        return ""
    return str(value).strip()


def rows_from_response(doc: dict[str, Any]) -> list[dict[str, Any]]:
    data = doc.get("data")
    if not isinstance(data, dict):
        return []
    rows = data.get("result")
    if not isinstance(rows, list):
        return []
    return [item for item in rows if isinstance(item, dict)]


def response_data(doc: dict[str, Any]) -> dict[str, Any]:
    data = doc.get("data")
    return data if isinstance(data, dict) else {}


def merged_response(first_doc: dict[str, Any], rows: list[dict[str, Any]], *, page_size: int, total_num: int) -> dict[str, Any]:
    doc = dict(first_doc)
    data = dict(response_data(first_doc))
    data["pageNum"] = 1
    data["pageSize"] = page_size
    data["totalNum"] = total_num
    data["result"] = rows
    doc["data"] = data
    return doc


def page_size_from_params(params: dict[str, Any], fallback: int = 100) -> int:
    try:
        return int(params.get("pageSize") or fallback)
    except (TypeError, ValueError):
        return fallback


def total_num_from_doc(doc: dict[str, Any], loaded_count: int) -> int:
    total = response_data(doc).get("totalNum")
    try:
        return int(total)
    except (TypeError, ValueError):
        return loaded_count


def should_page(params: dict[str, Any], doc: dict[str, Any], loaded_count: int) -> bool:
    page_size = page_size_from_params(params)
    total_num = total_num_from_doc(doc, loaded_count)
    return page_size > 0 and total_num > loaded_count


def fetch_all_pages(
    tool_name: str,
    endpoint: str,
    params: dict[str, Any],
    *,
    tenant_id: str,
    user_id: str,
    base_url: str,
    timeout_sec: int,
    post_json: PostJson,
) -> tuple[dict[str, Any], int]:
    first_params = dict(params)
    first_params["pageNum"] = int(first_params.get("pageNum") or 1)
    first_doc = post_json(endpoint, first_params, tenant_id=tenant_id, user_id=user_id, base_url=base_url, timeout_sec=timeout_sec)
    rows = rows_from_response(first_doc)
    if not should_page(first_params, first_doc, len(rows)):
        return first_doc, len(rows)

    page_size = page_size_from_params(first_params)
    total_num = total_num_from_doc(first_doc, len(rows))
    page_num = int(first_params["pageNum"]) + 1
    while len(rows) < total_num:
        page_params = dict(first_params)
        page_params["pageNum"] = page_num
        page_doc = post_json(endpoint, page_params, tenant_id=tenant_id, user_id=user_id, base_url=base_url, timeout_sec=timeout_sec)
        page_rows = rows_from_response(page_doc)
        if not page_rows:
            break
        rows.extend(page_rows)
        page_num += 1

    return merged_response(first_doc, rows, page_size=page_size, total_num=total_num), len(rows)


def default_post_json(
    endpoint: str,
    params: dict[str, Any],
    *,
    tenant_id: str,
    user_id: str,
    base_url: str,
    timeout_sec: int,
) -> dict[str, Any]:
    query = urlencode({"tenantId": tenant_id, "userId": user_id})
    url = f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}?{query}"
    body = json.dumps(params, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout_sec) as response:
            payload = response.read().decode("utf-8")
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Sky Tree request failed for {endpoint}: {exc}") from exc
    data = json.loads(payload)
    if not isinstance(data, dict):
        raise ValueError(f"Sky Tree response for {endpoint} must be a JSON object")
    return data


def tool_calls(plan: dict[str, Any]) -> list[dict[str, Any]]:
    calls = plan.get("toolCalls")
    if not isinstance(calls, list):
        return []
    return [item for item in calls if isinstance(item, dict) and item.get("enabled", True)]


def call_by_name(plan: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {clean_text(item.get("toolName")): item for item in tool_calls(plan)}


def source_config(plan: dict[str, Any]) -> tuple[str, str, str]:
    tenant = plan.get("tenantProfile") if isinstance(plan.get("tenantProfile"), dict) else {}
    source = plan.get("source") if isinstance(plan.get("source"), dict) else {}
    tenant_id = clean_text(tenant.get("tenantId") or source.get("tenantId"))
    user_id = clean_text(tenant.get("userId") or source.get("userId"))
    base_url = clean_text(source.get("baseUrl")) or "https://ds-proxy.zw-ai.com"
    if not tenant_id or not user_id:
        raise ValueError("shelf collection plan requires tenantProfile.tenantId and tenantProfile.userId")
    return tenant_id, user_id, base_url


def category_profile(plan: dict[str, Any]) -> dict[str, Any]:
    profile = plan.get("categoryProfile")
    return profile if isinstance(profile, dict) else {}


def date_range(plan: dict[str, Any]) -> dict[str, Any]:
    value = plan.get("dateRange")
    return value if isinstance(value, dict) else {}


def normalize_call_params(tool_name: str, params: dict[str, Any], plan: dict[str, Any]) -> dict[str, Any]:
    category = category_profile(plan)
    tenant_id, user_id, _base_url = source_config(plan)
    dates = date_range(plan)
    normalized = dict(params)
    if tool_name == "sky_tree.self.goods_list":
        normalized["c_id"] = normalized.pop("cid", normalized.get("c_id") or category.get("categoryId"))
        normalized.setdefault("user_id_list", user_id)
        normalized.setdefault("start_date", dates.get("ownMetricsEndDate") or dates.get("businessDate"))
        normalized.setdefault("end_date", dates.get("ownMetricsEndDate") or dates.get("businessDate"))
        normalized.setdefault("sortColumn", "real_amount")
        normalized.setdefault("pageNum", 1)
        normalized.setdefault("pageSize", 100)
    return normalized


def safe_filename(value: Any) -> str:
    text = clean_text(value)
    if not text:
        return "empty"
    return re.sub(r"[^\w\u4e00-\u9fff.-]+", "_", text).strip("_") or "empty"


def price_part(value: Any, *, open_ended: bool = False) -> str:
    if value in (None, ""):
        return "inf" if open_ended else "0"
    return safe_filename(value)


def price_band_label(row: dict[str, Any]) -> tuple[str, str, str]:
    min_price = row.get("min_price", row.get("minPrice"))
    max_price = row.get("max_price", row.get("maxPrice"))
    min_text = price_part(min_price)
    max_text = price_part(max_price, open_ended=True)
    api_max_text = "99999" if max_price in (None, "") else clean_text(max_price)
    return min_text, max_text, api_max_text


def keyword_seeds(plan: dict[str, Any]) -> list[str]:
    seeds = category_profile(plan).get("keywordSeeds")
    if isinstance(seeds, list):
        return [clean_text(item) for item in seeds if clean_text(item)]
    return []


def output_path(artifact_root: Path, relative_path: str) -> Path:
    return artifact_root / relative_path


def raw_response_path_for_price_band(base_output_path: str, min_price: str, max_price: str, keyword: str) -> str:
    base = Path(base_output_path)
    return str(base.parent / f"price_band_goods_{safe_filename(min_price)}_{safe_filename(max_price)}_{safe_filename(keyword)}.json")


def raw_response_path_for_keyword_fallback(base_output_path: str, category_id: str) -> str:
    base = Path(base_output_path or "shelf/raw/industry_keywords_7d.json")
    return str(base.parent / f"{base.stem}__fallback_{safe_filename(category_id)}{base.suffix or '.json'}")


def industry_keyword_fallback_categories(plan: dict[str, Any]) -> list[dict[str, str]]:
    values = category_profile(plan).get("industryKeywordFallbackCategories")
    if not isinstance(values, list):
        return []
    fallbacks: list[dict[str, str]] = []
    for item in values:
        if not isinstance(item, dict):
            continue
        category_id = clean_text(item.get("categoryId") or item.get("category_id"))
        if not category_id:
            continue
        fallbacks.append(
            {
                "categoryId": category_id,
                "categoryName": clean_text(item.get("categoryName") or item.get("category_name")),
                "reason": clean_text(item.get("reason"))
                or "Target category returned no industry keyword rows; fallback category is used as a search/trend proxy.",
            }
        )
    return fallbacks


def period_for_tool(tool_name: str, params: dict[str, Any]) -> str:
    if tool_name.startswith("sky_tree.market.monthly") or tool_name in {"sky_tree.market.price_band_summary", "sky_tree.market.price_band_goods"}:
        return f"month:{params.get('business_date') or params.get('start_date') or ''}"
    if tool_name.startswith("sky_tree.market.weekly"):
        return f"week:{params.get('start_date') or ''}"
    if tool_name == "sky_tree.market.industry_keywords_7d":
        return f"7d:{params.get('start_date') or ''}"
    if tool_name == "sky_tree.self.goods_metrics_nd":
        return f"nd:{params.get('start_date')}_to_{params.get('end_date')}"
    return "current"


def execution_record(
    *,
    tool_name: str,
    endpoint: str,
    tenant_id: str,
    user_id: str,
    category_id: str,
    params: dict[str, Any],
    raw_response_path: str,
    record_count: int,
    status: str,
    warnings: list[str] | None = None,
    file_breakdown: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "toolName": tool_name,
        "endpoint": endpoint,
        "tenantId": tenant_id,
        "userId": user_id,
        "categoryId": category_id,
        "requestParams": params,
        "period": period_for_tool(tool_name, params),
        "rawResponsePath": raw_response_path,
        "recordCount": record_count,
        "status": status,
        "warnings": warnings or [],
    }
    if file_breakdown is not None:
        record["fileBreakdown"] = file_breakdown
    return record


def failed_execution_record(
    call: dict[str, Any],
    *,
    plan: dict[str, Any],
    tenant_id: str,
    user_id: str,
    message: str,
    params_override: dict[str, Any] | None = None,
    file_breakdown: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    tool_name = clean_text(call.get("toolName"))
    endpoint = ENDPOINTS[tool_name]
    raw_path = clean_text(call.get("outputPath"))
    params = params_override
    if params is None:
        params = normalize_call_params(tool_name, call.get("params") if isinstance(call.get("params"), dict) else {}, plan)
    return execution_record(
        tool_name=tool_name,
        endpoint=endpoint,
        tenant_id=tenant_id,
        user_id=user_id,
        category_id=clean_text(category_profile(plan).get("categoryId")),
        params=params,
        raw_response_path=raw_path,
        record_count=0,
        status="failed",
        warnings=[message],
        file_breakdown=file_breakdown,
    )


def execute_simple_call(
    call: dict[str, Any],
    *,
    artifact_root: Path,
    plan: dict[str, Any],
    tenant_id: str,
    user_id: str,
    base_url: str,
    timeout_sec: int,
    post_json: PostJson,
) -> tuple[dict[str, Any], dict[str, Any]]:
    tool_name = clean_text(call.get("toolName"))
    endpoint = ENDPOINTS[tool_name]
    params = normalize_call_params(tool_name, call.get("params") if isinstance(call.get("params"), dict) else {}, plan)
    raw_path = clean_text(call.get("outputPath"))
    doc, record_count = fetch_all_pages(
        tool_name,
        endpoint,
        params,
        tenant_id=tenant_id,
        user_id=user_id,
        base_url=base_url,
        timeout_sec=timeout_sec,
        post_json=post_json,
    )
    write_json(output_path(artifact_root, raw_path), doc)
    category_id = clean_text(category_profile(plan).get("categoryId"))
    execution = execution_record(
        tool_name=tool_name,
        endpoint=endpoint,
        tenant_id=tenant_id,
        user_id=user_id,
        category_id=category_id,
        params=params,
        raw_response_path=raw_path,
        record_count=record_count,
        status="success",
    )
    return execution, doc


def execute_industry_keyword_fallback_call(
    call: dict[str, Any],
    *,
    fallback: dict[str, str],
    target_category: dict[str, Any],
    artifact_root: Path,
    plan: dict[str, Any],
    tenant_id: str,
    user_id: str,
    base_url: str,
    timeout_sec: int,
    post_json: PostJson,
) -> tuple[dict[str, Any], dict[str, Any]]:
    tool_name = "sky_tree.market.industry_keywords_7d"
    endpoint = ENDPOINTS[tool_name]
    params = normalize_call_params(tool_name, call.get("params") if isinstance(call.get("params"), dict) else {}, plan)
    params["category_id"] = fallback["categoryId"]
    raw_path = raw_response_path_for_keyword_fallback(clean_text(call.get("outputPath")), fallback["categoryId"])
    doc, record_count = fetch_all_pages(
        tool_name,
        endpoint,
        params,
        tenant_id=tenant_id,
        user_id=user_id,
        base_url=base_url,
        timeout_sec=timeout_sec,
        post_json=post_json,
    )
    write_json(output_path(artifact_root, raw_path), doc)
    execution = execution_record(
        tool_name=tool_name,
        endpoint=endpoint,
        tenant_id=tenant_id,
        user_id=user_id,
        category_id=fallback["categoryId"],
        params=params,
        raw_response_path=raw_path,
        record_count=record_count,
        status="success",
        warnings=[
            f"Fallback keyword category for target category {clean_text(target_category.get('categoryId'))}; "
            "do not treat these rows as native target-category keyword data."
        ],
    )
    execution["fallbackForCategoryId"] = clean_text(target_category.get("categoryId"))
    execution["fallbackForCategoryName"] = clean_text(target_category.get("categoryName"))
    execution["fallbackCategoryName"] = fallback.get("categoryName", "")
    execution["fallbackReason"] = fallback.get("reason", "")
    return execution, doc


def execute_price_band_goods(
    call: dict[str, Any],
    *,
    artifact_root: Path,
    plan: dict[str, Any],
    price_band_summary: dict[str, Any] | None,
    tenant_id: str,
    user_id: str,
    base_url: str,
    timeout_sec: int,
    post_json: PostJson,
) -> dict[str, Any]:
    if price_band_summary is None:
        raise ValueError("price_band_goods requires price_band_summary result")
    tool_name = "sky_tree.market.price_band_goods"
    endpoint = ENDPOINTS[tool_name]
    base_params = call.get("params") if isinstance(call.get("params"), dict) else {}
    raw_path_pattern = clean_text(call.get("outputPath")) or "shelf/raw/price_band_goods_*.json"
    bands = rows_from_response(price_band_summary)
    keywords = keyword_seeds(plan)
    file_breakdown: list[dict[str, Any]] = []
    total_count = 0
    warnings: list[str] = []

    for band in bands:
        min_file, max_file, api_max_price = price_band_label(band)
        if band.get("max_price", band.get("maxPrice")) in (None, ""):
            if "open-ended price band used max_price=99999 as ceiling" not in warnings:
                warnings.append("open-ended price band used max_price=99999 as ceiling (API requires max_price).")
        for keyword in keywords:
            params = dict(base_params)
            params["min_price"] = clean_text(band.get("min_price", band.get("minPrice"))) or "0"
            params["max_price"] = api_max_price
            params["keywords"] = keyword
            raw_path = raw_response_path_for_price_band(raw_path_pattern, min_file, max_file, keyword)
            doc, record_count = fetch_all_pages(
                tool_name,
                endpoint,
                params,
                tenant_id=tenant_id,
                user_id=user_id,
                base_url=base_url,
                timeout_sec=timeout_sec,
                post_json=post_json,
            )
            write_json(output_path(artifact_root, raw_path), doc)
            file_breakdown.append({"file": Path(raw_path).name, "recordCount": record_count, "status": "success"})
            total_count += record_count

    category_id = clean_text(category_profile(plan).get("categoryId"))
    manifest_params = {
        key: value
        for key, value in base_params.items()
        if key not in ("min_price", "max_price", "keywords")
    }
    manifest_params["keywords"] = "|".join(keywords)
    return execution_record(
        tool_name=tool_name,
        endpoint=endpoint,
        tenant_id=tenant_id,
        user_id=user_id,
        category_id=category_id,
        params=manifest_params,
        raw_response_path=raw_path_pattern,
        record_count=total_count,
        status="success",
        warnings=warnings,
        file_breakdown=file_breakdown,
    )


def goods_ids_from_raw(doc: dict[str, Any]) -> str:
    ids = []
    for row in rows_from_response(doc):
        value = row.get("goods_id") or row.get("goodsId") or row.get("i_id")
        text = clean_text(value)
        if text:
            ids.append(text)
    return ",".join(dict.fromkeys(ids))


def execute_goods_metrics(
    call: dict[str, Any],
    *,
    artifact_root: Path,
    plan: dict[str, Any],
    own_goods_doc: dict[str, Any] | None,
    tenant_id: str,
    user_id: str,
    base_url: str,
    timeout_sec: int,
    post_json: PostJson,
) -> dict[str, Any]:
    if own_goods_doc is None:
        raise ValueError("goods_metrics_nd requires own_goods result")
    params = dict(call.get("params") if isinstance(call.get("params"), dict) else {})
    params["goods_id_list"] = goods_ids_from_raw(own_goods_doc)
    raw_path = clean_text(call.get("outputPath"))
    tool_name = "sky_tree.self.goods_metrics_nd"
    endpoint = ENDPOINTS[tool_name]
    doc, record_count = fetch_all_pages(
        tool_name,
        endpoint,
        params,
        tenant_id=tenant_id,
        user_id=user_id,
        base_url=base_url,
        timeout_sec=timeout_sec,
        post_json=post_json,
    )
    write_json(output_path(artifact_root, raw_path), doc)
    category_id = clean_text(category_profile(plan).get("categoryId"))
    return execution_record(
        tool_name=tool_name,
        endpoint=endpoint,
        tenant_id=tenant_id,
        user_id=user_id,
        category_id=category_id,
        params=params,
        raw_response_path=raw_path,
        record_count=record_count,
        status="success",
    )


def run_collection(
    *,
    artifact_root: Path,
    collection_plan_path: Path | None = None,
    manifest_output: Path | None = None,
    post_json: PostJson = default_post_json,
    timeout_sec: int = 60,
) -> dict[str, Any]:
    collection_plan_path = collection_plan_path or artifact_root / "shelf/shelf_collection_plan.json"
    manifest_output = manifest_output or artifact_root / "shelf/raw_shelf_manifest.json"
    plan = load_json(collection_plan_path)
    tenant_id, user_id, base_url = source_config(plan)
    category = category_profile(plan)
    category_id = clean_text(category.get("categoryId"))
    calls = call_by_name(plan)
    executions: list[dict[str, Any]] = []
    raw_docs: dict[str, dict[str, Any]] = {}
    errors: list[dict[str, Any]] = []

    for tool_name in [name for name in ENDPOINTS if name in PHASE1_TOOLS and name in calls]:
        try:
            execution, doc = execute_simple_call(
                calls[tool_name],
                artifact_root=artifact_root,
                plan=plan,
                tenant_id=tenant_id,
                user_id=user_id,
                base_url=base_url,
                timeout_sec=timeout_sec,
                post_json=post_json,
            )
            executions.append(execution)
            raw_docs[tool_name] = doc
            if tool_name == "sky_tree.market.industry_keywords_7d" and execution.get("status") == "success" and execution.get("recordCount") == 0:
                for fallback in industry_keyword_fallback_categories(plan):
                    try:
                        fallback_execution, fallback_doc = execute_industry_keyword_fallback_call(
                            calls[tool_name],
                            fallback=fallback,
                            target_category=category,
                            artifact_root=artifact_root,
                            plan=plan,
                            tenant_id=tenant_id,
                            user_id=user_id,
                            base_url=base_url,
                            timeout_sec=timeout_sec,
                            post_json=post_json,
                        )
                        executions.append(fallback_execution)
                        if fallback_execution.get("recordCount"):
                            raw_docs[f"{tool_name}__fallback_{fallback['categoryId']}"] = fallback_doc
                            break
                    except Exception as exc:
                        message = str(exc)
                        failed = failed_execution_record(
                            calls[tool_name],
                            plan=plan,
                            tenant_id=tenant_id,
                            user_id=user_id,
                            message=message,
                            params_override={
                                **normalize_call_params(
                                    tool_name,
                                    calls[tool_name].get("params") if isinstance(calls[tool_name].get("params"), dict) else {},
                                    plan,
                                ),
                                "category_id": fallback["categoryId"],
                            },
                        )
                        failed["categoryId"] = fallback["categoryId"]
                        failed["rawResponsePath"] = raw_response_path_for_keyword_fallback(clean_text(calls[tool_name].get("outputPath")), fallback["categoryId"])
                        failed["fallbackForCategoryId"] = category_id
                        failed["fallbackForCategoryName"] = clean_text(category.get("categoryName"))
                        failed["fallbackCategoryName"] = fallback.get("categoryName", "")
                        failed["fallbackReason"] = fallback.get("reason", "")
                        executions.append(failed)
                        errors.append({"toolName": f"{tool_name}__fallback_{fallback['categoryId']}", "message": message})
        except Exception as exc:  # pragma: no cover - exercised through integration failures.
            message = str(exc)
            executions.append(
                failed_execution_record(
                    calls[tool_name],
                    plan=plan,
                    tenant_id=tenant_id,
                    user_id=user_id,
                    message=message,
                )
            )
            errors.append({"toolName": tool_name, "message": message})

    if "sky_tree.market.price_band_goods" in calls:
        tool_name = "sky_tree.market.price_band_goods"
        try:
            executions.append(
                execute_price_band_goods(
                    calls[tool_name],
                    artifact_root=artifact_root,
                    plan=plan,
                    price_band_summary=raw_docs.get("sky_tree.market.price_band_summary"),
                    tenant_id=tenant_id,
                    user_id=user_id,
                    base_url=base_url,
                    timeout_sec=timeout_sec,
                    post_json=post_json,
                )
            )
        except Exception as exc:
            message = str(exc)
            base_params = calls[tool_name].get("params") if isinstance(calls[tool_name].get("params"), dict) else {}
            manifest_params = {
                key: value
                for key, value in base_params.items()
                if key not in ("min_price", "max_price", "keywords")
            }
            manifest_params["keywords"] = "|".join(keyword_seeds(plan))
            executions.append(
                failed_execution_record(
                    calls[tool_name],
                    plan=plan,
                    tenant_id=tenant_id,
                    user_id=user_id,
                    message=message,
                    params_override=manifest_params,
                    file_breakdown=[],
                )
            )
            errors.append({"toolName": tool_name, "message": message})

    if "sky_tree.self.goods_metrics_nd" in calls:
        tool_name = "sky_tree.self.goods_metrics_nd"
        try:
            executions.append(
                execute_goods_metrics(
                    calls[tool_name],
                    artifact_root=artifact_root,
                    plan=plan,
                    own_goods_doc=raw_docs.get("sky_tree.self.goods_list"),
                    tenant_id=tenant_id,
                    user_id=user_id,
                    base_url=base_url,
                    timeout_sec=timeout_sec,
                    post_json=post_json,
                )
            )
        except Exception as exc:
            message = str(exc)
            executions.append(
                failed_execution_record(
                    calls[tool_name],
                    plan=plan,
                    tenant_id=tenant_id,
                    user_id=user_id,
                    message=message,
                )
            )
            errors.append({"toolName": tool_name, "message": message})

    success_count = len([item for item in executions if item.get("status") == "success"])
    expected_count = len(executions)
    manifest: dict[str, Any] = {
        "taskId": plan.get("taskId") or "",
        "skillName": "shelf-market-intelligence",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "source": {
            "provider": "sky_tree_market_insight",
            "baseUrl": base_url,
            "tenantId": tenant_id,
            "userId": user_id,
        },
        "categoryProfile": {
            "categoryId": category_id,
            "categoryName": category.get("categoryName"),
        },
        "toolExecutions": executions,
        "overallStatus": "complete" if not errors and success_count == expected_count else "partial",
        "gapsSummary": f"All {success_count} tools executed successfully. {success_count}/{expected_count} success."
        if not errors and success_count == expected_count
        else f"{success_count}/{expected_count} tools executed successfully; {len(errors)} tool(s) failed.",
    }
    if errors:
        manifest["dataGaps"] = [
            {
                "gapType": "tool_execution_failed",
                "source": item["toolName"],
                "message": item["message"],
            }
            for item in errors
        ]

    write_json(manifest_output, manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Sky Tree shelf collection plan and write raw shelf manifest.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--collection-plan", type=Path)
    parser.add_argument("--manifest-output", type=Path)
    parser.add_argument("--timeout-sec", type=int, default=60)
    args = parser.parse_args()

    manifest = run_collection(
        artifact_root=args.artifact_root,
        collection_plan_path=args.collection_plan,
        manifest_output=args.manifest_output,
        timeout_sec=args.timeout_sec,
    )
    output = args.manifest_output or args.artifact_root / "shelf/raw_shelf_manifest.json"
    print(f"shelf raw manifest: {output}")
    print(f"overallStatus={manifest['overallStatus']} toolExecutions={len(manifest['toolExecutions'])}")


if __name__ == "__main__":
    main()
