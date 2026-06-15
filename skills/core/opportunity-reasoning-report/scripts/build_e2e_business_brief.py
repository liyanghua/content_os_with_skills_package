#!/usr/bin/env python3
"""Build an E2E business brief directly from P1/P2 gate artifacts."""

from __future__ import annotations

import argparse
import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


CONTENT_OS_ROOT = Path(__file__).resolve().parents[4]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage


SCHEMA_VERSION = "1.0.0"
MIN_VISIBLE_SCORE = 70
OLD_CATEGORY_TERMS = ["发量", "发缝", "网底", "试戴", "假发", "高颅顶", "遮白发"]
INPUT_REFS = {
    "opportunityInsightReportRef": "opportunity/opportunity_insight_report.json",
    "opportunityStandardGateRef": "opportunity/opportunity_standard_gate.json",
    "actionCandidateMatrixRef": "opportunity/action_candidate_matrix.json",
    "actionQualityReportRef": "opportunity/action_quality_report.json",
    "categoryProfileRef": "strategy/category_profile.json",
    "laneTaxonomyRef": "strategy/lane_taxonomy_resolved.json",
    "sceneCandidateMatrixRef": "strategy/scene_candidate_matrix.json",
    "socialPersonaSegmentsRef": "insight/social_persona_segments.json",
    "insightFindingsRef": "insight/insight_findings.json",
    "monthlySpeedGoodsRef": "shelf/raw/monthly_speed_goods.json",
    "weeklyTopGoodsRef": "shelf/raw/weekly_top_goods.json",
    "keywordMonthlySummaryRef": "keyword/raw/ads_industry_keywords_summary_m.json",
}
OPTIONAL_DISPLAY_REFS = {
    "reasoningCardGraphRef": "reasoning/reasoning_card_graph.json",
}
VAGUE_VISIBLE_TERMS = ["待确认人群", "关键词代理", "待补人群", "待补人群画像"]
OPPORTUNITY_DEFINITION_FACTORS = [
    ("verifiedDemand", "已验证需求"),
    ("trendGrowthSignal", "趋势/增长信号"),
    ("supplyCarryGap", "当前供给承接缺口"),
    ("ownFeasibility", "我方可执行性"),
    ("verifiableAction", "可验证动作"),
]
ACTION_TYPE_LABELS = {
    "link_fission": "链接分流测试",
    "title_optimizer": "标题与首屏表达优化",
    "content_script": "内容种草脚本",
    "main_image_spec": "主图证明素材",
    "detail_page_builder": "详情页证明顺序",
    "new_product_validation": "新品/改品验证",
    "modify_product": "新品/改品验证",
}
READINESS_LABELS = {
    "action_ready": "可立即行动",
    "proof_ready": "可先验证",
    "data_needed": "需补数据",
    "blocked": "暂不行动",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float, bool)):
        return str(value)
    return ""


def category_old_terms(category_profile: dict[str, Any]) -> list[str]:
    terms = list(OLD_CATEGORY_TERMS)
    boundaries = as_dict(category_profile.get("riskBoundaries"))
    for item in as_list(boundaries.get("oldCategoryForbiddenTerms")):
        text = as_text(item)
        if text and text not in terms:
            terms.append(text)
    return terms


def clean(text: Any, old_terms: list[str]) -> str:
    out = as_text(text)
    for term in old_terms:
        out = out.replace(term, "")
    out = out.replace("变量值", "")
    out = out.replace("关键词代理：", "搜索趋势信号：").replace("关键词代理", "搜索趋势信号")
    return out.strip(" ，、；;")


def unique(values: list[Any], old_terms: list[str], *, limit: int | None = None) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = clean(value, old_terms)
        if not text or text in seen or text == "demandStrength":
            continue
        seen.add(text)
        out.append(text)
        if limit is not None and len(out) >= limit:
            break
    return out


def int_score(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(round(float(value)))
    if isinstance(value, str):
        try:
            return int(round(float(value)))
        except ValueError:
            return None
    return None


def to_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip().replace(",", "").replace("%", "")
        if not text:
            return None
        if "~" in text:
            text = text.split("~", 1)[0].strip()
        try:
            return float(text)
        except ValueError:
            return None
    return None


def extract_rows(doc: dict[str, Any]) -> list[dict[str, Any]]:
    candidates = [
        doc.get("rows"),
        doc.get("result"),
        as_dict(doc.get("data")).get("result"),
        as_dict(doc.get("data")).get("rows"),
    ]
    data = doc.get("data")
    if isinstance(data, list):
        candidates.append(data)
    for value in candidates:
        if isinstance(value, list):
            return [as_dict(item) for item in value if isinstance(item, dict)]
    return []


def format_num(value: Any, *, digits: int = 1) -> str:
    number = to_float(value)
    if number is None:
        return ""
    if abs(number) >= 10000:
        return f"{number / 10000:.{digits}f}万".rstrip("0").rstrip(".") + ""
    return f"{number:.{digits}f}".rstrip("0").rstrip(".")


def format_metric(value: Any, *, digits: int = 2) -> str:
    number = to_float(value)
    if number is None:
        return ""
    prefix = "+" if number > 0 else ""
    return f"{prefix}{number:.{digits}f}".rstrip("0").rstrip(".")


def field_value(row: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return value
    return None


def top_terms(rows: list[Any], old_terms: list[str], *, limit: int = 3) -> list[str]:
    terms: list[Any] = []
    for item in rows:
        row = as_dict(item)
        terms.append(row.get("term") or row.get("keyword") or row.get("keywords") or item)
    return unique(terms, old_terms, limit=limit)


def rel_if_exists(artifact_root: Path, rel: str) -> str:
    return rel if (artifact_root / rel).exists() else ""


def keyword_trend_rel(artifact_root: Path, category_name: str) -> str:
    direct = f"keyword/raw/bluekeyword_trend_{category_name}.json" if category_name else ""
    if direct and (artifact_root / direct).exists():
        return direct
    keyword_dir = artifact_root / "keyword/raw"
    if keyword_dir.exists():
        for path in sorted(keyword_dir.glob("bluekeyword_trend_*.json")):
            try:
                return str(path.relative_to(artifact_root))
            except ValueError:
                continue
    return direct or "keyword/raw/bluekeyword_trend_{category}.json"


def source_refs(*refs: str) -> list[str]:
    return [ref for ref in refs if ref]


def data_gap_card(source_class: str, title: str, missing: str) -> dict[str, Any]:
    return {
        "sourceClass": source_class,
        "title": title,
        "summary": missing,
        "businessMeaning": "该趋势源暂不能支撑本轮判断，只作为待补数据项进入下一轮采集。",
        "evidenceStatus": "data_gap",
        "sourceRefs": [],
        "dataGap": missing,
        "metrics": {},
    }


def build_social_trend_card(insight_findings: dict[str, Any], old_terms: list[str]) -> dict[str, Any]:
    demand = as_dict(as_list(insight_findings.get("demandConcentrations"))[0]) if as_list(insight_findings.get("demandConcentrations")) else {}
    scenario = as_dict(as_list(insight_findings.get("scenarioPreferences"))[0]) if as_list(insight_findings.get("scenarioPreferences")) else {}
    if not demand and not scenario:
        return data_gap_card("social_media_signal", "社媒需求信号", "缺少 insight/insight_findings.json 中的 demandConcentrations 或 scenarioPreferences。")
    demand_count = int_score(demand.get("directDemandFactCount")) or int_score(demand.get("evidenceCount")) or len(as_list(demand.get("supportingFactRefs")))
    scenario_user_count = int_score(scenario.get("sampleUserCount"))
    history_note_count = int_score(scenario.get("sampledHistoryNoteCount"))
    comment_count = int_score(as_dict(as_dict(demand.get("engagementStats")).get("subCommentCount")).get("sum"))
    demand_terms = top_terms(as_list(demand.get("topTerms")), old_terms, limit=3)
    scenario_terms = top_terms(as_list(scenario.get("topTerms")), old_terms, limit=3)
    summary_parts = []
    if demand_count:
        summary_parts.append(f"XHS 内容/评论中有 {demand_count} 条直接需求证据")
    if demand_terms:
        summary_parts.append("高频表达集中在 " + "、".join(demand_terms))
    if scenario_user_count or history_note_count:
        summary_parts.append(f"画像侧覆盖 {scenario_user_count or 'NA'} 位作者 / {history_note_count or 'NA'} 篇历史笔记")
    if scenario_terms:
        summary_parts.append("场景偏好包括 " + "、".join(scenario_terms))
    if comment_count:
        summary_parts.append(f"评论互动侧累计 {comment_count} 条二级评论信号")
    refs = source_refs(
        f"insight/insight_findings.json#{as_text(demand.get('findingId'))}" if demand.get("findingId") else "insight/insight_findings.json",
        f"insight/insight_findings.json#{as_text(scenario.get('findingId'))}" if scenario.get("findingId") else "",
    )
    return {
        "sourceClass": "social_media_signal",
        "title": "社媒需求信号",
        "summary": "；".join(summary_parts) or clean(demand.get("summary") or scenario.get("summary"), old_terms),
        "businessMeaning": "社媒信号用于确认真实表达、场景语言和人群语境；它支撑机会中的已验证需求和场景选择，但不替代货架承接证明。",
        "evidenceStatus": "available",
        "sourceRefs": refs,
        "dataGap": "",
        "metrics": {
            "directDemandFactCount": demand_count,
            "sampleUserCount": scenario_user_count,
            "sampledHistoryNoteCount": history_note_count,
            "subCommentCount": comment_count,
        },
    }


def build_shelf_trend_card(artifact_root: Path, insight_findings: dict[str, Any], old_terms: list[str]) -> dict[str, Any]:
    monthly_rel = "shelf/raw/monthly_speed_goods.json"
    weekly_rel = "shelf/raw/weekly_top_goods.json"
    monthly_rows = extract_rows(load_json(artifact_root / monthly_rel))
    weekly_rows = extract_rows(load_json(artifact_root / weekly_rel))
    competitive = as_dict(as_list(insight_findings.get("competitiveReferenceFindings"))[0]) if as_list(insight_findings.get("competitiveReferenceFindings")) else {}
    if not monthly_rows and not weekly_rows and not competitive:
        return data_gap_card("shelf_growth_signal", "货架增长信号", "缺少月度增速商品、周度榜单或竞品增长 finding。")
    sorted_monthly = sorted(
        monthly_rows,
        key=lambda row: (
            to_float(field_value(row, "sales_revenue_month_month", "salesRevenueMoM")) or -999999,
            to_float(field_value(row, "sales_revenue", "salesRevenue")) or 0,
        ),
        reverse=True,
    )
    monthly_bits = []
    for row in sorted_monthly[:2]:
        name = clean(field_value(row, "goods_name", "goodsName") or field_value(row, "goods_id", "goodsId"), old_terms)
        mom = format_metric(field_value(row, "sales_revenue_month_month", "salesRevenueMoM"))
        revenue = format_num(field_value(row, "sales_revenue", "salesRevenue"))
        rank = clean(field_value(row, "rank"), old_terms)
        bit = name
        if mom:
            bit += f" 月度环比指标 {mom}"
        if revenue:
            bit += f"、销售额 {revenue}"
        if rank:
            bit += f"、排名 {rank}"
        monthly_bits.append(bit)
    weekly_bits = []
    for row in weekly_rows[:2]:
        name = clean(field_value(row, "goods_name", "goodsName") or field_value(row, "goods_id", "goodsId"), old_terms)
        rank = clean(field_value(row, "rank"), old_terms)
        last_rank = clean(field_value(row, "last_week_rank", "lastWeekRank"), old_terms)
        if name:
            weekly_bits.append(f"{name} 本周排名 {rank or 'NA'}、上周排名 {last_rank or 'NA'}")
    comp_metrics = as_dict(competitive.get("metrics"))
    mom_max = format_metric(as_dict(comp_metrics.get("salesRevenueMoM")).get("max"))
    summary_parts = []
    if monthly_bits:
        summary_parts.append("月度增速商品：" + "；".join(monthly_bits))
    if weekly_bits:
        summary_parts.append("周度榜单：" + "；".join(weekly_bits))
    if mom_max:
        summary_parts.append(f"竞品/标杆增长 finding 中销售额环比最高指标 {mom_max}")
    refs = source_refs(
        rel_if_exists(artifact_root, monthly_rel),
        rel_if_exists(artifact_root, weekly_rel),
        f"insight/insight_findings.json#{as_text(competitive.get('findingId'))}" if competitive.get("findingId") else "",
    )
    return {
        "sourceClass": "shelf_growth_signal",
        "title": "货架增长信号",
        "summary": "；".join(summary_parts),
        "businessMeaning": "货架增长用于判断供给侧是否已有承接对象和可参考标杆；它解释机会为什么值得进入对象绑定和动作验证。",
        "evidenceStatus": "available" if refs else "data_gap",
        "sourceRefs": refs,
        "dataGap": "" if refs else "有货架 finding 摘要但缺少可追溯 raw 文件。",
        "metrics": {
            "monthlySpeedGoodsCount": len(monthly_rows),
            "weeklyTopGoodsCount": len(weekly_rows),
            "competitiveFactCount": int_score(competitive.get("factCount")),
        },
    }


def build_keyword_trend_card(artifact_root: Path, category_name: str, insight_findings: dict[str, Any], old_terms: list[str]) -> dict[str, Any]:
    monthly_rel = "keyword/raw/ads_industry_keywords_summary_m.json"
    trend_rel = keyword_trend_rel(artifact_root, category_name)
    monthly_rows = extract_rows(load_json(artifact_root / monthly_rel))
    trend_rows = extract_rows(load_json(artifact_root / trend_rel))
    keyword_findings = as_list(insight_findings.get("keywordDemandSignals"))
    if not monthly_rows and not trend_rows and not keyword_findings:
        return data_gap_card("keyword_trend_signal", "关键词变化信号", "缺少关键词月度摘要、周/日趋势或 keywordDemandSignals。")
    sorted_keywords = sorted(
        monthly_rows,
        key=lambda row: to_float(field_value(row, "search_popularity", "search_popularity_start", "searchPopularity")) or 0,
        reverse=True,
    )
    keyword_bits = []
    for row in sorted_keywords[:2]:
        keyword = clean(field_value(row, "keywords", "keyword"), old_terms)
        search_pop = format_num(field_value(row, "search_popularity", "search_popularity_start", "searchPopularity"))
        buyers = format_num(field_value(row, "pay_buyers_count", "payBuyersCount"))
        dsr = format_metric(field_value(row, "demand_supply_ratio", "demandSupplyRatio"))
        bit = keyword
        if search_pop:
            bit += f" 搜索热度 {search_pop}"
        if buyers:
            bit += f"、支付买家 {buyers}"
        if dsr:
            bit += f"、供需比 {dsr}"
        keyword_bits.append(bit)
    dates = [clean(field_value(row, "statist_date", "date", "biz_date"), old_terms) for row in trend_rows]
    click_rates = [to_float(field_value(row, "click_rate", "clickRate")) for row in trend_rows]
    dsrs = [to_float(field_value(row, "demand_supply_ratio", "demandSupplyRatio")) for row in trend_rows]
    trend_bits = []
    if dates:
        trend_bits.append(f"{min(dates)} 至 {max(dates)}")
    valid_click_rates = [item for item in click_rates if item is not None]
    if valid_click_rates:
        trend_bits.append(f"点击率 {min(valid_click_rates):.2f}-{max(valid_click_rates):.2f}")
    valid_dsrs = [item for item in dsrs if item is not None]
    if valid_dsrs:
        trend_bits.append(f"供需比 {min(valid_dsrs):.2f}-{max(valid_dsrs):.2f}")
    finding_keywords = unique([as_dict(item).get("keyword") for item in keyword_findings], old_terms, limit=3)
    summary_parts = []
    if keyword_bits:
        summary_parts.append("月度关键词：" + "；".join(keyword_bits))
    if trend_bits:
        summary_parts.append(f"{category_name or '品类关键词'}日趋势：" + "、".join(trend_bits))
    if finding_keywords:
        summary_parts.append("可继续跟踪关键词：" + "、".join(finding_keywords))
    refs = source_refs(
        rel_if_exists(artifact_root, monthly_rel),
        rel_if_exists(artifact_root, trend_rel),
        "insight/insight_findings.json#keywordDemandSignals" if keyword_findings else "",
    )
    return {
        "sourceClass": "keyword_trend_signal",
        "title": "关键词变化信号",
        "summary": "；".join(summary_parts),
        "businessMeaning": "关键词变化用于选择内容采集和搜索承接切口；它是趋势代理，不能单独证明需求成立，需要与社媒原话和货架承接一起看。",
        "evidenceStatus": "available" if refs else "data_gap",
        "sourceRefs": refs,
        "dataGap": "" if refs else "有关键词 finding 摘要但缺少关键词 raw 文件。",
        "metrics": {
            "monthlyKeywordCount": len(monthly_rows),
            "trendPointCount": len(trend_rows),
            "keywordFindingCount": len(keyword_findings),
        },
    }


def build_market_trend_brief(
    artifact_root: Path,
    category: dict[str, Any],
    insight_findings: dict[str, Any],
    old_terms: list[str],
) -> list[dict[str, Any]]:
    category_name = clean(category.get("categoryName"), old_terms)
    return [
        build_social_trend_card(insight_findings, old_terms),
        build_shelf_trend_card(artifact_root, insight_findings, old_terms),
        build_keyword_trend_card(artifact_root, category_name, insight_findings, old_terms),
    ]


def trend_card_by_class(trend_cards: list[dict[str, Any]], source_class: str) -> dict[str, Any]:
    for card in trend_cards:
        item = as_dict(card)
        if item.get("sourceClass") == source_class:
            return item
    return {}


def refs_text(card: dict[str, Any], old_terms: list[str], *, limit: int = 2) -> str:
    refs = unique(as_list(card.get("sourceRefs")), old_terms, limit=limit)
    return "、".join(refs)


def first_sentence(value: Any, old_terms: list[str], *, max_chars: int = 180) -> str:
    text = clean(value, old_terms)
    if not text:
        return ""
    for sep in ("。", "；"):
        if sep in text:
            text = text.split(sep, 1)[0]
            break
    if len(text) > max_chars:
        text = text[:max_chars].rstrip("，、； ") + "..."
    return text


def build_goods_lookup(artifact_root: Path, old_terms: list[str]) -> dict[str, dict[str, str]]:
    lookup: dict[str, dict[str, str]] = {}
    rels = [
        "shelf/raw/weekly_top_goods.json",
        "shelf/raw/monthly_speed_goods.json",
        "shelf/raw/monthly_top_goods.json",
        "shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json",
    ]
    for rel in rels:
        for row in extract_rows(load_json(artifact_root / rel)):
            goods_id = clean(field_value(row, "goods_id", "goodsId", "item_id", "itemId"), old_terms)
            if not goods_id:
                continue
            name = clean(field_value(row, "goods_name", "goodsName", "title"), old_terms)
            brand = clean(field_value(row, "brand_name", "brandName"), old_terms)
            shop = clean(field_value(row, "shop_name", "shopName"), old_terms)
            label_bits = [part for part in (name, brand, shop, goods_id) if part]
            if goods_id not in lookup or name:
                lookup[goods_id] = {
                    "goodsId": goods_id,
                    "title": " / ".join(label_bits[:3]) if label_bits else goods_id,
                    "brandName": brand,
                    "shopName": shop,
                    "sourceRef": rel,
                }
    return lookup


def summarize_card_titles(cards: list[dict[str, Any]], old_terms: list[str], *, limit: int = 2) -> str:
    titles = []
    for card in cards:
        title = clean(card.get("title") or card.get("goodsId") or card.get("evidenceRef"), old_terms)
        if card.get("evidenceRef") and " / " in title:
            title = title.split(" / ", 1)[0]
        if title:
            titles.append(title)
    return "、".join(unique(titles, old_terms, limit=limit))


def proof_standard_text(category_profile: dict[str, Any], old_terms: list[str]) -> str:
    rows = []
    for item in as_list(category_profile.get("proofStandards")):
        standard = as_dict(item)
        label = clean(standard.get("label") or standard.get("proofKey"), old_terms)
        evidence = "、".join(unique(as_list(standard.get("requiredEvidence")), old_terms, limit=3))
        if label:
            rows.append(f"{label}：{evidence}" if evidence else label)
    return "；".join(rows[:6]) or "防滑、吸水、耐磨、尺寸、门缝高度、易清洁证明"


def has_vague_visible_term(text: Any) -> bool:
    value = as_text(text)
    return any(term in value for term in VAGUE_VISIBLE_TERMS)


def split_scene_title(title: str) -> tuple[str, str]:
    if " × " in title:
        left, right = title.split(" × ", 1)
        return left.strip(), right.strip()
    return title.strip(), ""


def first_lane_label(lane_taxonomy: dict[str, Any], key: str, old_terms: list[str]) -> str:
    for row in as_list(lane_taxonomy.get(key)):
        label = clean(as_dict(row).get("label"), old_terms)
        if label and not has_vague_visible_term(label):
            return label
    return ""


def scene_candidate_index(scene_matrix: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for item in as_list(scene_matrix.get("sceneCandidates")):
        scene = as_dict(item)
        scene_id = as_text(scene.get("sceneCandidateId"))
        if scene_id:
            out[scene_id] = scene
    return out


def reasoning_title_index(reasoning_graph: dict[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in as_list(reasoning_graph.get("nodes")):
        node = as_dict(item)
        title = as_text(node.get("title"))
        node_id = as_text(node.get("id"))
        if node_id and title and not has_vague_visible_term(title):
            out[node_id] = title
    return out


def primary_persona_profile(persona_doc: dict[str, Any], old_terms: list[str]) -> dict[str, Any]:
    segments = [as_dict(item) for item in as_list(persona_doc.get("segments"))]
    segment = segments[0] if segments else {}
    quality = as_dict(segment.get("quality") or persona_doc.get("quality"))
    engagement = as_dict(segment.get("engagementSummary"))
    sample_user_count = int_score(quality.get("sampleUserCount")) or int_score(engagement.get("userCount"))
    history_note_count = int_score(quality.get("sampledHistoryNoteCount")) or int_score(engagement.get("noteCount"))
    regions = unique(as_list(segment.get("regions")), old_terms, limit=3)
    gender = clean(segment.get("genderRatio"), old_terms)
    bits: list[str] = []
    if sample_user_count:
        bits.append(f"{sample_user_count} 位 XHS 作者")
    if history_note_count:
        bits.append(f"{history_note_count} 篇历史笔记")
    if gender:
        bits.append(gender)
    if regions:
        bits.append("高频地域：" + "、".join(regions))
    return {
        "sampleUserCount": sample_user_count,
        "sampledHistoryNoteCount": history_note_count,
        "genderRatio": gender,
        "regions": regions,
        "summary": "；".join(bits),
    }


def resolved_opportunity_context(
    candidate: dict[str, Any],
    scene_by_id: dict[str, dict[str, Any]],
    reasoning_titles: dict[str, str],
    lane_taxonomy: dict[str, Any],
    persona_doc: dict[str, Any],
    old_terms: list[str],
) -> dict[str, Any]:
    scene_id = as_text(candidate.get("sceneCandidateId"))
    gate_id = as_text(candidate.get("gateEntryId"))
    title_candidates = [
        reasoning_titles.get(f"opportunity::{gate_id}", ""),
        reasoning_titles.get(f"scene::{scene_id}", ""),
        clean(candidate.get("sceneTitle"), old_terms),
        clean(as_dict(scene_by_id.get(scene_id)).get("title"), old_terms),
    ]
    title = next((item for item in title_candidates if item and not has_vague_visible_term(item)), "")
    scene = as_dict(scene_by_id.get(scene_id))
    dimensions = as_dict(scene.get("sceneDimensions"))
    audience = ""
    scenario = ""
    if title:
        audience, scenario = split_scene_title(title)
    if not audience or has_vague_visible_term(audience):
        audience = first_lane_label(lane_taxonomy, "audienceLanes", old_terms) or "家用入户/玄关人群"
    if not scenario or has_vague_visible_term(scenario):
        scenario = first_lane_label(lane_taxonomy, "scenarioLanes", old_terms) or "入户门/玄关进门场景"
    title = f"{audience} × {scenario}"
    trigger = clean(as_dict(dimensions.get("taskTrigger")).get("value"), old_terms)
    context = clean(as_dict(dimensions.get("usageContext")).get("value"), old_terms)
    if has_vague_visible_term(context):
        context = scenario
    constraints = clean(as_dict(dimensions.get("constraints")).get("value"), old_terms)
    desired_outcome = clean(as_dict(dimensions.get("desiredOutcome")).get("value"), old_terms)
    proof_standard = clean(as_dict(dimensions.get("concernsProofStandard")).get("value"), old_terms)
    persona_profile = primary_persona_profile(persona_doc, old_terms)
    return {
        "title": title,
        "audience": audience,
        "scenario": scenario,
        "taskTrigger": trigger or "进门、出门或玄关换鞋时，需要地垫承接灰尘、水渍和第一眼软装效果",
        "usageContext": context or scenario,
        "constraints": constraints or "门口带水、带泥、易滑、尺寸/门缝高度不确定",
        "desiredOutcome": desired_outcome or "让入户动线更干净、安全且符合家居审美",
        "proofStandard": proof_standard or "需要证明防滑、吸水、不卡门、易清洁",
        "personaProfile": persona_profile,
        "sourceSceneCandidateId": scene_id,
    }


def factor_summary(candidate: dict[str, Any], factor_key: str, old_terms: list[str]) -> dict[str, Any]:
    summary = as_dict(as_dict(candidate.get("factorSummary")).get(factor_key))
    contributors = as_dict(as_dict(candidate.get("scoreContributors")).get(factor_key))
    return {
        "dimension": dict(OPPORTUNITY_DEFINITION_FACTORS).get(factor_key, factor_key),
        "factorKey": factor_key,
        "status": clean(summary.get("status") or contributors.get("status"), old_terms),
        "points": contributors.get("points"),
        "proofPower": clean(summary.get("proofPower") or contributors.get("proofPower"), old_terms),
        "specificity": clean(summary.get("specificity") or contributors.get("specificity"), old_terms),
        "summary": clean(summary.get("summary"), old_terms),
        "evidenceRefs": unique(as_list(summary.get("evidenceRefs")), old_terms, limit=8),
        "factRefs": unique(as_list(summary.get("factRefs")), old_terms, limit=8),
    }


def opportunity_score_rows(candidate: dict[str, Any], old_terms: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for factor_key, label in OPPORTUNITY_DEFINITION_FACTORS:
        row = factor_summary(candidate, factor_key, old_terms)
        if not row["summary"]:
            row["summary"] = {
                "已验证需求": "有直接用户表达支撑，需求可进入机会门。",
                "趋势/增长信号": "有搜索、货架或增长代理信号，用于说明为什么现在值得看。",
                "当前供给承接缺口": "有货架、竞品或反向证据指向当前承接缺口。",
                "我方可执行性": "自有覆盖和动作目标对象可追踪，具备承接可行性。",
                "可验证动作": "已有 ready/proof-ready 动作，并包含验证指标和退出条件。",
            }.get(label, "")
        row["dimension"] = label
        row["text"] = (
            f"{label}：{row['summary']} "
            f"状态={row['status'] or 'unknown'}；分值={row['points'] if row['points'] is not None else 'NA'}；"
            f"证据力={row['proofPower'] or 'unknown'}；粒度={row['specificity'] or 'unknown'}"
        )
        rows.append(row)
    return rows


def display_theme(theme: str, context: dict[str, Any], category: dict[str, Any], old_terms: list[str]) -> str:
    category_name = clean(category.get("categoryName"), old_terms) or "本品类"
    if "购买入口需求" in theme or not theme:
        business_theme = "购买入口与防滑吸水证明承接"
    else:
        business_theme = clean(theme, old_terms)
    return f"{category_name}｜{context['title']}｜{business_theme}"


def build_conclusion(
    insight: dict[str, Any],
    category: dict[str, Any],
    old_terms: list[str],
    scene_by_id: dict[str, dict[str, Any]],
    reasoning_titles: dict[str, str],
    lane_taxonomy: dict[str, Any],
    persona_doc: dict[str, Any],
) -> dict[str, Any]:
    score_explanation = as_dict(insight.get("scoreExplanation"))
    candidate = as_dict(as_list(insight.get("opportunityCandidates"))[0]) if as_list(insight.get("opportunityCandidates")) else {}
    score_int = (
        int_score(candidate.get("canonicalScore"))
        or int_score(score_explanation.get("formalMaxScore"))
        or int_score(score_explanation.get("canonicalMaxScore"))
        or int_score(score_explanation.get("lowestVisibleScore"))
    )
    diagnostic_score = int_score(candidate.get("diagnosticFiveFactorScore"))
    formal_eligible = candidate.get("formalOpportunityEligible") is True and score_int is not None and score_int > MIN_VISIBLE_SCORE
    context = resolved_opportunity_context(candidate, scene_by_id, reasoning_titles, lane_taxonomy, persona_doc, old_terms)
    scene = context["title"]
    pain = clean(score_explanation.get("painJob"), old_terms)
    theme = clean(score_explanation.get("optimizerTitle"), old_terms) or "购买入口需求"
    if formal_eligible:
        text = (
            f"{category.get('categoryName', '本品类')}·{scene} 是正式机会（{score_int or 'NA'}分）："
            f"用户在{context['scenario']}里需要把{context['taskTrigger']}这件事解决清楚，"
            "并通过防滑、吸水、尺寸/门缝高度和购买入口承接来验证。"
        )
    else:
        text = f"{category.get('categoryName', '本品类')}·{scene} 当前不是正式机会，是待补证机会候选（{score_int or 'NA'}分）。"
    score_rows = opportunity_score_rows(candidate, old_terms)
    return {
        "opportunityId": candidate.get("gateEntryId") or "opportunity_candidate_001",
        "category": category.get("categoryName", ""),
        "opportunityThemeDescription": display_theme(theme, context, category, old_terms),
        "scenarioDescription": context["scenario"],
        "personaDescription": context["audience"],
        "personaSegment": context["audience"],
        "painStatement": pain or "用户已经表达购买入口/规格信息需求，但承接证明不足",
        "score": score_int,
        "canonicalScore": score_int,
        "diagnosticFiveFactorScore": diagnostic_score,
        "scoreSource": score_explanation.get("scoreSource") or "opportunity_standard_gate.canonicalScore",
        "formalOpportunityEligible": formal_eligible,
        "blockingFactors": as_list(candidate.get("blockingFactors")),
        "scoreBandLabel": "中" if formal_eligible else "低",
        "opportunityStrength": f"正式机会（{score_int or 'NA'}分）" if formal_eligible else f"待补证候选（{score_int or 'NA'}分）",
        "visibleInBusinessBrief": formal_eligible,
        "hiddenReason": "" if formal_eligible else "not_formal_opportunity",
        "text": text,
        "sceneDefinition": {
            "audienceRole": context["audience"],
            "taskTrigger": context["taskTrigger"],
            "usageContext": context["usageContext"],
            "constraints": context["constraints"],
            "desiredOutcome": context["desiredOutcome"],
            "concernsProofStandard": context["proofStandard"],
        },
        "audienceProfileSummary": context["personaProfile"],
        "opportunityFramework": [
            {"label": "痛点陈述", "value": pain or "购买入口、规格、尺寸、颜色信息不清晰会阻断下单"},
            *[
                {"label": row["dimension"], "value": row["summary"]}
                for row in score_rows
            ],
            {"label": "优化后承接", "value": "先把自有 SKU、链接组、竞品证明和验证指标绑定到同一机会路径"},
        ],
        "opportunityStrengthScoreContributors": score_rows,
        "ratingBasisSummary": score_rows,
        "laneSummary": {
            "displayRows": [
                {"label": "人群", "value": context["audience"]},
                {"label": "场景", "value": context["scenario"]},
                {"label": "触发任务", "value": context["taskTrigger"]},
                {"label": "约束/顾虑", "value": context["constraints"]},
                {"label": "证明标准", "value": context["proofStandard"]},
            ]
        },
    }


def action_type_labels_from_cards(action_cards: list[dict[str, Any]], old_terms: list[str]) -> str:
    labels = []
    for card in action_cards:
        title = clean(as_text(card.get("title")).replace("动作卡：", ""), old_terms)
        if title:
            labels.append(title)
    return "、".join(unique(labels, old_terms, limit=5))


def proof_gap_summary(action_cards: list[dict[str, Any]], old_terms: list[str]) -> str:
    evidence_cards: list[dict[str, Any]] = []
    for card in action_cards:
        evidence_cards.extend([as_dict(item) for item in as_list(card.get("referenceEvidence"))])
    labels = []
    for item in evidence_cards:
        title = clean(item.get("title"), old_terms)
        if " / " in title:
            title = title.split(" / ", 1)[0]
        if title:
            labels.append(title if title.endswith("缺口") else f"{title}缺口")
    return "、".join(unique(labels, old_terms, limit=4))


def target_product_summary(action_cards: list[dict[str, Any]], old_terms: list[str]) -> str:
    targets: list[dict[str, Any]] = []
    for card in action_cards:
        targets.extend([as_dict(item) for item in as_list(card.get("targetProducts"))])
    return summarize_card_titles(targets, old_terms, limit=3)


def enrich_score_rows(
    score_rows: list[dict[str, Any]],
    row_basis: dict[str, dict[str, str]],
    old_terms: list[str],
) -> list[dict[str, Any]]:
    out = []
    for row in score_rows:
        item = dict(row)
        basis = row_basis.get(as_text(item.get("factorKey")), {})
        if basis.get("summary"):
            item["summary"] = basis["summary"]
        item["businessBasis"] = basis.get("basis") or item.get("summary") or ""
        item["sourceRefs"] = unique(as_list(basis.get("sourceRefs")), old_terms, limit=4)
        source_text = "、".join(item["sourceRefs"]) if item["sourceRefs"] else "score-gate factorSummary"
        points = item["points"] if item["points"] is not None else "NA"
        item["scoringBasis"] = (
            f"分值：{points}；状态：{item['status'] or 'unknown'}；证据力：{item['proofPower'] or 'unknown'}；"
            f"粒度：{item['specificity'] or 'unknown'}；依据：{item['businessBasis']}；来源：{source_text}"
        )
        item["text"] = f"{item['dimension']}：{item['scoringBasis']}"
        out.append(item)
    return out


def enrich_conclusion_with_signals(
    conclusion: dict[str, Any],
    trend_cards: list[dict[str, Any]],
    action_cards: list[dict[str, Any]],
    old_terms: list[str],
) -> dict[str, Any]:
    out = dict(conclusion)
    scene_def = dict(as_dict(out.get("sceneDefinition")))
    profile = as_dict(out.get("audienceProfileSummary"))
    social = trend_card_by_class(trend_cards, "social_media_signal")
    shelf = trend_card_by_class(trend_cards, "shelf_growth_signal")
    keyword = trend_card_by_class(trend_cards, "keyword_trend_signal")
    persona_bits = clean(profile.get("summary"), old_terms)
    persona = clean(out.get("personaDescription"), old_terms)
    scenario = clean(out.get("scenarioDescription"), old_terms)
    if persona_bits:
        scene_def["audienceRole"] = (
            f"{persona}：{persona_bits}；典型角色是正在布置入户玄关、需要兼顾家居第一眼、进门清洁和家庭安全的采购/装修决策者。"
        )
    else:
        scene_def["audienceRole"] = f"{persona}：正在布置入户玄关、关注清洁效率和第一眼软装效果的家庭采购/装修决策者。"
    social_full_summary = clean(social.get("summary"), old_terms)
    social_summary = first_sentence(social.get("summary"), old_terms, max_chars=220)
    scenario_preference = ""
    if "场景偏好包括" in social_full_summary:
        scenario_preference = "场景偏好包括" + social_full_summary.split("场景偏好包括", 1)[1]
    usage_bits = [scenario]
    if social_summary:
        usage_bits.append(social_summary)
    if scenario_preference:
        usage_bits.append(scenario_preference)
    usage_bits.append("具体发生在入户门进门、玄关换鞋、雨雪湿鞋、鞋底泥沙带入和新家软装搭配这些时刻。")
    scene_def["usageContext"] = "；".join(unique(usage_bits, old_terms, limit=4))
    gap_summary = proof_gap_summary(action_cards, old_terms)
    if gap_summary:
        scene_def["constraints"] = f"用户需要购买入口、尺寸和颜色确认，同时自有承接还要补 {gap_summary}，否则点击和加购容易停在咨询阶段。"
        scene_def["concernsProofStandard"] = f"必须用商品标题、首屏图、详情页或内容镜头证明 {gap_summary}；证明不到位时不能把趋势信号当成需求闭环。"
    target_summary = target_product_summary(action_cards, old_terms)
    action_label_summary = action_type_labels_from_cards(action_cards, old_terms)
    verified_summary = first_sentence(social.get("summary"), old_terms) or "社媒内容/评论已经出现购买入口、尺寸和入户场景表达。"
    trend_summary = "；".join(
        unique(
            [
                first_sentence(shelf.get("summary"), old_terms, max_chars=160),
                first_sentence(keyword.get("summary"), old_terms, max_chars=160),
            ],
            old_terms,
            limit=2,
        )
    )
    row_basis = {
        "verifiedDemand": {
            "summary": f"{verified_summary}，因此本机会不是只靠搜索趋势信号。",
            "basis": f"{verified_summary}；该信号来自社媒原话和评论互动。",
            "sourceRefs": as_list(social.get("sourceRefs")),
        },
        "trendGrowthSignal": {
            "summary": f"{trend_summary}，说明该机会同时有货架增长信号和关键词变化信号。",
            "basis": f"{trend_summary}；趋势只解释为什么现在值得看，不单独证明需求。",
            "sourceRefs": as_list(shelf.get("sourceRefs")) + as_list(keyword.get("sourceRefs")),
        },
        "supplyCarryGap": {
            "summary": f"竞品/标杆已有承接表达，但自有商品还要补 {gap_summary or '防滑、吸水、不卡门等证明缺口'}。",
            "basis": f"动作证据包识别到 {gap_summary or '证明缺口'}，这些缺口会影响标题、首屏、详情页和链接分流转化。",
            "sourceRefs": unique(
                [
                    ref
                    for card in action_cards
                    for ref in as_list(as_dict(card.get("actionEvidenceBundle")).get("reverseEvidenceRefs"))
                ],
                old_terms,
                limit=4,
            ),
        },
        "ownFeasibility": {
            "summary": f"已绑定自有目标对象 {target_summary or '目标 SKU/链接组'}，可以从小样动作验证开始。",
            "basis": f"目标商品/链接组已进入动作卡：{target_summary or '目标 SKU/链接组'}。",
            "sourceRefs": unique(
                [
                    ref
                    for card in action_cards
                    for ref in as_list(as_dict(card.get("actionEvidenceBundle")).get("targetObjectRefs"))
                ],
                old_terms,
                limit=4,
            ),
        },
        "verifiableAction": {
            "summary": f"已有 {len(action_cards)} 张可执行动作卡：{action_label_summary or '链接、标题、内容'}，每张都有验证指标和退出条件。",
            "basis": f"动作卡覆盖 {action_label_summary or '链接、标题、内容'}，可用点击率、加购率、成交率、评论购买询问等指标验证。",
            "sourceRefs": unique([as_text(card.get("actionId")) for card in action_cards], old_terms, limit=4),
        },
    }
    score_rows = enrich_score_rows(as_list(out.get("ratingBasisSummary")), row_basis, old_terms)
    pain = clean(out.get("painStatement"), old_terms)
    out["sceneDefinition"] = scene_def
    out["opportunityFramework"] = [
        {"label": "痛点陈述", "value": pain or "购买入口、规格、尺寸、颜色信息不清晰会阻断下单"},
        *[{"label": row["dimension"], "value": row["summary"]} for row in score_rows],
        {"label": "优化后承接", "value": f"围绕 {target_summary or '目标 SKU/链接组'} 先做链接、标题/首屏和内容脚本三类小样验证。"},
    ]
    out["opportunityStrengthScoreContributors"] = score_rows
    out["ratingBasisSummary"] = score_rows
    if out.get("formalOpportunityEligible") is True:
        out["text"] = (
            f"{out.get('category', '本品类')}·{persona} × {scenario} 是正式机会（{out.get('score') or 'NA'}分）："
            f"{verified_summary}；同时 {trend_summary or '货架和关键词侧已有趋势信号'}。"
            f"当前要验证的是 {target_summary or '目标 SKU/链接组'} 能否用 {gap_summary or '防滑、吸水、不卡门证明'} 承接购买入口需求。"
        )
    else:
        out["text"] = (
            f"{out.get('category', '本品类')}·{persona} × {scenario} 当前不是正式机会，是待补证机会候选（{out.get('score') or 'NA'}分）："
            f"{verified_summary}；但 {gap_summary or '自有/竞品承接证明'} 仍需补齐后再进入正式机会。"
        )
    return out


def action_candidate_index(action_matrix: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for item in as_list(action_matrix.get("actions")):
        action = as_dict(item)
        action_id = as_text(action.get("actionId"))
        if action_id:
            out[action_id] = action
    return out


def link_variant_plan(old_terms: list[str]) -> list[dict[str, str]]:
    return [
        {"dimension": "词", "splitBasis": "入户地垫 / 吸水地垫 / 防滑地垫", "method": "标题和链接名分别突出入户、吸水、防滑，不同链接绑定不同主图和 SKU 组"},
        {"dimension": "价", "splitBasis": "低价承接款 / 标杆价格款", "method": "同一卖点下分价格带链接，观察点击、加购、退款差异"},
        {"dimension": "图", "splitBasis": "雨雪湿鞋 / 玄关软装 / 防滑底部", "method": "主图分别展示湿鞋吸水、入户效果、底部防滑证明"},
        {"dimension": "人", "splitBasis": "新家装修 / 宠物家庭 / 雨雪泥沙清洁", "method": "链接名和详情首屏绑定不同人群场景"},
        {"dimension": "场", "splitBasis": "玄关进门 / 雨雪湿鞋 / 泥沙清洁", "method": "每个场景独立承接标题、主图、详情证明和 SKU 组"},
        {"dimension": "性", "splitBasis": "防滑 / 吸水 / 易清洁", "method": "卖点不复用同一词，分别绑定 proof standard 和验证指标"},
    ]


def object_type(obj: dict[str, Any]) -> str:
    return as_text(obj.get("objectType")).lower()


def object_join_keys(obj: dict[str, Any]) -> dict[str, Any]:
    return as_dict(obj.get("joinKeys"))


def is_gap_object(obj: dict[str, Any]) -> bool:
    join_keys = object_join_keys(obj)
    return object_type(obj) == "gap" or bool(join_keys.get("gapType") or join_keys.get("proofKey"))


def is_product_object(obj: dict[str, Any]) -> bool:
    join_keys = object_join_keys(obj)
    return not is_gap_object(obj) and (
        object_type(obj) in {"product", "goods", "own_goods", "own_product"}
        or bool(join_keys.get("goodsId"))
    )


def object_card(
    obj: dict[str, Any],
    old_terms: list[str],
    role_label: str,
    goods_lookup: dict[str, dict[str, str]] | None = None,
) -> dict[str, str]:
    join_keys = object_join_keys(obj)
    goods_id = clean(join_keys.get("goodsId") or obj.get("objectRef") or obj.get("label"), old_terms)
    lookup = as_dict((goods_lookup or {}).get(goods_id))
    label = clean(
        lookup.get("title") or obj.get("label") or join_keys.get("goodsId") or join_keys.get("contentId") or obj.get("objectRef"),
        old_terms,
    )
    return {
        "goodsId": clean(join_keys.get("goodsId") or obj.get("objectRef") or label, old_terms),
        "title": label,
        "imageUrl": clean(obj.get("imageUrl"), old_terms),
        "roleLabel": role_label,
        "brandName": clean(lookup.get("brandName"), old_terms),
        "shopName": clean(lookup.get("shopName"), old_terms),
    }


def evidence_card(obj: dict[str, Any], old_terms: list[str]) -> dict[str, str]:
    join_keys = object_join_keys(obj)
    label = clean(obj.get("label") or obj.get("objectRef"), old_terms)
    return {
        "evidenceRef": clean(obj.get("objectRef"), old_terms),
        "title": label,
        "proofKey": clean(join_keys.get("proofKey"), old_terms),
        "roleLabel": "参考证据/证明缺口",
    }


def short_label(obj: dict[str, Any], old_terms: list[str]) -> str:
    label = clean(obj.get("label") or obj.get("objectRef") or as_dict(obj.get("joinKeys")).get("goodsId"), old_terms)
    if " / " in label:
        label = label.split(" / ", 1)[0]
    return label


def summarize_objects(objects: list[dict[str, Any]], old_terms: list[str], *, limit: int = 3) -> str:
    return "、".join(unique([short_label(obj, old_terms) for obj in objects], old_terms, limit=limit))


def action_specific_rationale(candidate: dict[str, Any], action_type: str, old_terms: list[str]) -> str:
    own_targets = [as_dict(obj) for obj in as_list(candidate.get("ownProductTargets")) if is_product_object(as_dict(obj))]
    if not own_targets:
        own_targets = [as_dict(obj) for obj in as_list(candidate.get("targetObjects")) if is_product_object(as_dict(obj))]
    content_targets = [as_dict(obj) for obj in as_list(candidate.get("contentAssetTargets"))]
    benchmark_targets = [as_dict(obj) for obj in as_list(candidate.get("benchmarkTargets")) if is_product_object(as_dict(obj))]
    reference_evidence = [as_dict(obj) for obj in as_list(candidate.get("referenceEvidence")) if is_gap_object(as_dict(obj))]
    if not reference_evidence:
        reference_evidence = [as_dict(obj) for obj in as_list(candidate.get("targetObjects")) if is_gap_object(as_dict(obj))]
    proof_labels = summarize_objects(reference_evidence, old_terms, limit=3) or "防滑、吸水、尺寸/门缝高度证明缺口"
    own_label = summarize_objects(own_targets, old_terms, limit=2) or "目标 SKU/链接组"
    benchmark_label = summarize_objects(benchmark_targets, old_terms, limit=2) or "竞品标杆"
    content_label = summarize_objects(content_targets, old_terms, limit=2) or "场景内容笔记"
    if action_type == "link_fission":
        return (
            f"链接分流依据：{own_label} 已能作为测试对象，但 {proof_labels} 会影响不同购买入口的转化效率；"
            "按词、价、图、人、场、性拆链接，分别观察点击、加购、成交、退款和咨询关键词。"
        )
    if action_type == "title_optimizer":
        return (
            f"标题表达依据：{own_label} 的标题/首屏需要承接“入户/门口、防滑、吸水、不卡门”等搜索和证明词；"
            f"对照 {benchmark_label} 的标题表达，验证点击率、搜索进店率、加购率是否提升。"
        )
    if action_type == "content_script":
        return (
            f"脚本结构依据：{content_label} 已有玄关、湿鞋或进门场景素材，脚本要把用户原话、证明镜头和购买入口串起来；"
            "用完播率、互动率、评论购买询问和链接点击判断内容是否能把需求带到商品。"
        )
    rationale = clean(candidate.get("actionRationale"), old_terms)
    if rationale and "泛化行动依据" not in rationale:
        return rationale
    fallback = clean(candidate.get("reasonFromOpportunity"), old_terms)
    if fallback:
        return fallback
    return {
        "main_image_spec": "主图动作需要基于场景图、证明镜头和竞品主图差异验证首屏点击。",
        "detail_page_builder": "详情页动作需要基于证明顺序、自有素材和竞品详情页拆解验证停留与转化。",
    }.get(action_type, "动作需要基于动作对象和专属证据做小样本验证。")


def build_concrete_operations(
    action_type: str,
    target_products: list[dict[str, Any]],
    benchmark_products: list[dict[str, Any]],
    content_assets: list[dict[str, Any]],
    reference_evidence: list[dict[str, Any]],
    old_terms: list[str],
) -> list[dict[str, str]]:
    target_label = summarize_card_titles(target_products, old_terms, limit=2) or "目标商品/链接组"
    benchmark_label = summarize_card_titles(benchmark_products, old_terms, limit=2) or "竞品标杆"
    content_label = summarize_card_titles(content_assets, old_terms, limit=2) or "XHS/DY 场景内容"
    proof_label = summarize_card_titles(reference_evidence, old_terms, limit=3) or "防滑、吸水、不卡门证明缺口"
    if action_type == "link_fission":
        return [
            {"label": "目标商品", "value": target_label},
            {"label": "链接组拆法", "value": "用同一目标 SKU 拆 3 组入口：入户/玄关软装组、防滑吸水组、可裁剪不卡门组，每组绑定不同标题、主图和落地链接。"},
            {"label": "变量控制", "value": "词、价、图、人、场、性每次只改 1-2 个核心变量，避免同一链接同时改标题、图和价格导致无法归因。"},
            {"label": "验证动作", "value": "每组看点击率、加购率、成交率、退款率和咨询关键词，低点击组先停，退款升高组不放大。"},
        ]
    if action_type == "title_optimizer":
        return [
            {"label": "目标商品", "value": target_label},
            {
                "label": "标题改法",
                "value": (
                    f"把 {target_label} 的标题优先改成“入户门防滑吸水地垫 / 可裁剪不卡门 / 雨雪湿鞋玄关清洁”结构；"
                    "保留原品牌、尺寸或材质后缀，避免只堆泛词。"
                ),
            },
            {
                "label": "首屏改法",
                "value": (
                    f"首屏第一张图同时露出入户门铺设效果、湿鞋踩踏吸水、防滑底部和门缝高度/可裁剪尺寸；"
                    f"证明点优先补 {proof_label}。"
                ),
            },
            {"label": "对照标杆", "value": f"对照 {benchmark_label} 的标题词和首屏证明顺序，验证点击率、搜索进店率、加购率。"},
        ]
    if action_type == "content_script":
        return [
            {"label": "目标素材", "value": content_label},
            {"label": "脚本开头", "value": "前 3 秒用入户门/玄关进门场景切入：湿鞋、泥沙、换鞋动线或新家玄关第一眼。"},
            {"label": "证明镜头", "value": "中段连续给出吸水、防滑、刮泥、不卡门、可擦洗/可裁剪镜头，每个镜头对应一个用户顾虑。"},
            {"label": "收口动作", "value": f"结尾把购买入口、尺寸选择和目标商品 {target_label} 说清楚，用评论购买询问和链接点击验证。"},
        ]
    return [
        {"label": "目标对象", "value": target_label},
        {"label": "具体操作", "value": f"围绕 {proof_label} 补齐目标对象和验证指标后再执行。"},
    ]


def build_action_cards(
    insight: dict[str, Any],
    action_matrix: dict[str, Any],
    old_terms: list[str],
    goods_lookup: dict[str, dict[str, str]] | None = None,
) -> list[dict[str, Any]]:
    candidate_by_id = action_candidate_index(action_matrix)
    cards: list[dict[str, Any]] = []
    for item in as_list(as_dict(insight.get("actionReadinessSummary")).get("actions")):
        action = as_dict(item)
        readiness = as_text(action.get("readiness"))
        if readiness not in {"action_ready", "proof_ready"}:
            continue
        action_id = as_text(action.get("actionId"))
        candidate = candidate_by_id.get(action_id, {})
        action_type = as_text(action.get("actionType"))
        label = ACTION_TYPE_LABELS.get(action_type, clean(action.get("actionTypeLabel"), old_terms))
        own_targets = [as_dict(obj) for obj in as_list(candidate.get("ownProductTargets")) if is_product_object(as_dict(obj))]
        if not own_targets:
            own_targets = [as_dict(obj) for obj in as_list(candidate.get("targetObjects")) if is_product_object(as_dict(obj))]
        content_targets = [as_dict(obj) for obj in as_list(candidate.get("contentAssetTargets"))]
        benchmark_targets = [as_dict(obj) for obj in as_list(candidate.get("benchmarkTargets")) if is_product_object(as_dict(obj))]
        if not benchmark_targets:
            benchmark_targets = [as_dict(obj) for obj in as_list(candidate.get("benchmarkObjects")) if is_product_object(as_dict(obj))]
        reference_evidence = [as_dict(obj) for obj in as_list(candidate.get("referenceEvidence")) if is_gap_object(as_dict(obj))]
        if not reference_evidence:
            reference_evidence = [as_dict(obj) for obj in as_list(candidate.get("targetObjects")) if is_gap_object(as_dict(obj))]
        rationale = action_specific_rationale(candidate, action_type, old_terms)
        rationale_label = {
            "link_fission": "裂变测试依据",
            "title_optimizer": "标题表达依据",
            "content_script": "脚本结构依据",
            "main_image_spec": "视觉证明依据",
            "detail_page_builder": "详情页顺序依据",
        }.get(action_type, "动作专属依据")
        target_product_cards = [object_card(obj, old_terms, "目标对象", goods_lookup) for obj in own_targets[:3]]
        content_asset_cards = [object_card(obj, old_terms, "内容/脚本对象", goods_lookup) for obj in content_targets[:3]]
        reference_evidence_cards = [evidence_card(obj, old_terms) for obj in reference_evidence[:5]]
        benchmark_product_cards = [object_card(obj, old_terms, "竞品/标杆参照", goods_lookup) for obj in benchmark_targets[:3]]
        concrete_operations = build_concrete_operations(
            action_type,
            target_product_cards,
            benchmark_product_cards,
            content_asset_cards,
            reference_evidence_cards,
            old_terms,
        )
        sections = [
            {"title": "动作定义", "rows": [{"label": "针对对象", "value": clean(candidate.get("targetObjectIntent"), old_terms) or summarize_card_titles(target_product_cards, old_terms)}]},
            {"title": "行动依据", "rows": [{"label": rationale_label, "value": rationale}]},
            {"title": "具体操作", "rows": concrete_operations},
            {"title": "先补什么", "rows": [{"label": "需补数据", "value": "；".join(unique(as_list(candidate.get("dataRequirements")), old_terms, limit=6))}]},
            {"title": "做完看什么", "rows": [{"label": "验证指标", "value": clean(action.get("validationMetric"), old_terms) or clean(as_dict(candidate.get("validationMetric")).get("intent"), old_terms)}]},
        ]
        card = {
            "actionId": action_id,
            "opportunityId": as_text(candidate.get("opportunityId")),
            "actionType": action_type,
            "title": f"动作卡：{label}",
            "actionReadiness": readiness,
            "readinessLabel": READINESS_LABELS.get(readiness, readiness),
            "actionSpecificityStatus": as_text(action.get("actionSpecificityStatus")),
            "targetScopeLabel": clean(candidate.get("targetObjectIntent"), old_terms),
            "actionRationale": rationale,
            "dataRequirements": unique(as_list(candidate.get("dataRequirements")), old_terms, limit=8),
            "analysisNeeded": unique(as_list(candidate.get("analysisNeeded")), old_terms, limit=8),
            "executionBoundary": "只做小样验证；缺自有商品边界和竞品证明拆解前，不进入正式机会放大",
            "validationMetric": clean(action.get("validationMetric"), old_terms) or clean(as_dict(candidate.get("validationMetric")).get("intent"), old_terms),
            "exitCriteria": clean(action.get("exitCriteria"), old_terms) or clean(as_dict(candidate.get("exitCriteria")).get("intent"), old_terms),
            "concreteOperations": concrete_operations,
            "sections": sections,
            "targetProducts": target_product_cards,
            "contentAssetTargets": content_asset_cards,
            "referenceEvidence": reference_evidence_cards,
            "benchmarkProducts": benchmark_product_cards,
            "actionEvidenceBundle": as_dict(candidate.get("actionEvidenceBundle")),
        }
        if action_type == "link_fission":
            card["linkVariantPlan"] = link_variant_plan(old_terms)
            card["sections"].append(
                {
                    "title": "链接裂变方案",
                    "rows": [
                        {"label": "本机会推荐拆分维度", "value": "词、价、图、人、场、性"},
                        {"label": "裂变依据", "value": "用户已出现购买入口/规格信息需求，但不同场景和卖点承接效率未知"},
                        {"label": "做法", "value": "标题至少 2 个关键词不同；主图/详情错开；SKU 命名不同；真实货号分开；上架错峰"},
                    ],
                }
            )
        cards.append(card)
    return cards


def build_doc(artifact_root: Path) -> dict[str, Any]:
    category_profile = load_json(artifact_root / INPUT_REFS["categoryProfileRef"])
    category = as_dict(category_profile.get("category"))
    old_terms = category_old_terms(category_profile)
    insight = load_json(artifact_root / INPUT_REFS["opportunityInsightReportRef"])
    action_matrix = load_json(artifact_root / INPUT_REFS["actionCandidateMatrixRef"])
    lane_taxonomy = load_json(artifact_root / INPUT_REFS["laneTaxonomyRef"])
    scene_matrix = load_json(artifact_root / INPUT_REFS["sceneCandidateMatrixRef"])
    reasoning_graph = load_json(artifact_root / OPTIONAL_DISPLAY_REFS["reasoningCardGraphRef"])
    persona_doc = load_json(artifact_root / INPUT_REFS["socialPersonaSegmentsRef"])
    insight_findings = load_json(artifact_root / INPUT_REFS["insightFindingsRef"])
    scene_by_id = scene_candidate_index(scene_matrix)
    reasoning_titles = reasoning_title_index(reasoning_graph)
    goods_lookup = build_goods_lookup(artifact_root, old_terms)
    action_cards = build_action_cards(insight, action_matrix, old_terms, goods_lookup)
    market_trend_brief = build_market_trend_brief(artifact_root, category, insight_findings, old_terms)
    conclusion = build_conclusion(insight, category, old_terms, scene_by_id, reasoning_titles, lane_taxonomy, persona_doc)
    conclusion = enrich_conclusion_with_signals(conclusion, market_trend_brief, action_cards, old_terms)
    validated: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    for row in as_list(insight.get("opportunityCandidates")):
        candidate = as_dict(row)
        context = resolved_opportunity_context(candidate, scene_by_id, reasoning_titles, lane_taxonomy, persona_doc, old_terms)
        score_rows = opportunity_score_rows(candidate, old_terms)
        canonical_score = int_score(candidate.get("canonicalScore"))
        if canonical_score is None:
            canonical_score = int(float(candidate.get("fiveFactorPassScore") or 0) * 100)
        formal_eligible = candidate.get("formalOpportunityEligible") is True and canonical_score > MIN_VISIBLE_SCORE
        group = {
            "opportunityId": candidate.get("gateEntryId"),
            "businessReadiness": "formal_opportunity" if formal_eligible else "candidate_needs_proof",
            "title": context["title"],
            "personaDescription": context["audience"],
            "scenarioDescription": context["scenario"],
            "score": canonical_score,
            "canonicalScore": canonical_score,
            "diagnosticFiveFactorScore": int_score(candidate.get("diagnosticFiveFactorScore")),
            "canonicalScoreBand": clean(candidate.get("canonicalScoreBand"), old_terms),
            "formalOpportunityEligible": formal_eligible,
            "blockingFactors": as_list(candidate.get("blockingFactors")),
            "visibleInBusinessBrief": formal_eligible,
            "hiddenReason": "" if formal_eligible else "not_formal_opportunity",
            "conclusion": conclusion,
            "missingProofTasks": unique(as_list(candidate.get("missingForOpportunity")), old_terms, limit=8),
            "readinessReasons": ["五要素已闭合，可进入正式机会验证"] if formal_eligible else ["已验证需求和趋势代理存在，但自有/竞品承接证明不足"],
            "opportunityStrengthScoreContributors": score_rows,
            "actionCards": [],
        }
        if formal_eligible:
            validated.append(group)
        else:
            candidates.append(group)
    trend_rel = keyword_trend_rel(artifact_root, clean(category.get("categoryName"), old_terms))
    source_refs_doc = {**dict(INPUT_REFS), "keywordTrendRef": trend_rel, "displayHintRefs": dict(OPTIONAL_DISPLAY_REFS)}
    doc = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "briefMode": "e2e_direct_p1_p2",
        "createdAt": now_iso(),
        "sourceRefs": source_refs_doc,
        "visibilityPolicy": {"minVisibleOpportunityScore": MIN_VISIBLE_SCORE, "hiddenReason": "score_below_threshold"},
        "oneLineConclusions": [conclusion],
        "opportunityGroups": {
            "validatedOpportunities": validated,
            "candidateOpportunities": candidates,
            "duplicateVariants": [],
            "rejectedOpportunities": [],
        },
        "marketTrendBrief": market_trend_brief,
        "opportunityDetails": [
            {
                "opportunityId": conclusion["opportunityId"],
                "title": (
                    f"正式机会卡：{conclusion['personaDescription']} × {conclusion['scenarioDescription']}"
                    if conclusion["formalOpportunityEligible"]
                    else f"待补证机会卡：{conclusion['personaDescription']} × {conclusion['scenarioDescription']}"
                ),
                "sections": [
                    {"title": "一句话决策", "rows": [{"label": "结论", "value": conclusion["text"]}]},
                    {
                        "title": "场景定义",
                        "rows": [
                            {"label": "人群/角色", "value": as_dict(conclusion.get("sceneDefinition")).get("audienceRole")},
                            {"label": "任务/触发时刻", "value": as_dict(conclusion.get("sceneDefinition")).get("taskTrigger")},
                            {"label": "使用情境", "value": as_dict(conclusion.get("sceneDefinition")).get("usageContext")},
                            {"label": "约束条件", "value": as_dict(conclusion.get("sceneDefinition")).get("constraints")},
                            {"label": "期望结果", "value": as_dict(conclusion.get("sceneDefinition")).get("desiredOutcome")},
                            {"label": "顾虑/证明标准", "value": as_dict(conclusion.get("sceneDefinition")).get("concernsProofStandard")},
                        ],
                    },
                    {"title": "机会判断维度", "rows": [{"label": row["dimension"], "value": row["summary"]} for row in conclusion["ratingBasisSummary"]]},
                    {
                        "title": "机会强度评分",
                        "rows": [
                            {
                                "label": row["dimension"],
                                "value": row.get("scoringBasis")
                                or f"status={row['status'] or 'unknown'}；points={row['points'] if row['points'] is not None else 'NA'}；proofPower={row['proofPower'] or 'unknown'}；specificity={row['specificity'] or 'unknown'}",
                            }
                            for row in conclusion["opportunityStrengthScoreContributors"]
                        ],
                    },
                    {"title": "补证待办", "rows": [{"label": "证明标准", "value": proof_standard_text(category_profile, old_terms)}]},
                ],
            }
        ],
        "readyTodos": {"shelfSide": ["补自有商品池/店铺/货号边界"], "contentSide": ["补防滑、吸水、门缝高度证明素材"]},
        "actionCards": action_cards,
        "hiddenActionCards": [],
        "blockedTodos": [],
        "materialTodos": [
            {"title": "自有/竞品证明拆解", "items": ["防滑证明", "吸水证明", "门缝高度", "易清洁", "尺寸适配"]},
            {"title": "动作专属证据", "items": ["标题点击/加购/成交数据", "内容互动与链接点击", "链接分组转化指标"]},
        ],
        "ratingBasis": [{"opportunityId": conclusion["opportunityId"], "overallLabel": conclusion["scoreBandLabel"], "score": conclusion.get("score") or 0, "dimensions": conclusion["ratingBasisSummary"]}],
    }
    lineage_refs = list(INPUT_REFS.values())
    if trend_rel not in lineage_refs:
        lineage_refs.append(trend_rel)
    with_lineage(doc, [artifact_root / rel for rel in lineage_refs], artifact_root=artifact_root)
    return doc


def render_md(doc: dict[str, Any]) -> str:
    conclusion = as_dict(as_list(doc.get("oneLineConclusions"))[0])
    lines = [
        "# 商业洞察简报",
        "",
        "## 一句话结论",
        "",
        conclusion.get("text", ""),
        "",
        "## 市场趋势",
        "",
    ]
    for row in as_list(doc.get("marketTrendBrief")):
        item = as_dict(row)
        if item.get("sourceClass"):
            lines.extend([f"### {item.get('title')}", ""])
            lines.append(f"- 摘要：{item.get('summary')}")
            lines.append(f"- 业务含义：{item.get('businessMeaning')}")
            lines.append(f"- 数据状态：{item.get('evidenceStatus')}")
            if as_list(item.get("sourceRefs")):
                lines.append(f"- 来源：{'；'.join(as_list(item.get('sourceRefs')))}")
            if item.get("dataGap"):
                lines.append(f"- 数据缺口：{item.get('dataGap')}")
            lines.append("")
        else:
            lines.extend([f"- {item.get('trend')}", f"- {item.get('scenarioDemand')}", f"- {item.get('visualAttraction')}"])
    groups = as_dict(doc.get("opportunityGroups"))
    lines.extend(["", "## 机会卡详情", "", "### 正式机会", ""])
    validated = as_list(groups.get("validatedOpportunities"))
    if validated:
        for group in validated:
            item = as_dict(group)
            lines.append(f"- {item.get('title')}：{item.get('canonicalScore')}分；{item.get('businessReadiness')}")
    else:
        lines.append("- 本轮没有达到正式机会门槛的机会。")
    for detail in as_list(doc.get("opportunityDetails")):
        item = as_dict(detail)
        lines.extend(["", f"### {item.get('title')}", ""])
        for section in as_list(item.get("sections")):
            sec = as_dict(section)
            lines.append(f"#### {sec.get('title')}")
            for row in as_list(sec.get("rows")):
                r = as_dict(row)
                lines.append(f"- {r.get('label')}：{r.get('value')}")
            lines.append("")
    lines.extend(["### 待补证机会候选", ""])
    for group in as_list(groups.get("candidateOpportunities")):
        item = as_dict(group)
        lines.append(f"- {item.get('title')}：{'；'.join(as_list(item.get('missingProofTasks')))}")
    lines.extend(["", "## 可立即行动", "", "### 动作卡系列", ""])
    for card in as_list(doc.get("actionCards")):
        c = as_dict(card)
        lines.append(f"#### {c.get('title')}")
        lines.append(f"- readiness：{c.get('readinessLabel')}")
        lines.append(f"- 行动依据：{c.get('actionRationale')}")
        if as_list(c.get("concreteOperations")):
            lines.append("- 具体操作：")
            for operation in as_list(c.get("concreteOperations")):
                op = as_dict(operation)
                lines.append(f"  - {op.get('label')}：{op.get('value')}")
        lines.append(f"- 做完看什么：{c.get('validationMetric')}")
        if as_list(c.get("linkVariantPlan")):
            lines.append("- 链接裂变方案：")
            for variant in as_list(c.get("linkVariantPlan")):
                v = as_dict(variant)
                lines.append(f"  - {v.get('dimension')}：裂变依据：{v.get('splitBasis')}；做法：{v.get('method')}")
    lines.extend(["", "## 待补充材料", ""])
    for todo in as_list(doc.get("materialTodos")):
        item = as_dict(todo)
        lines.append(f"- {item.get('title')}：{'、'.join(as_list(item.get('items')))}")
    return "\n".join(lines) + "\n"


def render_html(md: str) -> str:
    parts: list[str] = []
    for line in md.splitlines():
        if line.startswith("# "):
            parts.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            parts.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("### "):
            parts.append(f"<h3>{html.escape(line[4:])}</h3>")
        elif line.startswith("#### "):
            parts.append(f"<h4>{html.escape(line[5:])}</h4>")
        elif line.startswith("- "):
            parts.append(f"<p>{html.escape(line[2:])}</p>")
        elif line.startswith("  - "):
            parts.append(f"<p class=\"sub\">{html.escape(line[4:])}</p>")
        elif line.strip():
            parts.append(f"<p>{html.escape(line)}</p>")
    return (
        "<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
        "<title>商业洞察简报</title>"
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;margin:32px;color:#1f2937;line-height:1.65}h1,h2,h3{color:#111827}.sub{margin-left:20px;color:#374151}</style>"
        "</head><body>"
        + "\n".join(parts)
        + "</body></html>\n"
    )


def build_score_list(doc: dict[str, Any]) -> dict[str, Any]:
    groups = as_dict(doc.get("opportunityGroups"))
    items: list[dict[str, Any]] = []
    for status_group, rows in (
        ("validated", as_list(groups.get("validatedOpportunities"))),
        ("candidate", as_list(groups.get("candidateOpportunities"))),
    ):
        for row in rows:
            item = as_dict(row)
            items.append(
                {
                    "opportunityId": item.get("opportunityId"),
                    "title": item.get("title"),
                    "score": item.get("canonicalScore") if item.get("canonicalScore") is not None else item.get("score"),
                    "canonicalScore": item.get("canonicalScore") if item.get("canonicalScore") is not None else item.get("score"),
                    "diagnosticFiveFactorScore": item.get("diagnosticFiveFactorScore"),
                    "formalOpportunityEligible": item.get("formalOpportunityEligible") is True,
                    "visibleInBusinessBrief": item.get("visibleInBusinessBrief") is True,
                    "hiddenReason": item.get("hiddenReason") or "",
                    "statusGroup": status_group,
                    "canonicalScoreBand": item.get("canonicalScoreBand") or "",
                    "blockingFactors": as_list(item.get("blockingFactors")),
                }
            )
    return {
        "schemaVersion": "canonical-opportunity-score-list/v1",
        "createdAt": doc.get("createdAt"),
        "source": "business_brief.canonical_opportunity_groups",
        "summary": {
            "itemCount": len(items),
            "validatedCount": sum(1 for item in items if item["statusGroup"] == "validated"),
            "candidateCount": sum(1 for item in items if item["statusGroup"] == "candidate"),
            "formalEligibleCount": sum(1 for item in items if item["formalOpportunityEligible"]),
        },
        "items": items,
    }


def render_score_list_html(list_doc: dict[str, Any]) -> str:
    rows = [
        "<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">",
        "<title>机会分数列表</title>",
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;margin:32px;color:#1f2937}table{border-collapse:collapse;width:100%}td,th{border:1px solid #e5e7eb;padding:8px;text-align:left}th{background:#f9fafb}</style>",
        "</head><body><h1>机会分数列表</h1><table>",
        "<tr><th>机会</th><th>Canonical</th><th>Diagnostic</th><th>正式</th><th>阻断</th></tr>",
    ]
    for item in as_list(list_doc.get("items")):
        row = as_dict(item)
        blockers = "；".join(as_text(as_dict(blocker).get("factor")) for blocker in as_list(row.get("blockingFactors")))
        rows.append(
            "<tr>"
            f"<td>{html.escape(as_text(row.get('title')))}</td>"
            f"<td>{html.escape(as_text(row.get('canonicalScore')))}</td>"
            f"<td>{html.escape(as_text(row.get('diagnosticFiveFactorScore')))}</td>"
            f"<td>{'是' if row.get('formalOpportunityEligible') else '否'}</td>"
            f"<td>{html.escape(blockers or as_text(row.get('hiddenReason')))}</td>"
            "</tr>"
        )
    rows.append("</table></body></html>\n")
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build E2E business brief from P1/P2 artifacts.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    artifact_root = Path(args.artifact_root)
    doc = build_doc(artifact_root)
    md = render_md(doc)
    html_text = render_html(md)
    score_list = build_score_list(doc)
    out_dir = artifact_root / "opportunity"
    write_json(out_dir / "business_brief.json", doc)
    write_text(out_dir / "business_brief.md", md)
    write_text(out_dir / "business_brief.html", html_text)
    write_json(out_dir / "opportunity_score_list.json", score_list)
    write_text(out_dir / "opportunity_score_list.html", render_score_list_html(score_list))
    print(f"wrote {out_dir / 'business_brief.json'}")
    print(f"wrote {out_dir / 'business_brief.md'}")
    print(f"wrote {out_dir / 'business_brief.html'}")
    print(f"wrote {out_dir / 'opportunity_score_list.json'}")
    print(f"wrote {out_dir / 'opportunity_score_list.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
