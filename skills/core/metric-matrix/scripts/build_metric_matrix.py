#!/usr/bin/env python3
"""Build an observed metric matrix for content, market, and own-product facts."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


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


def repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def safe_float(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def safe_int(value: Any) -> int:
    return int(round(safe_float(value)))


def compact_number(value: float | int) -> str:
    number = float(value)
    if abs(number) >= 10000:
        return f"{number / 10000:.1f}万"
    if number.is_integer():
        return f"{int(number):,}"
    return f"{number:,.2f}"


def metric(
    key: str,
    label: str,
    value: float | int,
    *,
    unit: str = "",
    period: str = "",
    trend_direction: str = "unknown",
    source_refs: list[str] | None = None,
    quality_status: str = "verified",
    limitations: list[str] | None = None,
) -> dict[str, Any]:
    formatted = compact_number(value)
    if unit == "percent":
        formatted = f"{float(value) * 100:.2f}%"
    elif unit == "currency":
        formatted = f"¥{compact_number(value)}"
    return {
        "metricKey": key,
        "displayLabel": label,
        "value": value,
        "formattedValue": formatted,
        "unit": unit,
        "period": period,
        "trendDirection": trend_direction,
        "sourceRefs": source_refs or [],
        "qualityStatus": quality_status,
        "limitations": limitations or [],
    }


def raw_rows(path: Path) -> list[dict[str, Any]]:
    data = load_optional(path)
    if not data:
        return []
    payload = data.get("data") if isinstance(data.get("data"), dict) else data
    rows = payload.get("result") if isinstance(payload, dict) else []
    return [row for row in as_list(rows) if isinstance(row, dict)]


def resolve_collection_cards(artifact_root: Path, collection_dir: Path | None) -> tuple[Path | None, dict[str, Any] | None]:
    candidates: list[Path] = []
    if collection_dir:
        candidates.append(collection_dir if collection_dir.name.endswith(".json") else collection_dir / "collection_visual_cards.json")
    candidates.extend(
        [
            artifact_root / "collection/collection_visual_cards.json",
            repo_root() / "content-os/collection/collection_visual_cards.json",
        ]
    )
    for path in candidates:
        if path.exists():
            return path, load_json(path)
    return None, None


def resolve_shelf_raw_dir(artifact_root: Path, shelf_dir: Path | None) -> Path | None:
    candidates: list[Path] = []
    if shelf_dir:
        candidates.append(shelf_dir / "raw" if (shelf_dir / "raw").exists() else shelf_dir)
    candidates.extend([artifact_root / "shelf/raw", repo_root() / "shelf/raw"])
    for path in candidates:
        if path.exists():
            return path
    return None


def enterprise_identity(artifact_root: Path) -> dict[str, Any]:
    resolved = load_optional(artifact_root / "strategy/resolved_parameter_pack.json") or {}
    value = resolved.get("enterpriseIdentity")
    return value if isinstance(value, dict) else {}


def normalized_set(values: Any) -> set[str]:
    return {str(item).strip().casefold() for item in as_list(values) if str(item).strip()}


def classify_market_row(row: dict[str, Any], identity: dict[str, Any]) -> str:
    own_brands = normalized_set(identity.get("ownBrandNames")) | normalized_set(identity.get("ownBrandAliases"))
    own_shops = normalized_set(identity.get("ownShopNames"))
    own_shop_ids = normalized_set(identity.get("ownShopIds"))
    if not own_brands and not own_shops and not own_shop_ids:
        return "unknown"
    brand = str(row.get("brand_name") or row.get("brandName") or "").strip().casefold()
    shop = str(row.get("shop_name") or row.get("shopName") or "").strip().casefold()
    shop_id = str(row.get("shop_id") or row.get("shopId") or "").strip().casefold()
    brand_matches = bool(brand and brand in own_brands)
    shop_matches = bool((shop and shop in own_shops) or (shop_id and shop_id in own_shop_ids))
    if brand_matches:
        return "own"
    if brand:
        return "conflict" if shop_matches else "competitor"
    if shop_matches:
        return "own_fallback"
    return "unknown"


def goods_row(row: dict[str, Any], source_ref: str, *, growth: bool = False) -> dict[str, Any]:
    item = {
        "goodsId": str(row.get("goods_id") or row.get("goodsId") or ""),
        "goodsName": str(row.get("goods_name") or row.get("goodsName") or row.get("name") or ""),
        "brandName": str(row.get("brand_name") or row.get("brandName") or ""),
        "shopName": str(row.get("shop_name") or row.get("shopName") or ""),
        "rank": safe_int(row.get("rank")),
        "salesRevenue": round(safe_float(row.get("sales_revenue") or row.get("salesRevenue")), 2),
        "unitPrice": round(safe_float(row.get("unit_price") or row.get("unitPrice")), 2),
        "sourceRefs": [source_ref],
    }
    if growth:
        item["salesRevenueMoM"] = round(safe_float(row.get("sales_revenue_month_month") or row.get("salesRevenueMoM")), 4)
        item["salesRevenueYoY"] = round(safe_float(row.get("sales_revenue_yearonyear") or row.get("salesRevenueYoY")), 4)
    return item


def content_metrics(artifact_root: Path, collection_dir: Path | None) -> tuple[dict[str, Any], dict[str, Any]]:
    path, doc = resolve_collection_cards(artifact_root, collection_dir)
    cards = as_list((doc or {}).get("cards"))
    if not cards:
        evidence = load_optional(artifact_root / "evidence/evidence_pack.json") or {}
        cards = [
            {"id": block.get("evidenceId"), "title": ((block.get("facts") or {}).get("title") or ""), "metrics": block.get("facts") or {}}
            for block in as_list(evidence.get("evidenceBlocks"))
            if isinstance(block, dict) and block.get("type") == "engagementEvidence"
        ]
    keys = ("likedCount", "collectedCount", "commentCount", "shareCount")
    summary = {"contentCount": len(cards)}
    for key in keys:
        summary[key] = sum(safe_int((card.get("metrics") or {}).get(key)) for card in cards if isinstance(card, dict))
    summary["interactionCount"] = sum(summary[key] for key in keys)
    source_ref = str(path) if path else "evidence/evidence_pack.json#engagementEvidence"
    top_content: list[dict[str, Any]] = []
    for card in cards:
        if not isinstance(card, dict):
            continue
        metrics = card.get("metrics") if isinstance(card.get("metrics"), dict) else {}
        interaction_count = sum(safe_int(metrics.get(key)) for key in keys)
        top_content.append(
            {
                "contentId": str(card.get("id") or ""),
                "title": str(card.get("title") or card.get("desc") or "未命名内容"),
                "likedCount": safe_int(metrics.get("likedCount")),
                "collectedCount": safe_int(metrics.get("collectedCount")),
                "commentCount": safe_int(metrics.get("commentCount")),
                "shareCount": safe_int(metrics.get("shareCount")),
                "interactionCount": interaction_count,
                "sourceRefs": [source_ref],
            }
        )
    top_content.sort(key=lambda item: item["interactionCount"], reverse=True)
    metrics = [
        metric("contentCount", "内容样本数", summary["contentCount"], unit="item", source_refs=[source_ref]),
        metric("likedCount", "点赞总量", summary["likedCount"], unit="count", source_refs=[source_ref]),
        metric("collectedCount", "收藏总量", summary["collectedCount"], unit="count", source_refs=[source_ref]),
        metric("commentCount", "评论总量", summary["commentCount"], unit="count", source_refs=[source_ref]),
        metric("shareCount", "分享总量", summary["shareCount"], unit="count", source_refs=[source_ref]),
        metric("interactionCount", "互动总量", summary["interactionCount"], unit="count", source_refs=[source_ref]),
    ]
    return {"summary": summary, "metrics": metrics, "topContent": top_content[:5]}, {"collectionCardsRef": source_ref, "contentAvailable": bool(cards)}


def market_metrics(artifact_root: Path, shelf_dir: Path | None) -> tuple[dict[str, Any], dict[str, Any]]:
    raw_dir = resolve_shelf_raw_dir(artifact_root, shelf_dir)
    identity = enterprise_identity(artifact_root)
    files = {
        "monthlyTop": "monthly_top_goods.json",
        "monthlySpeed": "monthly_speed_goods.json",
        "weeklyTop": "weekly_top_goods.json",
        "weeklySpeed": "weekly_speed_goods.json",
        "priceBands": "price_band_summary.json",
    }
    rows_by_source = {key: raw_rows(raw_dir / name) if raw_dir else [] for key, name in files.items()}
    conflicts: list[dict[str, Any]] = []
    counts: defaultdict[str, int] = defaultdict(int)
    for source, rows in rows_by_source.items():
        if source == "priceBands":
            continue
        for row in rows:
            ownership = classify_market_row(row, identity)
            counts[ownership] += 1
            if ownership == "conflict":
                conflicts.append({**goods_row(row, f"{raw_dir}/{files[source]}"), "sourceDataset": source, "qualityStatus": "ownershipConflict"})

    def selected(source: str, ownership: set[str], *, growth: bool = False) -> list[dict[str, Any]]:
        items = [
            goods_row(row, f"{raw_dir}/{files[source]}", growth=growth)
            for row in rows_by_source[source]
            if classify_market_row(row, identity) in ownership
        ]
        sort_key = "salesRevenueMoM" if growth else "salesRevenue"
        items.sort(key=lambda item: float(item.get(sort_key) or 0), reverse=True)
        return items[:5]

    ownership_unknown = not bool(identity)
    competitor_quality = "needs_review" if ownership_unknown else "verified"
    price_bands = [
        {
            "priceBand": f"{row.get('min_price') or row.get('minPrice') or '0'}-{row.get('max_price') or row.get('maxPrice') or '+'}",
            "salesRevenue": round(safe_float(row.get("sales_revenue") or row.get("salesRevenue")), 2),
            "goodsCount": safe_int(row.get("num_total") or row.get("goodsCount")),
            "sourceRefs": [f"{raw_dir}/{files['priceBands']}"],
        }
        for row in rows_by_source["priceBands"]
    ]
    warnings: list[str] = []
    if conflicts:
        warnings.append(f"发现 {len(conflicts)} 条品牌与店铺归属冲突，已从强聚合中排除。")
    if ownership_unknown:
        warnings.append("缺少企业身份配置，真实竞品指标需要复核。")
    return {
        "ownMarketPerformance": {
            "qualityStatus": "verified" if not ownership_unknown else "needs_review",
            "topRevenueGoods": selected("monthlyTop", {"own", "own_fallback"}),
            "topGrowthGoods": selected("monthlySpeed", {"own", "own_fallback"}, growth=True),
        },
        "trueCompetitors": {
            "qualityStatus": competitor_quality,
            "topRevenueGoods": selected("monthlyTop", {"competitor"}),
            "topGrowthGoods": selected("monthlySpeed", {"competitor"}, growth=True),
        },
        "priceBands": price_bands[:6],
        "ownershipResolution": {
            "identitySource": "strategy/resolved_parameter_pack.json.enterpriseIdentity",
            "ownershipUnknown": ownership_unknown,
            "counts": dict(counts),
            "ownershipConflicts": conflicts,
            "warnings": warnings,
        },
    }, {"shelfRawDir": str(raw_dir or ""), "marketAvailable": bool(raw_dir and rows_by_source["monthlyTop"])}


def valid_statist_date(row: dict[str, Any]) -> str:
    value = str(row.get("statist_date") or "").strip()
    return value[:10] if len(value) >= 10 and value[4:5] == "-" and value[7:8] == "-" else ""


def own_product_metrics(artifact_root: Path, shelf_dir: Path | None) -> tuple[dict[str, Any], dict[str, Any]]:
    raw_dir = resolve_shelf_raw_dir(artifact_root, shelf_dir)
    goods_rows = raw_rows(raw_dir / "own_goods.json") if raw_dir else []
    all_rows = raw_rows(raw_dir / "own_goods_metrics_nd.json") if raw_dir else []
    rows = [row for row in all_rows if valid_statist_date(row)]
    invalid_count = len(all_rows) - len(rows)
    dates = sorted({valid_statist_date(row) for row in rows if valid_statist_date(row)})
    period = f"{dates[0]} 至 {dates[-1]}" if dates else ""
    summary = {
        "ownGoodsCount": len(goods_rows),
        "observationWindow": period,
        "visitors": sum(safe_int(row.get("visitors")) for row in rows),
        "searchVisitors": sum(safe_int(row.get("search_visitors")) for row in rows),
        "goodsViewCount": sum(safe_int(row.get("goods_view_num")) for row in rows),
        "realAmount": round(sum(safe_float(row.get("real_amount")) for row in rows), 2),
        "realBuyers": sum(safe_int(row.get("real_buyers")) for row in rows),
        "realQty": sum(safe_int(row.get("real_qty")) for row in rows),
        "refundAmount": round(sum(safe_float(row.get("order_refund")) for row in rows), 2),
    }
    summary["conversionRate"] = round(summary["realBuyers"] / summary["visitors"], 6) if summary["visitors"] else 0.0
    summary["uvValue"] = round(summary["realAmount"] / summary["visitors"], 6) if summary["visitors"] else 0.0
    grouped: defaultdict[str, dict[str, Any]] = defaultdict(lambda: {"realAmount": 0.0, "visitors": 0, "realBuyers": 0, "sourceRefs": []})
    by_date: defaultdict[str, dict[str, float]] = defaultdict(lambda: {"realAmount": 0.0, "visitors": 0.0})
    for row in rows:
        goods_id = str(row.get("goods_id") or "")
        item = grouped[goods_id]
        item["goodsId"] = goods_id
        item["goodsName"] = str(row.get("name") or "")
        item["realAmount"] = round(item["realAmount"] + safe_float(row.get("real_amount")), 2)
        item["visitors"] += safe_int(row.get("visitors"))
        item["realBuyers"] += safe_int(row.get("real_buyers"))
        date = valid_statist_date(row)
        by_date[date]["realAmount"] += safe_float(row.get("real_amount"))
        by_date[date]["visitors"] += safe_float(row.get("visitors"))
    top_goods = sorted(grouped.values(), key=lambda item: item["realAmount"], reverse=True)[:5]
    trend = {"firstDate": "", "lastDate": "", "realAmountDirection": "unknown", "visitorsDirection": "unknown"}
    if dates:
        first_date, last_date = dates[0], dates[-1]
        trend = {
            "firstDate": first_date,
            "lastDate": last_date,
            "firstRealAmount": round(by_date[first_date]["realAmount"], 2),
            "lastRealAmount": round(by_date[last_date]["realAmount"], 2),
            "firstVisitors": int(by_date[first_date]["visitors"]),
            "lastVisitors": int(by_date[last_date]["visitors"]),
            "realAmountDirection": "growing" if by_date[last_date]["realAmount"] > by_date[first_date]["realAmount"] else ("declining" if by_date[last_date]["realAmount"] < by_date[first_date]["realAmount"] else "flat"),
            "visitorsDirection": "growing" if by_date[last_date]["visitors"] > by_date[first_date]["visitors"] else ("declining" if by_date[last_date]["visitors"] < by_date[first_date]["visitors"] else "flat"),
        }
    source_ref = str(raw_dir / "own_goods_metrics_nd.json") if raw_dir else ""
    metrics = [
        metric("ownGoodsCount", "自有商品数", summary["ownGoodsCount"], unit="item", period=period, source_refs=[source_ref]),
        metric("visitors", "访客数", summary["visitors"], unit="count", period=period, source_refs=[source_ref]),
        metric("searchVisitors", "搜索访客数", summary["searchVisitors"], unit="count", period=period, source_refs=[source_ref]),
        metric("goodsViewCount", "商品浏览量", summary["goodsViewCount"], unit="count", period=period, source_refs=[source_ref]),
        metric("realAmount", "成交金额", summary["realAmount"], unit="currency", period=period, source_refs=[source_ref]),
        metric("realBuyers", "成交买家数", summary["realBuyers"], unit="count", period=period, source_refs=[source_ref]),
        metric("conversionRate", "成交转化率", summary["conversionRate"], unit="percent", period=period, source_refs=[source_ref]),
        metric("refundAmount", "退款金额", summary["refundAmount"], unit="currency", period=period, source_refs=[source_ref]),
        metric("uvValue", "UV 价值", summary["uvValue"], unit="currency", period=period, source_refs=[source_ref]),
    ]
    warnings = [f"发现 {invalid_count} 条自有商品指标日期异常，已从趋势聚合中排除。"] if invalid_count else []
    return {
        "summary": summary,
        "metrics": metrics,
        "topGoods": top_goods,
        "dailyTrend": trend,
        "dataQuality": {"rawRowCount": len(all_rows), "validRowCount": len(rows), "invalidRowCount": invalid_count, "warnings": warnings},
    }, {"ownGoodsMetricsRef": source_ref, "ownMetricsAvailable": bool(all_rows)}


def render_report(matrix: dict[str, Any]) -> str:
    content = matrix["contentEngagement"]["summary"]
    market = matrix["marketCompetition"]
    own = matrix["ownProductPerformance"]["summary"]
    warnings = matrix["dataQuality"]["warnings"]
    return "\n".join(
        [
            "# Metric Matrix Report",
            "",
            "## 内容互动指标",
            f"- 内容样本数: `{content['contentCount']}`",
            f"- 互动总量: `{content['interactionCount']}`",
            "",
            "## 市场与真实竞品指标",
            f"- 自有市场 TOP 商品: `{len(market['ownMarketPerformance']['topRevenueGoods'])}`",
            f"- 真实竞品 TOP 商品: `{len(market['trueCompetitors']['topRevenueGoods'])}`",
            f"- 归属冲突: `{len(market['ownershipResolution']['ownershipConflicts'])}`",
            "",
            "## 自有商品指标",
            f"- 自有商品数: `{own['ownGoodsCount']}`",
            f"- 观察窗口: `{own['observationWindow']}`",
            f"- 成交金额: `{own['realAmount']}`",
            "",
            "## 数据质量",
            *(f"- {warning}" for warning in warnings),
            "",
        ]
    )


def build_metric_matrix(*, artifact_root: Path, collection_dir: Path | None = None, shelf_dir: Path | None = None) -> dict[str, Any]:
    content, content_source = content_metrics(artifact_root, collection_dir)
    market, market_source = market_metrics(artifact_root, shelf_dir)
    own, own_source = own_product_metrics(artifact_root, shelf_dir)
    warnings = market["ownershipResolution"]["warnings"] + own["dataQuality"]["warnings"]
    issues: list[str] = []
    if not content_source["contentAvailable"]:
        issues.append("content engagement metrics unavailable")
    if not market_source["marketAvailable"]:
        issues.append("market shelf metrics unavailable")
    if not own_source["ownMetricsAvailable"]:
        issues.append("own product metrics unavailable")
    quality = {
        "overallPass": not issues,
        "score": 100 if not issues else max(0, 100 - len(issues) * 30),
        "checks": {
            "contentMetricsAvailable": content_source["contentAvailable"],
            "marketMetricsAvailable": market_source["marketAvailable"],
            "ownMetricsAvailable": own_source["ownMetricsAvailable"],
            "ownershipConflictsExcluded": True,
        },
        "issues": issues,
        "warnings": warnings,
    }
    matrix = {
        "taskId": artifact_root.name,
        "skillName": "metric-matrix",
        "createdAt": now_iso(),
        "inputRefs": {"artifactRoot": str(artifact_root), "resolvedParameterPackRef": "strategy/resolved_parameter_pack.json"},
        "preflight": {"status": "failed" if issues else ("warning" if warnings else "passed"), "issues": issues, "warnings": warnings},
        "sourceDiscovery": {**content_source, **market_source, **own_source},
        "contentEngagement": content,
        "marketCompetition": market,
        "ownProductPerformance": own,
        "dataQuality": {"warnings": warnings, "ownershipConflictCount": len(market["ownershipResolution"]["ownershipConflicts"]), "invalidOwnMetricRowCount": own["dataQuality"]["invalidRowCount"]},
        "qualityEval": quality,
    }
    output_dir = artifact_root / "metrics"
    write_json(output_dir / "metric_matrix.json", matrix)
    (output_dir / "metric_matrix_report.md").write_text(render_report(matrix), encoding="utf-8")
    write_json(output_dir / "metric_eval.json", quality)
    return matrix


def main() -> int:
    parser = argparse.ArgumentParser(description="Build observed metric matrix.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--collection-dir", type=Path)
    parser.add_argument("--shelf-dir", type=Path)
    args = parser.parse_args()
    try:
        matrix = build_metric_matrix(artifact_root=args.artifact_root, collection_dir=args.collection_dir, shelf_dir=args.shelf_dir)
    except Exception as exc:
        print(f"ISSUE: {exc}")
        return 1
    print(f"metric matrix generated: {args.artifact_root / 'metrics/metric_matrix.json'}")
    print(f"qualityPass={matrix['qualityEval']['overallPass']} preflight={matrix['preflight']['status']}")
    return 0 if matrix["qualityEval"]["overallPass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
