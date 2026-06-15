#!/usr/bin/env python3
"""Build a category-scoped EvidencePack from content and shelf evidence candidates."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONTENT_OS_ROOT = Path(__file__).resolve().parents[4]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage
from skills.shared.contracts.evidence_pack import semantic_coverage, semantic_fields_for_block

FORBIDDEN_TERMS = ["机会", "洞察", "评分", "商业建议", "opportunity", "insight", "score"]

PERSONA_SIGNAL_ROLES = (
    "audienceLaneSupport",
    "scenarioPreference",
    "contentExpressionPreference",
)

BASE_USABLE_FOR = {
    "contentEvidence": ["contentPotential", "visualConsistency"],
    "engagementEvidence": ["contentPotential"],
    "commentEvidence": ["demandStrength"],
    "productEvidence": ["shelfFit"],
    "shelfEvidence": ["shelfFit"],
    "visualEvidence": ["visualConsistency"],
    "enterpriseEvidence": ["ownProductFit"],
    "riskEvidence": ["riskGate"],
}

DEMAND_FORBIDDEN_EVIDENCE_TYPES = {
    "contentEvidence",
    "engagementEvidence",
    "productEvidence",
    "shelfEvidence",
}

TREND_SIGNAL_SUBTYPES = {
    "monthly_speed_goods",
    "weekly_speed_goods",
    "price_band_goods",
    "keyword_price_demand_proxy",
    "industry_keyword_7d",
}

TREND_SIGNAL_FACT_KEYS = {
    "salesRevenueMoM",
    "salesRevenueYoY",
    "searchPopularityMoM",
    "searchPopularityYoY",
    "payBuyersMoM",
    "payBuyersYoY",
    "demandSupplyRatioMoM",
    "demandSupplyRatioYoY",
}

RAW_IMAGE_KEYS = (
    "pic",
    "imageUrl",
    "mainImageUrl",
    "coverUrl",
    "pictUrl",
    "picUrl",
    "goods_img",
)


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def load_optional(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.exists():
        return None
    return load_json(path)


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
    parts = [part.strip() for part in text.replace("\r", "\n").split("\n") if part.strip()]
    return " / ".join(parts)


def first_present(row: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return value
    return None


def set_fact(target: dict[str, Any], key: str, value: Any) -> None:
    if value not in (None, ""):
        target[key] = value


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


def resolve_raw_path(raw_path: str, candidate_file: Path | None, output_dir: Path | None) -> Path | None:
    if not raw_path:
        return None
    path = Path(raw_path)
    if path.is_absolute():
        return path if path.exists() else None

    bases: list[Path] = []
    if candidate_file is not None:
        bases.extend([candidate_file.parent, candidate_file.parent.parent])
    if output_dir is not None:
        bases.extend([output_dir, output_dir.parent, output_dir.parent.parent])
    bases.append(Path.cwd())

    seen: set[Path] = set()
    for base in bases:
        candidate = (base / path).resolve()
        if candidate in seen:
            continue
        seen.add(candidate)
        if candidate.exists():
            return candidate
    return None


def resolve_raw_paths_from_manifest(raw_path: str, manifest_file: Path | None) -> list[Path]:
    if not raw_path:
        return []
    path = Path(raw_path)
    bases: list[Path] = []
    if manifest_file is not None:
        bases.extend([manifest_file.parent, manifest_file.parent.parent])
    bases.append(Path.cwd())

    resolved: list[Path] = []
    seen: set[Path] = set()
    for base in bases:
        pattern = path if path.is_absolute() else base / path
        matches = sorted(pattern.parent.glob(pattern.name)) if any(char in pattern.name for char in "*?[") else [pattern]
        for match in matches:
            candidate = match.resolve()
            if candidate in seen or not candidate.exists():
                continue
            seen.add(candidate)
            resolved.append(candidate)
    return resolved


def raw_path_for_source_ref(raw_file: Path, manifest_file: Path | None) -> str:
    if manifest_file is not None:
        for base in (manifest_file.parent.parent, manifest_file.parent):
            try:
                return str(raw_file.resolve().relative_to(base.resolve()))
            except ValueError:
                continue
    return str(raw_file)


def execution_raw_files(execution: dict[str, Any], manifest_file: Path | None) -> list[Path]:
    raw_response_path = str(execution.get("rawResponsePath") or "")
    files: list[Path] = []
    breakdown = execution.get("fileBreakdown")
    if manifest_file is not None and isinstance(breakdown, list) and breakdown:
        raw_dir = Path(raw_response_path).parent if raw_response_path else Path("shelf/raw")
        for item in breakdown:
            if not isinstance(item, dict):
                continue
            name = clean_text(item.get("file"))
            if not name:
                continue
            candidate = (manifest_file.parent.parent / raw_dir / name).resolve()
            if candidate.exists():
                files.append(candidate)
    if not files:
        files = resolve_raw_paths_from_manifest(raw_response_path, manifest_file)
    deduped: list[Path] = []
    seen: set[Path] = set()
    for raw_file in files:
        resolved = raw_file.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        deduped.append(resolved)
    return deduped


def load_raw_record(candidate: dict[str, Any], candidate_file: Path | None, output_dir: Path | None) -> dict[str, Any]:
    ref = source_ref(candidate)
    raw_path = str(ref.get("rawPath") or "")
    raw_file = resolve_raw_path(raw_path, candidate_file, output_dir)
    if raw_file is None:
        return {}
    try:
        doc = load_json(raw_file)
    except (OSError, json.JSONDecodeError, ValueError):
        return {}
    rows = raw_rows(doc)
    try:
        index = int(ref.get("recordIndex"))
    except (TypeError, ValueError):
        return {}
    if index < 0 or index >= len(rows):
        return {}
    return rows[index]


def enrich_candidate_from_raw(
    candidate: dict[str, Any],
    *,
    candidate_file: Path | None,
    output_dir: Path | None,
) -> dict[str, Any]:
    facts = candidate.get("facts")
    if not isinstance(facts, dict):
        return candidate
    raw = load_raw_record(candidate, candidate_file, output_dir)
    if not raw:
        return candidate

    enriched = dict(candidate)
    enriched_facts = dict(facts)
    for key in RAW_IMAGE_KEYS:
        value = raw.get(key)
        if value in (None, ""):
            continue
        target_key = "pic" if key == "goods_img" else key
        enriched_facts.setdefault(target_key, value)
    enriched["facts"] = enriched_facts
    return enriched


def price_band_goods_facts(row: dict[str, Any], raw_file: Path) -> dict[str, Any]:
    path_min_price, path_max_price, path_keyword = price_band_parts_from_path(raw_file)
    min_price = first_present(row, "min_price", "minPrice") or path_min_price
    max_price = first_present(row, "max_price", "maxPrice") or path_max_price
    facts: dict[str, Any] = {}
    set_fact(facts, "categoryId", first_present(row, "cid", "category_id", "categoryId"))
    set_fact(facts, "categoryName", first_present(row, "category_name", "categoryName"))
    set_fact(facts, "goodsId", first_present(row, "goods_id", "goodsId"))
    set_fact(facts, "goodsName", first_present(row, "goods_name", "goodsName"))
    set_fact(facts, "goodsUrl", first_present(row, "goods_url", "goodsUrl"))
    set_fact(facts, "shopUrl", first_present(row, "shop_url", "shopUrl"))
    set_fact(facts, "shopName", first_present(row, "shop_name", "shopName"))
    set_fact(facts, "shopRegion", first_present(row, "shop_region", "shopRegion"))
    set_fact(facts, "brandName", first_present(row, "brand_name", "brandName"))
    set_fact(facts, "pic", first_present(row, "goods_img", "pic", "imageUrl", "mainImageUrl"))
    set_fact(facts, "sourceKeyword", path_keyword or first_present(row, "sourceKeyword", "keyword"))
    set_fact(facts, "goodsKeywords", compact_multiline(first_present(row, "keywords", "goods_keywords", "ai_goods_keywords")))
    set_fact(facts, "aiGoodsKeywords", compact_multiline(first_present(row, "ai_goods_keywords", "aiGoodsKeywords")))
    set_fact(facts, "minPrice", min_price)
    set_fact(facts, "maxPrice", max_price)
    set_fact(facts, "priceBand", price_band_label(min_price, max_price))
    set_fact(facts, "unitPrice", first_present(row, "unit_price", "unitPrice"))
    set_fact(facts, "salesRevenue", first_present(row, "sales_revenue", "salesRevenue"))
    set_fact(facts, "salesRevenueMoM", first_present(row, "sales_revenue_month_month", "salesRevenueMoM"))
    set_fact(facts, "salesRevenueYoY", first_present(row, "sales_revenue_yearonyear", "salesRevenueYoY"))
    set_fact(facts, "salesRatio", first_present(row, "sales_ratio", "salesRatio"))
    set_fact(facts, "payBuyers", first_present(row, "pay_buyers", "payBuyers"))
    set_fact(facts, "visitors", first_present(row, "visitors"))
    set_fact(facts, "rank", first_present(row, "rank"))
    set_fact(facts, "lastMonthRank", first_present(row, "last_month_rank", "lastMonthRank"))
    set_fact(facts, "sycmRank", first_present(row, "sycm_rank", "sycmRank"))
    set_fact(facts, "sycmLastRank", first_present(row, "sycm_last_rank", "sycmLastRank"))
    set_fact(facts, "numTotal", first_present(row, "num_total", "numTotal"))
    set_fact(facts, "businessDate", first_present(row, "business_date", "businessDate"))
    set_fact(facts, "firstSaleDate", first_present(row, "first_sale_date", "firstSaleDate"))
    set_fact(facts, "sellingPoint", first_present(row, "selling_point", "sellingPoint"))
    set_fact(facts, "visualAnalysis", first_present(row, "visual_analysis", "visualAnalysis"))
    return facts


def industry_keyword_7d_facts(row: dict[str, Any]) -> dict[str, Any]:
    facts: dict[str, Any] = {}
    set_fact(facts, "keyword", first_present(row, "keywords", "keyword"))
    set_fact(facts, "categoryId", first_present(row, "category_id", "categoryId"))
    set_fact(facts, "categoryName", first_present(row, "category_name", "categoryName"))
    set_fact(facts, "bizDate", first_present(row, "biz_date", "bizDate"))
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


def own_product_facts(row: dict[str, Any]) -> dict[str, Any]:
    facts: dict[str, Any] = {}
    set_fact(facts, "categoryId", first_present(row, "cid", "c_id", "category_id", "categoryId"))
    set_fact(facts, "categoryName", first_present(row, "leaf_category", "category_name", "categoryName"))
    set_fact(facts, "goodsId", first_present(row, "goods_id", "goodsId", "i_id"))
    set_fact(facts, "goodsName", first_present(row, "goods_name", "goodsName", "commodity", "name"))
    set_fact(facts, "goodsUrl", first_present(row, "goods_url", "goodsUrl"))
    set_fact(facts, "shopUrl", first_present(row, "shop_url", "shopUrl"))
    set_fact(facts, "shopId", first_present(row, "shop_id", "shopId", "sid"))
    set_fact(facts, "shopName", first_present(row, "shop_name", "shopName", "nick"))
    set_fact(facts, "brandName", first_present(row, "brand_name", "brandName"))
    set_fact(facts, "pic", first_present(row, "main_image_url", "goods_img", "pic", "imageUrl", "mainImageUrl"))
    set_fact(facts, "mainImageUrl", first_present(row, "main_image_url", "mainImageUrl"))
    set_fact(facts, "sellingPoint", first_present(row, "selling_point", "sellingPoint"))
    set_fact(facts, "firstSaleDate", first_present(row, "first_sale_date", "firstSaleDate"))
    set_fact(facts, "leafCategory", first_present(row, "leaf_category", "leafCategory"))
    set_fact(facts, "parentCategoryId", first_present(row, "parent_cid", "parentCategoryId"))
    set_fact(facts, "parentCategoryName", first_present(row, "parent_name", "parentCategoryName"))
    set_fact(facts, "dominantColor", first_present(row, "dominant_color", "dominantColor"))
    set_fact(facts, "imageLayout", first_present(row, "image_layout", "imageLayout"))
    set_fact(facts, "shootingAngle", first_present(row, "shooting_angle", "shootingAngle"))
    set_fact(facts, "region", first_present(row, "region_str", "region"))
    set_fact(facts, "rank", first_present(row, "rank"))
    return facts


def source_ref_for_raw_execution(
    execution: dict[str, Any],
    *,
    raw_file: Path,
    record_index: int,
    manifest_file: Path | None,
    category: dict[str, Any],
) -> dict[str, Any]:
    ref: dict[str, Any] = {
        "toolName": execution.get("toolName"),
        "endpoint": execution.get("endpoint"),
        "rawPath": raw_path_for_source_ref(raw_file, manifest_file),
        "recordIndex": record_index,
    }
    for key in ("tenantId", "userId", "period"):
        set_fact(ref, key, execution.get(key))
    request_params = execution.get("requestParams")
    if isinstance(request_params, dict):
        ref["requestParams"] = request_params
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


def candidate_id_from_raw(sub_type: str, raw_file: Path, index: int) -> str:
    safe_stem = "".join(char if char.isalnum() else "_" for char in raw_file.stem).strip("_")
    return f"raw_{sub_type}_{safe_stem}_{index + 1:04d}"


def candidate_from_price_band_goods_raw(
    execution: dict[str, Any],
    row: dict[str, Any],
    *,
    raw_file: Path,
    record_index: int,
    manifest_file: Path | None,
    category: dict[str, Any],
) -> dict[str, Any]:
    return {
        "candidateId": candidate_id_from_raw("price_band_goods", raw_file, record_index),
        "evidenceType": "shelfEvidence",
        "subType": "price_band_goods",
        "claim": "价格带商品明细包含价格、排名、销售额、趋势和卖点字段，可用于货架承接与竞争空白分析。",
        "facts": price_band_goods_facts(row, raw_file),
        "sourceRef": source_ref_for_raw_execution(
            execution,
            raw_file=raw_file,
            record_index=record_index,
            manifest_file=manifest_file,
            category=category,
        ),
        "confidence": "high",
        "limitations": ["交易与排名字段来自货架代理数据，不能单独代表用户需求。"],
    }


def candidate_from_industry_keyword_7d_raw(
    execution: dict[str, Any],
    row: dict[str, Any],
    *,
    raw_file: Path,
    record_index: int,
    manifest_file: Path | None,
    category: dict[str, Any],
) -> dict[str, Any]:
    facts = industry_keyword_7d_facts(row)
    limitations = ["关键词指标是搜索与交易代理，不可直接等同于已验证需求。"]
    if execution.get("fallbackForCategoryId"):
        set_fact(facts, "targetCategoryId", execution.get("fallbackForCategoryId"))
        set_fact(facts, "targetCategoryName", execution.get("fallbackForCategoryName"))
        set_fact(facts, "fallbackCategoryId", execution.get("categoryId"))
        set_fact(facts, "fallbackCategoryName", execution.get("fallbackCategoryName"))
        set_fact(facts, "fallbackReason", execution.get("fallbackReason"))
        limitations.append("Rows come from a fallback category; use them as category-level search/trend proxy, not native target-category keyword data.")
    return {
        "candidateId": candidate_id_from_raw("industry_keyword_7d", raw_file, record_index),
        "evidenceType": "engagementEvidence",
        "subType": "industry_keyword_7d",
        "claim": "近 7 天关键词指标可作为搜索趋势和供需变化代理。",
        "facts": facts,
        "sourceRef": source_ref_for_raw_execution(
            execution,
            raw_file=raw_file,
            record_index=record_index,
            manifest_file=manifest_file,
            category=category,
        ),
        "confidence": "medium",
        "limitations": limitations,
    }


def candidate_from_own_product_raw(
    execution: dict[str, Any],
    row: dict[str, Any],
    *,
    raw_file: Path,
    record_index: int,
    manifest_file: Path | None,
    category: dict[str, Any],
) -> dict[str, Any]:
    facts = own_product_facts(row)
    return {
        "candidateId": candidate_id_from_raw("own_product", raw_file, record_index),
        "evidenceType": "enterpriseEvidence",
        "subType": "own_product",
        "claim": f"自有商品 {clean_text(facts.get('goodsName')) or clean_text(facts.get('goodsId'))} 已存在于企业商品池，可用于承接能力和动作目标对象绑定。",
        "facts": facts,
        "sourceRef": source_ref_for_raw_execution(
            execution,
            raw_file=raw_file,
            record_index=record_index,
            manifest_file=manifest_file,
            category=category,
        ),
        "confidence": "high",
        "limitations": ["dim_ind_goods_m 是租户商品池，只证明自有商品承接对象存在，不直接证明用户需求。"],
    }


def category_from_inputs(content_doc: dict[str, Any] | None, shelf_doc: dict[str, Any] | None, category_manifest: dict[str, Any] | None, shelf_manifest: dict[str, Any] | None) -> dict[str, Any]:
    for obj in (category_manifest, content_doc, shelf_doc, shelf_manifest):
        if not obj:
            continue
        profile = obj.get("categoryProfile")
        if isinstance(profile, dict) and profile.get("categoryId"):
            return dict(profile)
    raise ValueError("categoryProfile with categoryId is required")


def source_ref(candidate: dict[str, Any]) -> dict[str, Any]:
    ref = candidate.get("sourceRef")
    return dict(ref) if isinstance(ref, dict) else {}


def category_ref(candidate: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]:
    ref = candidate.get("categoryRef")
    if isinstance(ref, dict) and ref.get("categoryId"):
        return {"categoryId": ref.get("categoryId"), "categoryName": ref.get("categoryName")}
    source = source_ref(candidate)
    if source.get("categoryId"):
        return {"categoryId": source.get("categoryId"), "categoryName": fallback.get("categoryName")}
    return {"categoryId": fallback.get("categoryId"), "categoryName": fallback.get("categoryName")}


def raw_excerpt(candidate: dict[str, Any]) -> str | None:
    facts = candidate.get("facts") if isinstance(candidate.get("facts"), dict) else {}
    for key in ("content", "title", "goodsName", "goods_name", "sellingPoint", "selling_point"):
        value = facts.get(key)
        if value not in (None, ""):
            return str(value)[:240]
    return None


def metrics_from_facts(facts: dict[str, Any]) -> dict[str, Any]:
    metric_keys = {
        "likedCount", "collectedCount", "commentCount", "shareCount",
        "likeCount", "salesRevenue", "unitPrice", "salesRatio", "rank",
        "pay_buyers", "visitors", "uv_value", "old_buyer_pay_money",
    }
    return {key: value for key, value in facts.items() if key in metric_keys and value not in (None, "")}


def append_unique(items: list[str], value: str) -> None:
    if value not in items:
        items.append(value)


def has_trend_fact(facts: dict[str, Any]) -> bool:
    return any(facts.get(key) not in (None, "") for key in TREND_SIGNAL_FACT_KEYS)


def usable_for(evidence_type: str, sub_type: str, facts: dict[str, Any]) -> list[str]:
    dimensions = list(BASE_USABLE_FOR.get(evidence_type, []))
    normalized_sub_type = sub_type.strip()

    if normalized_sub_type in TREND_SIGNAL_SUBTYPES or has_trend_fact(facts):
        append_unique(dimensions, "trendStrength")

    if evidence_type in DEMAND_FORBIDDEN_EVIDENCE_TYPES and "demandStrength" in dimensions:
        dimensions = [dimension for dimension in dimensions if dimension != "demandStrength"]

    return dimensions


def normalize_candidate(candidate: dict[str, Any], *, index: int, source_name: str, category: dict[str, Any]) -> dict[str, Any]:
    evidence_type = str(candidate.get("evidenceType") or candidate.get("type") or "")
    if not evidence_type:
        raise ValueError(f"candidate missing evidenceType at index {index}")
    facts = dict(candidate.get("facts")) if isinstance(candidate.get("facts"), dict) else {}
    sub_type = str(candidate.get("subType") or "")
    ref = source_ref(candidate)
    cat_ref = category_ref(candidate, category)
    candidate_metrics = candidate.get("metrics") if isinstance(candidate.get("metrics"), dict) else {}
    metrics = {**candidate_metrics, **metrics_from_facts(facts)}
    confidence = candidate.get("confidence") or "medium"
    limitations = candidate.get("limitations") if isinstance(candidate.get("limitations"), list) else []
    block = {
        "evidenceId": f"ev_{index + 1:05d}",
        "type": evidence_type,
        "subType": sub_type,
        "source": source_name,
        "sourceCandidateId": candidate.get("candidateId") or "",
        "sourceRef": ref,
        "categoryRef": cat_ref,
        "capturedAt": candidate.get("capturedAt"),
        "claim": candidate.get("claim") or "",
        "rawExcerpt": raw_excerpt(candidate),
        "facts": facts,
        "metrics": metrics,
        "confidence": confidence,
        "usableFor": usable_for(evidence_type, sub_type, facts),
        "limitations": limitations,
    }
    block.update(
        semantic_fields_for_block(
            evidence_type=evidence_type,
            sub_type=sub_type,
            source_name=source_name,
            source_candidate_id=str(candidate.get("candidateId") or ""),
            source_ref=ref,
            category_ref=cat_ref,
            facts=facts,
            metrics=metrics,
            confidence=str(confidence),
            limitations=limitations,
        )
    )
    return block


def candidate_items(doc: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not doc:
        return []
    items = doc.get("evidenceCandidates")
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def source_identity(candidate: dict[str, Any]) -> tuple[str, str, str]:
    ref = source_ref(candidate)
    identity_key = ref.get("recordIndex")
    if identity_key in (None, ""):
        identity_key = ref.get("aggregateKey")
    return (
        clean_text(ref.get("toolName")),
        clean_text(ref.get("rawPath")),
        clean_text(identity_key),
    )


def has_raw_record_identity(candidate: dict[str, Any]) -> bool:
    ref = source_ref(candidate)
    return ref.get("recordIndex") not in (None, "")


def shelf_candidate_builder_module() -> Any | None:
    script_path = Path(__file__).resolve().parents[2] / "shelf-market-intelligence/scripts/build_shelf_evidence_candidates.py"
    if not script_path.exists():
        return None
    spec = importlib.util.spec_from_file_location("build_shelf_evidence_candidates", script_path)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def artifact_root_from_manifest(manifest_file: Path | None) -> Path | None:
    if manifest_file is None:
        return None
    # raw_shelf_manifest.json conventionally lives under <artifactRoot>/shelf/.
    if manifest_file.parent.name == "shelf":
        return manifest_file.parent.parent
    return manifest_file.parent


def expected_shelf_candidates_from_manifest(manifest_file: Path | None) -> list[dict[str, Any]]:
    artifact_root = artifact_root_from_manifest(manifest_file)
    if artifact_root is None:
        return []
    module = shelf_candidate_builder_module()
    if module is None or not hasattr(module, "build_candidates"):
        return []
    try:
        doc = module.build_candidates(
            artifact_root=artifact_root,
            manifest_path=manifest_file,
            include_probe_own_goods=False,
        )
    except Exception:
        return []
    return candidate_items(doc)


def clone_as_raw_supplement(candidate: dict[str, Any]) -> dict[str, Any]:
    cloned = dict(candidate)
    cloned["candidateId"] = f"raw_supplement_{clean_text(candidate.get('candidateId')) or 'candidate'}"
    ref = source_ref(candidate)
    ref["supplementReason"] = "candidateCoverageGap"
    ref["sourceLayer"] = "raw_supplement_fallback"
    cloned["sourceRef"] = ref
    limitations = candidate.get("limitations")
    cloned["limitations"] = list(limitations) if isinstance(limitations, list) else []
    append_unique(cloned["limitations"], "前置 shelf_evidence_candidates.json 漏映射，本条由 EvidencePack raw supplement fallback 临时补入。")
    return cloned


def candidate_coverage_gaps(
    expected_candidates: list[dict[str, Any]],
    existing_candidates: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    expected_raw_candidates = [candidate for candidate in expected_candidates if has_raw_record_identity(candidate)]
    existing_identities = {
        identity
        for candidate in existing_candidates
        if (identity := source_identity(candidate))[0] and identity[1] and identity[2]
    }
    missing = [
        candidate
        for candidate in expected_raw_candidates
        if (identity := source_identity(candidate))[0] and identity[1] and identity[2] and identity not in existing_identities
    ]

    expected_by_tool: Counter[str] = Counter()
    present_by_tool: Counter[str] = Counter()
    missing_by_tool: Counter[str] = Counter()
    subtypes_by_tool: dict[str, set[str]] = {}
    for candidate in expected_raw_candidates:
        identity = source_identity(candidate)
        tool_name = identity[0]
        if not tool_name:
            continue
        expected_by_tool[tool_name] += 1
        subtypes_by_tool.setdefault(tool_name, set()).add(clean_text(candidate.get("subType")))
        if identity in existing_identities:
            present_by_tool[tool_name] += 1
    for candidate in missing:
        tool_name = source_identity(candidate)[0]
        if tool_name:
            missing_by_tool[tool_name] += 1

    gaps = [
        {
            "toolName": tool_name,
            "subTypes": sorted(item for item in subtypes_by_tool.get(tool_name, set()) if item),
            "collectedRawRecordCount": expected_by_tool[tool_name],
            "candidateCount": present_by_tool[tool_name],
            "missingCandidateCount": missing_by_tool[tool_name],
        }
        for tool_name in sorted(missing_by_tool)
        if missing_by_tool[tool_name] > 0
    ]
    return [clone_as_raw_supplement(candidate) for candidate in missing], gaps


def fallback_coverage_gaps_from_supplements(supplements: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not supplements:
        return []
    missing_by_tool: Counter[str] = Counter()
    subtypes_by_tool: dict[str, set[str]] = {}
    for candidate in supplements:
        tool_name = source_identity(candidate)[0]
        if not tool_name:
            continue
        missing_by_tool[tool_name] += 1
        subtypes_by_tool.setdefault(tool_name, set()).add(clean_text(candidate.get("subType")))
    return [
        {
            "toolName": tool_name,
            "subTypes": sorted(item for item in subtypes_by_tool.get(tool_name, set()) if item),
            "collectedRawRecordCount": missing_by_tool[tool_name],
            "candidateCount": 0,
            "missingCandidateCount": missing_by_tool[tool_name],
        }
        for tool_name in sorted(missing_by_tool)
    ]


def raw_supplement_candidates_from_manifest(
    shelf_manifest: dict[str, Any] | None,
    *,
    manifest_file: Path | None,
    category: dict[str, Any],
    existing_candidates: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    expected_candidates = expected_shelf_candidates_from_manifest(manifest_file)
    if expected_candidates:
        supplements, _coverage_gaps = candidate_coverage_gaps(expected_candidates, existing_candidates)
        return supplements

    if not shelf_manifest:
        return []
    existing_identities = {
        identity
        for candidate in existing_candidates
        if (identity := source_identity(candidate))[1] and identity[2]
    }
    supplements: list[dict[str, Any]] = []
    executions = shelf_manifest.get("toolExecutions")
    if not isinstance(executions, list):
        return supplements

    for execution in executions:
        if not isinstance(execution, dict) or clean_text(execution.get("status")) not in ("", "success"):
            continue
        tool_name = clean_text(execution.get("toolName"))
        endpoint = clean_text(execution.get("endpoint"))
        raw_files = execution_raw_files(execution, manifest_file)
        if not raw_files:
            continue

        if tool_name == "sky_tree.market.price_band_goods" or "ads_goods_price_range_rank_m" in endpoint:
            for raw_file in raw_files:
                try:
                    rows = raw_rows(load_json(raw_file))
                except (OSError, json.JSONDecodeError, ValueError):
                    continue
                raw_path = raw_path_for_source_ref(raw_file, manifest_file)
                for index, row in enumerate(rows):
                    identity = (tool_name, raw_path, str(index))
                    if identity in existing_identities:
                        continue
                    supplements.append(
                        candidate_from_price_band_goods_raw(
                            execution,
                            row,
                            raw_file=raw_file,
                            record_index=index,
                            manifest_file=manifest_file,
                            category=category,
                        )
                    )
                    existing_identities.add(identity)
        elif tool_name == "sky_tree.market.industry_keywords_7d" or "ads_industry_keywords_7d" in endpoint:
            for raw_file in raw_files:
                try:
                    rows = raw_rows(load_json(raw_file))
                except (OSError, json.JSONDecodeError, ValueError):
                    continue
                raw_path = raw_path_for_source_ref(raw_file, manifest_file)
                for index, row in enumerate(rows):
                    identity = (tool_name, raw_path, str(index))
                    if identity in existing_identities:
                        continue
                    supplements.append(
                        candidate_from_industry_keyword_7d_raw(
                            execution,
                            row,
                            raw_file=raw_file,
                            record_index=index,
                            manifest_file=manifest_file,
                            category=category,
                        )
                    )
                    existing_identities.add(identity)
    return supplements


def own_goods_candidates_from_probe(
    manifest_file: Path | None,
    *,
    category: dict[str, Any],
    existing_candidates: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    artifact_root = artifact_root_from_manifest(manifest_file)
    if artifact_root is None:
        return []
    probe_path = artifact_root / "shelf/probe/shelf_data_completeness_probe.json"
    if not probe_path.exists():
        return []
    try:
        probe = load_json(probe_path)
    except (OSError, json.JSONDecodeError, ValueError):
        return []
    executions = probe.get("probeExecutions")
    if not isinstance(executions, list):
        return []

    existing_identities = {
        identity
        for candidate in existing_candidates
        if (identity := source_identity(candidate))[1] and identity[2]
    }
    candidates: list[dict[str, Any]] = []
    for execution in executions:
        if not isinstance(execution, dict):
            continue
        tool_name = clean_text(execution.get("toolName"))
        endpoint = clean_text(execution.get("endpoint"))
        if tool_name != "dataapi.shelf.dim_ind_goods_m" and "dim_ind_goods_m" not in endpoint:
            continue
        if clean_text(execution.get("status")) not in {"available", "success"}:
            continue
        raw_files = execution_raw_files(execution, manifest_file)
        for raw_file in raw_files:
            try:
                rows = raw_rows(load_json(raw_file))
            except (OSError, json.JSONDecodeError, ValueError):
                continue
            raw_path = raw_path_for_source_ref(raw_file, manifest_file)
            for index, row in enumerate(rows):
                identity = (tool_name, raw_path, str(index))
                if identity in existing_identities:
                    continue
                candidates.append(
                    candidate_from_own_product_raw(
                        execution,
                        row,
                        raw_file=raw_file,
                        record_index=index,
                        manifest_file=manifest_file,
                        category=category,
                    )
                )
                existing_identities.add(identity)
    return candidates


def shelf_manifest_has_tool(shelf_manifest: dict[str, Any] | None, *needles: str) -> bool:
    if not shelf_manifest:
        return False
    executions = shelf_manifest.get("toolExecutions")
    if not isinstance(executions, list):
        return False
    normalized_needles = [needle.lower() for needle in needles if needle]
    for execution in executions:
        if not isinstance(execution, dict):
            continue
        haystack = " ".join(
            clean_text(execution.get(key))
            for key in ("toolName", "endpoint", "rawResponsePath")
        ).lower()
        if any(needle in haystack for needle in normalized_needles):
            return True
    return False


def known_gaps_from_shelf_manifest(shelf_manifest: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not shelf_manifest:
        return []
    gaps: list[dict[str, Any]] = []
    if not shelf_manifest_has_tool(shelf_manifest, "ads_industry_keywords_7d", "industry_keywords_7d"):
        gaps.append(
            {
                "gapType": "raw_source_not_collected",
                "source": "sky_tree.market.industry_keywords_7d",
                "endpoint": "/ind-api/data/ads_industry_keywords_7d",
                "message": "近 7 天关键词 raw 未采集；接口文档已定义，但本次 raw_shelf_manifest 未包含该 tool execution。",
            }
        )
    return gaps


def persona_segments_from_doc(persona_doc: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not persona_doc:
        return []
    segments = persona_doc.get("segments")
    if not isinstance(segments, list):
        return []
    return [segment for segment in segments if isinstance(segment, dict)]


def persona_quality_metrics(segment: dict[str, Any], doc_quality: dict[str, Any]) -> dict[str, Any]:
    quality = segment.get("quality") if isinstance(segment.get("quality"), dict) else {}
    metrics: dict[str, Any] = {}
    for key in (
        "sampleUserCount",
        "sampledHistoryNoteCount",
        "filteredMerchantCount",
        "lowRelevanceFilteredCount",
        "expiredHistoryNoteFilteredCount",
    ):
        value = quality.get(key, doc_quality.get(key))
        if value not in (None, ""):
            metrics[key] = value
    return metrics


def persona_role_lane_key(role: str) -> str:
    if role == "scenarioPreference":
        return "persona:scenario"
    if role == "contentExpressionPreference":
        return "persona:expression"
    return "persona:audience"


def persona_role_claim(role: str) -> str:
    if role == "scenarioPreference":
        return "XHS 作者历史笔记聚合可作为场景偏好背景，只用于理解使用场景。"
    if role == "contentExpressionPreference":
        return "XHS 作者历史笔记聚合可作为内容表达偏好背景，只用于理解表达方式。"
    return "XHS 作者历史笔记聚合可作为人群赛道背景，只用于理解人群特征。"


def relative_artifact_path(path: Path | None) -> str:
    if not path:
        return ""
    parts = list(path.parts)
    for marker in ("insight", "evidence", "category", "shelf", "collection", "strategy", "opportunity"):
        if marker in parts:
            return Path(*parts[parts.index(marker):]).as_posix()
    return path.as_posix()


def persona_facts_for_role(segment: dict[str, Any], role: str, source_platform: str) -> dict[str, Any]:
    segment_id = clean_text(segment.get("personaId") or segment.get("segmentId") or segment.get("name"))
    facts: dict[str, Any] = {
        "semanticRole": role,
        "segmentId": segment_id,
        "laneKey": persona_role_lane_key(role),
        "name": segment.get("name"),
        "sourcePlatform": source_platform,
    }
    for key in (
        "genderRatio",
        "ageRange",
        "regions",
        "dimensionDistributions",
        "sampledUsers",
        "historyNoteSelection",
        "negativeExpressionStats",
        "sampleUserCount",
        "sampledHistoryNoteCount",
    ):
        if segment.get(key) not in (None, "", [], {}):
            facts[key] = segment.get(key)
    if role == "audienceLaneSupport":
        for key in ("coreNeeds", "purchaseBarriers", "keywords"):
            if segment.get(key) not in (None, "", [], {}):
                facts[key] = segment.get(key)
    elif role == "scenarioPreference":
        for key in ("scenes", "purchaseBarriers", "keywords"):
            if segment.get(key) not in (None, "", [], {}):
                facts[key] = segment.get(key)
    else:
        facts["contentExpressionPreference"] = segment.get("contentExpressionPreference") or segment.get("keywords") or []
        for key in ("keywords", "purchaseBarriers"):
            if segment.get(key) not in (None, "", [], {}):
                facts[key] = segment.get(key)
    return {key: value for key, value in facts.items() if value not in (None, "", [], {})}


def persona_candidates_from_doc(persona_doc: dict[str, Any] | None, persona_path: Path | None) -> list[dict[str, Any]]:
    segments = persona_segments_from_doc(persona_doc)
    if not segments:
        return []
    source_platform = clean_text((persona_doc or {}).get("sourcePlatform")) or "xhs"
    doc_quality = (persona_doc or {}).get("quality") if isinstance((persona_doc or {}).get("quality"), dict) else {}
    raw_path = relative_artifact_path(persona_path)
    candidates: list[dict[str, Any]] = []
    for index, segment in enumerate(segments, start=1):
        segment_id = clean_text(segment.get("personaId") or segment.get("segmentId") or f"persona_{index:03d}")
        confidence = clean_text(segment.get("confidence")) or "medium"
        for role in PERSONA_SIGNAL_ROLES:
            facts = persona_facts_for_role(segment, role, source_platform)
            candidates.append(
                {
                    "candidateId": f"persona_{segment_id}_{role}",
                    "evidenceType": "socialPersonaEvidence",
                    "subType": "social_persona_segment",
                    "claim": persona_role_claim(role),
                    "facts": facts,
                    "metrics": persona_quality_metrics(segment, doc_quality),
                    "sourceRef": {
                        "rawPath": raw_path,
                        "segmentId": segment_id,
                        "platform": source_platform,
                        "semanticRole": role,
                    },
                    "confidence": confidence,
                    "limitations": ["画像来自作者历史笔记聚合，只做人群/场景/表达背景，不证明已验证需求。"],
                }
            )
    return candidates


def validate_pack(pack: dict[str, Any]) -> None:
    blocks = pack.get("evidenceBlocks")
    if not isinstance(blocks, list):
        raise ValueError("evidenceBlocks must be a list")
    for block in blocks:
        if not block.get("evidenceId") or not block.get("type") or not block.get("sourceRef") or not block.get("categoryRef"):
            raise ValueError("every evidence block must include evidenceId, type, sourceRef, and categoryRef")
    business_visible_payload = []
    for block in blocks:
        facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
        business_visible_payload.append(
            " ".join(
                [
                    clean_text(block.get("claim")),
                    clean_text(block.get("rawExcerpt")),
                    compact_multiline(facts.get("content")),
                    compact_multiline(facts.get("title")),
                    compact_multiline(facts.get("goodsName")),
                    compact_multiline(facts.get("sellingPoint")),
                    compact_multiline(facts.get("visualAnalysis")),
                ]
            )
        )
    text = json.dumps({"evidenceText": business_visible_payload}, ensure_ascii=False)
    hits = [term for term in FORBIDDEN_TERMS if term.lower() in text.lower()]
    if hits:
        raise ValueError(f"forbidden terms found in evidence pack: {hits}")


def build_pack(args: argparse.Namespace) -> tuple[dict[str, Any], dict[str, Any]]:
    content_doc = load_optional(args.content_candidates)
    shelf_doc = load_optional(args.shelf_candidates)
    category_manifest = load_optional(args.category_content_manifest)
    shelf_manifest = load_optional(args.shelf_manifest)
    persona_path = getattr(args, "persona_segments", None)
    persona_doc = load_optional(persona_path)
    category = category_from_inputs(content_doc, shelf_doc, category_manifest, shelf_manifest)

    content_candidates = candidate_items(content_doc)
    shelf_candidates = candidate_items(shelf_doc)
    persona_candidates = persona_candidates_from_doc(persona_doc, persona_path)
    expected_shelf_candidates = expected_shelf_candidates_from_manifest(args.shelf_manifest)
    if expected_shelf_candidates:
        raw_supplement_candidates, candidate_coverage_gap_entries = candidate_coverage_gaps(
            expected_shelf_candidates,
            shelf_candidates,
        )
    else:
        raw_supplement_candidates = raw_supplement_candidates_from_manifest(
            shelf_manifest,
            manifest_file=args.shelf_manifest,
            category=category,
            existing_candidates=shelf_candidates,
        )
        candidate_coverage_gap_entries = fallback_coverage_gaps_from_supplements(raw_supplement_candidates)
    own_goods_supplement_candidates = own_goods_candidates_from_probe(
        args.shelf_manifest,
        category=category,
        existing_candidates=shelf_candidates + raw_supplement_candidates,
    )

    raw_supplement_warnings = []
    if raw_supplement_candidates:
        raw_supplement_warnings.append(
            "shelf_evidence_candidates.json is incomplete; EvidencePack used raw supplement fallback for missing shelf candidates."
        )
    blocks: list[dict[str, Any]] = []

    for candidate in content_candidates:
        enriched = enrich_candidate_from_raw(candidate, candidate_file=args.content_candidates, output_dir=args.output_dir)
        blocks.append(normalize_candidate(enriched, index=len(blocks), source_name="content-category-aggregation", category=category))
    for candidate in shelf_candidates:
        enriched = enrich_candidate_from_raw(candidate, candidate_file=args.shelf_candidates, output_dir=args.output_dir)
        blocks.append(normalize_candidate(enriched, index=len(blocks), source_name="shelf-market-intelligence", category=category))
    for candidate in raw_supplement_candidates:
        blocks.append(normalize_candidate(candidate, index=len(blocks), source_name="shelf-market-intelligence", category=category))
    for candidate in own_goods_supplement_candidates:
        blocks.append(normalize_candidate(candidate, index=len(blocks), source_name="shelf-market-intelligence", category=category))
    for candidate in persona_candidates:
        blocks.append(normalize_candidate(candidate, index=len(blocks), source_name="social-persona-segments", category=category))

    by_type = Counter(str(block.get("type")) for block in blocks)
    semantic_quality = semantic_coverage(blocks)
    persona_ingest = {
        "segmentCount": len(persona_segments_from_doc(persona_doc)),
        "evidenceBlockCount": len(persona_candidates),
        "sourceRef": relative_artifact_path(persona_path),
    }
    known_gaps: list[Any] = []
    if category_manifest and isinstance(category_manifest.get("warnings"), list):
        known_gaps.extend(category_manifest.get("warnings", []))
    if shelf_doc and isinstance(shelf_doc.get("quality"), dict) and isinstance(shelf_doc["quality"].get("dataGaps"), list):
        known_gaps.extend(shelf_doc["quality"]["dataGaps"])
    if shelf_manifest and isinstance(shelf_manifest.get("dataGaps"), list):
        known_gaps.extend(shelf_manifest.get("dataGaps", []))
    known_gaps.extend(known_gaps_from_shelf_manifest(shelf_manifest))

    content_queries = []
    if category_manifest:
        profile = category_manifest.get("categoryProfile") if isinstance(category_manifest.get("categoryProfile"), dict) else {}
        if profile.get("contentQuery"):
            content_queries.append(profile.get("contentQuery"))
        if isinstance(profile.get("contentKeywords"), list):
            content_queries.extend(profile.get("contentKeywords"))
    content_queries = sorted({str(item) for item in content_queries if item})

    shelf_task_id = shelf_manifest.get("taskId") if shelf_manifest else ""
    pack = {
        "evidencePackId": args.evidence_pack_id or f"evidence_pack_{category.get('categoryId')}",
        "taskId": args.task_id or (category_manifest.get("taskId") if category_manifest else ""),
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "skillName": "evidence-pack",
        "categoryProfile": {
            "categoryId": category.get("categoryId"),
            "categoryName": category.get("categoryName"),
            "contentQueries": content_queries,
            "shelfTaskId": shelf_task_id,
        },
        "sourceManifests": [
            str(args.category_content_manifest) if args.category_content_manifest else None,
            str(args.shelf_manifest) if args.shelf_manifest else None,
        ],
        "sourceCandidateRefs": [
            str(args.content_candidates) if args.content_candidates else None,
            str(args.shelf_candidates) if args.shelf_candidates else None,
            str(persona_path) if persona_path else None,
        ],
        "evidenceBlocks": blocks,
        "quality": {
            "coverage": "high" if content_candidates and (shelf_candidates or raw_supplement_candidates or own_goods_supplement_candidates) else "medium",
            "traceability": "high" if all(block.get("sourceRef") for block in blocks) else "low",
            "evidenceCount": len(blocks),
            "byType": dict(sorted(by_type.items())),
            "semanticCoverage": semantic_quality,
            "rawSupplementCount": len(raw_supplement_candidates),
            "ownGoodsSupplementCount": len(own_goods_supplement_candidates),
            "personaIngest": persona_ingest,
            "candidateCoverageGaps": candidate_coverage_gap_entries,
            "knownGaps": known_gaps,
            "warnings": raw_supplement_warnings,
        },
    }
    pack["sourceManifests"] = [item for item in pack["sourceManifests"] if item]
    pack["sourceCandidateRefs"] = [item for item in pack["sourceCandidateRefs"] if item]

    quality = {
        "taskId": pack["taskId"],
        "skillName": "evidence-pack",
        "createdAt": pack["createdAt"],
        "categoryProfile": {
            "categoryId": category.get("categoryId"),
            "categoryName": category.get("categoryName"),
        },
        "sourceSummary": {
            "contentCandidateCount": len(content_candidates),
            "shelfCandidateCount": len(shelf_candidates),
            "rawSupplementCount": len(raw_supplement_candidates),
            "ownGoodsSupplementCount": len(own_goods_supplement_candidates),
            "personaSegmentCount": persona_ingest["segmentCount"],
            "personaEvidenceBlockCount": persona_ingest["evidenceBlockCount"],
            "candidateCoverageGaps": candidate_coverage_gap_entries,
            "evidenceBlockCount": len(blocks),
        },
        "coverage": pack["quality"]["coverage"],
        "traceability": pack["quality"]["traceability"],
        "byType": pack["quality"]["byType"],
        "semanticCoverage": semantic_quality,
        "knownGaps": known_gaps,
        "warnings": raw_supplement_warnings,
    }

    validate_pack(pack)
    return pack, quality


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def first_existing(*paths: Path) -> Path | None:
    for path in paths:
        if path.exists():
            return path
    return None


def resolve_artifact_args(args: argparse.Namespace, parser: argparse.ArgumentParser) -> argparse.Namespace:
    artifact_root = args.artifact_root
    if artifact_root is not None:
        root = artifact_root
        cwd = Path.cwd()
        local_content_candidates = first_existing(
            root / "category/content_evidence_candidates.json",
            root / "content-os/category/content_evidence_candidates.json",
        )
        local_shelf_candidates = first_existing(
            root / "shelf/shelf_evidence_candidates.json",
            root / "content-os/shelf/shelf_evidence_candidates.json",
        )
        local_category_manifest = first_existing(
            root / "category/category_content_manifest.json",
            root / "content-os/category/category_content_manifest.json",
        )
        local_shelf_manifest = first_existing(
            root / "shelf/raw_shelf_manifest.json",
            root / "content-os/shelf/raw_shelf_manifest.json",
        )
        local_persona_segments = first_existing(
            root / "insight/social_persona_segments_clean.json",
            root / "insight/social_persona_segments.json",
            root / "content-os/insight/social_persona_segments_clean.json",
            root / "content-os/insight/social_persona_segments.json",
        )
        use_cwd_fallback = not any(
            (local_content_candidates, local_shelf_candidates, local_category_manifest, local_shelf_manifest)
        )

        args.content_candidates = args.content_candidates or first_existing(
            *(
                [local_content_candidates] if local_content_candidates else []
            ),
            *(
                [cwd / "category/content_evidence_candidates.json", cwd / "content-os/category/content_evidence_candidates.json"]
                if use_cwd_fallback
                else []
            ),
        )
        args.shelf_candidates = args.shelf_candidates or first_existing(
            *(
                [local_shelf_candidates] if local_shelf_candidates else []
            ),
            *(
                [cwd / "shelf/shelf_evidence_candidates.json", cwd / "content-os/shelf/shelf_evidence_candidates.json"]
                if use_cwd_fallback
                else []
            ),
        )
        args.category_content_manifest = args.category_content_manifest or first_existing(
            *(
                [local_category_manifest] if local_category_manifest else []
            ),
            *(
                [cwd / "category/category_content_manifest.json", cwd / "content-os/category/category_content_manifest.json"]
                if use_cwd_fallback
                else []
            ),
        )
        args.shelf_manifest = args.shelf_manifest or first_existing(
            *(
                [local_shelf_manifest] if local_shelf_manifest else []
            ),
            *(
                [cwd / "shelf/raw_shelf_manifest.json", cwd / "content-os/shelf/raw_shelf_manifest.json"]
                if use_cwd_fallback
                else []
            ),
        )
        args.persona_segments = args.persona_segments or first_existing(
            *(
                [local_persona_segments] if local_persona_segments else []
            )
        )
        args.output_dir = args.output_dir or root / "evidence"

    if args.output_dir is None:
        parser.error("--output-dir is required unless --artifact-root is provided")
    return args


def main() -> None:
    parser = argparse.ArgumentParser(description="Build category-scoped EvidencePack.")
    parser.add_argument("--artifact-root", type=Path)
    parser.add_argument("--content-candidates", type=Path)
    parser.add_argument("--shelf-candidates", type=Path)
    parser.add_argument("--category-content-manifest", type=Path)
    parser.add_argument("--shelf-manifest", type=Path)
    parser.add_argument("--persona-segments", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--task-id", default="")
    parser.add_argument("--evidence-pack-id", default="")
    args = resolve_artifact_args(parser.parse_args(), parser)

    pack, quality = build_pack(args)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    artifact_root = args.artifact_root or args.output_dir.parent
    upstreams = [
        args.content_candidates,
        args.shelf_candidates,
        args.category_content_manifest,
        args.shelf_manifest,
        args.persona_segments,
    ]
    with_lineage(pack, upstreams, artifact_root=artifact_root)
    with_lineage(quality, upstreams, artifact_root=artifact_root)
    write_json(args.output_dir / "evidence_pack.json", pack)
    write_json(args.output_dir / "evidence_quality_report.json", quality)

    print(f"evidence pack: {args.output_dir / 'evidence_pack.json'}")
    print(f"evidence quality report: {args.output_dir / 'evidence_quality_report.json'}")
    print(f"evidenceBlockCount={pack['quality']['evidenceCount']} byType={pack['quality']['byType']}")


if __name__ == "__main__":
    main()
