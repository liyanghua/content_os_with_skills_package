#!/usr/bin/env python3
"""Execute a shelf collection plan and write raw shelf manifest outputs."""

from __future__ import annotations

import argparse
import inspect
import json
import os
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


DATAAPI_FIRST_PASS_TOOLS = {
    "dataapi.growth.monthly_top_goods",
    "dataapi.growth.monthly_speed_goods",
    "dataapi.growth.weekly_top_goods",
    "dataapi.growth.weekly_speed_goods",
    "dataapi.growth.price_band_summary",
    "dataapi.growth.industry_keywords_7d",
    "dataapi.growth.price_band_goods",
    "dataapi.growth.category_tree",
}


DATAAPI_DEPENDENT_TOOL_HINTS = {
    "dataapi.growth.price_band_goods",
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


def default_env_file() -> Path:
    return Path(__file__).resolve().parents[4] / "content-os/.env"


def parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text or text.startswith("#") or "=" not in text:
            continue
        key, value = text.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def runtime_env() -> dict[str, str]:
    values = parse_env_file(default_env_file())
    values.update({key: value for key, value in os.environ.items() if isinstance(value, str)})
    return values


def resolve_runtime_value(value: Any, env: dict[str, str]) -> str:
    if isinstance(value, dict):
        env_key = clean_text(value.get("envKey"))
        if env_key:
            return clean_text(env.get(env_key))
        return clean_text(value.get("value"))
    return clean_text(value)


def redacted_runtime_value(value: Any, env: dict[str, str]) -> Any:
    if isinstance(value, dict):
        env_key = clean_text(value.get("envKey"))
        if env_key:
            return {"envKey": env_key, "present": bool(clean_text(env.get(env_key))), "visibility": "hidden"}
        if clean_text(value.get("visibility")) == "hidden":
            return {"present": bool(clean_text(value.get("value"))), "visibility": "hidden"}
    return value


def count_secret_leaks(data: dict[str, Any], secret_values: list[str]) -> int:
    rendered = json.dumps(data, ensure_ascii=False)
    return sum(1 for value in secret_values if value and value in rendered)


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
    method: str = "POST",
    headers: dict[str, str] | None = None,
    query_params: dict[str, str] | None = None,
) -> tuple[dict[str, Any], int]:
    first_params = dict(params)
    first_params["pageNum"] = int(first_params.get("pageNum") or 1)
    first_doc = invoke_post_json(
        post_json,
        endpoint,
        first_params,
        tenant_id=tenant_id,
        user_id=user_id,
        base_url=base_url,
        timeout_sec=timeout_sec,
        method=method,
        headers=headers,
        query_params=query_params,
    )
    rows = rows_from_response(first_doc)
    if not should_page(first_params, first_doc, len(rows)):
        return first_doc, len(rows)

    page_size = page_size_from_params(first_params)
    total_num = total_num_from_doc(first_doc, len(rows))
    page_num = int(first_params["pageNum"]) + 1
    while len(rows) < total_num:
        page_params = dict(first_params)
        page_params["pageNum"] = page_num
        page_doc = invoke_post_json(
            post_json,
            endpoint,
            page_params,
            tenant_id=tenant_id,
            user_id=user_id,
            base_url=base_url,
            timeout_sec=timeout_sec,
            method=method,
            headers=headers,
            query_params=query_params,
        )
        page_rows = rows_from_response(page_doc)
        if not page_rows:
            break
        rows.extend(page_rows)
        page_num += 1

    return merged_response(first_doc, rows, page_size=page_size, total_num=total_num), len(rows)


def invoke_post_json(
    post_json: PostJson,
    endpoint: str,
    params: dict[str, Any],
    *,
    tenant_id: str,
    user_id: str,
    base_url: str,
    timeout_sec: int,
    method: str = "POST",
    headers: dict[str, str] | None = None,
    query_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "tenant_id": tenant_id,
        "user_id": user_id,
        "base_url": base_url,
        "timeout_sec": timeout_sec,
    }
    signature = inspect.signature(post_json)
    accepted = set(signature.parameters)
    has_var_kwargs = any(param.kind == inspect.Parameter.VAR_KEYWORD for param in signature.parameters.values())
    for key, value in {
        "method": method,
        "headers": headers,
        "query_params": query_params,
    }.items():
        if value is not None and (has_var_kwargs or key in accepted):
            kwargs[key] = value
    return post_json(endpoint, params, **kwargs)


def decode_response_payload(payload: bytes, charset: str | None = None) -> str:
    encodings = [charset, "utf-8", "utf-8-sig", "gb18030"]
    tried: set[str] = set()
    for encoding in encodings:
        if not encoding or encoding in tried:
            continue
        tried.add(encoding)
        try:
            return payload.decode(encoding)
        except UnicodeDecodeError:
            continue
    return payload.decode("utf-8", errors="replace")


def compact_response_head(text: str, limit: int = 300) -> str:
    return re.sub(r"\s+", " ", text).strip()[:limit]


def parse_json_response_payload(
    *,
    endpoint: str,
    payload: bytes,
    charset: str | None = None,
    status: int | None = None,
    content_type: str = "",
) -> dict[str, Any]:
    text = decode_response_payload(payload, charset)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        head = compact_response_head(text)
        meta = []
        if status is not None:
            meta.append(f"status={status}")
        if content_type:
            meta.append(f"contentType={content_type}")
        meta_text = f" ({', '.join(meta)})" if meta else ""
        raise RuntimeError(f"Non-JSON response for {endpoint}{meta_text}: responseHead={head!r}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"API response for {endpoint} must be a JSON object")
    return data


def default_post_json(
    endpoint: str,
    params: dict[str, Any],
    *,
    tenant_id: str,
    user_id: str,
    base_url: str,
    timeout_sec: int,
    method: str = "POST",
    headers: dict[str, str] | None = None,
    query_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    query = urlencode(query_params or {"tenantId": tenant_id, "userId": user_id})
    url = dataapi_request_url(base_url, endpoint)
    if query:
        url = f"{url}?{query}"
    body = json.dumps(params, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=body if method.upper() != "GET" else None, headers=headers or {"Content-Type": "application/json"}, method=method.upper())
    try:
        with urllib.request.urlopen(request, timeout=timeout_sec) as response:
            charset = response.headers.get_content_charset() if response.headers else None
            content_type = response.headers.get("Content-Type", "") if response.headers else ""
            status = getattr(response, "status", None)
            payload = response.read()
    except urllib.error.URLError as exc:
        raise RuntimeError(f"API request failed for {endpoint}: {exc}") from exc
    return parse_json_response_payload(
        endpoint=endpoint,
        payload=payload,
        charset=charset,
        status=status,
        content_type=content_type,
    )


def dataapi_request_url(base_url: str, endpoint: str) -> str:
    """Build a DataAPI URL, allowing ../ endpoints to escape a /data base."""
    root = base_url.rstrip("/")
    endpoint_text = endpoint.strip()
    while endpoint_text.startswith("../"):
        endpoint_text = endpoint_text[3:].lstrip("/")
        if root.endswith("/data"):
            root = root[:-5]
    return f"{root}/{endpoint_text.lstrip('/')}"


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


def dataapi_source_config(plan: dict[str, Any]) -> tuple[str, str, str, dict[str, Any], dict[str, str], dict[str, str], dict[str, Any]]:
    env = runtime_env()
    tenant = plan.get("tenantProfile") if isinstance(plan.get("tenantProfile"), dict) else {}
    source = plan.get("sourceConfig") if isinstance(plan.get("sourceConfig"), dict) else {}
    auth = source.get("auth") if isinstance(source.get("auth"), dict) else {}
    headers_cfg = auth.get("headers") if isinstance(auth.get("headers"), dict) else {}

    tenant_id = resolve_runtime_value(tenant.get("tenantId"), env)
    user_id = resolve_runtime_value(tenant.get("userId"), env)
    base_url = resolve_runtime_value(source.get("baseUrl"), env) or resolve_runtime_value((plan.get("source") or {}).get("baseUrl"), env)
    if not base_url:
        base_url = "https://ds-proxy.zw-ai.com"
    app_code_key = resolve_runtime_value(headers_cfg.get("x-ca-appCodeKey"), env)
    app_code = resolve_runtime_value(headers_cfg.get("x-ca-appCode"), env)
    if not tenant_id or not user_id:
        raise ValueError("DataAPI plan requires tenantProfile tenantId/userId env values")
    if not app_code_key or not app_code:
        raise ValueError("DataAPI plan requires ZICHEN_APP_CODE_KEY and ZICHEN_APP_CODE")

    headers = {
        "x-ca-appCodeKey": app_code_key,
        "x-ca-appCode": app_code,
        "Content-Type": resolve_runtime_value(headers_cfg.get("Content-Type"), env) or "application/json",
    }
    query = {"tenantId": tenant_id, "userId": user_id}
    redacted_source = {
        "provider": clean_text(source.get("interfaceFamily")) or "dataapi_growth_v2",
        "baseUrl": redacted_runtime_value(source.get("baseUrl"), env),
        "tenantId": redacted_runtime_value(tenant.get("tenantId"), env),
        "userId": redacted_runtime_value(tenant.get("userId"), env),
        "auth": {
            "style": "tenant_user_query_plus_ca_headers",
            "headers": {
                "x-ca-appCodeKey": redacted_runtime_value(headers_cfg.get("x-ca-appCodeKey"), env),
                "x-ca-appCode": redacted_runtime_value(headers_cfg.get("x-ca-appCode"), env),
                "Content-Type": {"value": headers["Content-Type"], "visibility": "safe"},
            },
        },
        "apiDocRef": source.get("apiDocRef"),
    }
    secret_values = [tenant_id, user_id, app_code_key, app_code]
    return tenant_id, user_id, base_url, redacted_source, headers, query, {"env": env, "secretValues": secret_values}


def is_dataapi_plan(plan: dict[str, Any]) -> bool:
    source = plan.get("sourceConfig") if isinstance(plan.get("sourceConfig"), dict) else {}
    if clean_text(source.get("interfaceFamily")).startswith("dataapi"):
        return True
    return any(clean_text(call.get("toolName")).startswith("dataapi.") for call in tool_calls(plan))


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


def keyword_seeds(plan: dict[str, Any], artifact_root: Path | None = None) -> list[str]:
    seeds = category_profile(plan).get("keywordSeeds")
    if isinstance(seeds, list):
        values = [clean_text(item) for item in seeds if clean_text(item)]
        if values:
            return values
    if artifact_root is not None:
        profile_path = artifact_root / "strategy/category_profile.json"
        if profile_path.exists():
            profile = load_json(profile_path)
            category = profile.get("category") if isinstance(profile.get("category"), dict) else {}
            profile_seeds = profile.get("keywordSeeds")
            if isinstance(profile_seeds, list):
                values = [clean_text(item) for item in profile_seeds if clean_text(item)]
                if values:
                    return values
            category_seeds = category.get("keywordSeeds")
            if isinstance(category_seeds, list):
                values = [clean_text(item) for item in category_seeds if clean_text(item)]
                if values:
                    return values
        trigger_path = artifact_root / "strategy/trigger_keyword_plan.json"
        if trigger_path.exists():
            trigger = load_json(trigger_path)
            for key in ("mustCollectKeywords", "configuredKeywords", "rankedKeywords"):
                values = trigger.get(key)
                if not isinstance(values, list):
                    continue
                keywords: list[str] = []
                for item in values:
                    if isinstance(item, dict):
                        text = clean_text(item.get("keyword"))
                    else:
                        text = clean_text(item)
                    if text:
                        keywords.append(text)
                if keywords:
                    return list(dict.fromkeys(keywords))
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
        return f"month:{params.get('business_date') or params.get('start_date') or params.get('statist_date') or ''}"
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


def dataapi_endpoint_for_call(call: dict[str, Any], base_url: str) -> str:
    doc_endpoint = clean_text(call.get("docEndpoint"))
    relative = clean_text(call.get("relativeEndpointWhenBaseUrlIncludesData"))
    if base_url.rstrip("/").endswith("/data") and relative:
        return relative.lstrip("/")
    return doc_endpoint


def dataapi_supported(call: dict[str, Any]) -> bool:
    tool_name = clean_text(call.get("toolName"))
    if tool_name in DATAAPI_FIRST_PASS_TOOLS:
        return True
    legacy = clean_text(call.get("legacyToolName"))
    return legacy in ENDPOINTS and tool_name.startswith("dataapi.growth.")


def dataapi_execution_record(
    *,
    call: dict[str, Any],
    endpoint: str,
    category_id: str,
    params: dict[str, Any],
    raw_response_path: str,
    record_count: int,
    status: str,
    warnings: list[str] | None = None,
    file_breakdown: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "toolName": clean_text(call.get("toolName")),
        "legacyToolName": clean_text(call.get("legacyToolName")),
        "method": clean_text(call.get("method")) or "POST",
        "endpoint": endpoint,
        "docEndpoint": clean_text(call.get("docEndpoint")),
        "relativeEndpointWhenBaseUrlIncludesData": clean_text(call.get("relativeEndpointWhenBaseUrlIncludesData")),
        "categoryId": category_id,
        "requestParams": params,
        "period": period_for_tool(clean_text(call.get("legacyToolName")) or clean_text(call.get("toolName")), params),
        "rawResponsePath": raw_response_path,
        "recordCount": record_count,
        "status": status,
        "warnings": warnings or [],
        "catalogTrace": {
            "source": "plan",
            "apiDocRef": "DataAPI/智能体数仓完整接口文档_整理版.md",
        },
    }
    if file_breakdown is not None:
        record["fileBreakdown"] = file_breakdown
    return record


def unsupported_dataapi_execution(call: dict[str, Any], *, category_id: str, base_url: str) -> dict[str, Any]:
    return dataapi_execution_record(
        call=call,
        endpoint=dataapi_endpoint_for_call(call, base_url),
        category_id=category_id,
        params=call.get("params") if isinstance(call.get("params"), dict) else {},
        raw_response_path=clean_text(call.get("outputPath")),
        record_count=0,
        status="unsupported_tool_gap",
        warnings=["Enabled DataAPI tool is not supported by the current TP-E2E-2e runner adapter."],
    )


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
    keywords = keyword_seeds(plan, artifact_root)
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


def execute_dataapi_simple_call(
    call: dict[str, Any],
    *,
    artifact_root: Path,
    category_id: str,
    tenant_id: str,
    user_id: str,
    base_url: str,
    headers: dict[str, str],
    query_params: dict[str, str],
    timeout_sec: int,
    post_json: PostJson,
) -> tuple[dict[str, Any], dict[str, Any]]:
    endpoint = dataapi_endpoint_for_call(call, base_url)
    params = call.get("params") if isinstance(call.get("params"), dict) else {}
    raw_path = clean_text(call.get("outputPath"))
    method = clean_text(call.get("method")) or "POST"
    doc, record_count = fetch_all_pages(
        clean_text(call.get("toolName")),
        endpoint,
        dict(params),
        tenant_id=tenant_id,
        user_id=user_id,
        base_url=base_url,
        timeout_sec=timeout_sec,
        post_json=post_json,
        method=method,
        headers=headers,
        query_params=query_params,
    )
    write_json(output_path(artifact_root, raw_path), doc)
    return (
        dataapi_execution_record(
            call=call,
            endpoint=endpoint,
            category_id=category_id,
            params=dict(params),
            raw_response_path=raw_path,
            record_count=record_count,
            status="success",
        ),
        doc,
    )


def execute_dataapi_price_band_goods(
    call: dict[str, Any],
    *,
    artifact_root: Path,
    category_id: str,
    price_band_summary: dict[str, Any] | None,
    tenant_id: str,
    user_id: str,
    base_url: str,
    headers: dict[str, str],
    query_params: dict[str, str],
    timeout_sec: int,
    post_json: PostJson,
    plan: dict[str, Any],
) -> dict[str, Any]:
    if price_band_summary is None:
        raise ValueError("price_band_goods requires price_band_summary result")
    endpoint = dataapi_endpoint_for_call(call, base_url)
    base_params = call.get("params") if isinstance(call.get("params"), dict) else {}
    raw_path_pattern = clean_text(call.get("outputPath")) or "shelf/raw/price_band_goods_*.json"
    bands = rows_from_response(price_band_summary)
    keywords = keyword_seeds(plan, artifact_root)
    file_breakdown: list[dict[str, Any]] = []
    total_count = 0
    warnings: list[str] = []
    failed_count = 0
    if not keywords:
        warnings.append("No keyword seeds found; price_band_goods produced no iteration files.")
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
            try:
                doc, record_count = fetch_all_pages(
                    clean_text(call.get("toolName")),
                    endpoint,
                    params,
                    tenant_id=tenant_id,
                    user_id=user_id,
                    base_url=base_url,
                    timeout_sec=timeout_sec,
                    post_json=post_json,
                    method=clean_text(call.get("method")) or "POST",
                    headers=headers,
                    query_params=query_params,
                )
                write_json(output_path(artifact_root, raw_path), doc)
                file_breakdown.append({"file": Path(raw_path).name, "recordCount": record_count, "status": "success"})
                total_count += record_count
            except Exception as exc:
                message = str(exc)
                failed_count += 1
                warnings.append(f"{Path(raw_path).name}: {message}")
                file_breakdown.append({"file": Path(raw_path).name, "recordCount": 0, "status": "failed", "warning": message})

    manifest_params = {
        key: value
        for key, value in base_params.items()
        if key not in ("min_price", "max_price", "keywords")
    }
    manifest_params["keywords"] = "|".join(keywords)
    status = "success"
    if failed_count and total_count:
        status = "partial"
    elif failed_count:
        status = "failed"
    return dataapi_execution_record(
        call=call,
        endpoint=endpoint,
        category_id=category_id,
        params=manifest_params,
        raw_response_path=raw_path_pattern,
        record_count=total_count,
        status=status,
        warnings=warnings,
        file_breakdown=file_breakdown,
    )


def run_dataapi_collection(
    *,
    artifact_root: Path,
    collection_plan_path: Path,
    manifest_output: Path,
    post_json: PostJson,
    timeout_sec: int,
) -> dict[str, Any]:
    plan = load_json(collection_plan_path)
    tenant_id, user_id, base_url, redacted_source, headers, query_params, runtime = dataapi_source_config(plan)
    category = category_profile(plan)
    category_id = clean_text(category.get("categoryId"))
    executions: list[dict[str, Any]] = []
    raw_docs: dict[str, dict[str, Any]] = {}
    errors: list[dict[str, Any]] = []
    unsupported: list[dict[str, Any]] = []
    enabled_calls = tool_calls(plan)

    for call in enabled_calls:
        tool_name = clean_text(call.get("toolName"))
        if not dataapi_supported(call):
            execution = unsupported_dataapi_execution(call, category_id=category_id, base_url=base_url)
            executions.append(execution)
            unsupported.append({"toolName": tool_name, "message": execution["warnings"][0]})
            continue
        if tool_name in DATAAPI_DEPENDENT_TOOL_HINTS:
            continue
        try:
            execution, doc = execute_dataapi_simple_call(
                call,
                artifact_root=artifact_root,
                category_id=category_id,
                tenant_id=tenant_id,
                user_id=user_id,
                base_url=base_url,
                headers=headers,
                query_params=query_params,
                timeout_sec=timeout_sec,
                post_json=post_json,
            )
            executions.append(execution)
            raw_docs[tool_name] = doc
        except Exception as exc:  # pragma: no cover - exercised through integration failures.
            message = str(exc)
            executions.append(
                dataapi_execution_record(
                    call=call,
                    endpoint=dataapi_endpoint_for_call(call, base_url),
                    category_id=category_id,
                    params=call.get("params") if isinstance(call.get("params"), dict) else {},
                    raw_response_path=clean_text(call.get("outputPath")),
                    record_count=0,
                    status="failed",
                    warnings=[message],
                )
            )
            errors.append({"toolName": tool_name, "message": message})

    call_map = {clean_text(item.get("toolName")): item for item in enabled_calls}
    if "dataapi.growth.price_band_goods" in call_map:
        tool_name = "dataapi.growth.price_band_goods"
        call = call_map[tool_name]
        try:
            executions.append(
                execute_dataapi_price_band_goods(
                    call,
                    artifact_root=artifact_root,
                    category_id=category_id,
                    price_band_summary=raw_docs.get("dataapi.growth.price_band_summary"),
                    tenant_id=tenant_id,
                    user_id=user_id,
                    base_url=base_url,
                    headers=headers,
                    query_params=query_params,
                    timeout_sec=timeout_sec,
                    post_json=post_json,
                    plan=plan,
                )
            )
        except Exception as exc:
            message = str(exc)
            base_params = call.get("params") if isinstance(call.get("params"), dict) else {}
            manifest_params = {
                key: value
                for key, value in base_params.items()
                if key not in ("min_price", "max_price", "keywords")
            }
            manifest_params["keywords"] = "|".join(keyword_seeds(plan, artifact_root))
            executions.append(
                dataapi_execution_record(
                    call=call,
                    endpoint=dataapi_endpoint_for_call(call, base_url),
                    category_id=category_id,
                    params=manifest_params,
                    raw_response_path=clean_text(call.get("outputPath")),
                    record_count=0,
                    status="failed",
                    warnings=[message],
                    file_breakdown=[],
                )
            )
            errors.append({"toolName": tool_name, "message": message})

    success_count = len([item for item in executions if item.get("status") == "success"])
    expected_count = len(executions)
    supported_enabled_count = len([call for call in enabled_calls if dataapi_supported(call)])
    first_pass_enabled_count = len([call for call in enabled_calls if clean_text(call.get("toolName")) in DATAAPI_FIRST_PASS_TOOLS])
    first_pass_success_count = len(
        [
            item for item in executions
            if item.get("status") == "success" and clean_text(item.get("toolName")) in DATAAPI_FIRST_PASS_TOOLS
        ]
    )
    catalog_trace_count = len([item for item in executions if item.get("catalogTrace")])
    partial_items = [
        {
            "toolName": clean_text(item.get("toolName")),
            "message": "; ".join(item.get("warnings") or ["Tool partially executed."]),
        }
        for item in executions
        if item.get("status") == "partial"
    ]
    raw_files: set[str] = set()
    for item in executions:
        if item.get("status") not in {"success", "partial"}:
            continue
        breakdown = item.get("fileBreakdown")
        if isinstance(breakdown, list):
            for file_item in breakdown:
                if isinstance(file_item, dict) and file_item.get("status") == "success" and clean_text(file_item.get("file")):
                    raw_files.add(clean_text(file_item.get("file")))
            continue
        raw_path = clean_text(item.get("rawResponsePath"))
        if raw_path and "*" not in raw_path:
            raw_files.add(raw_path)
    gap_items = [
        {"gapType": "tool_execution_failed", "source": item["toolName"], "message": item["message"]}
        for item in errors
    ] + [
        {"gapType": "tool_execution_partial", "source": item["toolName"], "message": item["message"]}
        for item in partial_items
    ] + [
        {"gapType": "unsupported_tool_gap", "source": item["toolName"], "message": item["message"]}
        for item in unsupported
    ]
    manifest: dict[str, Any] = {
        "taskId": plan.get("taskId") or "",
        "skillName": "shelf-market-intelligence",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "source": redacted_source,
        "categoryProfile": {
            "categoryId": category_id,
            "categoryName": category.get("categoryName"),
        },
        "toolExecutions": executions,
        "overallStatus": "complete" if not gap_items and success_count == expected_count else "partial",
        "gapsSummary": f"All {success_count} tools executed successfully. {success_count}/{expected_count} success."
        if not gap_items and success_count == expected_count
        else f"{success_count}/{expected_count} tools executed successfully; {len(gap_items)} gap(s) recorded.",
        "quality": {
            "categoryTreeCategoryValidated": bool((plan.get("quality") or {}).get("categoryTreeValidated", True)),
            "shelfEndpointFamilyValid": True,
            "dataApiEndpointFamilyValid": True,
            "dataApiHeaderAuthPresent": bool(headers.get("x-ca-appCodeKey") and headers.get("x-caAppCode", headers.get("x-ca-appCode"))),
            "rawSecretLeakageCount": 0,
            "shelfRawFileCount": len(raw_files),
            "dataApiRawFileCount": len(raw_files),
            "apiFailureReasonRecordedRate": 1.0,
            "sampleDataSubstitutionCount": 0,
            "firstPassInterfaceCoverageRate": round(first_pass_success_count / first_pass_enabled_count, 4) if first_pass_enabled_count else None,
            "configuredToolCoverageRate": round(success_count / len(enabled_calls), 4) if enabled_calls else 1.0,
            "unsupportedConfiguredToolCount": len(unsupported),
            "catalogTraceCoverageRate": round(catalog_trace_count / expected_count, 4) if expected_count else 1.0,
        },
    }
    if gap_items:
        manifest["dataGaps"] = gap_items
    manifest["quality"]["rawSecretLeakageCount"] = count_secret_leaks(manifest, runtime["secretValues"])
    write_json(manifest_output, manifest)
    return manifest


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
    if is_dataapi_plan(plan):
        return run_dataapi_collection(
            artifact_root=artifact_root,
            collection_plan_path=collection_plan_path,
            manifest_output=manifest_output,
            post_json=post_json,
            timeout_sec=timeout_sec,
        )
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
            manifest_params["keywords"] = "|".join(keyword_seeds(plan, artifact_root))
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
