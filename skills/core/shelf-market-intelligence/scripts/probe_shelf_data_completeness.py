#!/usr/bin/env python3
"""Probe DataAPI shelf endpoint availability without producing business conclusions."""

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
OWN_GOODS_SEED_TOOL = "dataapi.shelf.goods_list_by_user_ids"
OWN_GOODS_SEED_TOOLS = [
    "dataapi.shelf.dim_ind_goods_m",
    OWN_GOODS_SEED_TOOL,
]
ALLOWED_STATUSES = {
    "available",
    "empty_data",
    "parameter_error",
    "api_error",
    "skipped_missing_dependency",
    "failed",
    "unsupported",
}


def endpoint(
    tool_name: str,
    group: str,
    method: str,
    doc_endpoint: str,
    *,
    downstream_role: str,
    proof_power: str,
    recommended_stage: str,
    body: dict[str, Any] | None = None,
    query: dict[str, Any] | None = None,
    requires: list[str] | None = None,
    known_doc_issues: list[str] | None = None,
) -> dict[str, Any]:
    if doc_endpoint.startswith("/data/"):
        relative = doc_endpoint.removeprefix("/data/").lstrip("/")
    else:
        relative = "../" + doc_endpoint.lstrip("/")
    return {
        "toolName": tool_name,
        "group": group,
        "method": method,
        "docEndpoint": doc_endpoint,
        "relativeEndpointWhenBaseUrlIncludesData": relative,
        "body": body or {},
        "query": query or {},
        "requires": requires or [],
        "downstreamRole": downstream_role,
        "proofPower": proof_power,
        "recommendedStage": recommended_stage,
        "knownDocIssues": known_doc_issues or [],
    }


CANDIDATE_ENDPOINTS: list[dict[str, Any]] = [
    endpoint(
        "dataapi.shelf.category_analysis_y",
        "category_metric_context",
        "POST",
        "/data/ads_category_analysis_y",
        downstream_role="category_context",
        proof_power="diagnostic",
        recommended_stage="now",
        body={"cid": "{categoryId}", "start_date": "{monthStart}", "end_date": "{monthEnd}", "pageNum": 1, "pageSize": 2},
    ),
    endpoint(
        "dataapi.shelf.category_analysis_m",
        "category_metric_context",
        "POST",
        "/data/ads_category_analysis_m",
        downstream_role="category_context",
        proof_power="diagnostic",
        recommended_stage="now",
        body={"cid": "{categoryId}", "start_date": "{monthStart}", "end_date": "{monthEnd}", "pageNum": 1, "pageSize": 2},
    ),
    endpoint(
        "dataapi.shelf.category_growth_stats_y",
        "category_metric_context",
        "POST",
        "/data/ads_category_growth_stats_y",
        downstream_role="category_context",
        proof_power="diagnostic",
        recommended_stage="next_phase",
        body={"cid": "{categoryId}", "start_date": "{monthStart}", "end_date": "{monthEnd}", "pageNum": 1, "pageSize": 2},
    ),
    endpoint(
        "dataapi.shelf.page_module_metric_d",
        "category_metric_context",
        "GET",
        "/data/ads_page_module_metric_d",
        downstream_role="metric_availability",
        proof_power="diagnostic",
        recommended_stage="now",
        query={"page_module": "热销商品", "date_type": "month", "cate_id": "{categoryId}"},
    ),
    endpoint(
        "dataapi.shelf.data_source_cate_trade_d",
        "category_metric_context",
        "POST",
        "/data/ads_data_source_cate_trade_d",
        downstream_role="metric_availability",
        proof_power="diagnostic",
        recommended_stage="now",
        body={"business_date": "{monthStart}", "date_type": "month", "page_module": "热销商品", "cate_id": "{categoryId}"},
    ),
    endpoint(
        "dataapi.shelf.competition_pattern_analysis_v3",
        "competition_benchmark",
        "POST",
        "/data/competition_pattern_analysis_v3",
        downstream_role="competitor_benchmark",
        proof_power="proxy",
        recommended_stage="now",
        body={"cid": "{categoryId}", "statist_date": "{monthStart}", "pageNum": 1, "pageSize": 2},
    ),
    endpoint(
        "dataapi.shelf.shop_competition_pattern_analysis_v3",
        "competition_benchmark",
        "POST",
        "/data/shop_competition_pattern_analysis_v3",
        downstream_role="competitor_benchmark",
        proof_power="proxy",
        recommended_stage="now",
        body={"cid": "{categoryId}", "statist_date": "{monthStart}", "user_id": "{userId}", "pageNum": 1, "pageSize": 2},
    ),
    endpoint(
        "dataapi.shelf.ads_cust_competition_pattern_m",
        "competition_benchmark",
        "GET",
        "/data/ads_cust_competition_pattern_m",
        downstream_role="own_competition_position",
        proof_power="reverse",
        recommended_stage="now",
        query={"statist_date": "{monthStart}", "cid": "{categoryId}", "pageNum": 1, "pageSize": 2},
    ),
    endpoint(
        "dataapi.shelf.dim_ind_goods_m",
        "competition_benchmark",
        "POST",
        "/data/dim_ind_goods_m",
        downstream_role="competitor_goods_dimension",
        proof_power="proxy",
        recommended_stage="next_phase",
        body={"cid": "{categoryId}", "statist_date": "{monthStart}", "pageNum": 1, "pageSize": 2},
    ),
    endpoint(
        "dataapi.shelf.ads_shop_analysis_m",
        "competition_benchmark",
        "POST",
        "/data/ads_shop_analysis_m",
        downstream_role="shop_competition_structure",
        proof_power="proxy",
        recommended_stage="next_phase",
        body={"cid": "{categoryId}", "statist_date": "{monthStart}", "pageNum": 1, "pageSize": 2},
    ),
    endpoint(
        "dataapi.shelf.category_top300_analysis",
        "competition_benchmark",
        "POST",
        "/data/ads_rpt_category_top300_analysis",
        downstream_role="top_goods_structure",
        proof_power="proxy",
        recommended_stage="now",
        body={"cid": "{categoryId}", "statist_date": "{monthStart}", "pageNum": 1, "pageSize": 2},
    ),
    endpoint(
        "dataapi.shelf.goods_list_by_user_ids",
        "own_goods_operation",
        "POST",
        "/data/goods/list/byUserIds",
        downstream_role="own_goods_inventory",
        proof_power="reverse",
        recommended_stage="now",
        query={"userIdList": "{userId}", "pageNum": 1, "pageSize": 2},
    ),
    endpoint(
        "dataapi.shelf.agent_dim_goods_shop_basic_all",
        "own_goods_operation",
        "POST",
        "/agent/dim_goods_shop_basic_all",
        downstream_role="own_goods_inventory",
        proof_power="reverse",
        recommended_stage="now",
        query={"goods_ids": "{goodsIdsCsv}"},
        requires=["goodsIdsCsv"],
    ),
    endpoint(
        "dataapi.shelf.mature_plan_agg_nd",
        "own_goods_operation",
        "POST",
        "/goods/ads_mature_plan_agg_nd",
        downstream_role="own_operation_metrics",
        proof_power="reverse",
        recommended_stage="now",
        body={"biz_date": "{weekEnd}", "three_level": "{categoryName}", "tnd": "7d", "pageNum": 1, "pageSize": 2, "user_id": "{userId}", "goods_id_list": "{goodsIdsCsv}"},
        requires=["goodsIdsCsv"],
    ),
    endpoint(
        "dataapi.shelf.goods_fact_item_summary_d",
        "own_goods_operation",
        "POST",
        "/data/goods/ads_fact_item_summary_d",
        downstream_role="own_operation_metrics",
        proof_power="reverse",
        recommended_stage="now",
        body={"goods_id_list": "{goodsIdsCsv}", "start_date": "{weekEnd}", "end_date": "{weekEnd}", "pageNum": 1, "pageSize": 2},
        query={"userIdList": "{userId}"},
        requires=["goodsIdsCsv"],
    ),
    endpoint(
        "dataapi.shelf.agent_goods_id_fact_item_summary_d",
        "own_goods_operation",
        "POST",
        "/agent/goods_id/ads_fact_item_summary_d",
        downstream_role="own_operation_metrics",
        proof_power="reverse",
        recommended_stage="now",
        query={"goods_id": "{firstGoodsId}", "start_time": "{weekEnd}", "end_time": "{weekEnd}"},
        requires=["firstGoodsId"],
    ),
    endpoint(
        "dataapi.shelf.goods_fact_item_summary_nd",
        "own_goods_operation",
        "POST",
        "/data/goods/ads_fact_item_summary_nd",
        downstream_role="own_operation_metrics",
        proof_power="reverse",
        recommended_stage="next_phase",
        body={"goods_id_list": "{quotedGoodsIds}", "start_date": "{weekStart}", "end_date": "{weekEnd}", "pageNum": 1, "pageSize": 2},
        requires=["goodsIdsCsv"],
        known_doc_issues=["返回示例为空对象；返回字段说明为空"],
    ),
    endpoint(
        "dataapi.shelf.goods_task_cm",
        "own_goods_operation",
        "POST",
        "/data/goods/ads_goods_shop_goods_task_cm",
        downstream_role="own_operation_metrics",
        proof_power="reverse",
        recommended_stage="now",
        query={"data_type": "商品", "pageNum": 1, "pageSize": 2, "biz_month_list": "{quotedMonthYm}", "goods_id_list": "{quotedGoodsIds}"},
        requires=["goodsIdsCsv"],
    ),
    endpoint(
        "dataapi.shelf.goods_task_cw",
        "own_goods_operation",
        "POST",
        "/data/goods/ads_goods_shop_goods_task_cw",
        downstream_role="own_operation_metrics",
        proof_power="reverse",
        recommended_stage="now",
        query={"biz_date_list": "{quotedWeekEnd}", "pageNum": 1, "pageSize": 2, "goods_id_list": "{quotedGoodsIds}"},
        requires=["goodsIdsCsv"],
    ),
    endpoint(
        "dataapi.shelf.get_main_image_info",
        "product_proof",
        "POST",
        "/get_main_image_info",
        downstream_role="visual_proof",
        proof_power="diagnostic",
        recommended_stage="action_phase",
        query={"goods_id_list": "{goodsIdsCsv}"},
        requires=["goodsIdsCsv"],
    ),
    endpoint(
        "dataapi.shelf.main_detail_analysis",
        "product_proof",
        "POST",
        "/analysis/main_detail_p",
        downstream_role="detail_page_proof",
        proof_power="diagnostic",
        recommended_stage="action_phase",
        query={"goods_ids": "{goodsIdsCsv}"},
        requires=["goodsIdsCsv"],
        known_doc_issues=["返回示例为空对象；返回字段说明为空"],
    ),
    endpoint(
        "dataapi.shelf.ecommerce_visual_analysis_m",
        "product_proof",
        "POST",
        "/data/cust/ads_ecommerce_visual_analysis_m",
        downstream_role="visual_proof",
        proof_power="diagnostic",
        recommended_stage="action_phase",
        query={"start_date": "{monthStart}", "end_date": "{monthEnd}", "goods_id": "{firstGoodsId}"},
        requires=["firstGoodsId"],
        known_doc_issues=["返回示例为空对象"],
    ),
    endpoint(
        "dataapi.shelf.goods_visual_analysis_m",
        "product_proof",
        "GET",
        "/data/cust/ads_goods_visual_analysis_m",
        downstream_role="visual_proof",
        proof_power="diagnostic",
        recommended_stage="action_phase",
        query={"start_date": "{monthStart}", "end_date": "{monthEnd}", "goods_id": "{firstGoodsId}"},
        requires=["firstGoodsId"],
        known_doc_issues=["返回示例为空对象；返回字段说明为空"],
    ),
    endpoint(
        "dataapi.shelf.ec_goods_visual_analysis_m",
        "product_proof",
        "GET",
        "/data/cust/ads_ec_goods_visual_analysis_m",
        downstream_role="visual_proof",
        proof_power="diagnostic",
        recommended_stage="action_phase",
        query={"start_date": "{monthStart}", "end_date": "{monthEnd}", "goods_id": "{firstGoodsId}"},
        requires=["firstGoodsId"],
        known_doc_issues=["返回示例为空对象"],
    ),
    endpoint(
        "dataapi.shelf.positive_comment_data",
        "review_question",
        "POST",
        "/get_positive_comment_data",
        downstream_role="review_positive_evidence",
        proof_power="direct",
        recommended_stage="action_phase",
        query={"goods_id_list": "{goodsIdsCsv}"},
        requires=["goodsIdsCsv"],
    ),
    endpoint(
        "dataapi.shelf.product_comment_content2",
        "review_question",
        "POST",
        "/product_comment_content2",
        downstream_role="purchase_barrier_review",
        proof_power="direct",
        recommended_stage="action_phase",
        query={"commodity_id_list": "{goodsIdsCsv}"},
        requires=["goodsIdsCsv"],
    ),
    endpoint(
        "dataapi.shelf.product_question_content2",
        "review_question",
        "POST",
        "/product_question_content2",
        downstream_role="purchase_barrier_question",
        proof_power="direct",
        recommended_stage="action_phase",
        query={"commodity_id_list": "{goodsIdsCsv}"},
        requires=["goodsIdsCsv"],
    ),
    endpoint(
        "dataapi.shelf.taotian_comment_keywords",
        "review_question",
        "POST",
        "/agent/taotian_comment_keywords",
        downstream_role="review_keyword_evidence",
        proof_power="direct",
        recommended_stage="action_phase",
        query={"goods_id_list": "{goodsIdsCsv}"},
        requires=["goodsIdsCsv"],
    ),
    endpoint(
        "dataapi.shelf.ads_ad_flow_goods_7d",
        "traffic_link_validation",
        "GET",
        "/data/cust/ads_ad_flow_goods_7d",
        downstream_role="traffic_validation",
        proof_power="diagnostic",
        recommended_stage="action_phase",
        query={"pageNum": 1, "pageSize": 2, "user_id_list": "{userId}", "category_name": "{categoryName}"},
    ),
    endpoint(
        "dataapi.shelf.ads_ad_flow_plan_goods_promotion_7d",
        "traffic_link_validation",
        "GET",
        "/data/cust/ads_ad_flow_plan_goods_promotion_7d",
        downstream_role="traffic_validation",
        proof_power="diagnostic",
        recommended_stage="action_phase",
        query={"pageNum": 1, "pageSize": 2, "user_id_list": "{userId}", "category_name": "{categoryName}"},
    ),
    endpoint(
        "dataapi.shelf.ads_ad_flow_plan_goods_keyword_7d",
        "traffic_link_validation",
        "GET",
        "/data/cust/ads_ad_flow_plan_goods_keyword_7d",
        downstream_role="traffic_validation",
        proof_power="diagnostic",
        recommended_stage="action_phase",
        query={"pageNum": 1, "pageSize": 2, "user_id_list": "{userId}", "cate_name": "{categoryName}"},
    ),
    endpoint(
        "dataapi.shelf.goods_ad_data_summary",
        "traffic_link_validation",
        "POST",
        "/data/goods/goods_ad_data_summary",
        downstream_role="traffic_validation",
        proof_power="diagnostic",
        recommended_stage="action_phase",
        query={"goods_id": "{firstGoodsId}", "start_statist_date": "{weekStart}", "end_statist_date": "{weekEnd}"},
        requires=["firstGoodsId"],
    ),
    endpoint(
        "dataapi.shelf.goods_wxt_goods_ad_data_sr",
        "traffic_link_validation",
        "POST",
        "/data/goods/ads_wxt_goods_ad_data_sr",
        downstream_role="traffic_validation",
        proof_power="diagnostic",
        recommended_stage="action_phase",
        body={"goods_id_list": "{goodsIdsCsv}", "start_date": "{weekStart}", "end_date": "{weekEnd}", "pageNum": 1, "pageSize": 2},
        requires=["goodsIdsCsv"],
    ),
    endpoint(
        "dataapi.shelf.goods_promotion_paid_metrics_summary_d",
        "traffic_link_validation",
        "POST",
        "/data/goods/ads_promotion_paid_metrics_summary_d",
        downstream_role="traffic_validation",
        proof_power="diagnostic",
        recommended_stage="action_phase",
        body={"goods_id_list": "{goodsIdsCsv}", "start_date": "{weekStart}", "end_date": "{weekEnd}", "pageNum": 1, "pageSize": 2},
        requires=["goodsIdsCsv"],
    ),
]


def load_json(path: Path) -> dict[str, Any]:
    return SHELF.load_json(path)


def write_json(path: Path, data: dict[str, Any]) -> None:
    SHELF.write_json(path, data)


def clean_text(value: Any) -> str:
    return SHELF.clean_text(value)


def rows_from_response(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return SHELF.rows_from_response(doc)


def endpoint_for(base_url: str, doc_endpoint: str, relative_when_data_base: str) -> str:
    if base_url.rstrip("/").endswith("/data"):
        return relative_when_data_base.lstrip("/")
    return doc_endpoint


def resolved_url_family(base_url: str, doc_endpoint: str, endpoint_value: str) -> str:
    if base_url.rstrip("/").endswith("/data"):
        if endpoint_value.startswith("../"):
            return "api_root_relative"
        return "data_base_relative"
    if doc_endpoint.startswith("/data/"):
        return "doc_data_absolute"
    return "doc_api_root_absolute"


def safe_filename(value: Any) -> str:
    text = clean_text(value)
    if not text:
        return "empty"
    return re.sub(r"[^\w\u4e00-\u9fff.-]+", "_", text).strip("_") or "empty"


def format_value(value: Any, context: dict[str, str]) -> Any:
    if isinstance(value, str):
        result = value
        for key, replacement in context.items():
            result = result.replace("{" + key + "}", replacement)
        return result
    if isinstance(value, dict):
        return {key: format_value(item, context) for key, item in value.items()}
    if isinstance(value, list):
        return [format_value(item, context) for item in value]
    return value


def drop_empty_params(params: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in params.items() if value not in (None, "")}


def redact_params(params: dict[str, Any]) -> dict[str, Any]:
    sensitive = {"tenantId", "userId", "user_id", "user_id_list", "userIdList", "operate_id"}
    redacted: dict[str, Any] = {}
    for key, value in params.items():
        if key in sensitive:
            redacted[key] = "<runtime>"
        else:
            redacted[key] = value
    return redacted


def raw_path_for(tool_name: str) -> str:
    return f"shelf/probe/raw/{safe_filename(tool_name.replace('.', '_'))}.json"


def extract_goods_ids_from_doc(doc: dict[str, Any], limit: int, seen: list[str]) -> None:
    for row in rows_from_response(doc):
        value = row.get("goods_id") or row.get("goodsId") or row.get("commodity_id") or row.get("i_id")
        text = clean_text(value)
        if text and text not in seen:
            seen.append(text)
            if len(seen) >= limit:
                return


def collect_goods_ids_from_paths(paths: list[Path], limit: int = 5) -> list[str]:
    goods_ids: list[str] = []
    for path in paths:
        if not path.exists():
            continue
        try:
            extract_goods_ids_from_doc(load_json(path), limit, goods_ids)
        except Exception:
            continue
        if len(goods_ids) >= limit:
            break
    return goods_ids


def collect_market_sample_goods_ids(artifact_root: Path, limit: int = 5) -> list[str]:
    candidates = [
        artifact_root / "shelf/raw/monthly_top_goods.json",
        artifact_root / "shelf/raw/monthly_speed_goods.json",
        artifact_root / "shelf/raw/weekly_top_goods.json",
        artifact_root / "shelf/raw/weekly_speed_goods.json",
    ]
    candidates.extend(sorted((artifact_root / "shelf/raw").glob("price_band_goods*.json")))
    return collect_goods_ids_from_paths(candidates, limit)


def collect_own_goods_ids(artifact_root: Path, limit: int = 5) -> list[str]:
    goods_ids, _source = collect_own_goods_seed(artifact_root, limit)
    return goods_ids


def collect_own_goods_seed(artifact_root: Path, limit: int = 5) -> tuple[list[str], str]:
    candidates = [
        ("shelf.raw.own_goods", artifact_root / "shelf/raw/own_goods.json"),
        ("shelf.raw.own_goods_metrics_nd", artifact_root / "shelf/raw/own_goods_metrics_nd.json"),
        ("dataapi.shelf.dim_ind_goods_m", artifact_root / "shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json"),
        ("dataapi.shelf.goods_list_by_user_ids", artifact_root / "shelf/probe/raw/dataapi_shelf_goods_list_by_user_ids.json"),
        ("dataapi.shelf.agent_dim_goods_shop_basic_all", artifact_root / "shelf/probe/raw/dataapi_shelf_agent_dim_goods_shop_basic_all.json"),
    ]
    for source, path in candidates:
        goods_ids = collect_goods_ids_from_paths([path], limit)
        if goods_ids:
            return goods_ids, source
    for path in sorted((artifact_root / "shelf/raw").glob("*own*goods*.json")):
        goods_ids = collect_goods_ids_from_paths([path], limit)
        if goods_ids:
            return goods_ids, f"shelf.raw.{path.name}"
    return [], ""


def month_ym(value: str) -> str:
    return value[:7] if len(value) >= 7 else value


def response_fields(doc: dict[str, Any]) -> list[str]:
    fields: set[str] = set()
    for row in rows_from_response(doc):
        fields.update(str(key) for key in row)
    if fields:
        return sorted(fields)
    return sorted(str(key) for key in doc.keys())


def is_parameter_error_message(message: str) -> bool:
    lowered = message.lower()
    return any(
        pattern in lowered
        for pattern in [
            "required parameter",
            "required parameters",
            "request parameter error",
            "does not exist",
            "can not cast",
            "cannot cast",
            "cast literal",
            "参数",
        ]
    )


def is_api_error_message(message: str) -> bool:
    lowered = message.lower()
    return any(
        pattern in lowered
        for pattern in [
            "non-json response",
            "nullpointerexception",
            "contenttype=application/cbor",
            "http error",
            "request processing failed",
            "server error",
        ]
    )


def classify_response(doc: dict[str, Any]) -> tuple[str, int, list[str]]:
    rows = rows_from_response(doc)
    if rows:
        return "available", len(rows), []
    code = clean_text(doc.get("code"))
    msg = clean_text(doc.get("msg") or doc.get("message"))
    if code and code != "200":
        warning = msg or f"API returned code={code}"
        if code == "10005" or is_parameter_error_message(warning):
            return "parameter_error", 0, [warning]
        return "api_error", 0, [warning]
    if not doc:
        return "empty_data", 0, ["Response is an empty JSON object; interface may be unavailable for this tenant/category or documentation is incomplete."]
    return "empty_data", 0, ["Response contains no data.result rows."]


def classify_exception(exc: Exception) -> str:
    message = str(exc)
    if is_parameter_error_message(message):
        return "parameter_error"
    if is_api_error_message(message):
        return "api_error"
    return "api_error"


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


def build_context(plan: dict[str, Any], tenant_id: str, user_id: str, goods_ids: list[str]) -> dict[str, str]:
    category = SHELF.category_profile(plan)
    dates = SHELF.date_range(plan)
    month_start = clean_text(dates.get("monthStartDate") or dates.get("businessDate"))
    month_end = clean_text(dates.get("monthEndDate") or month_start)
    week_start = clean_text(dates.get("weekStartDate") or dates.get("businessDate") or month_start)
    week_end = clean_text(dates.get("weekEndDate") or week_start)
    goods_csv = ",".join(goods_ids)
    return {
        "categoryId": clean_text(category.get("categoryId")),
        "categoryName": clean_text(category.get("categoryName")),
        "industryId": clean_text(category.get("industryId")),
        "industryName": clean_text(category.get("industryName")),
        "monthStart": month_start,
        "monthEnd": month_end,
        "monthYm": month_ym(month_start),
        "quotedMonthYm": f"'{month_ym(month_start)}'" if month_ym(month_start) else "",
        "weekStart": week_start,
        "weekEnd": week_end,
        "quotedWeekEnd": f"'{week_end}'" if week_end else "",
        "tenantId": tenant_id,
        "userId": user_id,
        "goodsIdsCsv": goods_csv,
        "quotedGoodsIds": ",".join(f"'{item}'" for item in goods_ids),
        "firstGoodsId": goods_ids[0] if goods_ids else "",
    }


def missing_requirements(spec: dict[str, Any], context: dict[str, str]) -> list[str]:
    return [key for key in spec.get("requires", []) if not clean_text(context.get(key))]


def skipped_record(spec: dict[str, Any], context: dict[str, str], missing: list[str]) -> dict[str, Any]:
    return {
        "probeId": spec["toolName"],
        "toolName": spec["toolName"],
        "group": spec["group"],
        "method": spec["method"],
        "endpoint": "",
        "docEndpoint": spec["docEndpoint"],
        "relativeEndpointWhenBaseUrlIncludesData": spec["relativeEndpointWhenBaseUrlIncludesData"],
        "requestBodyParams": {},
        "requestQueryParams": {},
        "status": "skipped_missing_dependency",
        "recordCount": 0,
        "fieldCoverage": [],
        "requiredParamsPresent": False,
        "downstreamRole": spec["downstreamRole"],
        "proofPower": spec["proofPower"],
        "recommendedStage": spec["recommendedStage"],
        "warnings": [f"Missing required runtime input: {', '.join(missing)}"],
        "rawResponsePath": "",
        "knownDocIssues": spec.get("knownDocIssues", []),
        "catalogTrace": {"source": "DataAPI/智能体数仓完整接口文档_整理版.md"},
    }


def execute_probe(
    spec: dict[str, Any],
    *,
    artifact_root: Path,
    context: dict[str, str],
    post_json: PostJson,
    tenant_id: str,
    user_id: str,
    base_url: str,
    headers: dict[str, str],
    runtime_query: dict[str, str],
    timeout_sec: int,
) -> dict[str, Any]:
    missing = missing_requirements(spec, context)
    if missing:
        return skipped_record(spec, context, missing)

    body = drop_empty_params(format_value(spec["body"], context))
    spec_query = drop_empty_params(format_value(spec["query"], context))
    endpoint_value = endpoint_for(base_url, spec["docEndpoint"], spec["relativeEndpointWhenBaseUrlIncludesData"])
    url_family = resolved_url_family(base_url, spec["docEndpoint"], endpoint_value)
    query = dict(runtime_query)
    query.update({key: str(value) for key, value in spec_query.items()})
    raw_path = raw_path_for(spec["toolName"])
    warnings = list(spec.get("knownDocIssues", []))

    try:
        doc = call_dataapi(
            post_json=post_json,
            endpoint=endpoint_value,
            method=spec["method"],
            body_params=body,
            query_params=query,
            tenant_id=tenant_id,
            user_id=user_id,
            base_url=base_url,
            headers=headers,
            timeout_sec=timeout_sec,
        )
        status, record_count, response_warnings = classify_response(doc)
        warnings.extend(response_warnings)
        write_json(artifact_root / raw_path, doc)
        fields = response_fields(doc)
    except Exception as exc:
        status = classify_exception(exc)
        record_count = 0
        fields = []
        warnings.append(str(exc))

    return {
        "probeId": spec["toolName"],
        "toolName": spec["toolName"],
        "group": spec["group"],
        "method": spec["method"],
        "endpoint": endpoint_value,
        "docEndpoint": spec["docEndpoint"],
        "relativeEndpointWhenBaseUrlIncludesData": spec["relativeEndpointWhenBaseUrlIncludesData"],
        "resolvedUrlFamily": url_family,
        "requestBodyParams": redact_params(body),
        "requestQueryParams": redact_params(query),
        "status": status,
        "recordCount": record_count,
        "fieldCoverage": fields,
        "requiredParamsPresent": True,
        "downstreamRole": spec["downstreamRole"],
        "proofPower": spec["proofPower"],
        "recommendedStage": spec["recommendedStage"],
        "warnings": warnings,
        "rawResponsePath": raw_path if status not in {"api_error", "failed"} else "",
        "knownDocIssues": spec.get("knownDocIssues", []),
        "catalogTrace": {"source": "DataAPI/智能体数仓完整接口文档_整理版.md"},
    }


def gap_items(executions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    gaps: list[dict[str, Any]] = []
    for item in executions:
        if item["status"] == "available":
            continue
        gaps.append(
            {
                "gapType": item["status"],
                "source": item["toolName"],
                "message": "; ".join(item.get("warnings") or [item["status"]]),
                "downstreamRole": item.get("downstreamRole"),
            }
        )
    return gaps


def ratio(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 1.0
    return round(numerator / denominator, 4)


def render_report(path: Path, probe: dict[str, Any]) -> None:
    lines = [
        "# Shelf Data Completeness Probe",
        "",
        f"- 类目：{probe['categoryProfile'].get('categoryName')} / {probe['categoryProfile'].get('categoryId')}",
        f"- 生成时间：{probe['createdAt']}",
        "- 边界：本报告只判断接口可用性，不生成机会卡、动作卡或评分。",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---:|",
    ]
    for key, value in probe["quality"].items():
        lines.append(f"| `{key}` | {value} |")
    lines.extend(["", "## Endpoint Matrix", "", "| Group | Tool | Status | Records | Role | Stage |", "|---|---|---:|---:|---|---|"])
    for item in probe["probeExecutions"]:
        lines.append(
            f"| {item['group']} | `{item['toolName']}` | {item['status']} | {item['recordCount']} | {item['downstreamRole']} | {item['recommendedStage']} |"
        )
    gaps = probe.get("dataGaps") or []
    if gaps:
        lines.extend(["", "## Gaps", ""])
        for gap in gaps:
            lines.append(f"- `{gap['source']}`: {gap['message']}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_probe(
    *,
    artifact_root: Path,
    collection_plan_path: Path | None = None,
    output_path: Path | None = None,
    post_json: PostJson = SHELF.default_post_json,
    timeout_sec: int = 60,
) -> dict[str, Any]:
    collection_plan_path = collection_plan_path or artifact_root / "shelf/shelf_collection_plan_dataapi_v2.json"
    output_path = output_path or artifact_root / "shelf/probe/shelf_data_completeness_probe.json"
    plan = load_json(collection_plan_path)
    tenant_id, user_id, base_url, redacted_source, headers, runtime_query, runtime = SHELF.dataapi_source_config(plan)
    market_goods_ids = collect_market_sample_goods_ids(artifact_root)
    own_goods_ids, own_goods_seed_source = collect_own_goods_seed(artifact_root)
    context = build_context(plan, tenant_id, user_id, own_goods_ids)
    category = SHELF.category_profile(plan)

    executions: list[dict[str, Any]] = []
    executed_seed_tools: set[str] = set()
    seed_specs = [spec for tool in OWN_GOODS_SEED_TOOLS for spec in CANDIDATE_ENDPOINTS if spec["toolName"] == tool]
    for seed_spec in seed_specs:
        if own_goods_ids:
            break
        seed_execution = execute_probe(
            seed_spec,
            artifact_root=artifact_root,
            context=context,
            post_json=post_json,
            tenant_id=tenant_id,
            user_id=user_id,
            base_url=base_url,
            headers=headers,
            runtime_query=runtime_query,
            timeout_sec=timeout_sec,
        )
        executed_seed_tools.add(seed_spec["toolName"])
        executions.append(seed_execution)
        own_goods_ids, own_goods_seed_source = collect_own_goods_seed(artifact_root)
        context = build_context(plan, tenant_id, user_id, own_goods_ids)

    for spec in CANDIDATE_ENDPOINTS:
        if spec["toolName"] in executed_seed_tools:
            continue
        executions.append(
            execute_probe(
                spec,
                artifact_root=artifact_root,
                context=context,
                post_json=post_json,
                tenant_id=tenant_id,
                user_id=user_id,
                base_url=base_url,
                headers=headers,
                runtime_query=runtime_query,
                timeout_sec=timeout_sec,
            )
        )

    gaps = gap_items(executions)
    attempted = [item for item in executions if item["status"] != "skipped_missing_dependency"]
    non_available = [item for item in executions if item["status"] != "available"]
    gaps_with_reason = [item for item in non_available if item.get("warnings")]
    role_count = len([item for item in executions if clean_text(item.get("downstreamRole"))])
    status_taxonomy_count = len([item for item in executions if item["status"] in ALLOWED_STATUSES])
    parameter_misclassified = len(
        [
            item for item in executions
            if item["status"] != "parameter_error" and is_parameter_error_message(" ".join(item.get("warnings") or []))
        ]
    )
    api_misclassified = len(
        [
            item for item in executions
            if item["status"] != "api_error" and is_api_error_message(" ".join(item.get("warnings") or []))
        ]
    )
    non_data_endpoint_count = len([item for item in executions if not clean_text(item.get("docEndpoint")).startswith("/data/")])
    non_data_calibrated_count = len(
        [
            item for item in executions
            if not clean_text(item.get("docEndpoint")).startswith("/data/")
            and (
                clean_text(item.get("relativeEndpointWhenBaseUrlIncludesData")).startswith("../")
                or item.get("resolvedUrlFamily") in {"api_root_relative", "doc_api_root_absolute"}
            )
        ]
    )
    own_market_overlap = set(own_goods_ids).intersection(set(market_goods_ids))

    probe: dict[str, Any] = {
        "taskId": "shelf_data_completeness_probe",
        "skillName": "shelf-market-intelligence",
        "artifactType": "shelf_data_completeness_probe",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "source": redacted_source,
        "categoryProfile": {
            "categoryId": clean_text(category.get("categoryId")),
            "categoryName": clean_text(category.get("categoryName")),
            "industryId": clean_text(category.get("industryId")),
            "industryName": clean_text(category.get("industryName")),
        },
        "sampleInputs": {
            "sampleGoodsIdCount": len(own_goods_ids),
            "sampleGoodsIds": own_goods_ids,
            "ownGoodsIdCount": len(own_goods_ids),
            "ownGoodsIds": own_goods_ids,
            "ownGoodsSeedSource": own_goods_seed_source,
            "marketSampleGoodsIdCount": len(market_goods_ids),
            "marketSampleGoodsIds": market_goods_ids,
        },
        "probeExecutions": executions,
        "overallStatus": "complete" if not gaps else "partial",
        "quality": {
            "probeRunnerImplemented": True,
            "candidateEndpointCount": len(CANDIDATE_ENDPOINTS),
            "probeAttemptCoverageRate": ratio(len(attempted), len(CANDIDATE_ENDPOINTS)),
            "availableEndpointCount": len([item for item in executions if item["status"] == "available"]),
            "emptyEndpointCount": len([item for item in executions if item["status"] == "empty_data"]),
            "parameterErrorEndpointCount": len([item for item in executions if item["status"] == "parameter_error"]),
            "apiErrorEndpointCount": len([item for item in executions if item["status"] == "api_error"]),
            "failedEndpointCount": len([item for item in executions if item["status"] == "failed"]),
            "skippedMissingDependencyCount": len([item for item in executions if item["status"] == "skipped_missing_dependency"]),
            "gapReasonCoverageRate": ratio(len(gaps_with_reason), len(non_available)),
            "downstreamRoleCoverageRate": ratio(role_count, len(executions)),
            "nonDataEndpointUrlCalibrationCoverageRate": ratio(non_data_calibrated_count, non_data_endpoint_count),
            "parameterErrorMisclassifiedCount": parameter_misclassified,
            "apiErrorMisclassifiedCount": api_misclassified,
            "ownGoodsSeedResolved": bool(own_goods_ids),
            "ownGoodsMarketGoodsMixingCount": len(own_market_overlap),
            "probeStatusTaxonomyCoverageRate": ratio(status_taxonomy_count, len(executions)),
            "sampleDataSubstitutionCount": 0,
            "rawSecretLeakageCount": 0,
        },
    }
    if gaps:
        probe["dataGaps"] = gaps
    probe["quality"]["rawSecretLeakageCount"] = SHELF.count_secret_leaks(probe, runtime["secretValues"])
    write_json(output_path, probe)
    render_report(output_path.with_suffix(".md"), probe)
    return probe


def main() -> None:
    parser = argparse.ArgumentParser(description="Probe DataAPI shelf endpoint completeness.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--collection-plan", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timeout-sec", type=int, default=60)
    args = parser.parse_args()

    probe = run_probe(
        artifact_root=args.artifact_root,
        collection_plan_path=args.collection_plan,
        output_path=args.output,
        timeout_sec=args.timeout_sec,
    )
    output = args.output or args.artifact_root / "shelf/probe/shelf_data_completeness_probe.json"
    print(f"shelf completeness probe: {output}")
    print(f"overallStatus={probe['overallStatus']} candidateEndpointCount={probe['quality']['candidateEndpointCount']}")


if __name__ == "__main__":
    main()
