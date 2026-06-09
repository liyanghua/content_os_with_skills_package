#!/usr/bin/env python3
"""Build full shelf evidence candidates from raw shelf manifest data."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def raw_rows(doc: Any) -> list[dict[str, Any]]:
    if isinstance(doc, list):
        return [item for item in doc if isinstance(item, dict)]
    if not isinstance(doc, dict):
        return []
    for key in ("result", "records", "rows", "items", "list"):
        value = doc.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
    for key in ("data", "result"):
        rows = raw_rows(doc.get(key))
        if rows:
            return rows
    return []


def clean_text(value: Any) -> str:
    if value in (None, ""):
        return ""
    return str(value).strip()


def compact_multiline(value: Any) -> str:
    text = clean_text(value)
    if not text:
        return ""
    return " / ".join(part.strip() for part in text.replace("\r", "\n").split("\n") if part.strip())


def first_present(row: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return value
    return None


def set_fact(target: dict[str, Any], key: str, value: Any) -> None:
    if value not in (None, ""):
        target[key] = value


def to_float(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    try:
        return float(str(value).replace(",", ""))
    except ValueError:
        return 0.0


def price_band_label(min_price: Any, max_price: Any) -> str:
    min_text = clean_text(min_price)
    max_text = clean_text(max_price)
    if min_text and max_text:
        return f"{min_text}-{max_text}"
    if min_text:
        return f"{min_text}+"
    if max_text:
        return f"0-{max_text}"
    return ""


def price_band_parts_from_path(raw_path: Path) -> tuple[str, str, str]:
    stem = raw_path.stem
    prefix = "price_band_goods_"
    if not stem.startswith(prefix):
        return "", "", ""
    parts = stem[len(prefix):].split("_", 2)
    if len(parts) != 3:
        return "", "", ""
    min_price, max_price, keyword = parts
    return min_price, "" if max_price == "inf" else max_price, keyword


def raw_path_for_source_ref(raw_file: Path, artifact_root: Path) -> str:
    try:
        return str(raw_file.resolve().relative_to(artifact_root.resolve()))
    except ValueError:
        return str(raw_file)


def execution_raw_files(execution: dict[str, Any], artifact_root: Path) -> list[Path]:
    raw_response_path = clean_text(execution.get("rawResponsePath"))
    files: list[Path] = []
    breakdown = execution.get("fileBreakdown")
    if isinstance(breakdown, list) and breakdown:
        raw_dir = Path(raw_response_path).parent if raw_response_path else Path("shelf/raw")
        for item in breakdown:
            if not isinstance(item, dict):
                continue
            filename = clean_text(item.get("file"))
            if not filename:
                continue
            candidate = (artifact_root / raw_dir / filename).resolve()
            if candidate.exists():
                files.append(candidate)
    if not files and raw_response_path:
        pattern = artifact_root / raw_response_path
        matches = sorted(pattern.parent.glob(pattern.name)) if any(char in pattern.name for char in "*?[") else [pattern]
        files = [path.resolve() for path in matches if path.exists()]
    deduped: list[Path] = []
    seen: set[Path] = set()
    for raw_file in files:
        if raw_file in seen:
            continue
        seen.add(raw_file)
        deduped.append(raw_file)
    return deduped


def source_ref(
    execution: dict[str, Any],
    *,
    raw_file: Path,
    record_index: int | None,
    artifact_root: Path,
    category: dict[str, Any],
    aggregate_key: str = "",
) -> dict[str, Any]:
    ref: dict[str, Any] = {
        "toolName": execution.get("toolName"),
        "endpoint": execution.get("endpoint"),
        "rawPath": raw_path_for_source_ref(raw_file, artifact_root),
    }
    if record_index is not None:
        ref["recordIndex"] = record_index
    if aggregate_key:
        ref["aggregateKey"] = aggregate_key
    for key in ("tenantId", "userId", "period"):
        set_fact(ref, key, execution.get(key))
    if isinstance(execution.get("requestParams"), dict):
        ref["requestParams"] = execution["requestParams"]
    set_fact(ref, "categoryId", execution.get("categoryId") or category.get("categoryId"))
    for key in (
        "fallbackForCategoryId",
        "fallbackForCategoryName",
        "fallbackCategoryName",
        "fallbackReason",
    ):
        set_fact(ref, key, execution.get(key))
    if execution.get("fallbackForCategoryId"):
        set_fact(ref, "targetCategoryId", execution.get("fallbackForCategoryId"))
        set_fact(ref, "fallbackCategoryId", execution.get("categoryId"))
    return {key: value for key, value in ref.items() if value not in (None, "")}


def candidate_id(sub_type: str, raw_file: Path, index: int | str) -> str:
    safe_stem = "".join(char if char.isalnum() else "_" for char in raw_file.stem).strip("_")
    return f"shelf_{sub_type}_{safe_stem}_{index}"


def common_goods_facts(row: dict[str, Any]) -> dict[str, Any]:
    facts: dict[str, Any] = {}
    set_fact(facts, "categoryId", first_present(row, "cid", "c_id", "category_id", "categoryId"))
    set_fact(facts, "categoryName", first_present(row, "category_name", "categoryName"))
    set_fact(facts, "goodsId", first_present(row, "goods_id", "goodsId", "i_id"))
    set_fact(facts, "goodsName", first_present(row, "goods_name", "goodsName", "name"))
    set_fact(facts, "goodsUrl", first_present(row, "goods_url", "goodsUrl"))
    set_fact(facts, "shopUrl", first_present(row, "shop_url", "shopUrl"))
    set_fact(facts, "shopId", first_present(row, "shop_id", "shopId"))
    set_fact(facts, "shopName", first_present(row, "shop_name", "shopName"))
    set_fact(facts, "brandName", first_present(row, "brand_name", "brandName"))
    set_fact(facts, "pic", first_present(row, "goods_img", "pic", "imageUrl", "mainImageUrl"))
    set_fact(facts, "goodsKeywords", compact_multiline(first_present(row, "goods_keywords", "keywords")))
    set_fact(facts, "aiGoodsKeywords", compact_multiline(first_present(row, "ai_goods_keywords", "aiGoodsKeywords")))
    set_fact(facts, "unitPrice", first_present(row, "unit_price", "unitPrice", "per_price"))
    set_fact(facts, "salesRevenue", first_present(row, "sales_revenue", "salesRevenue"))
    set_fact(facts, "salesRevenueMoM", first_present(row, "sales_revenue_month_month", "salesRevenueMoM"))
    set_fact(facts, "salesRevenueYoY", first_present(row, "sales_revenue_yearonyear", "salesRevenueYoY"))
    set_fact(facts, "salesRatio", first_present(row, "sales_ratio", "salesRatio"))
    set_fact(facts, "rank", first_present(row, "rank"))
    set_fact(facts, "lastMonthRank", first_present(row, "last_month_rank", "lastMonthRank"))
    set_fact(facts, "lastWeekRank", first_present(row, "last_week_rank", "lastWeekRank"))
    set_fact(facts, "weekRank", first_present(row, "week_rank", "weekRank"))
    set_fact(facts, "numTotal", first_present(row, "num_total", "numTotal"))
    set_fact(facts, "numPayersInterval", first_present(row, "num_payers_interval", "pay_buyers", "payBuyers"))
    set_fact(facts, "numVisitorsInterval", first_present(row, "num_visitors_interval", "visitors"))
    set_fact(facts, "statistDate", first_present(row, "statist_date", "business_date", "statistDate"))
    set_fact(facts, "firstSaleDate", first_present(row, "first_sale_date", "firstSaleDate"))
    set_fact(facts, "sellingPoint", first_present(row, "selling_point", "sellingPoint"))
    set_fact(facts, "visualAnalysis", first_present(row, "visual_analysis", "visualAnalysis"))
    set_fact(facts, "speedType", first_present(row, "speed_type", "speedType"))
    set_fact(facts, "gmsi", first_present(row, "gmsi"))
    set_fact(facts, "material", first_present(row, "material"))
    return facts


def price_band_summary_facts(row: dict[str, Any]) -> dict[str, Any]:
    facts: dict[str, Any] = {}
    min_price = first_present(row, "min_price", "minPrice")
    max_price = first_present(row, "max_price", "maxPrice")
    set_fact(facts, "categoryId", first_present(row, "cid", "category_id", "categoryId"))
    set_fact(facts, "categoryName", first_present(row, "category_name", "categoryName"))
    set_fact(facts, "minPrice", min_price)
    set_fact(facts, "maxPrice", max_price)
    set_fact(facts, "priceBand", price_band_label(min_price, max_price))
    set_fact(facts, "salesRevenue", first_present(row, "sales_revenue", "salesRevenue"))
    set_fact(facts, "businessDate", first_present(row, "business_date", "businessDate"))
    return facts


def price_band_goods_facts(row: dict[str, Any], raw_file: Path) -> dict[str, Any]:
    path_min_price, path_max_price, path_keyword = price_band_parts_from_path(raw_file)
    min_price = first_present(row, "min_price", "minPrice") or path_min_price
    max_price = first_present(row, "max_price", "maxPrice") or path_max_price
    facts = common_goods_facts(row)
    set_fact(facts, "sourceKeyword", path_keyword or first_present(row, "sourceKeyword", "keyword"))
    set_fact(facts, "minPrice", min_price)
    set_fact(facts, "maxPrice", max_price)
    set_fact(facts, "priceBand", price_band_label(min_price, max_price))
    set_fact(facts, "payBuyers", first_present(row, "pay_buyers", "payBuyers"))
    set_fact(facts, "visitors", first_present(row, "visitors"))
    set_fact(facts, "businessDate", first_present(row, "business_date", "businessDate"))
    return facts


def own_product_facts(row: dict[str, Any]) -> dict[str, Any]:
    facts = common_goods_facts(row)
    set_fact(facts, "channel", first_present(row, "channel"))
    set_fact(facts, "newOldFlag", first_present(row, "new_old_flag", "newOldFlag"))
    set_fact(facts, "productLevel", first_present(row, "product_level_2", "productLevel"))
    set_fact(facts, "created", first_present(row, "created"))
    set_fact(facts, "diagnosisGrade", first_present(row, "diagnosis_grade", "diagnosisGrade"))
    set_fact(facts, "diagnosisContent", first_present(row, "diagnosis_content", "diagnosisContent"))
    return facts


def own_product_performance_facts(row: dict[str, Any]) -> dict[str, Any]:
    facts = own_product_facts(row)
    set_fact(facts, "statistDate", first_present(row, "statist_date", "statistDate"))
    set_fact(facts, "visitors", first_present(row, "visitors"))
    set_fact(facts, "searchVisitors", first_present(row, "search_visitors", "searchVisitors"))
    set_fact(facts, "realAmount", first_present(row, "real_amount", "realAmount"))
    set_fact(facts, "realQty", first_present(row, "real_qty", "realQty"))
    set_fact(facts, "realBuyers", first_present(row, "real_buyers", "realBuyers"))
    set_fact(facts, "payPercent", first_present(row, "pay_percent", "payPercent"))
    set_fact(facts, "refundPercent", first_present(row, "refund_percent", "refundPercent"))
    set_fact(facts, "avgStayTime", first_present(row, "avg_stay_time", "avgStayTime"))
    set_fact(facts, "uvValue", first_present(row, "uv_value", "uvValue"))
    set_fact(facts, "realUvValue", first_present(row, "real_uv_value", "realUvValue"))
    set_fact(facts, "oldBuyerPayMoney", first_present(row, "old_buyer_pay_money", "oldBuyerPayMoney"))
    set_fact(facts, "orderRefund", first_present(row, "order_refund", "orderRefund"))
    set_fact(facts, "refundAmount", first_present(row, "refund_amount", "refundAmount"))
    return facts


def industry_keyword_7d_facts(row: dict[str, Any]) -> dict[str, Any]:
    facts: dict[str, Any] = {}
    set_fact(facts, "keyword", first_present(row, "keywords", "keyword"))
    set_fact(facts, "categoryId", first_present(row, "category_id", "categoryId"))
    set_fact(facts, "categoryName", first_present(row, "category_name", "categoryName"))
    set_fact(facts, "bizDate", first_present(row, "biz_date", "bizDate"))
    set_fact(facts, "dataSource", first_present(row, "data_source", "dataSource"))
    set_fact(facts, "searchPopularityRange", first_present(row, "search_popularity_range", "searchPopularityRange"))
    set_fact(facts, "searchPopularityStart", first_present(row, "search_popularity_start", "searchPopularityStart"))
    set_fact(facts, "searchPopularityEnd", first_present(row, "search_popularity_end", "searchPopularityEnd"))
    set_fact(facts, "searchPopularityMoM", first_present(row, "search_popularity_mom", "searchPopularityMoM"))
    set_fact(facts, "searchPopularityYoY", first_present(row, "search_popularity_yoy", "searchPopularityYoY"))
    set_fact(facts, "clickRate", first_present(row, "click_rate", "clickRate"))
    set_fact(facts, "clickRateMoM", first_present(row, "click_rate_mom", "clickRateMoM"))
    set_fact(facts, "clickRateYoY", first_present(row, "click_rate_yoy", "clickRateYoY"))
    set_fact(facts, "payBuyersRange", first_present(row, "pay_buyers_range", "payBuyersRange"))
    set_fact(facts, "payBuyersStart", first_present(row, "pay_buyers_start", "payBuyersStart"))
    set_fact(facts, "payBuyersEnd", first_present(row, "pay_buyers_end", "payBuyersEnd"))
    set_fact(facts, "payBuyersMoM", first_present(row, "pay_buyers_mom", "payBuyersMoM"))
    set_fact(facts, "payBuyersYoY", first_present(row, "pay_buyers_yoy", "payBuyersYoY"))
    set_fact(facts, "payRateRange", first_present(row, "pay_rate_range", "payRateRange"))
    set_fact(facts, "payRateStart", first_present(row, "pay_rate_start", "payRateStart"))
    set_fact(facts, "payRateEnd", first_present(row, "pay_rate_end", "payRateEnd"))
    set_fact(facts, "payRateMoM", first_present(row, "pay_rate_mom", "payRateMoM"))
    set_fact(facts, "payRateYoY", first_present(row, "pay_rate_yoy", "payRateYoY"))
    set_fact(facts, "demandSupplyRatio", first_present(row, "demand_supply_ratio", "demandSupplyRatio"))
    set_fact(facts, "demandSupplyRatioMoM", first_present(row, "demand_supply_ratio_mom", "demandSupplyRatioMoM"))
    set_fact(facts, "demandSupplyRatioYoY", first_present(row, "demand_supply_ratio_yoy", "demandSupplyRatioYoY"))
    set_fact(facts, "tmallClickShare", first_present(row, "tmall_click_share", "tmallClickShare"))
    set_fact(facts, "tmallClickShareMoM", first_present(row, "tmall_click_share_mom", "tmallClickShareMoM"))
    set_fact(facts, "tmallClickShareYoY", first_present(row, "tmall_click_share_yoy", "tmallClickShareYoY"))
    return facts


def make_candidate(
    *,
    execution: dict[str, Any],
    raw_file: Path,
    record_index: int,
    artifact_root: Path,
    category: dict[str, Any],
    evidence_type: str,
    sub_type: str,
    facts: dict[str, Any],
    confidence: str = "high",
    limitations: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "candidateId": candidate_id(sub_type, raw_file, f"{record_index + 1:04d}"),
        "evidenceType": evidence_type,
        "subType": sub_type,
        "claim": claim_for_subtype(sub_type, facts),
        "facts": facts,
        "sourceRef": source_ref(
            execution,
            raw_file=raw_file,
            record_index=record_index,
            artifact_root=artifact_root,
            category=category,
        ),
        "confidence": confidence,
        "limitations": limitations or ["Shelf data is a commerce proxy and must not be treated as verified user demand."],
    }


def claim_for_subtype(sub_type: str, facts: dict[str, Any]) -> str:
    name = clean_text(facts.get("goodsName")) or clean_text(facts.get("keyword")) or clean_text(facts.get("priceBand"))
    if sub_type == "price_band_summary":
        return f"Price band {name} has observed shelf revenue."
    if sub_type == "own_product":
        return f"Own product {name} is present in the selected category."
    if sub_type == "own_product_performance":
        return f"Own product {name} has observed operating metrics."
    if sub_type == "keyword_price_demand_proxy":
        return f"Keyword {name} has aggregate shelf activity across price-band goods."
    if sub_type == "industry_keyword_7d":
        return f"Keyword {name} has seven-day search and transaction proxy metrics."
    return f"Goods {name} is observed in shelf market data."


def map_simple_goods(
    execution: dict[str, Any],
    raw_file: Path,
    rows: list[dict[str, Any]],
    *,
    artifact_root: Path,
    category: dict[str, Any],
    sub_type: str,
) -> list[dict[str, Any]]:
    return [
        make_candidate(
            execution=execution,
            raw_file=raw_file,
            record_index=index,
            artifact_root=artifact_root,
            category=category,
            evidence_type="shelfEvidence",
            sub_type=sub_type,
            facts=common_goods_facts(row),
        )
        for index, row in enumerate(rows)
    ]


def map_price_band_summary(
    execution: dict[str, Any],
    raw_file: Path,
    rows: list[dict[str, Any]],
    *,
    artifact_root: Path,
    category: dict[str, Any],
) -> list[dict[str, Any]]:
    return [
        make_candidate(
            execution=execution,
            raw_file=raw_file,
            record_index=index,
            artifact_root=artifact_root,
            category=category,
            evidence_type="shelfEvidence",
            sub_type="price_band_summary",
            facts=price_band_summary_facts(row),
            confidence="medium",
        )
        for index, row in enumerate(rows)
    ]


def map_price_band_goods(
    execution: dict[str, Any],
    raw_file: Path,
    rows: list[dict[str, Any]],
    *,
    artifact_root: Path,
    category: dict[str, Any],
) -> list[dict[str, Any]]:
    return [
        make_candidate(
            execution=execution,
            raw_file=raw_file,
            record_index=index,
            artifact_root=artifact_root,
            category=category,
            evidence_type="shelfEvidence",
            sub_type="price_band_goods",
            facts=price_band_goods_facts(row, raw_file),
        )
        for index, row in enumerate(rows)
    ]


def map_own_product(
    execution: dict[str, Any],
    raw_file: Path,
    rows: list[dict[str, Any]],
    *,
    artifact_root: Path,
    category: dict[str, Any],
) -> list[dict[str, Any]]:
    return [
        make_candidate(
            execution=execution,
            raw_file=raw_file,
            record_index=index,
            artifact_root=artifact_root,
            category=category,
            evidence_type="enterpriseEvidence",
            sub_type="own_product",
            facts=own_product_facts(row),
        )
        for index, row in enumerate(rows)
    ]


def map_own_product_performance(
    execution: dict[str, Any],
    raw_file: Path,
    rows: list[dict[str, Any]],
    *,
    artifact_root: Path,
    category: dict[str, Any],
) -> list[dict[str, Any]]:
    return [
        make_candidate(
            execution=execution,
            raw_file=raw_file,
            record_index=index,
            artifact_root=artifact_root,
            category=category,
            evidence_type="enterpriseEvidence",
            sub_type="own_product_performance",
            facts=own_product_performance_facts(row),
        )
        for index, row in enumerate(rows)
    ]


def map_industry_keyword_7d(
    execution: dict[str, Any],
    raw_file: Path,
    rows: list[dict[str, Any]],
    *,
    artifact_root: Path,
    category: dict[str, Any],
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        facts = industry_keyword_7d_facts(row)
        limitations = ["关键词指标是搜索与交易代理，不可直接等同于已验证需求。"]
        if execution.get("fallbackForCategoryId"):
            set_fact(facts, "targetCategoryId", execution.get("fallbackForCategoryId"))
            set_fact(facts, "targetCategoryName", execution.get("fallbackForCategoryName"))
            set_fact(facts, "fallbackCategoryId", execution.get("categoryId"))
            set_fact(facts, "fallbackCategoryName", execution.get("fallbackCategoryName"))
            set_fact(facts, "fallbackReason", execution.get("fallbackReason"))
            limitations.append(
                "Rows come from a fallback category; use them as category-level search/trend proxy, not native target-category keyword data."
            )
        candidates.append(
            make_candidate(
            execution=execution,
            raw_file=raw_file,
            record_index=index,
            artifact_root=artifact_root,
            category=category,
            evidence_type="engagementEvidence",
            sub_type="industry_keyword_7d",
            facts=facts,
            confidence="medium",
            limitations=limitations,
        )
        )
    return candidates


def coverage_key_for_execution(execution: dict[str, Any], fallback_seen: dict[str, int]) -> str:
    tool_name = clean_text(execution.get("toolName")) or f"unknown_{len(fallback_seen) + 1}"
    fallback_category_id = clean_text(execution.get("categoryId")) if execution.get("fallbackForCategoryId") else ""
    if fallback_category_id:
        return f"{tool_name}__fallback_{fallback_category_id}"
    if tool_name in fallback_seen:
        fallback_seen[tool_name] += 1
        return f"{tool_name}__{fallback_seen[tool_name]}"
    fallback_seen[tool_name] = 0
    return tool_name


Mapper = Callable[[dict[str, Any], Path, list[dict[str, Any]]], list[dict[str, Any]]]


def mapper_for_execution(tool_name: str, endpoint: str) -> tuple[str, Callable[..., list[dict[str, Any]]]] | None:
    if tool_name == "sky_tree.market.monthly_top_goods":
        return "monthly_top_goods", lambda ex, rf, rows, **kw: map_simple_goods(ex, rf, rows, sub_type="monthly_top_goods", **kw)
    if tool_name == "sky_tree.market.monthly_speed_goods":
        return "monthly_speed_goods", lambda ex, rf, rows, **kw: map_simple_goods(ex, rf, rows, sub_type="monthly_speed_goods", **kw)
    if tool_name == "sky_tree.market.weekly_top_goods":
        return "weekly_top_goods", lambda ex, rf, rows, **kw: map_simple_goods(ex, rf, rows, sub_type="weekly_top_goods", **kw)
    if tool_name == "sky_tree.market.weekly_speed_goods":
        return "weekly_speed_goods", lambda ex, rf, rows, **kw: map_simple_goods(ex, rf, rows, sub_type="weekly_speed_goods", **kw)
    if tool_name == "sky_tree.market.price_band_summary":
        return "price_band_summary", map_price_band_summary
    if tool_name == "sky_tree.market.price_band_goods" or "ads_goods_price_range_rank_m" in endpoint:
        return "price_band_goods", map_price_band_goods
    if tool_name == "sky_tree.self.goods_list":
        return "own_product", map_own_product
    if tool_name == "sky_tree.self.goods_metrics_nd":
        return "own_product_performance", map_own_product_performance
    if tool_name == "sky_tree.market.industry_keywords_7d" or "ads_industry_keywords_7d" in endpoint:
        return "industry_keyword_7d", map_industry_keyword_7d
    return None


def keyword_proxy_candidates(
    price_band_candidates: list[dict[str, Any]],
    *,
    execution: dict[str, Any],
    raw_file: Path,
    artifact_root: Path,
    category: dict[str, Any],
) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = defaultdict(lambda: {"goodsCount": 0, "aggregateRevenue": 0.0, "businessDate": ""})
    for candidate in price_band_candidates:
        facts = candidate.get("facts") if isinstance(candidate.get("facts"), dict) else {}
        keyword = clean_text(facts.get("sourceKeyword"))
        if not keyword:
            continue
        grouped[keyword]["goodsCount"] += 1
        grouped[keyword]["aggregateRevenue"] += to_float(facts.get("salesRevenue"))
        if not grouped[keyword]["businessDate"]:
            grouped[keyword]["businessDate"] = clean_text(facts.get("businessDate"))

    candidates: list[dict[str, Any]] = []
    for index, (keyword, values) in enumerate(sorted(grouped.items()), 1):
        facts = {
            "categoryId": category.get("categoryId"),
            "keyword": keyword,
            "goodsCount": values["goodsCount"],
            "aggregateRevenue": round(values["aggregateRevenue"], 2),
        }
        set_fact(facts, "businessDate", values.get("businessDate"))
        candidates.append(
            {
                "candidateId": f"shelf_keyword_price_proxy_{index:03d}",
                "evidenceType": "engagementEvidence",
                "subType": "keyword_price_demand_proxy",
                "claim": claim_for_subtype("keyword_price_demand_proxy", facts),
                "facts": facts,
                "sourceRef": source_ref(
                    execution,
                    raw_file=raw_file,
                    record_index=None,
                    artifact_root=artifact_root,
                    category=category,
                    aggregate_key=f"keyword:{keyword}",
                ),
                "confidence": "medium",
                "limitations": [
                    "Keyword proxy is aggregated from price-band goods records.",
                    "Shelf data is a demand proxy, not final verified user demand.",
                ],
            }
        )
    return candidates


def keyword_7d_pending_gap(execution: dict[str, Any]) -> dict[str, Any] | None:
    status = clean_text(execution.get("status")).lower()
    warnings = execution.get("warnings")
    warning_text = " ".join(clean_text(item) for item in warnings if item) if isinstance(warnings, list) else clean_text(warnings)
    if status in ("pending", "missing", "not_collected") or "待采集" in warning_text or "placeholder" in warning_text.lower():
        return {
            "gapType": "raw_source_pending_collection",
            "source": "sky_tree.market.industry_keywords_7d",
            "endpoint": "/ind-api/data/ads_industry_keywords_7d",
            "message": "近 7 天关键词 raw 已登记待采集占位，但真实接口响应尚未采集；不生成关键词候选证据。",
        }
    return None


def missing_keyword_7d_gap(manifest: dict[str, Any]) -> dict[str, Any] | None:
    executions = manifest.get("toolExecutions")
    if not isinstance(executions, list):
        return None
    keyword_executions: list[dict[str, Any]] = []
    for execution in executions:
        if not isinstance(execution, dict):
            continue
        haystack = " ".join(clean_text(execution.get(key)) for key in ("toolName", "endpoint", "rawResponsePath")).lower()
        if "industry_keywords_7d" in haystack or "ads_industry_keywords_7d" in haystack:
            keyword_executions.append(execution)
    if not keyword_executions:
        return {
            "gapType": "raw_source_not_collected",
            "source": "sky_tree.market.industry_keywords_7d",
            "endpoint": "/ind-api/data/ads_industry_keywords_7d",
            "message": "近 7 天关键词 raw 未采集；接口文档已定义，但本次 raw_shelf_manifest 未包含该 tool execution。",
        }
    for execution in keyword_executions:
        pending_gap = keyword_7d_pending_gap(execution)
        if pending_gap:
            return pending_gap
    target_executions = [item for item in keyword_executions if not item.get("fallbackForCategoryId")]
    fallback_executions = [item for item in keyword_executions if item.get("fallbackForCategoryId")]
    for execution in target_executions:
        status = clean_text(execution.get("status")).lower()
        try:
            record_count = int(execution.get("recordCount") or 0)
        except (TypeError, ValueError):
            record_count = 0
        if status == "success" and record_count == 0:
            gap = {
                "gapType": "target_category_keyword_empty",
                "source": "sky_tree.market.industry_keywords_7d",
                "endpoint": "/ind-api/data/ads_industry_keywords_7d",
                "categoryId": execution.get("categoryId"),
                "categoryName": manifest.get("categoryProfile", {}).get("categoryName") if isinstance(manifest.get("categoryProfile"), dict) else "",
                "message": "目标类目近 7 天关键词接口返回 0 条；如有上级/相邻类目 fallback，仅可作为搜索趋势代理。",
            }
            fallback = next((item for item in fallback_executions if item.get("fallbackForCategoryId") == execution.get("categoryId")), None)
            if fallback:
                set_fact(gap, "fallbackCategoryId", fallback.get("categoryId"))
                set_fact(gap, "fallbackCategoryName", fallback.get("fallbackCategoryName"))
                set_fact(gap, "fallbackReason", fallback.get("fallbackReason"))
            return {key: value for key, value in gap.items() if value not in (None, "")}
    return None


def build_candidates(*, artifact_root: Path, manifest_path: Path | None = None) -> dict[str, Any]:
    manifest_path = manifest_path or artifact_root / "shelf/raw_shelf_manifest.json"
    manifest = load_json(manifest_path)
    category = manifest.get("categoryProfile") if isinstance(manifest.get("categoryProfile"), dict) else {}
    executions = manifest.get("toolExecutions") if isinstance(manifest.get("toolExecutions"), list) else []

    candidates: list[dict[str, Any]] = []
    coverage: dict[str, dict[str, Any]] = {}
    data_gaps: list[dict[str, Any]] = []
    price_band_goods_for_proxy: list[dict[str, Any]] = []
    price_band_execution: dict[str, Any] | None = None
    price_band_proxy_raw_file: Path | None = None
    coverage_seen: dict[str, int] = {}

    for execution in executions:
        if not isinstance(execution, dict):
            continue
        tool_name = clean_text(execution.get("toolName"))
        endpoint = clean_text(execution.get("endpoint"))
        raw_files = execution_raw_files(execution, artifact_root)
        mapping = mapper_for_execution(tool_name, endpoint)
        raw_record_count = 0
        mapped_candidates: list[dict[str, Any]] = []
        if mapping is not None:
            _sub_type, mapper = mapping
            for raw_file in raw_files:
                try:
                    rows = raw_rows(load_json(raw_file))
                except (OSError, json.JSONDecodeError, ValueError):
                    rows = []
                raw_record_count += len(rows)
                mapped_candidates.extend(
                    mapper(
                        execution,
                        raw_file,
                        rows,
                        artifact_root=artifact_root,
                        category=category,
                    )
                )
                if _sub_type == "price_band_goods":
                    price_band_execution = execution
                    price_band_proxy_raw_file = price_band_proxy_raw_file or raw_file
            candidates.extend(mapped_candidates)
            if _sub_type == "price_band_goods":
                price_band_goods_for_proxy.extend(mapped_candidates)
        else:
            for raw_file in raw_files:
                try:
                    raw_record_count += len(raw_rows(load_json(raw_file)))
                except (OSError, json.JSONDecodeError, ValueError):
                    pass

        expected_count = execution.get("recordCount")
        if expected_count in (None, ""):
            expected_count = raw_record_count
        try:
            expected_int = int(expected_count)
        except (TypeError, ValueError):
            expected_int = raw_record_count
        missing = max(expected_int - len(mapped_candidates), 0) if mapping is not None else expected_int
        coverage[coverage_key_for_execution(execution, coverage_seen)] = {
            "status": "mapped" if mapping is not None and missing == 0 else "partial" if mapping is not None else "unmapped",
            "rawRecordCount": expected_int,
            "loadedRawRecordCount": raw_record_count,
            "candidateCount": len(mapped_candidates),
            "missingCandidateCount": missing,
            "rawFileCount": len(raw_files),
        }

    if price_band_execution and price_band_proxy_raw_file:
        candidates.extend(
            keyword_proxy_candidates(
                price_band_goods_for_proxy,
                execution=price_band_execution,
                raw_file=price_band_proxy_raw_file,
                artifact_root=artifact_root,
                category=category,
            )
        )

    keyword_gap = missing_keyword_7d_gap(manifest)
    if keyword_gap:
        data_gaps.append(keyword_gap)

    return {
        "taskId": manifest.get("taskId") or "",
        "skillName": "shelf-market-intelligence",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "categoryProfile": category,
        "sourceManifestRef": raw_path_for_source_ref(manifest_path, artifact_root),
        "evidenceCandidates": candidates,
        "quality": {
            "coverageMode": "full_raw_manifest",
            "rawExecutionCount": len([item for item in executions if isinstance(item, dict)]),
            "candidateCount": len(candidates),
            "candidateCoverage": coverage,
            "dataGaps": data_gaps,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build full shelf evidence candidates from raw shelf manifest.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--shelf-manifest", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    doc = build_candidates(artifact_root=args.artifact_root, manifest_path=args.shelf_manifest)
    output = args.output or args.artifact_root / "shelf/shelf_evidence_candidates.json"
    write_json(output, doc)
    print(f"shelf evidence candidates: {output}")
    print(f"candidateCount={doc['quality']['candidateCount']}")


if __name__ == "__main__":
    main()
