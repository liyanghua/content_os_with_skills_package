#!/usr/bin/env python3
"""Render EvidencePack as a standalone HTML evidence explorer."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from html import escape
from pathlib import Path
from typing import Any


IMAGE_KEYS = (
    "coverUrl",
    "mainImageUrl",
    "imageUrl",
    "videoFirstFrameUrl",
    "firstFrameUrl",
    "thumbnailUrl",
    "posterUrl",
    "pic",
)

COMMERCE_KEYS = (
    "goodsName",
    "goods_name",
    "sellingPoint",
    "selling_point",
    "price",
    "unitPrice",
    "priceBand",
    "salesRevenue",
    "salesRevenueMoM",
    "salesRevenueYoY",
    "salesVolumeMoM",
    "salesVolumeYoY",
    "rank",
    "goodsId",
    "realAmount",
    "realQty",
    "realBuyers",
    "payPercent",
    "refundPercent",
    "avgStayTime",
    "uvValue",
    "searchVisitors",
    "payBuyers",
    "numTotal",
    "sourceKeyword",
    "goodsKeywords",
)


TYPE_LABELS = {
    "commentEvidence": "评论需求",
    "contentEvidence": "内容素材",
    "engagementEvidence": "互动/趋势代理",
    "shelfEvidence": "货架/竞品",
    "enterpriseEvidence": "自有商品",
    "riskEvidence": "风险/缺口",
    "productEvidence": "商品证据",
    "visualEvidence": "视觉证据",
}

USABLE_FOR_LABELS = {
    "demandStrength": "需求强度",
    "trendStrength": "趋势信号",
    "visualConsistency": "视觉证明",
    "contentPotential": "内容潜力",
    "shelfFit": "货架承接",
    "ownProductFit": "我方适配",
    "riskGate": "风险项",
}

FALLBACK_REASON_LABELS = {
    "candidateCoverageGap": "候选漏映射补入",
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be a JSON object")
    return data


def load_json_if_exists(path: Path) -> dict[str, Any]:
    return load_json(path) if path.exists() else {}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def facts_of(block: dict[str, Any]) -> dict[str, Any]:
    facts = block.get("facts")
    return facts if isinstance(facts, dict) else {}


def source_ref_of(block: dict[str, Any]) -> dict[str, Any]:
    source_ref = block.get("sourceRef")
    return source_ref if isinstance(source_ref, dict) else {}


def first_text(*values: Any, default: str = "") -> str:
    for value in values:
        if value not in (None, ""):
            return str(value)
    return default


def format_number_like(value: Any) -> str:
    if value in (None, ""):
        return ""
    text = str(value)
    try:
        num = float(text)
    except (TypeError, ValueError):
        return text
    if abs(num) >= 10000:
        return f"{num / 10000:.1f}万"
    if num.is_integer():
        return f"{num:,.0f}"
    return f"{num:,.2f}"


def value_text(value: Any) -> str:
    if value in (None, ""):
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def image_url(block: dict[str, Any]) -> str:
    facts = facts_of(block)
    for key in IMAGE_KEYS:
        value = facts.get(key)
        if value not in (None, ""):
            return str(value)
    return ""


def fallback_label(block: dict[str, Any]) -> str:
    source_ref = source_ref_of(block)
    labels: list[str] = []
    facts = facts_of(block)
    fallback_category = first_text(
        facts.get("fallbackCategoryName"),
        source_ref.get("fallbackCategoryName"),
        source_ref.get("fallbackCategoryId"),
    )
    target_category = first_text(
        facts.get("targetCategoryName"),
        source_ref.get("fallbackForCategoryName"),
        source_ref.get("targetCategoryId"),
    )
    if source_ref.get("fallbackForCategoryId") or facts.get("targetCategoryId"):
        if fallback_category and target_category:
            labels.append(f"上级/相邻类目代理：{fallback_category} → {target_category}")
        elif fallback_category:
            labels.append(f"上级/相邻类目代理：{fallback_category}")
    reason = str(source_ref.get("fallbackReason") or "")
    if reason and reason not in labels:
        labels.append(FALLBACK_REASON_LABELS.get(reason, reason))
    supplement_reason = str(source_ref.get("supplementReason") or "")
    if supplement_reason:
        labels.append(FALLBACK_REASON_LABELS.get(supplement_reason, supplement_reason))
    return " · ".join(dict.fromkeys(label for label in labels if label))


def has_commerce(block: dict[str, Any]) -> bool:
    facts = facts_of(block)
    return any(facts.get(key) not in (None, "") for key in COMMERCE_KEYS)


def content_id(block: dict[str, Any]) -> str:
    value = facts_of(block).get("contentId")
    return str(value) if value not in (None, "") else ""


def content_side_platform(block: dict[str, Any]) -> str:
    facts = facts_of(block)
    source_ref = source_ref_of(block)
    value = first_text(facts.get("platform"), source_ref.get("platform"), default="")
    text = value.lower().strip()
    if text in {"douyin", "抖音"}:
        return "dy"
    if text in {"xiaohongshu", "小红书"}:
        return "xhs"
    return text


def platform_label(platform: str) -> str:
    return {"dy": "抖音", "xhs": "小红书"}.get(platform, platform or "未知渠道")


def content_title(block: dict[str, Any]) -> str:
    facts = facts_of(block)
    return first_text(facts.get("title"), facts.get("desc"), block.get("rawExcerpt"), default="未命名内容")


def comment_text(block: dict[str, Any]) -> str:
    facts = facts_of(block)
    return first_text(facts.get("content"), facts.get("commentText"), block.get("rawExcerpt"), default="")


def goods_id(block: dict[str, Any]) -> str:
    value = facts_of(block).get("goodsId")
    return str(value) if value not in (None, "") else ""


def aggregate_search_text(blocks: list[dict[str, Any]]) -> str:
    return " ".join(search_text(block) for block in blocks)


def aggregate_types(blocks: list[dict[str, Any]]) -> str:
    return " ".join(sorted({str(block.get("type") or "unknown") for block in blocks}))


def aggregate_subtypes(blocks: list[dict[str, Any]]) -> str:
    return " ".join(sorted({str(block.get("subType") or "未标注") for block in blocks}))


def aggregate_usable_for(blocks: list[dict[str, Any]]) -> str:
    return " ".join(sorted({str(item) for block in blocks for item in as_list(block.get("usableFor"))}))


def group_content_evidence(blocks: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return content groups and unmounted evidence.

    Comment and engagement evidence are attached to their matching content card
    through facts.contentId. Evidence without a matching contentId remains
    visible in the unmounted section so traceability is not lost.
    """
    content_blocks = [
        block
        for block in blocks
        if str(block.get("type") or "") == "contentEvidence" and content_id(block)
    ]
    content_by_id = {content_id(block): block for block in content_blocks}
    groups: dict[str, dict[str, Any]] = {
        cid: {"content": block, "engagement": [], "comments": []}
        for cid, block in content_by_id.items()
    }
    unmounted: list[dict[str, Any]] = []
    for block in blocks:
        evidence_type = str(block.get("type") or "")
        cid = content_id(block)
        if evidence_type == "contentEvidence" and cid in groups:
            continue
        if cid in groups and evidence_type == "commentEvidence":
            groups[cid]["comments"].append(block)
        elif cid in groups and evidence_type == "engagementEvidence":
            groups[cid]["engagement"].append(block)
        else:
            unmounted.append(block)
    return list(groups.values()), unmounted


def group_own_product_evidence(blocks: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    own_product_blocks = [
        block
        for block in blocks
        if str(block.get("type") or "") == "enterpriseEvidence"
        and str(block.get("subType") or "") == "own_product"
        and goods_id(block)
    ]
    groups: dict[str, dict[str, Any]] = {
        goods_id(block): {"product": block, "performance": []}
        for block in own_product_blocks
    }
    unmounted: list[dict[str, Any]] = []
    for block in blocks:
        evidence_type = str(block.get("type") or "")
        sub_type = str(block.get("subType") or "")
        gid = goods_id(block)
        if evidence_type == "enterpriseEvidence" and sub_type == "own_product" and gid in groups:
            continue
        if evidence_type == "enterpriseEvidence" and sub_type == "own_product_performance" and gid in groups:
            groups[gid]["performance"].append(block)
        else:
            unmounted.append(block)
    return list(groups.values()), unmounted


def add_user_group(
    groups: dict[str, dict[str, Any]],
    *,
    group_id: str,
    kind: str,
    role: str,
    title: str,
    platform: str,
    region: str = "",
) -> dict[str, Any]:
    group = groups.get(group_id)
    if group is None:
        group = {
            "groupId": group_id,
            "kind": kind,
            "role": role,
            "title": title or "未知用户",
            "platform": platform,
            "channel": platform_label(platform),
            "region": region,
            "evidenceIds": [],
            "contentTitles": [],
            "commentSnippets": [],
            "contentCount": 0,
            "commentCount": 0,
        }
        groups[group_id] = group
    return group


def append_unique(values: list[str], value: Any, *, limit: int = 5) -> None:
    text = str(value or "").strip()
    if text and text not in values and len(values) < limit:
        values.append(text)


def group_user_evidence(blocks: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Aggregate content-side author/comment/region evidence for the user view.

    Only content-side evidence is considered. Shelf and enterprise `userId`
    fields are tenant/runtime identifiers and must not become consumer users.
    """
    content_blocks = [
        block for block in blocks
        if str(block.get("type") or "") == "contentEvidence" and content_id(block)
    ]
    content_by_id = {content_id(block): block for block in content_blocks}
    engagement_by_content: dict[str, list[dict[str, Any]]] = {}
    comments_by_content: dict[str, list[dict[str, Any]]] = {}
    for block in blocks:
        evidence_type = str(block.get("type") or "")
        cid = content_id(block)
        if not cid:
            continue
        if evidence_type == "engagementEvidence" and cid in content_by_id:
            engagement_by_content.setdefault(cid, []).append(block)
        elif evidence_type == "commentEvidence" and cid in content_by_id:
            comments_by_content.setdefault(cid, []).append(block)

    author_groups: dict[str, dict[str, Any]] = {}
    comment_user_groups: dict[str, dict[str, Any]] = {}
    region_groups: dict[str, dict[str, Any]] = {}

    for content in content_blocks:
        facts = facts_of(content)
        nickname = first_text(facts.get("authorNickname"), default="未知用户")
        platform = content_side_platform(content)
        group_id = f"author::{platform or 'unknown'}::{nickname}"
        group = add_user_group(
            author_groups,
            group_id=group_id,
            kind="content_author",
            role="内容作者",
            title=nickname,
            platform=platform,
        )
        cid = content_id(content)
        related = [content] + engagement_by_content.get(cid, [])
        group["contentCount"] += 1
        append_unique(group["contentTitles"], content_title(content))
        for block in related:
            evidence_id = str(block.get("evidenceId") or "")
            if evidence_id and evidence_id not in group["evidenceIds"]:
                group["evidenceIds"].append(evidence_id)

    for block in blocks:
        if str(block.get("type") or "") != "commentEvidence":
            continue
        facts = facts_of(block)
        cid = content_id(block)
        parent = content_by_id.get(cid)
        nickname = first_text(facts.get("authorNickname"), default="未知用户")
        region = first_text(facts.get("ipLocation"), default="未知地区")
        platform = content_side_platform(block) or (content_side_platform(parent) if parent else "")
        group_id = f"commenter::{platform or 'unknown'}::{nickname}::{region}"
        group = add_user_group(
            comment_user_groups,
            group_id=group_id,
            kind="comment_user",
            role="评论用户",
            title=nickname,
            platform=platform,
            region=region,
        )
        group["commentCount"] += 1
        append_unique(group["commentSnippets"], comment_text(block), limit=6)
        if parent:
            append_unique(group["contentTitles"], content_title(parent))
        evidence_id = str(block.get("evidenceId") or "")
        if evidence_id and evidence_id not in group["evidenceIds"]:
            group["evidenceIds"].append(evidence_id)

        region_id = f"region::{platform or 'unknown'}::{region}"
        region_group = add_user_group(
            region_groups,
            group_id=region_id,
            kind="comment_region",
            role="地域切片",
            title=region,
            platform=platform,
            region=region,
        )
        region_group["commentCount"] += 1
        append_unique(region_group["commentSnippets"], comment_text(block), limit=8)
        if parent:
            append_unique(region_group["contentTitles"], content_title(parent))
        if evidence_id and evidence_id not in region_group["evidenceIds"]:
            region_group["evidenceIds"].append(evidence_id)

    sort_key = lambda item: (-(int(item.get("commentCount") or 0) + int(item.get("contentCount") or 0)), str(item.get("title") or ""))
    return {
        "authors": sorted(author_groups.values(), key=sort_key),
        "commentUsers": sorted(comment_user_groups.values(), key=sort_key),
        "regions": sorted(region_groups.values(), key=sort_key),
    }


def split_business_view_blocks(blocks: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    views: dict[str, list[dict[str, Any]]] = {
        "competitor": [],
        "industryKeyword7d": [],
        "keywordPriceProxy": [],
        "priceBand": [],
        "other": [],
    }
    for block in blocks:
        evidence_type = str(block.get("type") or "")
        sub_type = str(block.get("subType") or "")
        if evidence_type == "shelfEvidence" and sub_type in {"price_band_summary", "price_band_goods"}:
            views["priceBand"].append(block)
        elif evidence_type == "engagementEvidence" and sub_type == "industry_keyword_7d":
            views["industryKeyword7d"].append(block)
        elif evidence_type == "engagementEvidence" and sub_type == "keyword_price_demand_proxy":
            views["keywordPriceProxy"].append(block)
        elif evidence_type in {"shelfEvidence", "productEvidence"}:
            views["competitor"].append(block)
        else:
            views["other"].append(block)
    return views


def summary_text(block: dict[str, Any], max_length: int) -> str:
    facts = facts_of(block)
    text = first_text(
        block.get("rawExcerpt"),
        facts.get("content"),
        facts.get("goodsName"),
        facts.get("goods_name"),
        facts.get("title"),
        facts.get("desc"),
        facts.get("sellingPoint"),
        facts.get("selling_point"),
        facts.get("risk"),
        default="无摘要文本",
    ).strip()
    if len(text) > max_length:
        return text[: max(0, max_length - 1)] + "…"
    return text


def search_text(block: dict[str, Any]) -> str:
    payload = {
        "evidenceId": block.get("evidenceId"),
        "type": block.get("type"),
        "subType": block.get("subType"),
        "usableFor": block.get("usableFor"),
        "rawExcerpt": block.get("rawExcerpt"),
        "facts": block.get("facts"),
        "source": block.get("source"),
        "sourceRef": block.get("sourceRef"),
    }
    return json.dumps(payload, ensure_ascii=False).lower()


def fallback_badge(block: dict[str, Any]) -> str:
    label = fallback_label(block)
    if not label:
        return ""
    return f'<span class="fallback-badge">{escape(label)}</span>'


def fact_rows_for_type(block: dict[str, Any]) -> list[tuple[str, str]]:
    facts = facts_of(block)
    evidence_type = str(block.get("type") or "")
    sub_type = str(block.get("subType") or "")
    if evidence_type == "commentEvidence":
        keys = (
            ("评论内容", "content"),
            ("作者", "authorNickname"),
            ("点赞", "likeCount"),
            ("IP", "ipLocation"),
            ("时间", "createdAt"),
            ("内容 ID", "contentId"),
        )
    elif evidence_type == "contentEvidence":
        keys = (
            ("标题", "title"),
            ("描述", "desc"),
            ("作者", "authorNickname"),
            ("关键词", "sourceKeyword"),
            ("内容链接", "awemeUrl"),
        )
    elif evidence_type == "engagementEvidence" and sub_type == "industry_keyword_7d":
        keys = (
            ("关键词", "keyword"),
            ("目标类目", "targetCategoryName"),
            ("代理类目", "fallbackCategoryName"),
            ("搜索人气", "searchPopularityRange"),
            ("搜索 MoM", "searchPopularityMoM"),
            ("搜索 YoY", "searchPopularityYoY"),
            ("支付买家", "payBuyersRange"),
            ("买家 MoM", "payBuyersMoM"),
            ("支付转化", "payRateRange"),
            ("供需比", "demandSupplyRatio"),
            ("供需 MoM", "demandSupplyRatioMoM"),
            ("天猫点击占比", "tmallClickShare"),
            ("日期", "bizDate"),
        )
    elif evidence_type == "engagementEvidence":
        keys = (
            ("关键词", "keyword"),
            ("点赞", "likedCount"),
            ("评论", "commentCount"),
            ("收藏", "collectedCount"),
            ("分享", "shareCount"),
            ("销售额", "salesRevenue"),
        )
    elif evidence_type == "shelfEvidence" and sub_type == "price_band_goods":
        keys = (
            ("商品名", "goodsName"),
            ("查询词", "sourceKeyword"),
            ("商品关键词", "goodsKeywords"),
            ("价格带", "priceBand"),
            ("商品数", "numTotal"),
            ("客单价", "unitPrice"),
            ("销售额", "salesRevenue"),
            ("MoM", "salesRevenueMoM"),
            ("YoY", "salesRevenueYoY"),
            ("支付买家", "payBuyers"),
            ("访客", "visitors"),
            ("排名", "rank"),
            ("上月排名", "lastMonthRank"),
            ("品牌", "brandName"),
            ("店铺", "shopName"),
            ("卖点", "sellingPoint"),
            ("视觉分析", "visualAnalysis"),
        )
    elif evidence_type == "shelfEvidence" and sub_type == "price_band_summary":
        keys = (
            ("类目", "categoryName"),
            ("价格带", "priceBand"),
            ("最低价", "minPrice"),
            ("最高价", "maxPrice"),
            ("商品数", "goodsCount"),
            ("销售额", "salesRevenue"),
            ("日期", "businessDate"),
        )
    elif evidence_type == "shelfEvidence":
        keys = (
            ("商品名", "goodsName"),
            ("卖点", "sellingPoint"),
            ("价格", "price"),
            ("客单价", "unitPrice"),
            ("价格带", "priceBand"),
            ("销售额", "salesRevenue"),
            ("MoM", "salesRevenueMoM"),
            ("YoY", "salesRevenueYoY"),
            ("排名", "rank"),
            ("上周排名", "lastWeekRank"),
            ("上月排名", "lastMonthRank"),
            ("支付买家", "payBuyers"),
            ("访客", "visitors"),
        )
    elif evidence_type == "enterpriseEvidence" and sub_type == "own_product_performance":
        keys = (
            ("商品 ID", "goodsId"),
            ("统计日期", "statistDate"),
            ("访客", "visitors"),
            ("搜索访客", "searchVisitors"),
            ("成交金额", "realAmount"),
            ("成交件数", "realQty"),
            ("支付买家", "realBuyers"),
            ("支付转化率", "payPercent"),
            ("退款率", "refundPercent"),
            ("平均停留", "avgStayTime"),
            ("UV 价值", "uvValue"),
            ("老客金额", "old_buyer_pay_money"),
            ("退款金额", "orderRefund"),
        )
    elif evidence_type == "enterpriseEvidence":
        keys = (
            ("商品 ID", "goodsId"),
            ("商品名", "goodsName"),
            ("卖点", "sellingPoint"),
            ("价格", "price"),
            ("客单价", "unitPrice"),
            ("销售额", "salesRevenue"),
            ("成交金额", "realAmount"),
            ("成交件数", "realQty"),
            ("支付买家", "realBuyers"),
            ("访客", "visitors"),
            ("搜索访客", "searchVisitors"),
            ("UV 价值", "uvValue"),
            ("商品层级", "productLevel"),
            ("新老品", "newOldFlag"),
        )
    elif evidence_type == "riskEvidence":
        keys = (
            ("风险/缺口", "risk"),
            ("影响维度", "impactDimension"),
            ("建议处理", "recommendation"),
        )
    else:
        keys = tuple((key, key) for key in sorted(facts)[:8])

    rows: list[tuple[str, str]] = []
    for label, key in keys:
        value = facts.get(key)
        if value in (None, ""):
            continue
        if key in {"salesRevenue", "price", "unitPrice", "likedCount", "commentCount", "collectedCount", "shareCount", "likeCount", "visitors", "pay_buyers", "payBuyers", "searchVisitors", "realAmount", "realQty", "realBuyers", "uvValue", "old_buyer_pay_money", "orderRefund", "numTotal", "goodsCount"}:
            rendered = format_number_like(value)
        elif key in {"payPercent", "refundPercent"}:
            try:
                rendered = f"{float(value) * 100:.2f}%"
            except (TypeError, ValueError):
                rendered = value_text(value)
        elif key == "avgStayTime":
            try:
                rendered = f"{float(value):.1f} 秒"
            except (TypeError, ValueError):
                rendered = value_text(value)
        else:
            rendered = value_text(value)
        rows.append((label, rendered))
    return rows


def distribution(blocks: list[dict[str, Any]]) -> dict[str, Any]:
    by_type = Counter(str(block.get("type") or "unknown") for block in blocks)
    by_sub_type = Counter(str(block.get("subType") or "未标注") for block in blocks)
    by_usable = Counter()
    for block in blocks:
        for item in as_list(block.get("usableFor")):
            by_usable[str(item)] += 1
    return {
        "byType": dict(sorted(by_type.items())),
        "bySubType": dict(sorted(by_sub_type.items())),
        "byUsableFor": dict(sorted(by_usable.items())),
    }


def option_tags(values: list[str]) -> str:
    return "\n".join(f'<option value="{escape(value)}">{escape(value)}</option>' for value in values)


def chips(values: list[Any], labels: dict[str, str] | None = None) -> str:
    labels = labels or {}
    parts = []
    for value in values:
        text = str(value)
        label = labels.get(text, text)
        parts.append(f'<span class="chip">{escape(label)}<small>{escape(text)}</small></span>')
    return "".join(parts)


def render_stat_table(title: str, items: dict[str, int], labels: dict[str, str] | None = None) -> str:
    labels = labels or {}
    rows = []
    for key, count in items.items():
        label = labels.get(key, key)
        rows.append(
            "<tr>"
            f"<th>{escape(label)}<small>{escape(key)}</small></th>"
            f"<td>{count}</td>"
            "</tr>"
        )
    return (
        '<section class="stat-table">'
        f"<h2>{escape(title)}</h2>"
        "<table><tbody>"
        + "".join(rows)
        + "</tbody></table></section>"
    )


def quality_gap_rows(pack: dict[str, Any]) -> list[dict[str, Any]]:
    quality = pack.get("quality")
    if not isinstance(quality, dict):
        return []
    gaps = quality.get("knownGaps")
    return [gap for gap in gaps if isinstance(gap, dict)] if isinstance(gaps, list) else []


def render_quality_gaps(pack: dict[str, Any]) -> str:
    gaps = quality_gap_rows(pack)
    if not gaps:
        return ""
    items = []
    for gap in gaps:
        title = first_text(gap.get("gapType"), gap.get("source"), default="quality_gap")
        message = first_text(gap.get("message"), gap.get("source"), default=json.dumps(gap, ensure_ascii=False))
        meta_parts = [
            first_text(gap.get("categoryName"), gap.get("categoryId")),
            first_text(gap.get("fallbackCategoryName"), gap.get("fallbackCategoryId")),
            gap.get("source"),
        ]
        meta = " · ".join(str(part) for part in meta_parts if part not in (None, ""))
        items.append(
            "<li>"
            f"<strong>{escape(str(title))}</strong>"
            f"<span>{escape(str(message))}</span>"
            f"<small>{escape(meta)}</small>"
            "</li>"
        )
    return (
        '<section class="quality-gap-panel">'
        "<h2>质量提示</h2>"
        "<ul>"
        + "".join(items)
        + "</ul>"
        "</section>"
    )


def render_card(block: dict[str, Any], max_text_length: int, *, filter_target: bool = False, extra_class: str = "") -> str:
    evidence_id = str(block.get("evidenceId") or "")
    evidence_type = str(block.get("type") or "unknown")
    sub_type = str(block.get("subType") or "")
    usable = [str(item) for item in as_list(block.get("usableFor"))]
    image = image_url(block)
    commerce = has_commerce(block)
    title = first_text(
        facts_of(block).get("goodsName"),
        facts_of(block).get("goods_name"),
        facts_of(block).get("title"),
        block.get("rawExcerpt"),
        default=evidence_id,
    )
    rows = fact_rows_for_type(block)
    rows_html = "".join(
        f'<div class="fact-row"><span>{escape(label)}</span><strong>{escape(value)}</strong></div>'
        for label, value in rows[:8]
    )
    image_html = (
        f'<img class="thumb" loading="lazy" src="{escape(image)}" alt="{escape(title[:40])}">'
        if image
        else '<div class="thumb empty">无图片字段</div>'
    )
    class_name = " ".join(part for part in ("evidence-card", extra_class) if part)
    filter_attr = ' data-filter-target="true"' if filter_target else ""
    return f"""
<article class="{escape(class_name)}"{filter_attr}
  data-evidence-id="{escape(evidence_id)}"
  data-count="1"
  data-type="{escape(evidence_type)}"
  data-types="{escape(evidence_type)}"
  data-subtype="{escape(sub_type)}"
  data-subtypes="{escape(sub_type)}"
  data-usablefor="{escape(" ".join(usable))}"
  data-has-image="{str(bool(image)).lower()}"
  data-has-commerce="{str(commerce).lower()}"
  data-search="{escape(search_text(block))}">
  <button class="card-button" type="button" data-open-id="{escape(evidence_id)}">
    <div class="media-cell">{image_html}</div>
    <div class="card-main">
      <div class="card-kicker">
        <span>{escape(evidence_id)}</span>
        <span>{escape(TYPE_LABELS.get(evidence_type, evidence_type))}</span>
        <span>{escape(sub_type or "未标注")}</span>
        {fallback_badge(block)}
      </div>
      <h3>{escape(title)}</h3>
      <p>{escape(summary_text(block, max_text_length))}</p>
      <div class="chip-row">{chips(usable, USABLE_FOR_LABELS)}</div>
    </div>
    <div class="fact-cell">{rows_html}</div>
  </button>
</article>
"""


def render_child_button(block: dict[str, Any], max_text_length: int) -> str:
    evidence_id = str(block.get("evidenceId") or "")
    evidence_type = str(block.get("type") or "unknown")
    sub_type = str(block.get("subType") or "")
    title = first_text(
        facts_of(block).get("content"),
        facts_of(block).get("keyword"),
        facts_of(block).get("goodsName"),
        facts_of(block).get("goods_name"),
        block.get("rawExcerpt"),
        default=evidence_id,
    )
    all_rows = fact_rows_for_type(block)
    rows = all_rows if evidence_type == "enterpriseEvidence" and sub_type == "own_product_performance" else all_rows[:4]
    meta = " · ".join(
        escape(part)
        for part in (
            evidence_id,
            TYPE_LABELS.get(evidence_type, evidence_type),
            sub_type or "未标注",
            fallback_label(block),
        )
        if part
    )
    rows_html = "".join(
        f'<span><b>{escape(label)}</b>{escape(value)}</span>'
        for label, value in rows
    )
    return f"""
<button class="child-evidence-item" type="button" data-open-id="{escape(evidence_id)}">
  <span class="child-meta">{meta}</span>
  <strong>{escape(title)}</strong>
  <span class="child-summary">{escape(summary_text(block, max_text_length))}</span>
  <span class="child-facts">{rows_html}</span>
</button>
"""


def render_child_section(title: str, blocks: list[dict[str, Any]], max_text_length: int) -> str:
    if not blocks:
        return ""
    items = "".join(render_child_button(block, max_text_length) for block in blocks)
    return f"""
<section class="child-evidence-section">
  <div class="child-section-title">{escape(title)}<span>{len(blocks)}</span></div>
  <div class="child-evidence-list">{items}</div>
</section>
"""


def render_content_group(group: dict[str, Any], max_text_length: int) -> str:
    content = group["content"]
    children = list(group.get("engagement") or []) + list(group.get("comments") or [])
    all_blocks = [content] + children
    cid = content_id(content)
    content_html = render_card(content, max_text_length)
    engagement_html = render_child_section("关联互动", list(group.get("engagement") or []), max_text_length)
    comments_html = render_child_section("关联评论", list(group.get("comments") or []), max_text_length)
    return f"""
<article class="content-evidence-group" data-filter-target="true"
  data-content-id="{escape(cid)}"
  data-count="{len(all_blocks)}"
  data-types="{escape(aggregate_types(all_blocks))}"
  data-subtypes="{escape(aggregate_subtypes(all_blocks))}"
  data-usablefor="{escape(aggregate_usable_for(all_blocks))}"
  data-has-image="{str(any(image_url(block) for block in all_blocks)).lower()}"
  data-has-commerce="{str(any(has_commerce(block) for block in all_blocks)).lower()}"
  data-search="{escape(aggregate_search_text(all_blocks))}">
  <div class="group-header">
    <span>内容主证据</span>
    <strong>contentId：{escape(cid)}</strong>
    <em>{len(group.get("engagement") or [])} 条互动 · {len(group.get("comments") or [])} 条评论</em>
  </div>
  {content_html}
  <div class="child-panel">
    {engagement_html}
    {comments_html}
  </div>
</article>
"""


def render_own_product_group(group: dict[str, Any], max_text_length: int) -> str:
    product = group["product"]
    performance = list(group.get("performance") or [])
    all_blocks = [product] + performance
    gid = goods_id(product)
    product_html = render_card(product, max_text_length)
    performance_html = render_child_section("关联经营指标", performance, max_text_length)
    return f"""
<article class="own-product-group" data-filter-target="true"
  data-goods-id="{escape(gid)}"
  data-count="{len(all_blocks)}"
  data-types="{escape(aggregate_types(all_blocks))}"
  data-subtypes="{escape(aggregate_subtypes(all_blocks))}"
  data-usablefor="{escape(aggregate_usable_for(all_blocks))}"
  data-has-image="{str(any(image_url(block) for block in all_blocks)).lower()}"
  data-has-commerce="{str(any(has_commerce(block) for block in all_blocks)).lower()}"
  data-search="{escape(aggregate_search_text(all_blocks))}">
  <div class="group-header">
    <span>自有商品主证据</span>
    <strong>goodsId：{escape(gid)}</strong>
    <em>{len(performance)} 条经营指标</em>
  </div>
  {product_html}
  <div class="child-panel">
    {performance_html}
  </div>
</article>
"""


def user_group_search_text(group: dict[str, Any]) -> str:
    payload = {
        "groupId": group.get("groupId"),
        "kind": group.get("kind"),
        "role": group.get("role"),
        "title": group.get("title"),
        "platform": group.get("platform"),
        "channel": group.get("channel"),
        "region": group.get("region"),
        "contentTitles": group.get("contentTitles"),
        "commentSnippets": group.get("commentSnippets"),
        "evidenceIds": group.get("evidenceIds"),
    }
    return json.dumps(payload, ensure_ascii=False).lower()


def render_user_group_card(group: dict[str, Any]) -> str:
    group_id = str(group.get("groupId") or "")
    title = str(group.get("title") or "未知用户")
    role = str(group.get("role") or "用户")
    channel = str(group.get("channel") or "未知渠道")
    region = str(group.get("region") or "")
    content_titles = [str(item) for item in as_list(group.get("contentTitles")) if str(item or "").strip()]
    snippets = [str(item) for item in as_list(group.get("commentSnippets")) if str(item or "").strip()]
    evidence_ids = [str(item) for item in as_list(group.get("evidenceIds")) if str(item or "").strip()]
    content_count = int(group.get("contentCount") or 0)
    comment_count = int(group.get("commentCount") or 0)
    count_text = " · ".join(
        part for part in (
            f"{content_count} 条内容" if content_count else "",
            f"{comment_count} 条评论" if comment_count else "",
            region if region and role != "地域切片" else "",
        )
        if part
    )
    title_list = "；".join(content_titles[:3]) or "暂无关联内容标题"
    snippet_list = "；".join(snippets[:3]) or "暂无评论片段"
    rows = [
        ("渠道", channel),
        ("角色", role),
        ("关联内容", str(content_count or len(content_titles))),
        ("评论数", str(comment_count)),
    ]
    if region:
        rows.append(("IP/地区", region))
    rows_html = "".join(
        f'<div class="fact-row"><span>{escape(label)}</span><strong>{escape(value)}</strong></div>'
        for label, value in rows if value not in ("", "0")
    )
    evidence_attr = " ".join(evidence_ids)
    return f"""
<article class="user-group-card" data-filter-target="true"
  data-user-group-id="{escape(group_id)}"
  data-count="{max(1, len(evidence_ids))}"
  data-types="userEvidence"
  data-subtypes="{escape(str(group.get("kind") or "user"))}"
  data-usablefor=""
  data-has-image="false"
  data-has-commerce="false"
  data-search="{escape(user_group_search_text(group))}">
  <button class="user-card-button" type="button" data-open-user-group="{escape(group_id)}" data-evidence-ids="{escape(evidence_attr)}">
    <div class="user-avatar" aria-hidden="true">{escape(title[:1] or "用")}</div>
    <div class="user-card-main">
      <div class="card-kicker">
        <span>{escape(role)}</span>
        <span>{escape(channel)}</span>
        {f'<span>{escape(region)}</span>' if region else ''}
      </div>
      <h3>{escape(title)}</h3>
      <p>{escape(count_text or "用户相关证据")}</p>
      <p class="user-related-content">{escape(title_list)}</p>
      <p class="user-comment-snippet">{escape(snippet_list)}</p>
    </div>
    <div class="fact-cell">{rows_html}</div>
  </button>
</article>
"""


def render_user_group_list(groups: list[dict[str, Any]]) -> str:
    if not groups:
        return '<div class="empty-view">暂无该类用户证据</div>'
    return '<div class="user-card-list">' + "".join(render_user_group_card(group) for group in groups) + "</div>"


def persona_segment_search_text(segment: dict[str, Any]) -> str:
    payload = {
        "personaId": segment.get("personaId"),
        "name": segment.get("name"),
        "coreNeeds": segment.get("coreNeeds"),
        "scenes": segment.get("scenes"),
        "purchaseBarriers": segment.get("purchaseBarriers"),
        "keywords": segment.get("keywords"),
        "sampledUsers": segment.get("sampledUsers"),
        "evidenceRoles": segment.get("evidenceRoles"),
    }
    return json.dumps(payload, ensure_ascii=False).lower()


def render_persona_segment_card(segment: dict[str, Any]) -> str:
    persona_id = str(segment.get("personaId") or "")
    title = first_text(segment.get("name"), default=persona_id or "画像分组")
    needs = ordered = [str(item) for item in as_list(segment.get("coreNeeds")) if str(item or "").strip()]
    scenes = [str(item) for item in as_list(segment.get("scenes")) if str(item or "").strip()]
    barriers = [str(item) for item in as_list(segment.get("purchaseBarriers")) if str(item or "").strip()]
    keywords = [str(item) for item in as_list(segment.get("keywords")) if str(item or "").strip()]
    users = [item for item in as_list(segment.get("sampledUsers")) if isinstance(item, dict)]
    quality = segment.get("quality") if isinstance(segment.get("quality"), dict) else {}
    rows = [
        ("样本用户", first_text(quality.get("sampleUserCount"), len(users))),
        ("历史笔记", first_text(quality.get("sampledHistoryNoteCount"), sum(int(user.get("historyNoteCount") or 0) for user in users))),
        ("置信度", segment.get("confidence")),
        ("角色", " / ".join(str(item) for item in as_list(segment.get("evidenceRoles")))),
    ]
    rows_html = "".join(
        f'<div class="fact-row"><span>{escape(label)}</span><strong>{escape(str(value))}</strong></div>'
        for label, value in rows if value not in (None, "")
    )
    theme_text = "；".join(needs[:4] + scenes[:4] + barriers[:3] + keywords[:5]) or "暂无典型内容主题"
    user_text = "；".join(
        first_text(user.get("nickname"), user.get("region"), default="未知用户")
        for user in users[:6]
    ) or "暂无作者样本"
    return f"""
<article class="persona-segment-card" data-filter-target="true"
  data-persona-id="{escape(persona_id)}"
  data-count="{max(1, len(users))}"
  data-types="personaEvidence"
  data-subtypes="social_persona_segment"
  data-usablefor="audienceLaneSupport scenarioPreference"
  data-has-image="false"
  data-has-commerce="false"
  data-search="{escape(persona_segment_search_text(segment))}">
  <button class="user-card-button" type="button" data-open-persona-segment="{escape(persona_id)}">
    <div class="user-avatar" aria-hidden="true">画</div>
    <div class="user-card-main">
      <div class="card-kicker">
        <span>画像分组</span>
        <span>小红书</span>
        <span>{escape(str(segment.get("confidence") or "unknown"))}</span>
      </div>
      <h3>{escape(title)}</h3>
      <p class="user-related-content">典型内容主题：{escape(theme_text)}</p>
      <p class="user-comment-snippet">作者历史笔记：{escape(user_text)}</p>
    </div>
    <div class="fact-cell">{rows_html}</div>
  </button>
</article>
"""


def render_persona_segments_list(segments: list[dict[str, Any]]) -> str:
    if not segments:
        return '<div class="empty-view">暂无画像分组；请先生成 insight/social_persona_segments.json</div>'
    return '<div class="user-card-list persona-card-list">' + "".join(render_persona_segment_card(segment) for segment in segments) + "</div>"


def render_user_view_section(user_groups: dict[str, list[dict[str, Any]]], persona_doc: dict[str, Any]) -> str:
    authors = user_groups.get("authors", [])
    comment_users = user_groups.get("commentUsers", [])
    regions = user_groups.get("regions", [])
    persona_segments = [item for item in as_list(persona_doc.get("segments")) if isinstance(item, dict)]
    count = len(persona_segments) + len(authors) + len(comment_users) + len(regions)
    body = f"""
<section class="user-subsection persona-subsection">
  <div class="child-section-title">画像分组<span>{len(persona_segments)}</span></div>
  {render_persona_segments_list(persona_segments)}
</section>
<section class="user-subsection">
  <div class="child-section-title">内容作者<span>{len(authors)}</span></div>
  {render_user_group_list(authors)}
</section>
<section class="user-subsection">
  <div class="child-section-title">评论用户<span>{len(comment_users)}</span></div>
  {render_user_group_list(comment_users)}
</section>
<section class="user-subsection">
  <div class="child-section-title">地域切片<span>{len(regions)}</span></div>
  {render_user_group_list(regions)}
</section>
"""
    return render_business_view_section(
        class_name="user-view-section",
        section_id="view-users",
        title="用户相关",
        subtitle="优先展示 XHS 画像分组、作者历史笔记和典型内容主题；没有画像产物时保留内容作者、评论用户和地域切片。",
        count=count,
        body_html=body,
    )


def render_unmounted_section(blocks: list[dict[str, Any]], max_text_length: int) -> str:
    if not blocks:
        return ""
    cards = "".join(render_card(block, max_text_length, filter_target=True) for block in blocks)
    return f"""
<section class="unmounted-section">
  <div class="section-heading">
    <h2>未挂载证据</h2>
    <p>这些证据没有可匹配的 contentId，或属于货架、自有商品、风险等非内容侧证据。</p>
  </div>
  <div class="unmounted-list">{cards}</div>
</section>
"""


def render_business_view_section(
    *,
    class_name: str,
    section_id: str,
    title: str,
    subtitle: str,
    count: int,
    body_html: str,
) -> str:
    empty = '<div class="empty-view">暂无该视角证据</div>' if not body_html else ""
    return f"""
<section id="{escape(section_id)}" class="business-view-section {escape(class_name)}">
  <div class="view-heading">
    <div>
      <h2>{escape(title)}</h2>
      <p>{escape(subtitle)}</p>
    </div>
    <span>{count} 条</span>
  </div>
  <div class="section-body">{body_html}{empty}</div>
</section>
"""


def render_card_list(blocks: list[dict[str, Any]], max_text_length: int, *, extra_class: str = "") -> str:
    if not blocks:
        return ""
    cards = "".join(
        render_card(block, max_text_length, filter_target=True, extra_class=extra_class)
        for block in blocks
    )
    return f'<div class="unmounted-list">{cards}</div>'


def render_html(pack: dict[str, Any], *, artifact_root: Path, max_text_length: int, embed_json: bool) -> str:
    blocks = [block for block in as_list(pack.get("evidenceBlocks")) if isinstance(block, dict)]
    persona_doc = load_json_if_exists(artifact_root / "insight/social_persona_segments.json")
    persona_segments = [item for item in as_list(persona_doc.get("segments")) if isinstance(item, dict)]
    content_groups, unmounted_blocks = group_content_evidence(blocks)
    own_product_groups, final_unmounted_blocks = group_own_product_evidence(unmounted_blocks)
    user_groups = group_user_evidence(blocks)
    view_blocks = split_business_view_blocks(final_unmounted_blocks)
    dist = distribution(blocks)
    types = sorted({str(block.get("type") or "unknown") for block in blocks})
    subtypes = sorted({str(block.get("subType") or "未标注") for block in blocks})
    usable_values = sorted({str(item) for block in blocks for item in as_list(block.get("usableFor"))})
    category = pack.get("categoryProfile") if isinstance(pack.get("categoryProfile"), dict) else {}
    data_json = json.dumps({"evidenceBlocks": blocks, "personaSegments": persona_segments}, ensure_ascii=False)
    safe_data_json = (
        data_json
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    data_script = (
        f'<script id="data-evidence-json" type="application/json">{safe_data_json}</script>'
        if embed_json
        else '<script id="data-evidence-json" type="application/json">{}</script>'
    )
    grouped_cards = "".join(render_content_group(group, max_text_length) for group in content_groups)
    own_product_cards = "".join(render_own_product_group(group, max_text_length) for group in own_product_groups)
    user_cards = render_user_view_section(user_groups, persona_doc)
    competitor_cards = render_card_list(view_blocks["competitor"], max_text_length, extra_class="competitor-evidence-card")
    industry_keyword_cards = render_card_list(view_blocks["industryKeyword7d"], max_text_length, extra_class="industry-keyword-card")
    keyword_proxy_cards = render_card_list(view_blocks["keywordPriceProxy"], max_text_length, extra_class="keyword-proxy-card")
    price_band_cards = render_card_list(view_blocks["priceBand"], max_text_length, extra_class="price-band-card")
    unmounted_section = render_unmounted_section(view_blocks["other"], max_text_length)
    evidence_sections = (
        render_business_view_section(
            class_name="content-view-section",
            section_id="view-content",
            title="内容（互动+评论）",
            subtitle="以内容证据为父节点，挂载同 contentId 的互动指标和评论需求。",
            count=sum(1 + len(group.get("engagement") or []) + len(group.get("comments") or []) for group in content_groups),
            body_html=grouped_cards,
        )
        + render_business_view_section(
            class_name="own-product-view-section",
            section_id="view-own-products",
            title="自有商品",
            subtitle="以自有商品为父节点，挂载访客、成交、转化、退款等经营指标。",
            count=sum(1 + len(group.get("performance") or []) for group in own_product_groups),
            body_html=own_product_cards,
        )
        + user_cards
        + render_business_view_section(
            class_name="competitor-view-section",
            section_id="view-competitors",
            title="竞品相关",
            subtitle="竞品商品与竞品指标：排名、销售额、增长、客单价、卖点和图片。",
            count=len(view_blocks["competitor"]),
            body_html=competitor_cards,
        )
        + render_business_view_section(
            class_name="industry-keyword-view-section",
            section_id="view-industry-keywords",
            title="行业关键词 7D",
            subtitle="近 7 天行业关键词：搜索人气、支付买家、转化、供需比等搜索/交易信号；若使用上级/相邻类目，会在卡片中明确标注。",
            count=len(view_blocks["industryKeyword7d"]),
            body_html=industry_keyword_cards,
        )
        + render_business_view_section(
            class_name="keyword-proxy-view-section",
            section_id="view-keyword-proxy",
            title="货架关键词代理",
            subtitle="由价格带商品按查询词聚合得到的货架关键词代理，用于观察不同关键词下的商品覆盖和销售分布。",
            count=len(view_blocks["keywordPriceProxy"]),
            body_html=keyword_proxy_cards,
        )
        + render_business_view_section(
            class_name="price-band-view-section",
            section_id="view-price-bands",
            title="价格带",
            subtitle="价格带汇总与价格带商品，用于观察商品数、销售额分布和竞争空白。",
            count=len(view_blocks["priceBand"]),
            body_html=price_band_cards,
        )
        + unmounted_section
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Evidence Explorer · 证据浏览器</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f7f8fa;
      --panel: #ffffff;
      --text: #20242a;
      --muted: #667085;
      --line: #d9dee7;
      --accent: #0f766e;
      --accent-soft: #e6f5f3;
      --warn: #9a5b00;
      --shadow: 0 10px 30px rgba(20, 32, 46, .08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.45;
      letter-spacing: 0;
    }}
    header {{
      padding: 28px 32px 18px;
      background: var(--panel);
      border-bottom: 1px solid var(--line);
    }}
    .eyebrow {{
      color: var(--accent);
      font-size: 13px;
      font-weight: 700;
      margin: 0 0 6px;
    }}
    h1 {{
      font-size: 28px;
      line-height: 1.2;
      margin: 0;
      font-weight: 750;
    }}
    .meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px 18px;
      color: var(--muted);
      margin-top: 12px;
      font-size: 13px;
    }}
    main {{ padding: 22px 32px 36px; }}
    .summary-grid {{
      display: grid;
      grid-template-columns: 220px repeat(3, minmax(0, 1fr));
      gap: 12px;
      align-items: stretch;
      margin-bottom: 18px;
    }}
    .quality-gap-panel {{
      margin: -4px 0 18px;
      padding: 14px 16px;
      background: #fff8ec;
      border: 1px solid #ffd7a8;
      border-radius: 8px;
      box-shadow: var(--shadow);
    }}
    .quality-gap-panel h2 {{
      margin: 0 0 8px;
      color: #8a4b00;
      font-size: 15px;
    }}
    .quality-gap-panel ul {{
      display: flex;
      flex-direction: column;
      gap: 8px;
      list-style: none;
      margin: 0;
      padding: 0;
    }}
    .quality-gap-panel li {{
      display: grid;
      grid-template-columns: minmax(160px, .35fr) minmax(0, 1fr);
      gap: 6px 12px;
      align-items: baseline;
      font-size: 13px;
    }}
    .quality-gap-panel strong {{ color: #8a4b00; }}
    .quality-gap-panel span {{ color: #2f2415; overflow-wrap: anywhere; }}
    .quality-gap-panel small {{
      grid-column: 2;
      color: #8a6a3f;
      overflow-wrap: anywhere;
    }}
    .metric, .stat-table {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
    }}
    .metric {{ padding: 16px; }}
    .metric span {{ display: block; color: var(--muted); font-size: 13px; }}
    .metric strong {{ display: block; font-size: 36px; line-height: 1.1; margin-top: 8px; }}
    .stat-table {{ padding: 14px; min-width: 0; }}
    .stat-table h2 {{ font-size: 14px; margin: 0 0 8px; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ border-top: 1px solid var(--line); padding: 7px 0; font-size: 13px; vertical-align: top; }}
    th {{ text-align: left; font-weight: 650; }}
    th small {{ display: block; color: var(--muted); font-weight: 500; margin-top: 2px; }}
    td {{ text-align: right; color: var(--accent); font-weight: 750; }}
    .filters {{
      position: sticky;
      top: 0;
      z-index: 5;
      display: grid;
      grid-template-columns: minmax(220px, 1.3fr) repeat(5, minmax(130px, 1fr));
      gap: 10px;
      padding: 12px;
      margin: 0 0 16px;
      background: rgba(247, 248, 250, .94);
      border: 1px solid var(--line);
      border-radius: 8px;
      backdrop-filter: blur(12px);
    }}
    input, select {{
      width: 100%;
      height: 38px;
      border: 1px solid var(--line);
      border-radius: 6px;
      background: #fff;
      color: var(--text);
      padding: 0 10px;
      font-size: 14px;
    }}
    .business-view-nav {{
      display: grid;
      grid-template-columns: repeat(7, minmax(0, 1fr));
      gap: 8px;
      margin: 0 0 16px;
    }}
    .business-view-nav a {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      min-height: 44px;
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--panel);
      color: var(--text);
      text-decoration: none;
      font-size: 13px;
      font-weight: 750;
      box-shadow: 0 4px 18px rgba(20, 32, 46, .04);
    }}
    .business-view-nav a:hover {{ border-color: #97c9c3; background: #f6faf9; }}
    .business-view-nav span {{
      color: var(--accent);
      font-size: 12px;
      font-weight: 750;
    }}
    .result-bar {{
      display: flex;
      justify-content: space-between;
      gap: 12px;
      color: var(--muted);
      font-size: 13px;
      margin: 0 0 10px;
    }}
    .evidence-list, .unmounted-list {{
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .business-view-section {{
      margin: 0 0 16px;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
      overflow: hidden;
      scroll-margin-top: 88px;
    }}
    .business-view-section .section-body {{
      display: flex;
      flex-direction: column;
      gap: 10px;
      padding: 12px;
      background: #fbfcfd;
    }}
    .view-heading {{
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 14px;
      padding: 14px 16px;
      border-bottom: 1px solid var(--line);
      background: #fff;
    }}
    .view-heading h2 {{
      margin: 0;
      font-size: 18px;
      line-height: 1.3;
    }}
    .view-heading p {{
      margin: 4px 0 0;
      color: var(--muted);
      font-size: 13px;
    }}
    .view-heading > span {{
      flex: 0 0 auto;
      color: var(--accent);
      background: var(--accent-soft);
      border-radius: 999px;
      padding: 4px 9px;
      font-size: 12px;
      font-weight: 750;
    }}
    .empty-view {{
      border: 1px dashed var(--line);
      border-radius: 8px;
      background: #fff;
      color: var(--muted);
      padding: 14px;
      font-size: 13px;
    }}
    .content-evidence-group, .own-product-group, .unmounted-section {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
      overflow: hidden;
    }}
    [data-filter-target="true"][hidden] {{ display: none; }}
    .content-evidence-group[hidden], .own-product-group[hidden], .unmounted-section[hidden], .unmounted-list > .evidence-card[hidden] {{ display: none; }}
    .user-group-card[hidden] {{ display: none; }}
    .group-header, .section-heading {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px 14px;
      align-items: baseline;
      justify-content: space-between;
      padding: 12px 14px;
      background: #f6faf9;
      border-bottom: 1px solid var(--line);
      color: var(--muted);
      font-size: 13px;
    }}
    .group-header strong {{
      color: var(--text);
      font-size: 14px;
    }}
    .group-header em {{
      font-style: normal;
      color: var(--accent);
      font-weight: 700;
    }}
    .section-heading {{
      display: block;
      background: #fbfcfd;
    }}
    .section-heading h2 {{
      margin: 0;
      font-size: 17px;
    }}
    .section-heading p {{
      margin: 4px 0 0;
      color: var(--muted);
      font-size: 13px;
    }}
    .evidence-card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      overflow: hidden;
      box-shadow: 0 4px 18px rgba(20, 32, 46, .05);
    }}
    .evidence-card[hidden] {{ display: none; }}
    .content-evidence-group > .evidence-card, .own-product-group > .evidence-card {{
      border: 0;
      border-radius: 0;
      box-shadow: none;
    }}
    .card-button {{
      width: 100%;
      display: grid;
      grid-template-columns: 118px minmax(0, 1fr) minmax(260px, .7fr);
      gap: 16px;
      align-items: stretch;
      border: 0;
      background: transparent;
      padding: 14px;
      text-align: left;
      cursor: pointer;
      color: inherit;
      font: inherit;
    }}
    .card-button:hover {{ background: #f9fbfb; }}
    .thumb {{
      width: 100%;
      aspect-ratio: 1;
      border-radius: 6px;
      object-fit: cover;
      border: 1px solid var(--line);
      background: #eef1f4;
    }}
    .thumb.empty {{
      display: grid;
      place-items: center;
      color: var(--muted);
      font-size: 13px;
    }}
    .card-kicker {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      color: var(--muted);
      font-size: 12px;
      margin-bottom: 6px;
    }}
    .card-kicker span {{
      background: #f1f4f7;
      border-radius: 999px;
      padding: 2px 7px;
    }}
    .fallback-badge {{
      background: #fff4e6 !important;
      color: #9a5b00;
      border: 1px solid #ffd7a8;
      border-radius: 999px;
      padding: 2px 7px;
      font-weight: 750;
    }}
    h3 {{
      margin: 0 0 7px;
      font-size: 17px;
      line-height: 1.35;
    }}
    .card-main p {{
      margin: 0 0 10px;
      color: #344054;
      font-size: 14px;
    }}
    .chip-row {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .chip {{
      display: inline-flex;
      align-items: baseline;
      gap: 5px;
      padding: 3px 8px;
      background: var(--accent-soft);
      color: var(--accent);
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
    }}
    .chip small {{ color: #407c77; font-weight: 500; }}
    .fact-cell {{
      display: flex;
      flex-direction: column;
      gap: 6px;
      min-width: 0;
    }}
    .fact-row {{
      display: grid;
      grid-template-columns: 64px minmax(0, 1fr);
      gap: 8px;
      align-items: baseline;
      font-size: 13px;
    }}
    .fact-row span {{ color: var(--muted); }}
    .fact-row strong {{
      font-weight: 650;
      overflow-wrap: anywhere;
    }}
    .child-panel {{
      border-top: 1px solid var(--line);
      background: #fbfcfd;
      padding: 12px 14px 14px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}
    .child-evidence-section {{
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      overflow: hidden;
    }}
    .child-section-title {{
      display: flex;
      justify-content: space-between;
      gap: 10px;
      padding: 9px 11px;
      background: #f8fafc;
      color: var(--text);
      font-size: 13px;
      font-weight: 750;
      border-bottom: 1px solid var(--line);
    }}
    .child-section-title span {{
      color: var(--accent);
    }}
    .child-evidence-list {{
      display: flex;
      flex-direction: column;
    }}
    .child-evidence-item {{
      display: grid;
      grid-template-columns: minmax(190px, .65fr) minmax(0, 1fr) minmax(0, 1.1fr);
      gap: 10px;
      align-items: baseline;
      width: 100%;
      border: 0;
      border-top: 1px solid var(--line);
      background: #fff;
      color: inherit;
      padding: 10px 11px;
      text-align: left;
      cursor: pointer;
      font: inherit;
    }}
    .child-evidence-item:first-child {{ border-top: 0; }}
    .child-evidence-item:hover {{ background: #f9fbfb; }}
    .child-meta {{
      color: var(--muted);
      font-size: 12px;
    }}
    .child-evidence-item strong {{
      font-size: 13px;
      overflow-wrap: anywhere;
    }}
    .child-summary {{
      color: #344054;
      font-size: 13px;
      overflow-wrap: anywhere;
    }}
    .child-facts {{
      grid-column: 1 / -1;
      display: flex;
      flex-wrap: wrap;
      gap: 6px 12px;
      color: var(--muted);
      font-size: 12px;
    }}
    .child-facts b {{
      color: var(--text);
      margin-right: 4px;
    }}
    .user-subsection {{
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      overflow: hidden;
    }}
    .user-subsection + .user-subsection {{ margin-top: 12px; }}
    .user-card-list {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      padding: 10px;
      background: #fbfcfd;
    }}
    .user-group-card {{
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      overflow: hidden;
      box-shadow: 0 4px 18px rgba(20, 32, 46, .04);
    }}
    .user-card-button {{
      width: 100%;
      display: grid;
      grid-template-columns: 48px minmax(0, 1fr);
      gap: 12px;
      border: 0;
      background: transparent;
      color: inherit;
      padding: 12px;
      text-align: left;
      cursor: pointer;
      font: inherit;
    }}
    .user-card-button:hover {{ background: #f9fbfb; }}
    .user-card-button .fact-cell {{
      grid-column: 2;
      margin-top: 2px;
    }}
    .user-avatar {{
      width: 48px;
      height: 48px;
      display: grid;
      place-items: center;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 800;
      font-size: 20px;
    }}
    .user-card-main h3 {{ font-size: 16px; }}
    .user-card-main p {{
      margin: 0 0 6px;
      color: #344054;
      font-size: 13px;
      overflow-wrap: anywhere;
    }}
    .user-related-content {{
      color: var(--text) !important;
      font-weight: 650;
    }}
    .user-comment-snippet {{ color: var(--muted) !important; }}
    .unmounted-section {{
      margin-top: 4px;
    }}
    .unmounted-list {{
      padding: 10px;
    }}
    .drawer {{
      position: fixed;
      inset: 0;
      z-index: 20;
      display: none;
      background: rgba(17, 24, 39, .36);
    }}
    .drawer.open {{ display: block; }}
    .drawer-panel {{
      position: absolute;
      top: 0;
      right: 0;
      width: min(760px, 94vw);
      height: 100%;
      background: #fff;
      border-left: 1px solid var(--line);
      box-shadow: -18px 0 48px rgba(17, 24, 39, .18);
      display: flex;
      flex-direction: column;
    }}
    .drawer-head {{
      padding: 18px 20px;
      border-bottom: 1px solid var(--line);
      display: flex;
      justify-content: space-between;
      gap: 12px;
    }}
    .drawer-head h2 {{
      margin: 0;
      font-size: 18px;
    }}
    .close-btn {{
      width: 34px;
      height: 34px;
      border-radius: 6px;
      border: 1px solid var(--line);
      background: #fff;
      cursor: pointer;
      font-size: 20px;
      line-height: 1;
    }}
    .drawer-body {{
      padding: 18px 20px 24px;
      overflow: auto;
    }}
    pre {{
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      background: #101828;
      color: #f9fafb;
      border-radius: 8px;
      padding: 14px;
      font-size: 12px;
      line-height: 1.55;
    }}
    .detail-section {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
      margin-bottom: 12px;
    }}
    .detail-section h3 {{
      font-size: 14px;
      margin-bottom: 8px;
    }}
    @media (max-width: 1100px) {{
      .summary-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .business-view-nav {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
      .user-card-list {{ grid-template-columns: 1fr; }}
      .filters {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .card-button {{ grid-template-columns: 92px minmax(0, 1fr); }}
      .fact-cell {{ grid-column: 2; }}
    }}
    @media (max-width: 680px) {{
      header, main {{ padding-left: 16px; padding-right: 16px; }}
      .summary-grid, .business-view-nav, .filters {{ grid-template-columns: 1fr; }}
      .user-card-list {{ grid-template-columns: 1fr; }}
      .card-button {{ grid-template-columns: 1fr; }}
      .media-cell {{ width: 120px; }}
      .fact-cell {{ grid-column: auto; }}
      .child-evidence-item {{ grid-template-columns: 1fr; }}
      .child-facts {{ grid-column: auto; }}
    }}
  </style>
</head>
<body>
  <header>
    <p class="eyebrow">Evidence Explorer</p>
    <h1>证据浏览器</h1>
    <div class="meta">
      <span>taskId：{escape(str(pack.get("taskId") or ""))}</span>
      <span>evidencePackId：{escape(str(pack.get("evidencePackId") or ""))}</span>
      <span>类目：{escape(first_text(category.get("categoryName"), category.get("categoryId"), default="未标注"))}</span>
      <span>createdAt：{escape(str(pack.get("createdAt") or ""))}</span>
    </div>
  </header>
  <main>
    <section class="summary-grid">
      <div class="metric"><span>总证据数</span><strong>{len(blocks)}</strong></div>
      {render_stat_table("按类型", dist["byType"], TYPE_LABELS)}
      {render_stat_table("按用途", dist["byUsableFor"], USABLE_FOR_LABELS)}
      {render_stat_table("按子类型", dict(list(dist["bySubType"].items())[:8]))}
    </section>
    {render_quality_gaps(pack)}

    <nav class="business-view-nav" aria-label="业务视角导航">
      <a href="#view-content">内容（互动+评论）<span>{sum(1 + len(group.get("engagement") or []) + len(group.get("comments") or []) for group in content_groups)}</span></a>
      <a href="#view-own-products">自有商品<span>{sum(1 + len(group.get("performance") or []) for group in own_product_groups)}</span></a>
      <a href="#view-users">用户相关<span>{len(persona_segments) + sum(len(items) for items in user_groups.values())}</span></a>
      <a href="#view-competitors">竞品相关<span>{len(view_blocks["competitor"])}</span></a>
      <a href="#view-industry-keywords">行业关键词 7D<span>{len(view_blocks["industryKeyword7d"])}</span></a>
      <a href="#view-keyword-proxy">货架关键词代理<span>{len(view_blocks["keywordPriceProxy"])}</span></a>
      <a href="#view-price-bands">价格带<span>{len(view_blocks["priceBand"])}</span></a>
    </nav>

    <section class="filters" aria-label="证据筛选">
      <input id="searchInput" type="search" placeholder="搜索 evidenceId、评论、用户昵称、IP、内容、商品、品牌、价格、关键词">
      <select id="typeFilter"><option value="">全部类型</option>{option_tags(types)}</select>
      <select id="usableForFilter"><option value="">全部用途</option>{option_tags(usable_values)}</select>
      <select id="subTypeFilter"><option value="">全部子类型</option>{option_tags(subtypes)}</select>
      <select id="hasImageFilter"><option value="">图片不限</option><option value="true">有图片</option><option value="false">无图片字段</option></select>
      <select id="hasCommerceFilter"><option value="">商业字段不限</option><option value="true">有销售/价格字段</option><option value="false">无销售/价格字段</option></select>
    </section>

    <div class="result-bar">
      <span id="resultCount">显示 {len(blocks)} / {len(blocks)}</span>
      <span>EvidencePack 原始字段完整保留在详情抽屉</span>
    </div>
    <section id="evidenceList" class="evidence-list">{evidence_sections}</section>
  </main>

  <aside id="drawer" class="drawer" aria-hidden="true">
    <div class="drawer-panel" role="dialog" aria-modal="true" aria-labelledby="drawerTitle">
      <div class="drawer-head">
        <h2 id="drawerTitle">证据详情</h2>
        <button id="closeDrawer" class="close-btn" type="button" aria-label="关闭">×</button>
      </div>
      <div id="drawerBody" class="drawer-body"></div>
    </div>
  </aside>
  {data_script}
  <script>
    const filterTargets = Array.from(document.querySelectorAll('[data-filter-target="true"]'));
    const totalCount = filterTargets.reduce((sum, item) => sum + Number(item.dataset.count || '1'), 0);
    const evidenceData = (() => {{
      const node = document.getElementById('data-evidence-json');
      try {{
        const parsed = JSON.parse(node ? node.textContent : '{{}}');
        return Array.isArray(parsed.evidenceBlocks) ? parsed.evidenceBlocks : [];
      }} catch (error) {{
        return [];
      }}
    }})();
    const evidenceById = new Map(evidenceData.map(item => [String(item.evidenceId || ''), item]));
    const personaData = (() => {{
      const node = document.getElementById('data-evidence-json');
      try {{
        const parsed = JSON.parse(node ? node.textContent : '{{}}');
        return Array.isArray(parsed.personaSegments) ? parsed.personaSegments : [];
      }} catch (error) {{
        return [];
      }}
    }})();
    const personaById = new Map(personaData.map(item => [String(item.personaId || ''), item]));

    function applyFilters() {{
      const q = document.getElementById('searchInput').value.trim().toLowerCase();
      const type = document.getElementById('typeFilter').value;
      const usable = document.getElementById('usableForFilter').value;
      const subType = document.getElementById('subTypeFilter').value;
      const hasImage = document.getElementById('hasImageFilter').value;
      const hasCommerce = document.getElementById('hasCommerceFilter').value;
      let visible = 0;
      filterTargets.forEach(card => {{
        const types = (card.dataset.types || card.dataset.type || '').split(' ');
        const subtypes = (card.dataset.subtypes || card.dataset.subtype || '').split(' ');
        const usableValues = (card.dataset.usablefor || '').split(' ');
        const match =
          (!q || card.dataset.search.includes(q)) &&
          (!type || types.includes(type)) &&
          (!usable || usableValues.includes(usable)) &&
          (!subType || subtypes.includes(subType)) &&
          (!hasImage || card.dataset.hasImage === hasImage) &&
          (!hasCommerce || card.dataset.hasCommerce === hasCommerce);
        card.hidden = !match;
        if (match) visible += Number(card.dataset.count || '1');
      }});
      document.getElementById('resultCount').textContent = `显示 ${{visible}} / ${{totalCount}}`;
    }}

    function escapeHtml(value) {{
      return String(value ?? '').replace(/[&<>"']/g, char => ({{
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
      }}[char]));
    }}

    function detailRows(item) {{
      const facts = item.facts && typeof item.facts === 'object' ? item.facts : {{}};
      const rows = [
        ['证据编号', item.evidenceId],
        ['类型', item.type],
        ['子类型', item.subType || '未标注'],
        ['用途', Array.isArray(item.usableFor) ? item.usableFor.join(' / ') : ''],
        ['摘要', item.rawExcerpt || facts.content || facts.goodsName || facts.title || ''],
        ['来源', item.source || ''],
      ];
      return rows.filter(([, value]) => value !== undefined && value !== null && value !== '')
        .map(([label, value]) => `<div class="fact-row"><span>${{escapeHtml(label)}}</span><strong>${{escapeHtml(value)}}</strong></div>`)
        .join('');
    }}

    function openDrawer(evidenceId) {{
      const item = evidenceById.get(String(evidenceId));
      if (!item) return;
      const drawer = document.getElementById('drawer');
      const body = document.getElementById('drawerBody');
      document.getElementById('drawerTitle').textContent = `证据详情 · ${{item.evidenceId || ''}}`;
      body.innerHTML = `
        <section class="detail-section">
          <h3>核心字段</h3>
          ${{detailRows(item)}}
        </section>
        <section class="detail-section">
          <h3>完整 facts JSON</h3>
          <pre>${{escapeHtml(JSON.stringify(item.facts || {{}}, null, 2))}}</pre>
        </section>
        <section class="detail-section">
          <h3>完整 EvidenceBlock JSON</h3>
          <pre>${{escapeHtml(JSON.stringify(item, null, 2))}}</pre>
        </section>
      `;
      drawer.classList.add('open');
      drawer.setAttribute('aria-hidden', 'false');
    }}

    function openUserGroupDrawer(button) {{
      const ids = (button.dataset.evidenceIds || '').split(' ').filter(Boolean);
      const items = ids.map(id => evidenceById.get(id)).filter(Boolean);
      if (!items.length) return;
      const drawer = document.getElementById('drawer');
      const body = document.getElementById('drawerBody');
      const card = button.closest('[data-user-group-id]');
      const title = card ? card.querySelector('h3')?.textContent || '用户相关' : '用户相关';
      document.getElementById('drawerTitle').textContent = `用户相关 · ${{title}}`;
      const listHtml = items.map(item => `
        <button class="child-evidence-item" type="button" data-open-id="${{escapeHtml(item.evidenceId || '')}}">
          <span class="child-meta">${{escapeHtml(item.evidenceId || '')}} · ${{escapeHtml(item.type || '')}} · ${{escapeHtml(item.subType || '未标注')}}</span>
          <strong>${{escapeHtml(item.rawExcerpt || item.facts?.content || item.facts?.title || item.facts?.goodsName || '')}}</strong>
          <span class="child-summary">${{escapeHtml(item.facts?.ipLocation || item.facts?.authorNickname || item.facts?.contentId || '')}}</span>
        </button>
      `).join('');
      const blocksHtml = items.map(item => `
        <section class="detail-section">
          <h3>${{escapeHtml(item.evidenceId || '')}} · ${{escapeHtml(item.type || '')}}</h3>
          <pre>${{escapeHtml(JSON.stringify(item, null, 2))}}</pre>
        </section>
      `).join('');
      body.innerHTML = `
        <section class="detail-section">
          <h3>关联证据列表</h3>
          <div class="child-evidence-list">${{listHtml}}</div>
        </section>
        ${{blocksHtml}}
      `;
      body.querySelectorAll('[data-open-id]').forEach(itemButton => {{
        itemButton.addEventListener('click', () => openDrawer(itemButton.dataset.openId));
      }});
      drawer.classList.add('open');
      drawer.setAttribute('aria-hidden', 'false');
    }}

    function openPersonaSegmentDrawer(button) {{
      const persona = personaById.get(String(button.dataset.openPersonaSegment || ''));
      if (!persona) return;
      const drawer = document.getElementById('drawer');
      const body = document.getElementById('drawerBody');
      document.getElementById('drawerTitle').textContent = `画像分组 · ${{persona.name || persona.personaId || ''}}`;
      const users = Array.isArray(persona.sampledUsers) ? persona.sampledUsers : [];
      const userHtml = users.map(user => {{
        const notes = Array.isArray(user.topHistoryNotes) ? user.topHistoryNotes : [];
        const notesHtml = notes.map(note => `<li>${{escapeHtml(note.title || note.noteId || '未命名笔记')}}<small>${{escapeHtml(note.createdAt || '')}}</small></li>`).join('');
        return `<section class="detail-section"><h3>${{escapeHtml(user.nickname || user.userId || '未知作者')}}</h3><p>${{escapeHtml(user.region || '')}} · ${{escapeHtml(user.historyNoteCount || 0)}} 篇历史笔记</p><ul>${{notesHtml}}</ul></section>`;
      }}).join('');
      body.innerHTML = `
        <section class="detail-section">
          <h3>典型内容主题</h3>
          <p>${{escapeHtml([...(persona.coreNeeds || []), ...(persona.scenes || []), ...(persona.purchaseBarriers || []), ...(persona.keywords || [])].join('；'))}}</p>
        </section>
        <section class="detail-section">
          <h3>作者历史笔记</h3>
          ${{userHtml || '<p>暂无作者历史笔记</p>'}}
        </section>
        <section class="detail-section">
          <h3>完整 SocialPersonaSegment JSON</h3>
          <pre>${{escapeHtml(JSON.stringify(persona, null, 2))}}</pre>
        </section>
      `;
      drawer.classList.add('open');
      drawer.setAttribute('aria-hidden', 'false');
    }}

    function closeDrawer() {{
      const drawer = document.getElementById('drawer');
      drawer.classList.remove('open');
      drawer.setAttribute('aria-hidden', 'true');
    }}

    ['searchInput', 'typeFilter', 'usableForFilter', 'subTypeFilter', 'hasImageFilter', 'hasCommerceFilter']
      .forEach(id => document.getElementById(id).addEventListener('input', applyFilters));
    document.querySelectorAll('[data-open-id]').forEach(button => {{
      button.addEventListener('click', () => openDrawer(button.dataset.openId));
    }});
    document.querySelectorAll('[data-open-user-group]').forEach(button => {{
      button.addEventListener('click', () => openUserGroupDrawer(button));
    }});
    document.querySelectorAll('[data-open-persona-segment]').forEach(button => {{
      button.addEventListener('click', () => openPersonaSegmentDrawer(button));
    }});
    document.getElementById('closeDrawer').addEventListener('click', closeDrawer);
    document.getElementById('drawer').addEventListener('click', event => {{
      if (event.target.id === 'drawer') closeDrawer();
    }});
    document.addEventListener('keydown', event => {{
      if (event.key === 'Escape') closeDrawer();
    }});
  </script>
</body>
</html>
"""


def build_report(
    *,
    artifact_root: Path,
    output: Path | None = None,
    max_text_length: int = 180,
    embed_json: bool = True,
) -> Path:
    evidence_path = artifact_root / "evidence" / "evidence_pack.json"
    if not evidence_path.exists():
        raise FileNotFoundError(f"missing EvidencePack: {evidence_path}")
    pack = load_json(evidence_path)
    html = render_html(pack, artifact_root=artifact_root, max_text_length=max_text_length, embed_json=embed_json)
    output_path = output or (artifact_root / "evidence" / "evidence_pack_report.html")
    write_text(output_path, html)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a standalone EvidencePack HTML explorer.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-text-length", type=int, default=180)
    parser.add_argument("--no-embed-json", action="store_true")
    args = parser.parse_args()

    output_path = build_report(
        artifact_root=args.artifact_root,
        output=args.output,
        max_text_length=max(40, args.max_text_length),
        embed_json=not args.no_embed_json,
    )
    print(f"evidence pack report: {output_path}")


if __name__ == "__main__":
    main()
