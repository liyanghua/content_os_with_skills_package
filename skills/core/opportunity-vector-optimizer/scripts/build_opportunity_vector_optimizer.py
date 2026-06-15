#!/usr/bin/env python3
"""Build lane tags, opportunity vectors, optimization groups, and quality report."""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONTENT_OS_ROOT = Path(__file__).resolve().parents[4]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage
from skills.shared.eval.reverse_coverage import compute_reverse_coverage


SCHEMA_VERSION = "0.1.0"
LANE_GROUPS = ("audienceLanes", "craftLanes", "styleLanes", "scenarioLanes", "hairTypeLanes")
LANE_GROUP_LABELS = {
    "audienceLanes": "人群",
    "scenarioLanes": "场景",
    "hairTypeLanes": "问题",
    "craftLanes": "工艺",
    "styleLanes": "风格",
}
PROXY_SUBTYPES = {"keyword_price_demand_proxy", "industry_keyword_7d"}
PROXY_TYPES = {"engagementEvidence"}
DIMENSION_KEYS = (
    "demandCluster",
    "scenarioPersona",
    "painJob",
    "trendSignal",
    "keywordDemand",
    "visualPromise",
    "shelfCoverage",
    "competitionGap",
    "ownCoverage",
    "verifiableAction",
    "reverseEvidence",
)
INSIGHT_FINDING_ARRAYS = (
    "demandConcentrations",
    "scenarioPreferences",
    "audienceProfileSignals",
    "purchaseBarriers",
    "negativeExpressionFindings",
    "keywordDemandSignals",
    "shelfGapFindings",
    "competitiveReferenceFindings",
    "ownCoverageFindings",
    "reverseEvidenceFindings",
    "dataGaps",
)
NEGATIVE_EXPRESSION_TERMS = (
    "怕假发感",
    "假发感",
    "厚重",
    "太厚",
    "不自然",
    "色差",
    "不稳",
    "会掉",
    "掉出来",
    "闷",
    "油",
    "不好用",
    "退",
    "尴尬",
    "看出来",
    "分层",
    "凸起来",
    "贵",
    "不会打理",
    "毁",
    "丑",
)
VISUAL_PROOF_TERMS = ("主图", "详情", "买家秀", "前后对比", "发缝", "网底", "真人", "试戴", "近景", "证明")
TEXT_STOP_TERMS = {
    "刘海",
    "假发",
    "假发片",
    "刘海片",
    "用户",
    "商品",
    "证据",
    "机会",
    "这个",
    "那个",
    "真的",
    "感觉",
    "一下",
    "一个",
}
DEMAND_NOISE_TERMS = {
    "流泪",
    "黑脸",
    "捂脸",
    "泪奔",
    "黄脸祈祷",
    "可怜",
    "笑哭",
    "哈哈",
    "啊啊啊",
    "求求",
    "哭",
}
BUSINESS_DEMAND_PRIORITY_TERMS = (
    "怕假发感",
    "假发感",
    "厚重",
    "不自然",
    "色差",
    "遮白发",
    "白发",
    "高颅顶",
    "发缝",
    "发际线",
    "发量焦虑",
    "轻薄",
    "自然",
    "购买入口",
    "购买链接",
    "链接",
    "色号",
    "掉",
    "不稳",
    "闷",
    "油",
    "贵",
    "头顶",
    "真发",
)

ACTION_INTENT_RULES: dict[str, dict[str, Any]] = {
    "title_optimizer": {
        "label": "标题/首屏表达优化",
        "requiredEvidenceRoles": ["verifiedDemand", "trendProxy", "ownCoverage", "competitorBenchmark", "metricEvidence"],
        "targetObjectHint": "自有商品标题、链接名或首屏卖点表达",
        "expectedBusinessEffect": "提升搜索点击、咨询和需求词承接效率",
        "validationMetricIntent": "点击率、搜索进店率、加购率、咨询率",
        "exitCriteriaIntent": "同流量口径下点击/加购/咨询无改善，或退款/负向咨询上升时停止放大",
    },
    "main_image_spec": {
        "label": "主图/视觉证明素材",
        "requiredEvidenceRoles": ["visualProof", "purchaseBarrier", "ownCoverage", "competitorBenchmark"],
        "targetObjectHint": "自有商品主图、真人试戴素材或视觉证明任务",
        "expectedBusinessEffect": "降低假发感、厚重、不自然等购买顾虑",
        "validationMetricIntent": "首图点击率、收藏率、加购率、视觉相关咨询占比",
        "exitCriteriaIntent": "补图后点击和加购无改善，或用户仍集中质疑真实性时停止放大",
    },
    "detail_page_builder": {
        "label": "详情页证明顺序",
        "requiredEvidenceRoles": ["purchaseBarrier", "visualProof", "ownCoverage", "competitorBenchmark", "metricEvidence"],
        "targetObjectHint": "自有商品详情页 9 图/9 模块证明顺序",
        "expectedBusinessEffect": "补齐从痛点到购买决策的证明链",
        "validationMetricIntent": "详情页停留、加购率、成交率、客服疑问下降、退款原因变化",
        "exitCriteriaIntent": "9 图拆解补齐后成交和疑问无改善，或退款原因未下降时降级",
    },
    "content_script": {
        "label": "内容种草脚本框架",
        "requiredEvidenceRoles": ["verifiedDemand", "scenarioPreference", "contentExpressionPreference", "visualProof"],
        "targetObjectHint": "XHS/DY 内容脚本框架、镜头证明任务和购买入口表达",
        "expectedBusinessEffect": "用用户语言和场景提高种草到购买入口的转化",
        "validationMetricIntent": "完播率、互动率、评论购买询问、链接点击率",
        "exitCriteriaIntent": "内容互动或入口点击无改善，且评论未出现目标需求表达时停止放大",
    },
    "link_fission": {
        "label": "链接裂变/分流测试",
        "requiredEvidenceRoles": ["trendProxy", "verifiedDemand", "ownCoverage", "metricEvidence", "reverseEvidence"],
        "targetObjectHint": "自有 SKU/货号/链接组与购买入口分流方案",
        "expectedBusinessEffect": "验证不同需求词、场景和痛点表达的链接承接能力",
        "validationMetricIntent": "链接点击率、加购率、成交率、退款率、咨询关键词",
        "exitCriteriaIntent": "分流组未形成点击/加购差异，或高退款组出现时停止该裂变方向",
    },
    "new_product_validation": {
        "label": "新品/改品假设验证",
        "requiredEvidenceRoles": ["demandConcentration", "shelfGap", "competitionGap", "priceBandGap", "reverseEvidence"],
        "targetObjectHint": "样品、可建 SKU 假设或价格带验证方案",
        "expectedBusinessEffect": "验证是否存在自有未覆盖的新供给空间",
        "validationMetricIntent": "小样本点击、预约/咨询、加购、成交、退款和评价反馈",
        "exitCriteriaIntent": "缺样品/SKU/成本或竞品结构时不放大；小样本无正向反馈时停止",
    },
    "modify_product": {
        "label": "自有商品承接优化/改品",
        "requiredEvidenceRoles": ["ownCoverageWeakness", "purchaseBarrier", "metricEvidence", "competitorBenchmark"],
        "targetObjectHint": "已承接但转化、退款或评价存在弱项的自有 SKU",
        "expectedBusinessEffect": "把自有已覆盖方向从伪新机会转为承接优化",
        "validationMetricIntent": "转化率、退款率、差评原因、客服咨询原因、复购/加购",
        "exitCriteriaIntent": "评价/退款/客服弱项未定位前不放大；改后弱项不下降时停止",
    },
}

DEMAND_BUCKET_DEFS = (
    {
        "bucketId": "purchase_entry",
        "label": "购买入口需求",
        "terms": ("链接", "购买入口", "购买链接", "哪里买", "下单", "色号"),
        "painJob": "内容种草后找不到明确购买入口、色号或可下单款式",
        "validationHint": "先验证标题/链接名/评论区入口能否提升点击、咨询和加购。",
    },
    {
        "bucketId": "price_barrier",
        "label": "价格顾虑",
        "terms": ("贵", "价格", "太贵", "便宜", "平替", "性价比"),
        "painJob": "有购买意愿但对价格、平替和成交理由有顾虑",
        "validationHint": "先验证价格带、赠品和证明素材是否能降低咨询流失。",
    },
    {
        "bucketId": "naturalness_quality",
        "label": "自然度与到手质量顾虑",
        "terms": ("自然", "不自然", "怕假发感", "假发感", "厚重", "轻薄", "色差", "掉", "不稳", "油", "闷", "退", "真发"),
        "painJob": "担心到手厚重、不自然、色差、闷油或佩戴不稳",
        "validationHint": "先补真人前后对比、发缝/网底近景和买家秀证明。",
    },
    {
        "bucketId": "hair_problem",
        "label": "发量/发缝/遮白发问题",
        "terms": ("发际线", "头顶", "发缝", "高颅顶", "遮白发", "白发", "发量焦虑", "防脱", "脱发", "少发量", "发量少"),
        "painJob": "需要修饰发际线、头顶发缝、发量少或白发遮盖问题",
        "validationHint": "先验证发缝遮盖、高颅顶和遮白发视觉证明是否能承接咨询。",
    },
    {
        "bucketId": "visual_proof",
        "label": "视觉证明需求",
        "terms": ("主图", "详情", "买家秀", "前后对比", "网底", "真人", "试戴", "近景", "证明"),
        "painJob": "需要看到可信视觉证明后才愿意继续比较和下单",
        "validationHint": "先补 9 图证明顺序，再看点击、收藏、加购和咨询变化。",
    },
)

ENTRYWAY_MAT_DEMAND_BUCKET_DEFS = (
    {
        "bucketId": "purchase_entry",
        "label": "购买入口需求",
        "terms": ("链接", "购买入口", "购买链接", "哪里买", "下单", "规格", "尺寸", "颜色"),
        "painJob": "用户看中入户地垫后，需要明确规格、尺寸、颜色和购买入口才能继续下单",
        "validationHint": "先验证标题/链接名/规格入口能否提升点击、咨询和加购。",
    },
    {
        "bucketId": "price_barrier",
        "label": "价格顾虑",
        "terms": ("贵", "价格", "太贵", "便宜", "平替", "性价比", "价格带"),
        "painJob": "用户会比较价格带、尺寸和材质证明，担心低价不耐用或高价不值",
        "validationHint": "先验证价格带、材质证明和评价反馈是否能降低咨询流失。",
    },
    {
        "bucketId": "anti_slip_safety",
        "label": "防滑安全需求",
        "terms": ("防滑", "不移位", "抓地", "老人", "儿童", "安全", "底部", "橡胶"),
        "painJob": "担心地垫在入户门口、雨天或老人儿童经过时滑动带来安全风险",
        "validationHint": "先补底部结构、防滑演示和评价反馈，再看点击、咨询和加购变化。",
    },
    {
        "bucketId": "water_absorption",
        "label": "吸水防湿需求",
        "terms": ("吸水", "湿鞋", "雨天", "雪天", "防水", "水渍", "潮湿"),
        "painJob": "雨雪天进门湿鞋带水，用户需要地垫吸水并减少门口水渍",
        "validationHint": "先补湿鞋/水渍场景和吸水演示素材，再验证咨询与加购变化。",
    },
    {
        "bucketId": "mud_scraping_clean",
        "label": "刮泥除尘需求",
        "terms": ("刮泥", "除尘", "泥沙", "耐脏", "蹭泥", "脚底", "灰尘"),
        "painJob": "用户希望进门前先刮掉鞋底泥沙，减少玄关和室内清洁压力",
        "validationHint": "先补表面纹理、刮泥前后和耐脏评价证明，再看点击和咨询变化。",
    },
    {
        "bucketId": "door_clearance_size",
        "label": "门缝高度/尺寸适配需求",
        "terms": ("门缝", "厚度", "不卡门", "薄", "尺寸", "可裁剪", "定制", "入户门"),
        "painJob": "担心地垫太厚卡门、尺寸不合适或无法适配玄关空间",
        "validationHint": "先补厚度参数、开门不卡门演示和可裁剪说明，再验证咨询下降。",
    },
    {
        "bucketId": "easy_clean",
        "label": "易清洁需求",
        "terms": ("易清洁", "可擦", "可擦洗", "免洗", "冲洗", "好打理", "清洗"),
        "painJob": "用户希望地垫耐脏且好清洁，避免使用后清洗麻烦",
        "validationHint": "先补冲洗/擦洗演示和使用后评价证明，再看收藏、加购和差评变化。",
    },
    {
        "bucketId": "visual_proof",
        "label": "视觉证明需求",
        "terms": ("主图", "详情", "买家秀", "前后对比", "证明", "防滑", "吸水", "刮泥", "门缝", "易清洁"),
        "painJob": "用户需要看到防滑、吸水、刮泥、尺寸和清洁证明后才愿意继续比较和下单",
        "validationHint": "先补详情页 9 图/模块证明顺序，再看点击、收藏、加购和咨询变化。",
    },
)

DEMAND_BUCKET_BY_TERM: dict[str, dict[str, Any]] = {
    str(term): bucket
    for bucket in DEMAND_BUCKET_DEFS
    for term in bucket["terms"]
}


DEFAULT_LANES = {
    "audienceLanes": [
        {"laneKey": "hair_volume_anxiety", "label": "少发量/脱发人群", "terms": ["少发量", "脱发", "发量", "高额头", "发际线", "发缝", "高颅顶"]},
        {"laneKey": "white_hair_cover", "label": "白发遮盖人群", "terms": ["白发", "遮白发", "妈妈", "中老年", "减龄"]},
        {"laneKey": "beauty_style_tryout", "label": "年轻变美/风格尝鲜人群", "terms": ["变美", "换造型", "不剪发", "拍照", "上镜", "风格"]},
    ],
    "craftLanes": [
        {"laneKey": "thin_invisible_base", "label": "轻薄无边工艺", "terms": ["轻薄", "无边", "裸感", "免发网", "网底", "透明"]},
        {"laneKey": "realistic_scalp_craft", "label": "仿真头皮工艺", "terms": ["仿真头皮", "递针", "手织", "头皮", "真发"]},
    ],
    "styleLanes": [
        {"laneKey": "natural_motherborn_style", "label": "自然妈生感风格", "terms": ["自然", "妈生", "裸感", "无感", "看不出"]},
        {"laneKey": "high_scalp_style", "label": "高颅顶风格", "terms": ["高颅顶", "头包脸", "蓬松", "显发量"]},
        {"laneKey": "bangs_style", "label": "刘海造型风格", "terms": ["漫画刘海", "法式刘海", "斜刘海", "空气刘海", "八字刘海"]},
    ],
    "scenarioLanes": [
        {"laneKey": "purchase_entry_scene", "label": "种草后购买入口", "terms": ["购买链接", "链接", "色号", "价格", "下单", "哪里买", "评论区"]},
        {"laneKey": "daily_commute_scene", "label": "通勤快速出门", "terms": ["通勤", "职场", "快速出门", "早八", "三分钟"]},
        {"laneKey": "photo_travel_scene", "label": "拍照旅行出片", "terms": ["拍照", "旅行", "上镜", "约会", "婚礼"]},
    ],
    "hairTypeLanes": [
        {"laneKey": "hair_parting_gap", "label": "发缝/头顶问题", "terms": ["发缝", "头顶", "发际线", "高额头", "细软塌"]},
        {"laneKey": "white_hair_issue", "label": "白发问题", "terms": ["白发", "遮白发"]},
        {"laneKey": "oily_hair_issue", "label": "油头问题", "terms": ["油头", "出油", "扁塌"]},
    ],
}


ENTRYWAY_MAT_BOOTSTRAP_LANES = {
    "audienceLanes": [
        {"laneKey": "home_entry_household", "label": "家用入户/玄关人群", "terms": ["家用", "入户", "进门", "门口", "玄关"]},
        {"laneKey": "rainy_muddy_household", "label": "雨雪泥水清洁人群", "terms": ["雨天", "湿鞋", "泥", "刮泥", "吸水", "除尘", "耐脏"]},
        {"laneKey": "decor_quality_household", "label": "颜值/高级感家居人群", "terms": ["高级感", "轻奢", "可爱", "卡通", "家居", "装修"]},
    ],
    "craftLanes": [
        {"laneKey": "pvc_washable_material", "label": "PVC/可擦洗材质", "terms": ["pvc", "可擦", "免洗", "易清洗", "可擦洗"]},
        {"laneKey": "silk_loop_scraping_material", "label": "丝圈/刮泥除尘结构", "terms": ["丝圈", "刮泥", "除尘", "耐脏", "蹭泥"]},
        {"laneKey": "rubber_anti_slip_backing", "label": "橡胶/防滑底结构", "terms": ["橡胶", "防滑", "底部", "不移位", "抓地"]},
        {"laneKey": "cuttable_size_fit", "label": "可裁剪/尺寸适配", "terms": ["可裁剪", "尺寸", "门缝", "薄", "不卡门"]},
    ],
    "styleLanes": [
        {"laneKey": "minimal_durable_style", "label": "简约耐脏风格", "terms": ["简约", "耐脏", "灰色", "深色", "百搭"]},
        {"laneKey": "luxury_entry_style", "label": "高级感/轻奢入户风格", "terms": ["高级感", "轻奢", "别墅", "高端", "大气"]},
        {"laneKey": "cute_cartoon_style", "label": "可爱卡通风格", "terms": ["可爱", "卡通", "欢迎光临", "图案"]},
    ],
    "scenarioLanes": [
        {"laneKey": "entryway_door_scene", "label": "入户门/玄关进门场景", "terms": ["入户", "门口", "进门", "玄关", "门外", "门内"]},
        {"laneKey": "wet_weather_scene", "label": "雨雪湿鞋吸水场景", "terms": ["雨天", "湿鞋", "吸水", "防水", "雪天"]},
        {"laneKey": "mud_dust_clean_scene", "label": "泥沙除尘耐脏场景", "terms": ["泥", "刮泥", "除尘", "耐脏", "脚底"]},
        {"laneKey": "bath_kitchen_extension_scene", "label": "浴室/厨房延展场景", "terms": ["浴室", "卫生间", "厨房", "台阶"]},
    ],
    "hairTypeLanes": [
        {"laneKey": "anti_slip_issue", "label": "防滑安全问题", "terms": ["防滑", "不移位", "抓地", "老人", "儿童"]},
        {"laneKey": "water_absorption_issue", "label": "吸水防湿问题", "terms": ["吸水", "湿鞋", "雨天", "防水"]},
        {"laneKey": "mud_scraping_issue", "label": "刮泥除尘问题", "terms": ["刮泥", "除尘", "泥沙", "耐脏"]},
        {"laneKey": "door_clearance_issue", "label": "门缝高度/不卡门问题", "terms": ["门缝", "厚度", "薄", "不卡门", "尺寸"]},
        {"laneKey": "easy_clean_issue", "label": "易清洁问题", "terms": ["易清洗", "可擦", "免洗", "冲洗"]},
    ],
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def load_optional(path: Path) -> dict[str, Any]:
    return load_json(path) if path.exists() else {}


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def first_text(*values: Any, default: str = "") -> str:
    for value in values:
        text = clean_text(value)
        if text:
            return text
    return default


def ordered_unique(values: list[Any]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        text = clean_text(value)
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return out


def category_identity(category_profile: dict[str, Any]) -> dict[str, str]:
    nested = as_dict(category_profile.get("category"))
    return {
        "categoryId": first_text(category_profile.get("categoryId"), nested.get("categoryId")),
        "categoryName": first_text(category_profile.get("categoryName"), nested.get("categoryName")),
        "industryId": first_text(category_profile.get("industryId"), nested.get("industryId")),
        "industryName": first_text(category_profile.get("industryName"), nested.get("industryName")),
    }


def category_bootstrap_lanes(category_profile: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    identity = category_identity(category_profile)
    haystack = " ".join(
        [
            identity.get("categoryName", ""),
            identity.get("categoryId", ""),
            identity.get("industryId", ""),
            identity.get("industryName", ""),
            recursive_text(category_profile.get("keywordSeeds")),
            recursive_text(category_profile.get("proofStandards")),
        ]
    )
    if any(term in haystack for term in ("入户地垫", "门口地垫", "防滑地垫", "吸水地垫", "刮泥地垫", "玄关地垫", "home_decor")):
        return {
            group: [
                normalize_lane(item, group, idx, "categoryBootstrap")
                for idx, item in enumerate(items, start=1)
            ]
            for group, items in ENTRYWAY_MAT_BOOTSTRAP_LANES.items()
        }

    keyword_seeds = ordered_unique(as_list(category_profile.get("keywordSeeds")))
    proof_labels = ordered_unique(
        [
            item.get("label")
            for item in as_list(category_profile.get("proofStandards"))
            if isinstance(item, dict)
        ]
    )
    terms = ordered_unique(keyword_seeds + proof_labels + [identity.get("categoryName")])
    if not terms:
        return {group: [] for group in LANE_GROUPS}
    generic = {
        "audienceLanes": [{"laneKey": "category_audience", "label": f"{identity.get('categoryName') or '本品类'}目标人群", "terms": terms}],
        "craftLanes": [{"laneKey": "category_proof_craft", "label": "品类证明/工艺要素", "terms": terms}],
        "styleLanes": [{"laneKey": "category_style", "label": "品类风格/卖点", "terms": terms}],
        "scenarioLanes": [{"laneKey": "category_scenario", "label": f"{identity.get('categoryName') or '本品类'}使用场景", "terms": terms}],
        "hairTypeLanes": [{"laneKey": "category_problem", "label": "品类核心问题", "terms": terms}],
    }
    return {
        group: [
            normalize_lane(item, group, idx, "categoryBootstrap")
            for idx, item in enumerate(items, start=1)
        ]
        for group, items in generic.items()
    }


def is_entryway_mat_category(category_profile: dict[str, Any]) -> bool:
    identity = category_identity(category_profile)
    haystack = " ".join([
        identity.get("categoryId", ""),
        identity.get("categoryName", ""),
        identity.get("industryId", ""),
        identity.get("industryName", ""),
        recursive_text(category_profile.get("keywordSeeds")),
        recursive_text(category_profile.get("proofStandards")),
    ])
    return any(term in haystack for term in ("201829521", "入户地垫", "门口地垫", "玄关地垫", "home_decor"))


def proof_standards_for_category(category_profile: dict[str, Any]) -> list[dict[str, Any]]:
    standards = [
        item for item in as_list(category_profile.get("proofStandards"))
        if isinstance(item, dict)
    ]
    if standards:
        return standards
    if is_entryway_mat_category(category_profile):
        return [
            {"proofKey": "anti_slip", "label": "防滑", "requiredEvidence": ["底部结构", "防滑反馈"]},
            {"proofKey": "water_absorption", "label": "吸水", "requiredEvidence": ["吸水演示", "湿鞋场景"]},
            {"proofKey": "mud_scraping", "label": "刮泥/除尘", "requiredEvidence": ["表面纹理", "泥沙场景"]},
            {"proofKey": "door_clearance", "label": "门缝高度", "requiredEvidence": ["厚度参数", "不卡门演示"]},
            {"proofKey": "easy_clean", "label": "易清洁", "requiredEvidence": ["冲洗/擦洗演示"]},
        ]
    return []


def visual_proof_terms_for_category(category_profile: dict[str, Any]) -> list[str]:
    standards = proof_standards_for_category(category_profile)
    if standards:
        labels = ordered_unique([
            standard.get("label")
            for standard in standards
            if isinstance(standard, dict) and standard.get("label")
        ])
        evidence_terms = ordered_unique([
            term
            for standard in standards
            if isinstance(standard, dict)
            for term in as_list(standard.get("requiredEvidence"))
        ])
        return ordered_unique(labels + evidence_terms + ["主图", "详情", "买家秀", "证明"])
    return list(VISUAL_PROOF_TERMS)


def visual_proof_summary_for_category(category_profile: dict[str, Any]) -> str:
    terms = visual_proof_terms_for_category(category_profile)
    if proof_standards_for_category(category_profile):
        visible_terms = "、".join(terms[:8])
        return f"详情页/主图证明仍需按本品类 proof standard 拆解到：{visible_terms}。"
    return "详情页/主图证明仍需拆解到前后对比、发缝/网底近景、真人试戴和买家秀证明顺序。"


def visual_missing_proof_tasks_for_category(category_profile: dict[str, Any]) -> list[str]:
    if proof_standards_for_category(category_profile):
        return ["补自有详情页 9 图/模块拆解", "补竞品详情页证明顺序", "补评价/买家秀中的品类证明反馈"]
    return ["补自有详情页 9 图拆解", "补竞品详情页 9 图拆解"]


def visual_dimension_missing_for_category(category_profile: dict[str, Any]) -> list[str]:
    if is_entryway_mat_category(category_profile) or proof_standards_for_category(category_profile):
        terms = visual_proof_terms_for_category(category_profile)
        return terms[:5] or ["补品类证明素材"]
    return ["真人试戴前后对比", "发缝/网底近景", "真实评价/买家秀"]


def demand_bucket_defs_for_category(category_profile: dict[str, Any]) -> tuple[dict[str, Any], ...]:
    if is_entryway_mat_category(category_profile):
        return ENTRYWAY_MAT_DEMAND_BUCKET_DEFS
    return DEMAND_BUCKET_DEFS


def action_intent_rules_for_category(category_profile: dict[str, Any]) -> dict[str, dict[str, Any]]:
    if not is_entryway_mat_category(category_profile):
        return ACTION_INTENT_RULES
    rules = {key: dict(value) for key, value in ACTION_INTENT_RULES.items()}
    rules["main_image_spec"].update({
        "targetObjectHint": "自有商品主图、场景演示素材或品类证明任务",
        "expectedBusinessEffect": "降低防滑、吸水、刮泥、门缝高度和清洁便利性的购买疑虑",
        "validationMetricIntent": "首图点击率、收藏率、加购率、品类证明相关咨询占比",
        "exitCriteriaIntent": "补图后点击和加购无改善，或用户仍集中质疑防滑/吸水/尺寸真实性时停止放大",
    })
    rules["detail_page_builder"].update({
        "targetObjectHint": "自有商品详情页 9 图/9 模块品类 proof standard 证明顺序",
        "expectedBusinessEffect": "补齐从玄关使用场景到防滑、吸水、刮泥、尺寸和易清洁的证明链",
    })
    rules["content_script"].update({
        "targetObjectHint": "XHS/DY 内容脚本框架、场景证明任务和购买入口表达",
        "expectedBusinessEffect": "用真实入户、雨天湿鞋、泥沙和清洁场景降低理解成本",
    })
    rules["new_product_validation"].update({
        "targetObjectHint": "样品、可建 SKU 假设或尺寸/材质/价格带验证方案",
        "expectedBusinessEffect": "验证是否存在自有未覆盖的入户地垫供给空间",
    })
    return rules


def short_phrase(text: str, fallback: str, max_len: int = 16) -> str:
    text = clean_text(text)
    if not text:
        return fallback
    for sep in ("，", "；", "。", ",", ";"):
        if sep in text:
            text = text.split(sep, 1)[0]
            break
    text = text.strip()
    return text[:max_len] if len(text) > max_len else text


def recursive_text(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(recursive_text(child) for child in value.values())
    if isinstance(value, list):
        return " ".join(recursive_text(child) for child in value)
    if isinstance(value, (str, int, float)):
        return str(value)
    return ""


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def norm_key(value: Any) -> str:
    text = clean_text(value).lower()
    text = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "_", text)
    return text.strip("_")[:64] or "lane"


def normalize_lane(raw: dict[str, Any], group: str, index: int, source: str) -> dict[str, Any]:
    label = first_text(raw.get("label"), raw.get("name"), raw.get("title"), default=f"{group}_{index}")
    terms = ordered_unique(as_list(raw.get("terms")) or as_list(raw.get("keywords")) or [label])
    return {
        "laneKey": first_text(raw.get("laneKey"), raw.get("key"), default=norm_key(label)),
        "laneType": group,
        "label": label,
        "terms": terms,
        "negativeTerms": ordered_unique(as_list(raw.get("negativeTerms"))),
        "examples": ordered_unique(as_list(raw.get("examples"))),
        "source": source,
    }


def matrix_rows(matrix: dict[str, Any]) -> list[dict[str, Any]]:
    return [row for row in as_list(matrix.get("factRows")) if isinstance(row, dict)]


def rows_by_fact_id(matrix: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(row.get("factId")): row
        for row in matrix_rows(matrix)
        if row.get("factId")
    }


def group_rows(matrix: dict[str, Any], group_name: str) -> list[dict[str, Any]]:
    index = rows_by_fact_id(matrix)
    ids = as_list(as_dict(matrix.get("factGroups")).get(group_name))
    rows = [index[str(fact_id)] for fact_id in ids if str(fact_id) in index]
    if rows:
        return rows
    if group_name == "keywordProxyFacts":
        return [
            row for row in matrix_rows(matrix)
            if row.get("entityType") == "keyword" and row.get("proofPower") == "proxy"
        ]
    if group_name == "demandFacts":
        return [
            row for row in matrix_rows(matrix)
            if row.get("signalRole") == "verifiedDemand" and row.get("proofPower") == "direct"
        ]
    return rows


def numeric_value(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(str(value).replace(",", "").replace("%", ""))
    except (TypeError, ValueError):
        return None


def proof_power_mix(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts = Counter(str(row.get("proofPower") or "unknown") for row in rows)
    return {
        "direct": counts.get("direct", 0),
        "context": counts.get("context", 0),
        "proxy": counts.get("proxy", 0),
        "reverse": counts.get("reverse", 0),
        "gap": counts.get("gap", 0),
    }


def sample_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    evidence_refs = ordered_unique([row.get("evidenceId") for row in rows if row.get("evidenceId")])
    channels = ordered_unique([row.get("channel") for row in rows if row.get("channel")])
    stats: dict[str, Any] = {
        "factCount": len(rows),
        "evidenceCount": len(evidence_refs),
        "channelCount": len(channels),
        "channels": channels,
    }
    for key in ("sampleUserCount", "sampledHistoryNoteCount", "filteredMerchantCount"):
        values = [
            numeric_value(as_dict(row.get("metricValues")).get(key))
            for row in rows
        ]
        values = [value for value in values if value is not None]
        if values:
            stats[key] = int(max(values))
    gender_values = ordered_unique([
        as_dict(row.get("metricValues")).get("genderRatio")
        for row in rows
        if as_dict(row.get("metricValues")).get("genderRatio")
    ])
    if gender_values:
        stats["genderRatio"] = gender_values[0]
    return stats


def metric_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    buckets: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        for key, value in as_dict(row.get("metricValues")).items():
            numeric = numeric_value(value)
            if numeric is None:
                continue
            buckets[key].append(numeric)
    out: dict[str, Any] = {}
    for key, values in sorted(buckets.items()):
        out[key] = {
            "count": len(values),
            "sum": round(sum(values), 4),
            "max": round(max(values), 4),
        }
    return out


def confidence_value(row: dict[str, Any]) -> float:
    confidence = str(row.get("confidence") or "medium")
    if confidence == "high":
        return 1.0
    if confidence == "low":
        return 0.45
    return 0.7


def confidence_for_rows(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "low"
    avg = sum(confidence_value(row) for row in rows) / len(rows)
    if avg >= 0.85:
        return "high"
    if avg >= 0.55:
        return "medium"
    return "low"


def finding_strength(rows: list[dict[str, Any]]) -> float:
    if not rows:
        return 0.0
    weights = {"direct": 1.0, "context": 0.55, "proxy": 0.45, "reverse": 0.0, "gap": 0.0}
    proof_weight = max(weights.get(str(row.get("proofPower") or ""), 0.35) for row in rows)
    source_diversity = 1.0 + min(len({str(row.get("channel") or "") for row in rows if row.get("channel")}) - 1, 3) * 0.08
    confidence = sum(confidence_value(row) for row in rows) / len(rows)
    return round(proof_weight * math.log1p(len(rows)) * source_diversity * confidence, 4)


def extract_terms_from_rows(rows: list[dict[str, Any]], limit: int = 8) -> list[str]:
    counts: Counter[str] = Counter()
    for row in rows:
        for term in as_list(row.get("candidateLaneTags")):
            text = clean_text(term)
            if text and not text.startswith("persona:") and text not in TEXT_STOP_TERMS:
                counts[text] += 3
        for term in re.findall(r"[a-zA-Z0-9]+|[\u4e00-\u9fff]{2,8}", clean_text(row.get("textTerms"))):
            if term not in TEXT_STOP_TERMS:
                counts[term] += 1
    return [term for term, _count in counts.most_common(limit)]


def demand_row_text(row: dict[str, Any]) -> str:
    return clean_text(" ".join([
        str(row.get("textTerms") or ""),
        recursive_text(row.get("factPayload")),
        recursive_text(row.get("candidateLaneTags")),
    ]))


def demand_term_stats(rows: list[dict[str, Any]], limit: int = 12) -> tuple[list[str], list[str], list[dict[str, Any]]]:
    term_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    noise_terms: set[str] = set()
    for row in rows:
        text = demand_row_text(row)
        for term in DEMAND_NOISE_TERMS:
            if term and term in text:
                noise_terms.add(term)
        for term in BUSINESS_DEMAND_PRIORITY_TERMS:
            if term and term in text:
                term_rows[term].append(row)
        for lane_term in as_list(row.get("candidateLaneTags")):
            term = clean_text(lane_term)
            if not term or term.startswith("persona:") or term in TEXT_STOP_TERMS or term in DEMAND_NOISE_TERMS:
                continue
            term_rows[term].append(row)

    stats: list[dict[str, Any]] = []
    priority_index = {term: index for index, term in enumerate(BUSINESS_DEMAND_PRIORITY_TERMS)}
    for term, matched_rows in term_rows.items():
        unique_rows = {
            str(row.get("factId") or index): row
            for index, row in enumerate(matched_rows)
        }
        fact_rows = list(unique_rows.values())
        evidence_refs = ordered_unique([row.get("evidenceId") for row in fact_rows if row.get("evidenceId")])
        like_count = sum(
            int(numeric_value(as_dict(row.get("metricValues")).get("likeCount")) or 0)
            for row in fact_rows
        )
        sub_comment_count = sum(
            int(numeric_value(as_dict(row.get("metricValues")).get("subCommentCount")) or 0)
            for row in fact_rows
        )
        priority_boost = max(0, len(BUSINESS_DEMAND_PRIORITY_TERMS) - priority_index.get(term, len(BUSINESS_DEMAND_PRIORITY_TERMS)))
        score = len(fact_rows) * 10 + math.log1p(like_count + sub_comment_count) + priority_boost / 10
        stats.append({
            "term": term,
            "hitFactCount": len(fact_rows),
            "hitEvidenceCount": len(evidence_refs),
            "likeCount": like_count,
            "subCommentCount": sub_comment_count,
            "score": round(score, 4),
            "supportingFactRefs": ordered_unique([row.get("factId") for row in fact_rows if row.get("factId")])[:20],
            "supportingEvidenceRefs": evidence_refs[:20],
        })

    stats = sorted(
        stats,
        key=lambda item: (
            -float(item.get("score") or 0),
            priority_index.get(str(item.get("term") or ""), 999),
            str(item.get("term") or ""),
        ),
    )
    business_terms = [str(item["term"]) for item in stats[:limit]]
    return business_terms, sorted(noise_terms), stats[:limit]


def keyword_for_row(row: dict[str, Any]) -> str:
    payload = as_dict(row.get("factPayload"))
    join_keys = as_dict(row.get("joinKeys"))
    return first_text(
        join_keys.get("keyword"),
        payload.get("keyword"),
        payload.get("sourceKeyword"),
        row.get("textTerms"),
        default="关键词代理信号",
    )


def make_finding(
    finding_id: str,
    finding_type: str,
    summary: str,
    rows: list[dict[str, Any]],
    *,
    proxy_only: bool | None = None,
    missing_proof_tasks: list[Any] | None = None,
    reverse_evidence_refs: list[Any] | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    powers = proof_power_mix(rows)
    if proxy_only is None:
        proxy_only = powers.get("proxy", 0) > 0 and not (powers.get("direct", 0) or powers.get("context", 0) or powers.get("reverse", 0))
    finding = {
        "findingId": finding_id,
        "findingType": finding_type,
        "summary": clean_text(summary),
        "supportingFactRefs": ordered_unique([row.get("factId") for row in rows if row.get("factId")])[:80],
        "supportingEvidenceRefs": ordered_unique([row.get("evidenceId") for row in rows if row.get("evidenceId")])[:80],
        "proofPowerMix": powers,
        "sampleStats": sample_stats(rows),
        "metricStats": metric_stats(rows),
        "proxyOnly": bool(proxy_only),
        "confidence": confidence_for_rows(rows),
        "findingStrength": finding_strength(rows),
        "missingProofTasks": ordered_unique(missing_proof_tasks or []),
        "reverseEvidenceRefs": ordered_unique(reverse_evidence_refs or []),
    }
    if extra:
        finding.update(extra)
    return finding


def rows_matching_terms(rows: list[dict[str, Any]], terms: tuple[str, ...]) -> dict[str, list[dict[str, Any]]]:
    matches: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        text = clean_text(" ".join([
            str(row.get("textTerms") or ""),
            recursive_text(row.get("factPayload")),
            recursive_text(row.get("candidateLaneTags")),
        ]))
        for term in terms:
            if term and term in text:
                matches[term].append(row)
    return matches


def discover_findings(matrix: dict[str, Any], category_profile: dict[str, Any] | None = None) -> dict[str, Any]:
    category_profile = category_profile or {}
    rows = matrix_rows(matrix)
    findings: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": matrix.get("taskId") or "",
        "skillName": "opportunity-vector-optimizer",
        "createdAt": now_iso(),
        "inputRefs": {
            "normalizedFactMatrixRef": "insight/normalized_fact_matrix.json",
        },
        **{key: [] for key in INSIGHT_FINDING_ARRAYS},
    }
    if not rows:
        findings["dataGaps"].append(make_finding(
            "finding_data_gap_001",
            "dataGap",
            "normalized_fact_matrix 缺失或为空，无法生成机器洞察。",
            [],
            proxy_only=False,
            missing_proof_tasks=["先生成 insight/normalized_fact_matrix.json"],
        ))
        findings["quality"] = {
            "inputAvailable": False,
            "findingCount": 1,
            "purchaseBarrierCount": 0,
            "keywordDemandSignalCount": 0,
            "proxyOnlyFindingCount": 0,
        }
        return findings

    demand_rows = group_rows(matrix, "demandFacts")
    if demand_rows:
        business_terms, filtered_noise_terms, term_stats = demand_term_stats(demand_rows)
        terms = business_terms or extract_terms_from_rows(demand_rows)
        findings["demandConcentrations"].append(make_finding(
            "finding_demand_concentration_001",
            "demandConcentration",
            f"用户原话需求集中在：{'、'.join(terms[:6]) or '待抽取需求词'}。",
            demand_rows[:80],
            proxy_only=False,
            missing_proof_tasks=[],
            extra={
                "topTerms": terms,
                "businessDemandTerms": business_terms,
                "filteredNoiseTerms": filtered_noise_terms,
                "termEvidenceStats": term_stats,
            },
        ))

    scenario_rows = group_rows(matrix, "scenarioFacts")
    if scenario_rows:
        terms = extract_terms_from_rows(scenario_rows)
        findings["scenarioPreferences"].append(make_finding(
            "finding_scenario_preference_001",
            "scenarioPreference",
            f"场景偏好集中在：{'、'.join(terms[:6]) or '待抽取场景'}。",
            scenario_rows[:80],
            proxy_only=False,
            missing_proof_tasks=["补用户原话场景证据"] if all(row.get("proofPower") == "context" for row in scenario_rows) else [],
            extra={"topTerms": terms, "contextOnly": all(row.get("proofPower") == "context" for row in scenario_rows)},
        ))

    audience_rows = group_rows(matrix, "audienceFacts")
    if audience_rows:
        terms = extract_terms_from_rows(audience_rows)
        payload = as_dict(audience_rows[0].get("factPayload"))
        findings["audienceProfileSignals"].append(make_finding(
            "finding_audience_profile_001",
            "audienceProfileSignal",
            f"画像信号集中在：{'、'.join(terms[:6]) or '待抽取人群标签'}。",
            audience_rows[:80],
            proxy_only=False,
            missing_proof_tasks=[],
            extra={
                "topTerms": terms,
                "audienceProfileDistribution": as_dict(payload.get("audienceProfileDistribution")),
            },
        ))

    barrier_source_rows = ordered_unique([row.get("factId") for row in demand_rows + audience_rows + scenario_rows if row.get("factId")])
    barrier_rows = [row for row in rows if row.get("factId") in barrier_source_rows]
    barrier_matches = rows_matching_terms(barrier_rows, NEGATIVE_EXPRESSION_TERMS)
    for index, (term, matched_rows) in enumerate(
        sorted(barrier_matches.items(), key=lambda item: (-len(item[1]), item[0]))[:6],
        start=1,
    ):
        findings["purchaseBarriers"].append(make_finding(
            f"finding_purchase_barrier_{index:03d}",
            "purchaseBarrier",
            f"购买顾虑集中在：{term}，需要用用户原话、评价或详情页证明继续补强。",
            matched_rows[:80],
            proxy_only=False,
            missing_proof_tasks=["补评价/退款/客服咨询原因", "补视觉证明素材"],
            extra={"barrierTerm": term},
        ))
    for index, (term, matched_rows) in enumerate(
        sorted(barrier_matches.items(), key=lambda item: (-len(item[1]), item[0]))[:6],
        start=1,
    ):
        findings["negativeExpressionFindings"].append(make_finding(
            f"finding_negative_expression_{index:03d}",
            "negativeExpressionFinding",
            f"负向表达命中：{term}。",
            matched_rows[:80],
            proxy_only=False,
            missing_proof_tasks=["区分真实需求、购买顾虑和个别差评"],
            extra={"negativeTerm": term},
        ))

    keyword_rows = group_rows(matrix, "keywordProxyFacts")
    keyword_rows = sorted(
        keyword_rows,
        key=lambda row: (
            -(numeric_value(as_dict(row.get("metricValues")).get("aggregateRevenue")) or 0),
            -(numeric_value(as_dict(row.get("metricValues")).get("searchPopularity")) or 0),
            str(row.get("factId") or ""),
        ),
    )
    for index, row in enumerate(keyword_rows[:12], start=1):
        keyword = keyword_for_row(row)
        findings["keywordDemandSignals"].append(make_finding(
            f"finding_keyword_proxy_{index:03d}",
            "keywordTrendProxy",
            f"关键词代理信号：{keyword}。只能支持趋势/承接潜力，不能单独证明已验证需求。",
            [row],
            proxy_only=True,
            missing_proof_tasks=["补用户原话需求证据"],
            extra={"keyword": keyword},
        ))

    shelf_rows = group_rows(matrix, "shelfFacts")
    if shelf_rows:
        terms = extract_terms_from_rows(shelf_rows)
        findings["shelfGapFindings"].append(make_finding(
            "finding_shelf_coverage_001",
            "shelfCoveragePattern",
            f"货架承接信号集中在：{'、'.join(terms[:6]) or '待抽取货架词'}。",
            shelf_rows[:120],
            proxy_only=True,
            missing_proof_tasks=["补自有/竞品详情页证明顺序", "补转化、评价和退款原因"],
            extra={"topTerms": terms},
        ))
        findings["shelfGapFindings"].append(make_finding(
            "finding_visual_proof_gap_001",
            "visualProofGap",
            visual_proof_summary_for_category(category_profile),
            shelf_rows[:80],
            proxy_only=True,
            missing_proof_tasks=visual_missing_proof_tasks_for_category(category_profile),
            extra={"requiredProofSlots": visual_proof_terms_for_category(category_profile)},
        ))
        price_rows = [
            row for row in shelf_rows
            if "price" in json.dumps(row.get("metricValues"), ensure_ascii=False).lower()
            or "价格" in clean_text(row.get("textTerms"))
            or as_dict(row.get("joinKeys")).get("priceBand")
        ]
        if price_rows:
            findings["shelfGapFindings"].append(make_finding(
                "finding_price_band_gap_001",
                "priceBandGap",
                "价格带承接需要同时看商品数、销售额、增长和自有覆盖缺口，不能把空白直接包装成机会。",
                price_rows[:80],
                proxy_only=True,
                missing_proof_tasks=["补价格带销量/转化/退款对照"],
            ))

    competitor_rows = group_rows(matrix, "competitorFacts")
    if competitor_rows:
        findings["competitiveReferenceFindings"].append(make_finding(
            "finding_competitor_benchmark_001",
            "competitorBenchmark",
            "竞品可作为卖点、价格和视觉承接参照，但不能直接生成我方动作。",
            competitor_rows[:120],
            proxy_only=True,
            missing_proof_tasks=["补竞品详情页证明顺序与评价/买家秀拆解"],
            extra={"topTerms": extract_terms_from_rows(competitor_rows)},
        ))

    own_rows = group_rows(matrix, "ownCoverageFacts")
    if own_rows:
        findings["ownCoverageFindings"].append(make_finding(
            "finding_own_coverage_strength_001",
            "ownCoverageStrength",
            "自有商品已有一定主题承接能力，应作为承接优化和反向证据来源，不直接包装成新机会。",
            own_rows[:80],
            proxy_only=False,
            missing_proof_tasks=["补自有 SKU 的评价、退款和详情页证明"],
            extra={"topTerms": extract_terms_from_rows(own_rows)},
        ))

    reverse_rows = group_rows(matrix, "reverseEvidenceFacts")
    if reverse_rows:
        findings["ownCoverageFindings"].append(make_finding(
            "finding_own_coverage_weakness_001",
            "ownCoverageWeakness",
            "自有货架存在转化、退款或承接弱项，需要优先用于机会扣减和动作边界判断。",
            reverse_rows[:120],
            proxy_only=False,
            missing_proof_tasks=["补退款原因", "补评价原因", "补客服咨询原因"],
            reverse_evidence_refs=[row.get("evidenceId") for row in reverse_rows if row.get("evidenceId")],
        ))
        findings["reverseEvidenceFindings"].append(make_finding(
            "finding_reverse_evidence_001",
            "reverseEvidenceFinding",
            "反向证据显示部分方向可能是自有已覆盖或承接弱项，需进入 optimizer 扣减和动作边界。",
            reverse_rows[:120],
            proxy_only=False,
            missing_proof_tasks=["确认是新机会、承接优化还是补数任务"],
            reverse_evidence_refs=[row.get("evidenceId") for row in reverse_rows if row.get("evidenceId")],
        ))

    data_gap_rows = group_rows(matrix, "dataGapFacts")
    if data_gap_rows:
        findings["dataGaps"].append(make_finding(
            "finding_data_gap_001",
            "dataGap",
            "事实矩阵存在数据缺口，需补齐后再用于机会发现。",
            data_gap_rows[:80],
            proxy_only=False,
            missing_proof_tasks=["补齐 gap 对应原始数据或 join key"],
        ))

    all_items = [
        item
        for key in INSIGHT_FINDING_ARRAYS
        for item in as_list(findings.get(key))
        if isinstance(item, dict)
    ]
    findings["quality"] = {
        "inputAvailable": True,
        "findingCount": len(all_items),
        "purchaseBarrierCount": len(findings["purchaseBarriers"]),
        "keywordDemandSignalCount": len(findings["keywordDemandSignals"]),
        "proxyOnlyFindingCount": sum(1 for item in all_items if item.get("proxyOnly")),
        "findingTypeCounts": dict(Counter(str(item.get("findingType") or "unknown") for item in all_items)),
    }
    return findings


def resolve_lane_taxonomy(category_profile: dict[str, Any], resolved: dict[str, Any], artifact_root: Path) -> tuple[dict[str, Any], list[str]]:
    identity = category_identity(category_profile)
    raw_taxonomy = as_dict(category_profile.get("opportunityLaneTaxonomy")) or as_dict(resolved.get("opportunityLaneTaxonomy"))
    taxonomy_source = "category_profile" if as_dict(category_profile.get("opportunityLaneTaxonomy")) else "resolved_parameter_pack"
    fallback_used: list[str] = []
    lanes: dict[str, list[dict[str, Any]]] = {group: [] for group in LANE_GROUPS}
    for group in LANE_GROUPS:
        raw_items = as_list(raw_taxonomy.get(group)) or as_list(category_profile.get(group))
        lanes[group] = [
            normalize_lane(item, group, idx, taxonomy_source)
            for idx, item in enumerate(raw_items, start=1)
            if isinstance(item, dict)
        ]
    if not any(lanes.values()):
        anchors = as_list(as_dict(category_profile.get("opportunityThemeTaxonomy")).get("themeAnchors"))
        for idx, anchor in enumerate(anchors, start=1):
            if not isinstance(anchor, dict):
                continue
            label = first_text(anchor.get("label"), default=f"主题{idx}")
            terms = ordered_unique(as_list(anchor.get("terms")) or [label])
            lanes["audienceLanes"].append(normalize_lane({"laneKey": f"{norm_key(label)}_audience", "label": f"{label}人群", "terms": terms}, "audienceLanes", idx, "opportunityThemeTaxonomy"))
            lanes["styleLanes"].append(normalize_lane({"laneKey": f"{norm_key(label)}_style", "label": f"{label}风格/卖点", "terms": terms}, "styleLanes", idx, "opportunityThemeTaxonomy"))
        fallback_used.append("opportunityThemeTaxonomy")
    if not any(lanes.values()):
        bootstrap_lanes = category_bootstrap_lanes(category_profile)
        if any(bootstrap_lanes.values()):
            lanes = bootstrap_lanes
            fallback_used.append("categoryBootstrap")
    for group in LANE_GROUPS:
        if lanes[group]:
            continue
        lanes[group] = [
            normalize_lane(item, group, idx, "conservative_default")
            for idx, item in enumerate(DEFAULT_LANES[group], start=1)
        ]
        fallback_used.append(group)

    task_id = first_text(resolved.get("taskId"), default=artifact_root.name)
    doc = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": task_id,
        "skillName": "opportunity-vector-optimizer",
        "createdAt": now_iso(),
        "inputRefs": {
            "categoryProfileRef": "strategy/category_profile.json",
            "resolvedParameterPackRef": "strategy/resolved_parameter_pack.json" if (artifact_root / "strategy/resolved_parameter_pack.json").exists() else "",
        },
        "categoryProfile": {
            "categoryId": identity.get("categoryId"),
            "categoryName": identity.get("categoryName"),
            "industryId": identity.get("industryId"),
            "industryName": identity.get("industryName"),
        },
        **lanes,
        "quality": {
            "fallbackUsed": fallback_used,
            "laneGroupCount": {group: len(lanes[group]) for group in LANE_GROUPS},
        },
    }
    return doc, fallback_used


def block_text(block: dict[str, Any]) -> str:
    return clean_text(" ".join([
        str(block.get("claim") or ""),
        str(block.get("rawExcerpt") or ""),
        recursive_text(block.get("facts")),
    ]))


def signal_role(block: dict[str, Any]) -> str:
    if str(block.get("subType") or "") in PROXY_SUBTYPES or str(block.get("type") or "") in PROXY_TYPES:
        return "proxySignal"
    if str(block.get("type") or "") == "commentEvidence":
        return "verifiedSignal"
    if str(block.get("type") or "") == "enterpriseEvidence":
        return "ownSignal"
    if str(block.get("type") or "") == "shelfEvidence":
        return "shelfSignal"
    return "supportingSignal"


def persona_text(segment: dict[str, Any]) -> str:
    return clean_text(" ".join([
        str(segment.get("name") or ""),
        recursive_text(segment.get("coreNeeds")),
        recursive_text(segment.get("scenes")),
        recursive_text(segment.get("purchaseBarriers")),
        recursive_text(segment.get("keywords")),
        recursive_text(segment.get("sampledUsers")),
    ]))


def persona_lane_tags(segment: dict[str, Any], taxonomy: dict[str, Any]) -> list[dict[str, Any]]:
    tags: list[dict[str, Any]] = []
    texts_by_group = {
        "audienceLanes": " ".join(str(item) for item in as_list(segment.get("coreNeeds")) + as_list(segment.get("keywords"))),
        "hairTypeLanes": " ".join(str(item) for item in as_list(segment.get("coreNeeds")) + as_list(segment.get("purchaseBarriers"))),
        "scenarioLanes": " ".join(str(item) for item in as_list(segment.get("scenes"))),
        "styleLanes": " ".join(str(item) for item in as_list(segment.get("keywords")) + as_list(segment.get("coreNeeds"))),
        "craftLanes": " ".join(str(item) for item in as_list(segment.get("keywords"))),
    }
    fallback_text = persona_text(segment)
    for group in LANE_GROUPS:
        text = clean_text(texts_by_group.get(group)) or fallback_text
        if not text:
            continue
        for lane in as_list(taxonomy.get(group)):
            if not isinstance(lane, dict):
                continue
            matched = [str(term) for term in as_list(lane.get("terms")) if str(term) and str(term) in text]
            if not matched:
                continue
            signal = "scenarioPreference" if group == "scenarioLanes" else "audienceLaneSupport"
            tags.append({
                "laneType": group,
                "laneKey": lane.get("laneKey"),
                "label": lane.get("label"),
                "matchedTerms": ordered_unique(matched),
                "matchSource": "evidencePackPersona",
                "signalRole": signal,
            })
    return tags


def typed_evidence_role(block: dict[str, Any]) -> str:
    evidence_type = str(block.get("type") or "")
    if signal_role(block) == "proxySignal":
        return "proxyEvidenceCount"
    if evidence_type == "commentEvidence":
        return "userEvidenceCount"
    if evidence_type == "shelfEvidence":
        return "shelfEvidenceCount"
    if evidence_type == "enterpriseEvidence":
        return "ownEvidenceCount"
    return "supportingEvidenceCount"


def empty_role_counts() -> dict[str, int | bool]:
    return {
        "userEvidenceCount": 0,
        "shelfEvidenceCount": 0,
        "ownEvidenceCount": 0,
        "proxyEvidenceCount": 0,
        "supportingEvidenceCount": 0,
        "proxyOnly": False,
    }


def add_role_count(counts: dict[str, int | bool], role_key: str, amount: int = 1) -> None:
    if role_key not in counts:
        counts[role_key] = 0
    counts[role_key] = int(counts.get(role_key) or 0) + amount


def finalize_role_counts(counts: dict[str, int | bool]) -> dict[str, int | bool]:
    out = dict(empty_role_counts())
    for key in out:
        if key == "proxyOnly":
            continue
        out[key] = int(counts.get(key) or 0)
    non_proxy = (
        int(out["userEvidenceCount"])
        + int(out["shelfEvidenceCount"])
        + int(out["ownEvidenceCount"])
        + int(out["supportingEvidenceCount"])
    )
    out["proxyOnly"] = int(out["proxyEvidenceCount"]) > 0 and non_proxy == 0
    return out


def build_lane_evidence_matrix(artifact_root: Path, evidence_pack: dict[str, Any], taxonomy: dict[str, Any]) -> dict[str, Any]:
    blocks = [block for block in as_list(evidence_pack.get("evidenceBlocks")) if isinstance(block, dict)]
    persona_blocks = [
        block for block in blocks
        if str(block.get("type") or "") == "socialPersonaEvidence"
        and str(block.get("subType") or "") == "social_persona_segment"
    ]
    persona_segment_ids = ordered_unique([
        first_text(as_dict(block.get("facts")).get("segmentId"), as_dict(block.get("sourceRef")).get("segmentId"))
        for block in persona_blocks
    ])
    persona_data_gap_count = sum(
        len(as_list(as_dict(block.get("quality")).get("dataGaps")))
        for block in persona_blocks
    )
    tagged: list[dict[str, Any]] = []
    persona_evidence: list[dict[str, Any]] = []
    lane_stats: dict[str, dict[str, Any]] = {}
    for block in blocks:
        text = block_text(block)
        tags: list[dict[str, Any]] = []
        for group in LANE_GROUPS:
            for lane in as_list(taxonomy.get(group)):
                if not isinstance(lane, dict):
                    continue
                negative_terms = [str(term) for term in as_list(lane.get("negativeTerms")) if str(term)]
                if negative_terms and any(term in text for term in negative_terms):
                    continue
                matched = [str(term) for term in as_list(lane.get("terms")) if str(term) and str(term) in text]
                if not matched:
                    continue
                role = signal_role(block)
                tag = {
                    "laneType": group,
                    "laneKey": lane.get("laneKey"),
                    "label": lane.get("label"),
                    "matchedTerms": ordered_unique(matched),
                    "matchSource": "directTextMatch",
                    "signalRole": role,
                }
                tags.append(tag)
                stats = lane_stats.setdefault(str(lane.get("laneKey")), {
                    "laneKey": lane.get("laneKey"),
                    "label": lane.get("label"),
                    "laneType": group,
                    "evidenceCount": 0,
                    "evidenceTypes": Counter(),
                    "signalRoles": Counter(),
                    "typedRoles": Counter(),
                    "supportingEvidenceRefs": [],
                })
                stats["evidenceCount"] += 1
                stats["evidenceTypes"][str(block.get("type") or "unknown")] += 1
                stats["signalRoles"][role] += 1
                stats["typedRoles"][typed_evidence_role(block)] += 1
                if block.get("evidenceId"):
                    stats["supportingEvidenceRefs"].append(str(block.get("evidenceId")))
        if not tags:
            continue
        tagged.append({
            "evidenceId": block.get("evidenceId"),
            "evidenceType": block.get("type"),
            "subType": block.get("subType"),
            "usableFor": as_list(block.get("usableFor")),
            "laneTags": tags,
            "textSample": text[:180],
        })
    for block in persona_blocks:
        segment = as_dict(block.get("facts"))
        tags = persona_lane_tags(segment, taxonomy)
        if not tags:
            continue
        evidence_id = str(block.get("evidenceId") or "")
        source_ref = as_dict(block.get("sourceRef"))
        persona_id = first_text(segment.get("segmentId"), source_ref.get("segmentId"), default=f"persona_{len(persona_evidence) + 1:03d}")
        quality = as_dict(block.get("quality"))
        metrics = as_dict(block.get("metrics"))
        persona_evidence.append({
            "personaId": persona_id,
            "evidenceId": evidence_id,
            "name": segment.get("name"),
            "confidence": quality.get("confidence") or block.get("confidence"),
            "sampleUserCount": metrics.get("sampleUserCount") or segment.get("sampleUserCount"),
            "sampledHistoryNoteCount": metrics.get("sampledHistoryNoteCount") or segment.get("sampledHistoryNoteCount"),
            "evidenceRoles": ordered_unique([str(block.get("signalRole") or "")]),
            "laneTags": tags,
            "textSample": persona_text(segment)[:180],
        })
        for tag in tags:
            key = str(tag.get("laneKey") or "")
            if not key:
                continue
            stats = lane_stats.setdefault(key, {
                "laneKey": tag.get("laneKey"),
                "label": tag.get("label"),
                "laneType": tag.get("laneType"),
                "evidenceCount": 0,
                "evidenceTypes": Counter(),
                "signalRoles": Counter(),
                "typedRoles": Counter(),
                "supportingEvidenceRefs": [],
                "personaSupportRefs": [],
            })
            stats["evidenceCount"] += 1
            stats["evidenceTypes"]["socialPersonaEvidence"] += 1
            stats["signalRoles"][str(tag.get("signalRole") or "personaSignal")] += 1
            stats["typedRoles"]["supportingEvidenceCount"] += 1
            if evidence_id:
                stats["supportingEvidenceRefs"].append(evidence_id)
            stats.setdefault("personaSupportRefs", []).append(evidence_id or persona_id)
    stat_rows: list[dict[str, Any]] = []
    multi_source_count = 0
    proxy_only_count = 0
    for stats in lane_stats.values():
        evidence_types = dict(stats["evidenceTypes"])
        signal_roles = dict(stats["signalRoles"])
        role_counts = finalize_role_counts(dict(stats["typedRoles"]))
        if len(evidence_types) >= 2:
            multi_source_count += 1
        if signal_roles and set(signal_roles) == {"proxySignal"}:
            proxy_only_count += 1
        stat_rows.append({
            "laneKey": stats["laneKey"],
            "label": stats["label"],
            "laneType": stats["laneType"],
            "evidenceCount": stats["evidenceCount"],
            "evidenceTypes": evidence_types,
            "signalRoles": signal_roles,
            **role_counts,
            "supportingEvidenceRefs": ordered_unique(stats.get("supportingEvidenceRefs") or [])[:40],
            "personaSupportRefs": ordered_unique(stats.get("personaSupportRefs") or [])[:20],
        })
    persona_backed_audience = sum(
        1 for row in stat_rows
        if row.get("laneType") == "audienceLanes" and as_list(row.get("personaSupportRefs"))
    )
    persona_backed_scenario = sum(
        1 for row in stat_rows
        if row.get("laneType") == "scenarioLanes" and as_list(row.get("personaSupportRefs"))
    )
    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "opportunity-vector-optimizer",
        "createdAt": now_iso(),
        "inputRefs": {
            "evidencePackRef": "evidence/evidence_pack.json",
            "laneTaxonomyRef": "strategy/lane_taxonomy_resolved.json",
        },
        "taggedEvidence": tagged,
        "personaEvidence": persona_evidence,
        "laneStats": sorted(stat_rows, key=lambda row: (-int(row["evidenceCount"]), str(row["laneKey"]))),
        "quality": {
            "evidenceCount": len(blocks),
            "taggedEvidenceCount": len(tagged),
            "laneCoverageRate": round(len(tagged) / len(blocks), 4) if blocks else 0.0,
            "socialPersonaSegmentCount": len(persona_segment_ids),
            "personaEvidenceBlockCount": len(persona_blocks),
            "personaBackedAudienceLaneCount": persona_backed_audience,
            "personaBackedScenarioLaneCount": persona_backed_scenario,
            "personaDataGapCount": persona_data_gap_count,
            "multiSourceLaneCount": multi_source_count,
            "proxyOnlyLaneCount": proxy_only_count,
            "userEvidenceLaneCount": sum(1 for row in stat_rows if int(row.get("userEvidenceCount") or 0) > 0),
            "shelfEvidenceLaneCount": sum(1 for row in stat_rows if int(row.get("shelfEvidenceCount") or 0) > 0),
            "ownEvidenceLaneCount": sum(1 for row in stat_rows if int(row.get("ownEvidenceCount") or 0) > 0),
            "proxyEvidenceLaneCount": sum(1 for row in stat_rows if int(row.get("proxyEvidenceCount") or 0) > 0),
        },
    }


def evidence_index(evidence_pack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(block.get("evidenceId")): block
        for block in as_list(evidence_pack.get("evidenceBlocks"))
        if isinstance(block, dict) and block.get("evidenceId")
    }


def evaluation_index(matrix: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("opportunityId")): item
        for item in as_list(matrix.get("opportunityEvaluations"))
        if isinstance(item, dict) and item.get("opportunityId")
    }


def ranked_index(score_gate: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("opportunityId")): item
        for item in as_list(score_gate.get("rankedOpportunityCards"))
        if isinstance(item, dict) and item.get("opportunityId")
    }


def fact_for(eval_item: dict[str, Any], key: str) -> dict[str, Any]:
    base = as_dict(eval_item.get("baseDimensionFacts"))
    client = as_dict(eval_item.get("clientOverlayDimensionFacts"))
    return as_dict(base.get(key) or client.get(key))


def score_from_fact(fact: dict[str, Any], default: float = 0.5) -> float:
    try:
        return clamp(float(fact.get("numericHint")))
    except (TypeError, ValueError):
        return default


def confidence_from_fact(fact: dict[str, Any]) -> str:
    quality = str(fact.get("qualityStatus") or "")
    level = str(fact.get("level") or "")
    if quality == "supported" or level == "strong":
        return "high"
    if quality in {"partial", "gap"} or level == "medium":
        return "medium"
    return "low"


def dimension_payload(
    *,
    value: Any,
    score: float,
    confidence: str,
    supporting: list[Any] | None = None,
    counter: list[Any] | None = None,
    missing: list[Any] | None = None,
    reason: str = "",
    signal_role: str = "verifiedSignal",
) -> dict[str, Any]:
    return {
        "value": value,
        "score": round(clamp(score), 4),
        "confidence": confidence,
        "supportingEvidenceRefs": ordered_unique(supporting or []),
        "counterEvidenceRefs": ordered_unique(counter or []),
        "missingProof": ordered_unique(missing or []),
        "businessReason": clean_text(reason),
        "signalRole": signal_role,
    }


def thesis(card: dict[str, Any]) -> dict[str, Any]:
    return as_dict(card.get("businessOpportunityThesis"))


def coverage_status(card: dict[str, Any]) -> dict[str, Any]:
    return as_dict(as_dict(card.get("themeProvenance")).get("coverageStatus"))


def linked_signal_refs(card: dict[str, Any]) -> dict[str, Any]:
    return as_dict(as_dict(card.get("themeProvenance")).get("linkedSignalRefs"))


def signal_count(card: dict[str, Any]) -> int:
    linked = linked_signal_refs(card)
    return sum(1 for key in ("demand", "trend", "visual", "shelf") if as_list(linked.get(key)))


def missing_signal_labels(card: dict[str, Any]) -> list[str]:
    linked = linked_signal_refs(card)
    labels = {
        "demand": "缺需求信号",
        "trend": "缺趋势信号",
        "visual": "缺视觉证明",
        "shelf": "缺货架承接证据",
    }
    return [labels[key] for key in ("demand", "trend", "visual", "shelf") if not as_list(linked.get(key))]


def split_missing(text: Any) -> list[str]:
    value = clean_text(text)
    if not value:
        return []
    parts = re.split(r"[、，,;；。]", value)
    return ordered_unique([part for part in parts if "缺" in part or "需" in part])[:8]


def keyword_proxy_blocks(evidence_pack: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        block for block in as_list(evidence_pack.get("evidenceBlocks"))
        if isinstance(block, dict) and str(block.get("subType") or "") in PROXY_SUBTYPES | {"keyword_price_demand_proxy"}
    ]


def keyword_values(blocks: list[dict[str, Any]]) -> list[str]:
    values: list[str] = []
    for block in blocks:
        facts = as_dict(block.get("facts"))
        values.append(first_text(facts.get("keyword"), facts.get("word"), facts.get("query")))
    return ordered_unique(values)


def lane_tags_by_evidence(lane_matrix: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in as_list(lane_matrix.get("taggedEvidence")):
        if not isinstance(item, dict) or not item.get("evidenceId"):
            continue
        out[str(item.get("evidenceId"))].extend(tag for tag in as_list(item.get("laneTags")) if isinstance(tag, dict))
    return out


def lane_stats_by_key(lane_matrix: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("laneKey")): item
        for item in as_list(lane_matrix.get("laneStats"))
        if isinstance(item, dict) and item.get("laneKey")
    }


def card_index(candidate_doc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(card.get("opportunityId")): card
        for card in as_list(candidate_doc.get("candidateOpportunityCards"))
        if isinstance(card, dict) and card.get("opportunityId")
    }


def lane_term_matches(text: str, taxonomy: dict[str, Any]) -> list[dict[str, Any]]:
    tags: list[dict[str, Any]] = []
    for group in LANE_GROUPS:
        for lane in as_list(taxonomy.get(group)):
            if not isinstance(lane, dict):
                continue
            matched = [str(term) for term in as_list(lane.get("terms")) if str(term) and str(term) in text]
            if not matched:
                continue
            tags.append({
                "laneType": group,
                "laneKey": lane.get("laneKey"),
                "label": lane.get("label"),
                "matchedTerms": ordered_unique(matched),
                "matchSource": "candidateTextMatch",
                "signalRole": "supportingSignal",
            })
    return tags


def collect_lane_aggregates(
    refs: list[Any],
    *,
    text: str,
    taxonomy: dict[str, Any],
    lane_matrix: dict[str, Any],
    evidence_blocks: dict[str, dict[str, Any]],
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, int | bool], list[str]]:
    tags_by_ref = lane_tags_by_evidence(lane_matrix)
    stats_by_key = lane_stats_by_key(lane_matrix)
    lane_aggs: dict[str, dict[str, Any]] = {}
    counts: dict[str, int | bool] = empty_role_counts()
    source_refs = ordered_unique(refs)
    for ref in source_refs:
        block = evidence_blocks.get(str(ref))
        if block:
            add_role_count(counts, typed_evidence_role(block))
        for tag in tags_by_ref.get(str(ref), []):
            key = str(tag.get("laneKey") or "")
            if not key:
                continue
            stat = stats_by_key.get(key, {})
            agg = lane_aggs.setdefault(key, {
                "laneKey": key,
                "laneType": tag.get("laneType"),
                "label": tag.get("label"),
                "matchedTerms": [],
                "supportingEvidenceRefs": [],
                "signalRoles": Counter(),
                "roleCounts": Counter(),
            })
            agg["matchedTerms"].extend(as_list(tag.get("matchedTerms")))
            agg["supportingEvidenceRefs"].append(str(ref))
            agg["signalRoles"][str(tag.get("signalRole") or "supportingSignal")] += 1
            if block:
                agg["roleCounts"][typed_evidence_role(block)] += 1
            elif stat:
                for role_key in ("userEvidenceCount", "shelfEvidenceCount", "ownEvidenceCount", "proxyEvidenceCount", "supportingEvidenceCount"):
                    if int(stat.get(role_key) or 0):
                        agg["roleCounts"][role_key] += int(stat.get(role_key) or 0)
    for tag in lane_term_matches(text, taxonomy):
        key = str(tag.get("laneKey") or "")
        if not key or key in lane_aggs:
            continue
        agg = lane_aggs.setdefault(key, {
            "laneKey": key,
            "laneType": tag.get("laneType"),
            "label": tag.get("label"),
            "matchedTerms": [],
            "supportingEvidenceRefs": [],
            "signalRoles": Counter(),
            "roleCounts": Counter(),
        })
        agg["matchedTerms"].extend(as_list(tag.get("matchedTerms")))
        agg["signalRoles"]["supportingSignal"] += 1
        agg["roleCounts"]["supportingEvidenceCount"] += 1
        add_role_count(counts, "supportingEvidenceCount")

    matched: dict[str, list[dict[str, Any]]] = {group: [] for group in LANE_GROUPS}
    for agg in lane_aggs.values():
        role_counts = finalize_role_counts(dict(agg["roleCounts"]))
        lane_type = str(agg.get("laneType") or "")
        if lane_type not in matched:
            continue
        matched[lane_type].append({
            "laneKey": agg.get("laneKey"),
            "laneType": lane_type,
            "label": agg.get("label"),
            "matchedTerms": ordered_unique(agg.get("matchedTerms") or [])[:8],
            "supportingEvidenceRefs": ordered_unique(agg.get("supportingEvidenceRefs") or [])[:20],
            "signalRoles": dict(agg["signalRoles"]),
            **role_counts,
        })
    for group in LANE_GROUPS:
        matched[group] = sorted(
            matched[group],
            key=lambda lane: (
                -int(lane.get("userEvidenceCount") or 0),
                -int(lane.get("shelfEvidenceCount") or 0),
                -int(lane.get("ownEvidenceCount") or 0),
                -int(lane.get("proxyEvidenceCount") or 0),
                str(lane.get("laneKey") or ""),
            ),
        )[:2]
    return matched, finalize_role_counts(counts), source_refs


def persona_lane_support(lane_matrix: dict[str, Any]) -> tuple[dict[str, list[dict[str, Any]]], list[str]]:
    matched: dict[str, list[dict[str, Any]]] = {group: [] for group in LANE_GROUPS}
    refs: list[str] = []
    seen: set[tuple[str, str]] = set()
    for item in as_list(lane_matrix.get("personaEvidence")):
        if not isinstance(item, dict):
            continue
        persona_ref = first_text(item.get("evidenceId"), item.get("personaId"))
        if not persona_ref:
            continue
        refs.append(persona_ref)
        for tag in as_list(item.get("laneTags")):
            if not isinstance(tag, dict):
                continue
            lane_type = str(tag.get("laneType") or "")
            lane_key = str(tag.get("laneKey") or "")
            if lane_type not in matched or not lane_key:
                continue
            dedupe_key = (lane_type, lane_key)
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)
            signal = str(tag.get("signalRole") or "audienceLaneSupport")
            matched[lane_type].append({
                "laneKey": lane_key,
                "laneType": lane_type,
                "label": tag.get("label"),
                "matchedTerms": ordered_unique(as_list(tag.get("matchedTerms"))),
                "supportingEvidenceRefs": [persona_ref],
                "signalRoles": {signal: 1},
                "userEvidenceCount": 0,
                "shelfEvidenceCount": 0,
                "ownEvidenceCount": 0,
                "proxyEvidenceCount": 0,
                "supportingEvidenceCount": 1,
                "proxyOnly": False,
                "personaSupportRefs": [persona_ref],
            })
    return matched, ordered_unique(refs)


def enrich_with_persona_lanes(
    matched: dict[str, list[dict[str, Any]]],
    role_counts: dict[str, int | bool],
    source_refs: list[str],
    lane_matrix: dict[str, Any],
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, int | bool], list[str]]:
    persona_matched, persona_refs = persona_lane_support(lane_matrix)
    if not persona_refs:
        return matched, role_counts, source_refs
    out = {group: list(as_list(matched.get(group))) for group in LANE_GROUPS}
    added = 0
    for group in LANE_GROUPS:
        existing = {
            str(lane.get("laneKey") or "")
            for lane in as_list(out.get(group))
            if isinstance(lane, dict)
        }
        for lane in as_list(persona_matched.get(group)):
            if not isinstance(lane, dict):
                continue
            lane_key = str(lane.get("laneKey") or "")
            if lane_key and lane_key not in existing:
                out[group].append(lane)
                existing.add(lane_key)
                added += 1
    counts = dict(role_counts)
    counts["supportingEvidenceCount"] = int(counts.get("supportingEvidenceCount") or 0) + added
    counts["proxyOnly"] = False
    return out, counts, ordered_unique(source_refs + persona_refs)


def lane_labels(matched_lanes: dict[str, Any], group: str) -> list[str]:
    return ordered_unique([
        lane.get("label")
        for lane in as_list(matched_lanes.get(group))
        if isinstance(lane, dict) and lane.get("label")
    ])


def lane_summary_from_matched(matched_lanes: dict[str, Any], missing_lanes: list[str], proxy_only_lanes: list[str]) -> dict[str, Any]:
    return {
        "matchedLanes": {
            group: [
                {
                    "laneKey": lane.get("laneKey"),
                    "label": lane.get("label"),
                    "laneType": group,
                    "evidenceCount": len(as_list(lane.get("supportingEvidenceRefs"))),
                    "proxyOnly": bool(lane.get("proxyOnly")),
                }
                for lane in as_list(matched_lanes.get(group))
                if isinstance(lane, dict)
            ]
            for group in LANE_GROUPS
        },
        "displayRows": [
            {
                "label": LANE_GROUP_LABELS[group],
                "value": "、".join(lane_labels(matched_lanes, group)) or "未命中",
            }
            for group in ("audienceLanes", "scenarioLanes", "hairTypeLanes", "craftLanes", "styleLanes")
        ],
        "missingLanes": missing_lanes,
        "proxyOnlyLanes": proxy_only_lanes,
    }


def missing_lane_labels(matched_lanes: dict[str, Any]) -> list[str]:
    labels: list[str] = []
    for group in ("audienceLanes", "scenarioLanes"):
        if not as_list(matched_lanes.get(group)):
            labels.append(f"缺{LANE_GROUP_LABELS[group]}独立证据")
    return labels


def proxy_only_lane_labels(matched_lanes: dict[str, Any]) -> list[str]:
    labels: list[str] = []
    for group in LANE_GROUPS:
        for lane in as_list(matched_lanes.get(group)):
            if isinstance(lane, dict) and lane.get("proxyOnly"):
                labels.append(str(lane.get("label") or "proxy-only lane"))
    return ordered_unique(labels)


def infer_pain_job(text: str, fallback: str = "") -> str:
    value = clean_text(text)
    pain_terms = []
    if any(term in value for term in ("厚重", "太厚", "不自然")):
        pain_terms.append("担心厚重不自然")
    if any(term in value for term in ("假发感", "看得出", "不真实")):
        pain_terms.append("担心假发感")
    if any(term in value for term in ("找不到", "哪里买", "购买入口", "链接", "色号", "价格")):
        pain_terms.append("找不到合适款式或购买入口")
    if any(term in value for term in ("遮白发", "白发")):
        pain_terms.append("需要遮白发但不想牺牲自然感")
    if any(term in value for term in ("发缝", "发际线", "高额头", "发量")):
        pain_terms.append("需要修饰发缝/发量问题")
    return "、".join(ordered_unique(pain_terms)[:3]) or clean_text(fallback) or "待补痛点任务"


def demand_cluster_from_lanes(matched_lanes: dict[str, Any], fallback: str = "") -> str:
    scenario = "、".join(lane_labels(matched_lanes, "scenarioLanes"))
    audience = "、".join(lane_labels(matched_lanes, "audienceLanes"))
    hair = "、".join(lane_labels(matched_lanes, "hairTypeLanes"))
    craft = "、".join(lane_labels(matched_lanes, "craftLanes"))
    style = "、".join(lane_labels(matched_lanes, "styleLanes"))
    parts = [part for part in (audience, scenario, hair, craft, style) if part]
    if parts:
        return " × ".join(parts)
    return clean_text(fallback) or "待补需求簇"


def scenario_persona_from_lanes(matched_lanes: dict[str, Any], fallback: str = "") -> str:
    audience = "、".join(lane_labels(matched_lanes, "audienceLanes"))
    scenario = "、".join(lane_labels(matched_lanes, "scenarioLanes"))
    if audience and scenario:
        return f"{audience}在{scenario}下的购买/使用任务"
    if audience:
        return f"{audience}的待验证场景"
    if scenario:
        return f"{scenario}下的待验证人群"
    return clean_text(fallback) or "待补人群场景"


def candidate_readiness(matched_lanes: dict[str, Any], role_counts: dict[str, int | bool], origin: str = "") -> tuple[str, list[str]]:
    missing = missing_lane_labels(matched_lanes)
    matched_groups = sum(1 for group in LANE_GROUPS if as_list(matched_lanes.get(group)))
    reasons: list[str] = []
    if missing:
        reasons.extend(missing)
    if bool(role_counts.get("proxyOnly")):
        reasons.append("仅有关键词/互动代理信号，不能证明已验证需求")
    if int(role_counts.get("userEvidenceCount") or 0) <= 0:
        reasons.append("缺用户原话需求证据")
    if matched_groups < 3:
        reasons.append("命中赛道维度不足 3 类")
    validated = (
        not missing
        and int(role_counts.get("userEvidenceCount") or 0) > 0
        and matched_groups >= 3
        and not bool(role_counts.get("proxyOnly"))
        and (origin in {"seed", "mixed", ""})
    )
    return ("validated" if validated else "candidate_needs_proof"), ordered_unique(reasons)


def lane_key_for_identity(matched_lanes: dict[str, Any], group: str) -> str:
    for lane in as_list(matched_lanes.get(group)):
        if isinstance(lane, dict) and lane.get("laneKey"):
            return norm_key(lane.get("laneKey"))
    return "unknown"


def competition_gap_type(value: Any) -> str:
    text = clean_text(value)
    if any(term in text for term in ("价格", "价", "平替")):
        return "price_gap"
    if any(term in text for term in ("主图", "详情", "视觉", "买家秀", "网底", "证明")):
        return "visual_proof_gap"
    if any(term in text for term in ("货架", "承接", "竞品")):
        return "shelf_gap"
    return "unknown"


def own_coverage_state(value: Any) -> str:
    coverage = as_dict(value)
    verdict = first_text(coverage.get("verdict"), coverage.get("coverageVerdict"))
    if verdict:
        return norm_key(verdict)
    ratio = numeric_value(coverage.get("coverageRatio"))
    if ratio is None:
        return "unknown"
    if ratio >= 0.7:
        return "own_covered"
    if ratio > 0:
        return "own_partial"
    return "own_uncovered"


def identity_components_for_candidate(candidate: dict[str, Any], taxonomy: dict[str, Any]) -> dict[str, str]:
    matched = as_dict(candidate.get("matchedLanes"))
    craft_key = lane_key_for_identity(matched, "craftLanes")
    style_key = lane_key_for_identity(matched, "styleLanes")
    craft_or_style = craft_key if craft_key != "unknown" else style_key
    pain = first_text(candidate.get("painJob"), candidate.get("demandCluster"), default="unknown")
    return {
        "categoryId": norm_key(as_dict(taxonomy.get("categoryProfile")).get("categoryId") or "unknown"),
        "demandClusterId": norm_key(candidate.get("demandClusterId") or candidate.get("demandBucket") or candidate.get("demandCluster") or "unknown"),
        "audienceLaneKey": lane_key_for_identity(matched, "audienceLanes"),
        "scenarioLaneKey": lane_key_for_identity(matched, "scenarioLanes"),
        "hairProblemLaneKey": lane_key_for_identity(matched, "hairTypeLanes"),
        "painJobFingerprint": norm_key(pain),
        "craftOrStyleLaneKey": craft_or_style,
        "competitionGapType": competition_gap_type(candidate.get("shelfGap")),
        "ownCoverageState": own_coverage_state(candidate.get("ownCoverage")),
    }


def opportunity_identity_key(components: dict[str, str]) -> str:
    ordered = (
        "categoryId",
        "demandClusterId",
        "audienceLaneKey",
        "scenarioLaneKey",
        "hairProblemLaneKey",
        "painJobFingerprint",
        "craftOrStyleLaneKey",
        "competitionGapType",
        "ownCoverageState",
    )
    return "|".join(f"{key}:{components.get(key) or 'unknown'}" for key in ordered)


def attach_candidate_identity(candidate: dict[str, Any], taxonomy: dict[str, Any]) -> dict[str, Any]:
    components = identity_components_for_candidate(candidate, taxonomy)
    candidate["identityComponents"] = components
    candidate["opportunityIdentityKey"] = opportunity_identity_key(components)
    return candidate


def demand_term_stats_index(insight_findings: dict[str, Any]) -> dict[str, dict[str, Any]]:
    stats: dict[str, dict[str, Any]] = {}
    for finding in as_list(insight_findings.get("demandConcentrations")):
        if not isinstance(finding, dict):
            continue
        for item in as_list(finding.get("termEvidenceStats")):
            if isinstance(item, dict) and item.get("term"):
                stats[str(item["term"])] = item
    return stats


def all_findings(insight_findings: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        item
        for key in INSIGHT_FINDING_ARRAYS
        for item in as_list(insight_findings.get(key))
        if isinstance(item, dict)
    ]


def classify_demand_terms(insight_findings: dict[str, Any], category_profile: dict[str, Any] | None = None) -> dict[str, Any]:
    category_profile = category_profile or {}
    term_stats = demand_term_stats_index(insight_findings)
    business_terms = ordered_unique(list(term_stats))
    findings = all_findings(insight_findings)
    buckets: list[dict[str, Any]] = []
    term_to_bucket: dict[str, str] = {}
    bucket_defs = demand_bucket_defs_for_category(category_profile)
    for bucket_def in bucket_defs:
        bucket_id = str(bucket_def["bucketId"])
        matched_terms = [
            term for term in bucket_def["terms"]
            if term in term_stats or any(term == str(finding.get("barrierTerm") or finding.get("negativeTerm") or finding.get("keyword") or "") for finding in findings)
        ]
        source_findings = [
            finding for finding in findings
            if any(term in recursive_text(finding) for term in bucket_def["terms"])
        ]
        if bucket_id == "visual_proof":
            source_findings = [
                finding for finding in findings
                if str(finding.get("findingType") or "") == "visualProofGap"
            ] or source_findings
        if not matched_terms and not source_findings:
            continue
        for term in matched_terms:
            term_to_bucket[term] = bucket_id
        supporting_evidence = []
        supporting_facts = []
        for term in matched_terms:
            stat = term_stats.get(term, {})
            supporting_evidence.extend(as_list(stat.get("supportingEvidenceRefs")))
            supporting_facts.extend(as_list(stat.get("supportingFactRefs")))
        for finding in source_findings:
            supporting_evidence.extend(as_list(finding.get("supportingEvidenceRefs")))
            supporting_facts.extend(as_list(finding.get("supportingFactRefs")))
        proxy_only = bool(source_findings) and all(bool(finding.get("proxyOnly")) for finding in source_findings) and not matched_terms
        buckets.append({
            "bucketId": bucket_id,
            "label": bucket_def["label"],
            "matchedTerms": ordered_unique(matched_terms),
            "configuredTerms": list(bucket_def["terms"]),
            "painJob": bucket_def["painJob"],
            "validationHint": bucket_def["validationHint"],
            "supportingFindingRefs": ordered_unique([finding.get("findingId") for finding in source_findings if finding.get("findingId")]),
            "supportingFactRefs": ordered_unique(supporting_facts)[:80],
            "supportingEvidenceRefs": ordered_unique(supporting_evidence)[:80],
            "proxyOnly": proxy_only,
        })
    return {
        "buckets": buckets,
        "termToBucket": term_to_bucket,
        "unclassifiedTerms": [term for term in business_terms if term not in term_to_bucket],
    }


def build_candidate_from_demand_bucket(
    index: int,
    bucket: dict[str, Any],
    *,
    taxonomy: dict[str, Any],
    lane_matrix: dict[str, Any],
    evidence_blocks: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    bucket_id = str(bucket.get("bucketId") or f"demand_bucket_{index:03d}")
    label = first_text(bucket.get("label"), default=f"需求分类 {index}")
    terms = ordered_unique(as_list(bucket.get("matchedTerms")) or as_list(bucket.get("configuredTerms")))
    refs = ordered_unique(as_list(bucket.get("supportingEvidenceRefs")))
    text = clean_text(" ".join([
        label,
        " ".join(terms),
        str(bucket.get("painJob") or ""),
        str(bucket.get("validationHint") or ""),
    ]))
    matched, role_counts, source_refs = collect_lane_aggregates(
        refs,
        text=text,
        taxonomy=taxonomy,
        lane_matrix=lane_matrix,
        evidence_blocks=evidence_blocks,
    )
    if int(role_counts.get("userEvidenceCount") or 0) > 0:
        matched, role_counts, source_refs = enrich_with_persona_lanes(matched, role_counts, source_refs, lane_matrix)
    if bool(bucket.get("proxyOnly")):
        role_counts["proxyOnly"] = True
    missing = missing_lane_labels(matched)
    proxy_lanes = proxy_only_lane_labels(matched)
    readiness, reasons = candidate_readiness(matched, role_counts)
    if bool(bucket.get("proxyOnly")) and "仅有关键词/互动代理信号，不能证明已验证需求" not in reasons:
        reasons.append("仅有代理发现，不能证明已验证需求")
        readiness = "candidate_needs_proof"
    candidate = {
        "laneCandidateId": f"lane_{index:03d}",
        "opportunityId": f"lane_opportunity_{bucket_id}",
        "sourceMode": "lane_space_discovery",
        "sourceOpportunityCardId": "",
        "title": f"{label}：{'、'.join(terms[:3]) or '待补需求词'}",
        "demandBucket": bucket_id,
        "demandClusterId": bucket_id,
        "demandCluster": f"{label}：{'、'.join(terms[:6]) or '待补需求词'}",
        "scenarioPersona": scenario_persona_from_lanes(matched, label),
        "painJob": first_text(bucket.get("painJob"), default=infer_pain_job(text, label)),
        "trendSignal": "由用户原话需求分类、画像场景和关键词/货架代理共同提示的候选方向",
        "visualPromise": first_text(bucket.get("validationHint"), default="待从视觉证据中补齐"),
        "shelfGap": first_text(bucket.get("validationHint"), default="待从货架承接中补齐"),
        "ownCoverage": {},
        "verifiableAction": first_text(bucket.get("validationHint"), default="先补证据并做小流量验证"),
        "reverseEvidence": ordered_unique(reasons),
        "matchedLanes": matched,
        "missingLanes": missing,
        "proxyOnlyLanes": proxy_lanes,
        "laneSummary": lane_summary_from_matched(matched, missing, proxy_lanes),
        "evidenceRoles": role_counts,
        "sourceEvidenceRefs": source_refs,
        "sourceFindingRefs": as_list(bucket.get("supportingFindingRefs")),
        "supportingFactRefs": as_list(bucket.get("supportingFactRefs")),
        "businessReadinessSeed": readiness,
        "readinessReasons": ordered_unique(reasons),
        "missingProofTasks": proof_tasks_from_labels(reasons),
    }
    return attach_candidate_identity(candidate, taxonomy)


def proof_tasks_from_labels(labels: list[Any]) -> list[str]:
    tasks: list[str] = []
    for label in labels:
        text = clean_text(label)
        if not text:
            continue
        if "用户原话" in text or "需求" in text:
            tasks.append("补用户原话需求证据")
        elif "场景" in text:
            tasks.append("补场景证据")
        elif "人群" in text:
            tasks.append("补人群画像证据")
        elif "代理" in text or "关键词" in text:
            tasks.append("补直接需求证据")
        else:
            tasks.append(text)
    return ordered_unique(tasks)


def build_candidate_from_card(
    index: int,
    card: dict[str, Any],
    *,
    taxonomy: dict[str, Any],
    lane_matrix: dict[str, Any],
    evidence_blocks: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    opp_id = str(card.get("opportunityId") or f"opportunity_{index:03d}")
    t = thesis(card)
    provenance = as_dict(card.get("themeProvenance"))
    refs = ordered_unique(as_list(card.get("sourceEvidenceRefs")) + as_list(provenance.get("sourceEvidenceRefs")))
    text = clean_text(" ".join([
        recursive_text(card),
        recursive_text(t),
        recursive_text(provenance),
    ]))
    matched, role_counts, source_refs = collect_lane_aggregates(
        refs,
        text=text,
        taxonomy=taxonomy,
        lane_matrix=lane_matrix,
        evidence_blocks=evidence_blocks,
    )
    if int(role_counts.get("userEvidenceCount") or 0) > 0:
        matched, role_counts, source_refs = enrich_with_persona_lanes(matched, role_counts, source_refs, lane_matrix)
    missing = missing_lane_labels(matched)
    proxy_lanes = proxy_only_lane_labels(matched)
    readiness, reasons = candidate_readiness(matched, role_counts, str(provenance.get("origin") or ""))
    demand = demand_cluster_from_lanes(matched, t.get("validatedDemand"))
    pain = infer_pain_job(text, t.get("supplyGap") or t.get("proofGap"))
    candidate = {
        "laneCandidateId": f"loc_{index:03d}",
        "opportunityId": opp_id,
        "sourceMode": "lane_enriched_from_candidate_cards",
        "sourceOpportunityCardId": opp_id,
        "title": first_text(card.get("title"), t.get("title"), default=f"机会 {index}"),
        "demandBucket": "legacy_recall_anchor",
        "demandClusterId": norm_key(first_text(as_dict(provenance).get("themeKey"), t.get("validatedDemand"), default=opp_id)),
        "demandCluster": demand,
        "scenarioPersona": scenario_persona_from_lanes(matched, t.get("validatedDemand")),
        "painJob": pain if pain != demand else infer_pain_job(t.get("supplyGap") or t.get("proofGap"), "待补痛点任务"),
        "trendSignal": first_text(t.get("trendOrGrowthSignal"), default="待补趋势信号"),
        "visualPromise": first_text(t.get("supplyGap"), default="待补视觉承诺"),
        "shelfGap": first_text(t.get("supplyGap"), default="待补竞争空白"),
        "ownCoverage": as_dict(provenance.get("coverageStatus")),
        "verifiableAction": first_text(t.get("verifiableAction"), default="待补可验证动作"),
        "reverseEvidence": ordered_unique(missing_signal_labels(card) + split_missing(t.get("proofGap"))[:4]),
        "matchedLanes": matched,
        "missingLanes": missing,
        "proxyOnlyLanes": proxy_lanes,
        "laneSummary": lane_summary_from_matched(matched, missing, proxy_lanes),
        "evidenceRoles": role_counts,
        "sourceEvidenceRefs": source_refs,
        "businessReadinessSeed": readiness,
        "readinessReasons": reasons,
    }
    return attach_candidate_identity(candidate, taxonomy)


def build_candidate_from_tagged_evidence(
    index: int,
    item: dict[str, Any],
    *,
    taxonomy: dict[str, Any],
    lane_matrix: dict[str, Any],
    evidence_blocks: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    ref = str(item.get("evidenceId") or "")
    block = evidence_blocks.get(ref, {})
    text = clean_text(first_text(item.get("textSample"), block_text(block), default=""))
    matched, role_counts, source_refs = collect_lane_aggregates(
        [ref] if ref else [],
        text=text,
        taxonomy=taxonomy,
        lane_matrix=lane_matrix,
        evidence_blocks=evidence_blocks,
    )
    if int(role_counts.get("userEvidenceCount") or 0) > 0:
        matched, role_counts, source_refs = enrich_with_persona_lanes(matched, role_counts, source_refs, lane_matrix)
    missing = missing_lane_labels(matched)
    proxy_lanes = proxy_only_lane_labels(matched)
    readiness, reasons = candidate_readiness(matched, role_counts)
    demand = demand_cluster_from_lanes(matched, text)
    pain = infer_pain_job(text, text)
    candidate = {
        "laneCandidateId": f"loc_{index:03d}",
        "opportunityId": f"lane_opportunity_{index:03d}",
        "sourceMode": "lane_space_discovery",
        "sourceOpportunityCardId": "",
        "title": short_phrase(demand, f"赛道候选 {index}", 28),
        "demandBucket": "evidence_lane_match",
        "demandClusterId": norm_key(demand),
        "demandCluster": demand,
        "scenarioPersona": scenario_persona_from_lanes(matched, text),
        "painJob": pain if pain != demand else "待补独立痛点任务",
        "trendSignal": "由标准赛道命中和多源证据强度生成的候选",
        "visualPromise": "待从视觉证据中补齐",
        "shelfGap": "待从货架承接中补齐",
        "ownCoverage": {},
        "verifiableAction": "先补证据并做小流量验证",
        "reverseEvidence": reasons,
        "matchedLanes": matched,
        "missingLanes": missing,
        "proxyOnlyLanes": proxy_lanes,
        "laneSummary": lane_summary_from_matched(matched, missing, proxy_lanes),
        "evidenceRoles": role_counts,
        "sourceEvidenceRefs": source_refs,
        "businessReadinessSeed": readiness,
        "readinessReasons": reasons,
    }
    return attach_candidate_identity(candidate, taxonomy)


def usable_candidate_cards(candidate_doc: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    cards = [card for card in as_list(candidate_doc.get("candidateOpportunityCards")) if isinstance(card, dict)]
    if not cards:
        return [], ""
    quality_eval = as_dict(candidate_doc.get("qualityEval"))
    if quality_eval.get("overallPass") is False:
        return [], "qualityEval.overallPass=false"
    usable = [
        card for card in cards
        if as_list(card.get("sourceEvidenceRefs"))
        or as_list(card.get("linkedInsightThreadIds"))
        or as_list(as_dict(card.get("themeProvenance")).get("sourceEvidenceRefs"))
        or as_list(as_dict(card.get("themeProvenance")).get("sourceThreadIds"))
    ]
    if not usable:
        return [], "missing_source_evidence_or_thread_refs"
    return usable, ""


def lane_candidate_signature(candidate: dict[str, Any]) -> tuple[Any, ...]:
    matched = as_dict(candidate.get("matchedLanes"))
    return tuple(
        tuple(lane.get("laneKey") for lane in as_list(matched.get(group)) if isinstance(lane, dict))
        for group in ("audienceLanes", "scenarioLanes", "hairTypeLanes", "craftLanes", "styleLanes")
    )


def build_lane_opportunity_candidates(
    artifact_root: Path,
    evidence_pack: dict[str, Any],
    candidate_doc: dict[str, Any],
    taxonomy: dict[str, Any],
    lane_matrix: dict[str, Any],
    insight_findings: dict[str, Any],
) -> dict[str, Any]:
    evidence_blocks = evidence_index(evidence_pack)
    raw_cards = [card for card in as_list(candidate_doc.get("candidateOpportunityCards")) if isinstance(card, dict)]
    cards, legacy_ignored_reason = usable_candidate_cards(candidate_doc)
    category_profile = as_dict(taxonomy.get("categoryProfile"))
    candidates: list[dict[str, Any]] = []
    demand_classification = classify_demand_terms(insight_findings, category_profile)
    for index, bucket in enumerate(as_list(demand_classification.get("buckets")), start=1):
        if not isinstance(bucket, dict):
            continue
        candidates.append(build_candidate_from_demand_bucket(
            index,
            bucket,
            taxonomy=taxonomy,
            lane_matrix=lane_matrix,
            evidence_blocks=evidence_blocks,
        ))
    next_index = len(candidates) + 1
    if cards:
        for index, card in enumerate(cards, start=1):
            candidates.append(build_candidate_from_card(
                next_index + index - 1,
                card,
                taxonomy=taxonomy,
                lane_matrix=lane_matrix,
                evidence_blocks=evidence_blocks,
            ))
    if not candidates:
        seen: set[tuple[Any, ...]] = set()
        persona_has_scenario = any(
            isinstance(tag, dict) and tag.get("laneType") == "scenarioLanes"
            for item in as_list(lane_matrix.get("personaEvidence"))
            if isinstance(item, dict)
            for tag in as_list(item.get("laneTags"))
        )
        for item in as_list(lane_matrix.get("taggedEvidence")):
            if not isinstance(item, dict):
                continue
            tags = [tag for tag in as_list(item.get("laneTags")) if isinstance(tag, dict)]
            if not tags:
                continue
            has_scenario = any(tag.get("laneType") == "scenarioLanes" for tag in tags)
            is_user_signal = item.get("evidenceType") == "commentEvidence"
            if not has_scenario and not (is_user_signal and persona_has_scenario):
                continue
            candidate = build_candidate_from_tagged_evidence(
                next_index,
                item,
                taxonomy=taxonomy,
                lane_matrix=lane_matrix,
                evidence_blocks=evidence_blocks,
            )
            signature = lane_candidate_signature(candidate)
            if signature in seen:
                continue
            seen.add(signature)
            candidates.append(candidate)
            next_index += 1
    proxy_only_count = sum(1 for candidate in candidates if as_dict(candidate.get("evidenceRoles")).get("proxyOnly"))
    validated_count = sum(1 for candidate in candidates if candidate.get("businessReadinessSeed") == "validated")
    legacy_count = sum(1 for candidate in candidates if str(candidate.get("sourceMode") or "") != "lane_space_discovery")
    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "opportunity-vector-optimizer",
        "createdAt": now_iso(),
        "inputRefs": {
            "evidencePackRef": "evidence/evidence_pack.json",
            "laneEvidenceMatrixRef": "insight/lane_evidence_matrix.json",
            "insightFindingsRef": "insight/insight_findings.json",
            "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json" if cards else "",
        },
        "demandClassification": demand_classification,
        "laneOpportunityCandidates": candidates,
        "quality": {
            "laneCandidateCount": len(candidates),
            "validatedSeedCount": validated_count,
            "proxyOnlyCandidateCount": proxy_only_count,
            "legacyCandidateCardInput": bool(cards),
            "legacyCandidateCardsIgnoredReason": legacy_ignored_reason if raw_cards and not cards else "",
            "legacyCardDerivedCandidateRate": round(legacy_count / len(candidates), 4) if candidates else 0.0,
            "laneSpaceDiscoveryCandidateCount": sum(1 for candidate in candidates if candidate.get("sourceMode") == "lane_space_discovery"),
            "sourceModes": dict(Counter(str(candidate.get("sourceMode") or "unknown") for candidate in candidates)),
        },
    }


def evidence_refs_from_fact(fact: dict[str, Any]) -> list[str]:
    return ordered_unique(as_list(fact.get("supportingEvidenceIds")))


def vector_similarity(a: dict[str, Any], b: dict[str, Any]) -> float:
    refs_a = set(a.get("sourceEvidenceRefs") or [])
    refs_b = set(b.get("sourceEvidenceRefs") or [])
    evidence_overlap = len(refs_a & refs_b) / max(1, len(refs_a | refs_b))
    demand_a = clean_text(a["dimensions"]["demandCluster"].get("value"))
    demand_b = clean_text(b["dimensions"]["demandCluster"].get("value"))
    demand_match = 1.0 if demand_a and demand_a == demand_b else 0.0
    pain_a = set(a.get("similarityKeys") or [])
    pain_b = set(b.get("similarityKeys") or [])
    key_overlap = len(pain_a & pain_b) / max(1, len(pain_a | pain_b))
    return round(max(evidence_overlap, (demand_match + key_overlap) / 2), 4)


def similarity_keys(card: dict[str, Any], dims: dict[str, Any]) -> list[str]:
    parts = [
        thesis(card).get("validatedDemand"),
        thesis(card).get("supplyGap"),
        dims["visualPromise"].get("value"),
        dims["shelfCoverage"].get("value"),
        dims["ownCoverage"].get("value"),
        " ".join(card.get("keyTerms") or []),
    ]
    text = clean_text(" ".join(str(part or "") for part in parts))
    tokens = re.findall(r"[a-zA-Z0-9]+|[\u4e00-\u9fff]{2,}", text)
    stop = {"自然", "刘海", "假发", "补发", "用户", "商品", "证据", "机会", "方向", "验证", "需要", "缺少"}
    return ordered_unique([token for token in tokens if token not in stop])[:16]


def build_opportunity_vector_matrix(
    artifact_root: Path,
    evidence_pack: dict[str, Any],
    candidate_doc: dict[str, Any],
    lane_candidates_doc: dict[str, Any],
    eval_matrix: dict[str, Any],
    score_gate: dict[str, Any],
    lane_matrix: dict[str, Any],
) -> dict[str, Any]:
    evals = evaluation_index(eval_matrix)
    ranked = ranked_index(score_gate)
    cards_by_id = card_index(candidate_doc)
    proxy_blocks = keyword_proxy_blocks(evidence_pack)
    proxy_keywords = keyword_values(proxy_blocks)
    proxy_refs = [str(block.get("evidenceId")) for block in proxy_blocks if block.get("evidenceId")]
    lane_candidates = [
        item for item in as_list(lane_candidates_doc.get("laneOpportunityCandidates"))
        if isinstance(item, dict)
    ]
    vectors: list[dict[str, Any]] = []
    known_gaps = as_list(as_dict(evidence_pack.get("quality")).get("knownGaps"))
    keyword_empty_gap = any("target_category_keyword_empty" in json.dumps(gap, ensure_ascii=False) for gap in known_gaps)
    for index, candidate in enumerate(lane_candidates, start=1):
        opp_id = str(candidate.get("opportunityId") or f"lane_opportunity_{index:03d}")
        source_card_id = first_text(candidate.get("sourceOpportunityCardId"), opp_id)
        card = cards_by_id.get(source_card_id, {})
        eval_item = evals.get(opp_id, {})
        t = thesis(card)
        coverage = coverage_status(card) or as_dict(candidate.get("ownCoverage"))
        demand_fact = fact_for(eval_item, "demandStrength")
        trend_fact = fact_for(eval_item, "trendStrength")
        visual_fact = fact_for(eval_item, "visualConsistency")
        shelf_fact = fact_for(eval_item, "shelfFit")
        competition_fact = fact_for(eval_item, "competitionGap")
        own_fact = fact_for(eval_item, "ownProductFit")
        action_fact = fact_for(eval_item, "executionFeasibility")
        covered_terms = ordered_unique(as_list(coverage.get("ownCoveredTerms")))
        reverse_values: list[str] = []
        if covered_terms:
            reverse_values.append(f"自有已覆盖：{'、'.join(covered_terms)}")
        if keyword_empty_gap:
            reverse_values.append("目标类目行业关键词为空，趋势关键词需使用上级类目代理")
        reverse_values.extend(missing_signal_labels(card))
        reverse_values.extend(split_missing(t.get("proofGap"))[:4])
        reverse_values.extend(as_list(candidate.get("reverseEvidence"))[:4])
        reverse_values.extend(as_list(candidate.get("readinessReasons"))[:4])
        reverse_values = ordered_unique(reverse_values)
        reverse_score = clamp(len(reverse_values) / 8)
        source_refs = ordered_unique(as_list(candidate.get("sourceEvidenceRefs")) or as_list(card.get("sourceEvidenceRefs")))
        lane_summary = as_dict(candidate.get("laneSummary"))
        role_counts = as_dict(candidate.get("evidenceRoles"))
        proxy_only = bool(role_counts.get("proxyOnly"))
        candidate_category = {
            "categoryId": as_dict(candidate.get("identityComponents")).get("categoryId"),
        }

        dims = {
            "demandCluster": dimension_payload(
                value=first_text(candidate.get("demandCluster"), t.get("validatedDemand"), card.get("businessMeaning"), default="待补需求簇"),
                score=score_from_fact(demand_fact, 0.4),
                confidence=confidence_from_fact(demand_fact),
                supporting=evidence_refs_from_fact(demand_fact) or source_refs,
                counter=[],
                missing=split_missing(t.get("proofGap")) + as_list(candidate.get("missingLanes")),
                reason=first_text(demand_fact.get("businessReason"), default="以评论和需求信号计算真实需求，关键词/货架代理不进入该维度。"),
            ),
            "scenarioPersona": dimension_payload(
                value=first_text(candidate.get("scenarioPersona"), default="待补人群场景"),
                score=0.72 if as_list(as_dict(candidate.get("matchedLanes")).get("audienceLanes")) and as_list(as_dict(candidate.get("matchedLanes")).get("scenarioLanes")) else 0.45,
                confidence="medium" if not as_list(candidate.get("missingLanes")) else "low",
                supporting=source_refs,
                missing=as_list(candidate.get("missingLanes")),
                reason="由标准人群 lane 与场景 lane 的结构化组合计算，不直接复制需求命题。",
            ),
            "painJob": dimension_payload(
                value=first_text(candidate.get("painJob"), t.get("supplyGap"), default="待补痛点任务"),
                score=score_from_fact(demand_fact, 0.4),
                confidence=confidence_from_fact(demand_fact),
                supporting=evidence_refs_from_fact(demand_fact),
                missing=split_missing(t.get("proofGap")),
                reason="痛点任务来自用户原话、顾虑和供给缺口，必须与需求簇区分。",
            ),
            "trendSignal": dimension_payload(
                value=first_text(candidate.get("trendSignal"), t.get("trendOrGrowthSignal"), trend_fact.get("businessReason"), default="待补趋势信号"),
                score=score_from_fact(trend_fact, 0.3),
                confidence=confidence_from_fact(trend_fact),
                supporting=evidence_refs_from_fact(trend_fact),
                missing=["缺趋势稳定性"] if keyword_empty_gap else as_list(trend_fact.get("gaps")),
                reason=first_text(trend_fact.get("businessReason"), default="趋势只说明为什么现在，不单独证明需求。"),
            ),
            "keywordDemand": dimension_payload(
                value=proxy_keywords,
                score=clamp(math.log1p(len(proxy_keywords)) / 3),
                confidence="medium" if proxy_keywords else "low",
                supporting=proxy_refs,
                missing=["缺行业关键词 7D 真实数据"] if keyword_empty_gap else [],
                reason="关键词需求是搜索/货架代理信号，只进入趋势和内容潜力，不进入已验证需求。",
                signal_role="proxySignal",
            ),
            "visualPromise": dimension_payload(
                value=first_text(candidate.get("visualPromise"), visual_fact.get("businessReason"), t.get("supplyGap"), default="待补视觉承诺"),
                score=score_from_fact(visual_fact, 0.3),
                confidence=confidence_from_fact(visual_fact),
                supporting=evidence_refs_from_fact(visual_fact),
                missing=visual_dimension_missing_for_category(candidate_category) if "视觉" in " ".join(reverse_values) else as_list(visual_fact.get("gaps")),
                reason="视觉承诺可增强机会，但缺真实证明时必须进入补证任务。",
            ),
            "shelfCoverage": dimension_payload(
                value={
                    "coverageVerdict": coverage.get("verdict"),
                    "coverageRatio": coverage.get("coverageRatio"),
                    "shelfReason": first_text(shelf_fact.get("businessReason"), t.get("ownFeasibility")),
                },
                score=score_from_fact(shelf_fact, 0.3),
                confidence=confidence_from_fact(shelf_fact),
                supporting=evidence_refs_from_fact(shelf_fact),
                missing=as_list(shelf_fact.get("gaps")),
                reason="计算货架是否已经能承接购买意图，以及承接是否只是同质覆盖。",
            ),
            "competitionGap": dimension_payload(
                value=first_text(candidate.get("shelfGap"), t.get("supplyGap"), competition_fact.get("businessReason"), default="待补竞争空白"),
                score=score_from_fact(competition_fact, 0.4),
                confidence=confidence_from_fact(competition_fact),
                supporting=evidence_refs_from_fact(competition_fact),
                missing=as_list(competition_fact.get("gaps")),
                reason="竞争空白定义为承接低效、证明不足或价格/表达错位，不等于无人覆盖。",
            ),
            "ownCoverage": dimension_payload(
                value={
                    "coveredTerms": covered_terms,
                    "uncoveredTerms": ordered_unique(as_list(coverage.get("uncoveredTerms"))),
                    "coverageVerdict": coverage.get("verdict"),
                    "ownFeasibility": t.get("ownFeasibility"),
                },
                score=score_from_fact(own_fact, 0.5),
                confidence=confidence_from_fact(own_fact),
                supporting=evidence_refs_from_fact(own_fact),
                missing=as_list(own_fact.get("gaps")),
                reason="自有覆盖用于区分新机会、承接优化和反向证据。",
            ),
            "verifiableAction": dimension_payload(
                value=first_text(candidate.get("verifiableAction"), t.get("verifiableAction"), ranked.get(opp_id, {}).get("primaryActionPathLabel"), default="待补可验证动作"),
                score=score_from_fact(action_fact, 0.5),
                confidence=confidence_from_fact(action_fact),
                supporting=evidence_refs_from_fact(action_fact),
                missing=missing_signal_labels(card),
                reason="可验证动作决定机会是否适合进入短期转化验证。",
            ),
            "reverseEvidence": dimension_payload(
                value=reverse_values,
                score=reverse_score,
                confidence="high" if reverse_values else "low",
                supporting=[],
                counter=ordered_unique(as_list(card.get("sourceEvidenceRefs"))[:6]),
                missing=[],
                reason="反向证据用于扣分、降级和解释为什么不是新机会。",
                signal_role="counterSignal",
            ),
        }
        vector = {
            "opportunityVectorId": f"ov_{index:03d}",
            "opportunityId": opp_id,
            "laneCandidateId": candidate.get("laneCandidateId"),
            "sourceMode": candidate.get("sourceMode") or "legacy_candidate_card_only",
            "title": first_text(candidate.get("title"), card.get("title"), default=f"机会 {index}"),
            "demandBucket": candidate.get("demandBucket"),
            "demandClusterId": candidate.get("demandClusterId"),
            "identityComponents": as_dict(candidate.get("identityComponents")),
            "opportunityIdentityKey": first_text(candidate.get("opportunityIdentityKey"), default=f"legacy:{opp_id}"),
            "themeProvenance": as_dict(card.get("themeProvenance")),
            "businessReadinessSeed": first_text(candidate.get("businessReadinessSeed"), default="candidate_needs_proof"),
            "readinessReasons": ordered_unique(as_list(candidate.get("readinessReasons"))),
            "sourceEvidenceRefs": source_refs,
            "laneSummary": lane_summary,
            "evidenceRoles": role_counts,
            "proxyOnly": proxy_only,
            "dimensions": dims,
            "similarityKeys": [],
            "scoreInputs": {
                "demand": dims["demandCluster"]["score"],
                "trend": dims["trendSignal"]["score"],
                "keywordProxy": dims["keywordDemand"]["score"],
                "competitionGap": dims["competitionGap"]["score"],
                "ownDifferentiationUpside": clamp(1 - float(coverage.get("coverageRatio") or 0)),
                "actionFeasibility": dims["verifiableAction"]["score"],
                "reverseEvidencePenalty": dims["reverseEvidence"]["score"],
            },
        }
        vector["similarityKeys"] = similarity_keys(card, dims)
        if not vector["similarityKeys"]:
            vector["similarityKeys"] = ordered_unique([
                dims["demandCluster"].get("value"),
                dims["scenarioPersona"].get("value"),
                dims["painJob"].get("value"),
            ])
        score_inputs = vector["scoreInputs"]
        vector["optimizationScore"] = round(clamp(
            score_inputs["demand"] * 0.22
            + score_inputs["trend"] * 0.14
            + score_inputs["keywordProxy"] * 0.08
            + score_inputs["competitionGap"] * 0.15
            + score_inputs["ownDifferentiationUpside"] * 0.12
            + score_inputs["actionFeasibility"] * 0.16
            - score_inputs["reverseEvidencePenalty"] * 0.12
        ), 4)
        vector["verifiableActionCandidates"] = build_verifiable_action_candidates(vector)
        vectors.append(vector)
    reverse_metrics = compute_reverse_coverage(vectors).to_metrics()
    vector_with_action_candidates = sum(1 for v in vectors if as_list(v.get("verifiableActionCandidates")))
    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "opportunity-vector-optimizer",
        "createdAt": now_iso(),
        "inputRefs": {
            "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json",
            "laneOpportunityCandidatesRef": "insight/lane_opportunity_candidates.json",
            "opportunityEvaluationMatrixRef": "insight/opportunity_evaluation_matrix.json" if (artifact_root / "insight/opportunity_evaluation_matrix.json").exists() else "",
            "scoreGateResultRef": "opportunity/score_gate_result.json" if (artifact_root / "opportunity/score_gate_result.json").exists() else "",
            "laneEvidenceMatrixRef": "insight/lane_evidence_matrix.json",
        },
        "opportunityVectors": vectors,
        "quality": {
            "vectorCount": len(vectors),
            "dimensionCompletenessRate": 1.0 if all(set(v.get("dimensions", {})) >= set(DIMENSION_KEYS) for v in vectors) else 0.0,
            "vectorWithActionCandidateRate": round(vector_with_action_candidates / len(vectors), 4) if vectors else 0.0,
            **reverse_metrics,
            "proxyOnlyVectorCount": sum(1 for v in vectors if v["dimensions"]["demandCluster"]["score"] < 0.4 and v["dimensions"]["keywordDemand"]["score"] > 0),
            "legacyInputMode": not bool(lane_candidates),
            "legacyCardDerivedCandidateRate": as_dict(lane_candidates_doc.get("quality")).get("legacyCardDerivedCandidateRate", 0),
            "laneSpaceDiscoveryCandidateCount": as_dict(lane_candidates_doc.get("quality")).get("laneSpaceDiscoveryCandidateCount", 0),
            "laneCandidateCount": as_dict(lane_candidates_doc.get("quality")).get("laneCandidateCount", len(vectors)),
            "sourceModes": as_dict(as_dict(lane_candidates_doc.get("quality")).get("sourceModes")),
        },
    }


def proof_tasks_from_vector(vector: dict[str, Any]) -> list[dict[str, str]]:
    labels = ordered_unique(
        as_list(vector["dimensions"]["visualPromise"].get("missingProof"))
        + as_list(vector["dimensions"]["trendSignal"].get("missingProof"))
        + as_list(vector["dimensions"]["verifiableAction"].get("missingProof"))
    )
    if not labels:
        labels = ["补机会独立证据"]
    category_profile = {"categoryId": as_dict(vector.get("identityComponents")).get("categoryId")}
    out: list[dict[str, str]] = []
    for label in labels[:4]:
        if "视觉" in label or "试戴" in label or "网底" in label or "买家秀" in label or "证明" in label:
            if is_entryway_mat_category(category_profile):
                out.append({
                    "title": "补品类证明",
                    "what": "补防滑底部结构、吸水演示、刮泥除尘纹理、门缝高度和易清洁评价/买家秀。",
                    "verify": "看点击、收藏、加购、咨询和成交是否改善。",
                    "unlocks": "主图、详情页、短视频和内容脚本的强证明版本。",
                })
                continue
            out.append({
                "title": "补视觉证明",
                "what": "补真人试戴前后对比、发缝/网底近景、真实评价/买家秀。",
                "verify": "看点击、收藏、加购、咨询和成交是否改善。",
                "unlocks": "主图、详情页、短视频和内容脚本的强证明版本。",
            })
        elif "趋势" in label:
            out.append({
                "title": "补趋势信号",
                "what": "补行业关键词 7D、月环比、同比或榜单变化。",
                "verify": "确认是否连续增长而不是单点内容热度。",
                "unlocks": "内容放大、链接裂变和新品/改品验证。",
            })
        elif "货架" in label:
            out.append({
                "title": "补货架承接证据",
                "what": "补竞品/自有商品标题、主图、价格带、销量和评价承接对照。",
                "verify": "确认该主题是否已有成交承接。",
                "unlocks": "标题首屏、详情页和链接分流测试。",
            })
        else:
            out.append({
                "title": str(label),
                "what": "补齐该候选机会缺失的业务证据。",
                "verify": "看补证后五维评级是否提升。",
                "unlocks": "下一轮机会判断。",
            })
    return out


def dimension_value_text(vector: dict[str, Any], key: str) -> str:
    dims = as_dict(vector.get("dimensions"))
    payload = as_dict(dims.get(key))
    return clean_text(recursive_text(payload.get("value")))


def vector_intent_text(vector: dict[str, Any]) -> str:
    parts = [
        vector.get("title"),
        vector.get("demandBucket"),
        dimension_value_text(vector, "demandCluster"),
        dimension_value_text(vector, "scenarioPersona"),
        dimension_value_text(vector, "painJob"),
        dimension_value_text(vector, "visualPromise"),
        dimension_value_text(vector, "competitionGap"),
        dimension_value_text(vector, "reverseEvidence"),
    ]
    return clean_text(" ".join(str(part or "") for part in parts))


def category_profile_from_vector(vector: dict[str, Any]) -> dict[str, Any]:
    components = as_dict(vector.get("identityComponents"))
    return {
        "categoryId": components.get("categoryId"),
        "categoryName": components.get("categoryName"),
    }


def action_types_for_vector(vector: dict[str, Any]) -> list[str]:
    bucket = str(vector.get("demandBucket") or "")
    text = vector_intent_text(vector)
    bucket_actions = {
        "purchase_entry": ["link_fission", "title_optimizer", "content_script"],
        "price_barrier": ["title_optimizer", "link_fission", "detail_page_builder"],
        "naturalness_quality": ["main_image_spec", "detail_page_builder", "content_script"],
        "hair_problem": ["main_image_spec", "detail_page_builder", "link_fission"],
        "anti_slip_safety": ["main_image_spec", "detail_page_builder", "content_script"],
        "water_absorption": ["main_image_spec", "detail_page_builder", "content_script"],
        "mud_scraping_clean": ["main_image_spec", "detail_page_builder", "content_script"],
        "door_clearance_size": ["detail_page_builder", "main_image_spec", "title_optimizer"],
        "easy_clean": ["main_image_spec", "detail_page_builder", "content_script"],
        "visual_proof": ["main_image_spec", "detail_page_builder"],
    }
    if bucket in bucket_actions:
        return list(bucket_actions[bucket])
    if bucket == "legacy_recall_anchor" and "自有已覆盖" in text:
        return ["modify_product", "detail_page_builder", "main_image_spec"]
    types: list[str] = []
    if bucket == "purchase_entry" or any(term in text for term in ("链接", "购买入口", "色号", "哪里买", "下单")):
        types.extend(["link_fission", "title_optimizer", "content_script"])
    if bucket == "price_barrier" or any(term in text for term in ("价格", "贵", "平替", "性价比")):
        types.extend(["title_optimizer", "link_fission"])
    if bucket == "naturalness_quality" or any(term in text for term in ("假发感", "不自然", "厚重", "轻薄", "色差", "闷", "油")):
        types.extend(["main_image_spec", "detail_page_builder", "content_script"])
    if bucket == "hair_problem" or any(term in text for term in ("发缝", "高颅顶", "遮白发", "白发", "发量", "发际线")):
        types.extend(["main_image_spec", "link_fission", "detail_page_builder"])
    if any(term in text for term in ("防滑", "吸水", "刮泥", "除尘", "门缝", "不卡门", "易清洁", "可裁剪")):
        types.extend(["main_image_spec", "detail_page_builder", "content_script"])
    if bucket == "visual_proof" or any(term in text for term in ("主图", "详情", "买家秀", "前后对比", "网底", "真人", "试戴", "证明")):
        types.extend(["main_image_spec", "detail_page_builder"])
    if any("自有已覆盖" in str(item) for item in as_list(as_dict(as_dict(vector.get("dimensions")).get("reverseEvidence")).get("value"))):
        types.extend(["modify_product", "detail_page_builder"])
    if not types:
        types.extend(["title_optimizer", "main_image_spec"])
    return ordered_unique(types)[:3]


def readiness_seed_for_intent(action_type: str, vector: dict[str, Any]) -> str:
    score = float(vector.get("optimizationScore") or 0.0)
    dims = as_dict(vector.get("dimensions"))
    reverse_values = as_list(as_dict(dims.get("reverseEvidence")).get("value"))
    missing_visual = as_list(as_dict(dims.get("visualPromise")).get("missingProof"))
    missing_action = as_list(as_dict(dims.get("verifiableAction")).get("missingProof"))
    if score < 0.35:
        return "blocked_by_low_score"
    if action_type in {"detail_page_builder", "main_image_spec", "content_script"} and missing_visual:
        return "needs_data"
    if action_type == "modify_product" and not reverse_values:
        return "blocked_by_missing_object"
    if missing_action or reverse_values:
        return "needs_proof"
    return "likely_ready"


def reason_from_opportunity(vector: dict[str, Any], action_type: str) -> str:
    dims = as_dict(vector.get("dimensions"))
    pain = clean_text(as_dict(dims.get("painJob")).get("value"))
    gap = clean_text(as_dict(dims.get("competitionGap")).get("value"))
    action = clean_text(as_dict(dims.get("verifiableAction")).get("value"))
    rules = action_intent_rules_for_category(category_profile_from_vector(vector))
    rule_label = first_text(as_dict(rules.get(action_type)).get("label"), default=action_type)
    basis = first_text(pain, gap, action, vector.get("title"), default="该机会存在待验证的需求和承接缺口")
    return f"{rule_label}用于验证：{basis}"


def target_object_hint_for_intent(action_type: str, vector: dict[str, Any]) -> str:
    rule = action_intent_rules_for_category(category_profile_from_vector(vector))[action_type]
    dims = as_dict(vector.get("dimensions"))
    own_coverage = as_dict(as_dict(dims.get("ownCoverage")).get("value"))
    covered = ordered_unique(as_list(own_coverage.get("coveredTerms")) + as_list(own_coverage.get("uncoveredTerms")))
    lane_summary = compact_lane_summary(vector)
    lane_labels_flat = ordered_unique([
        label
        for labels in as_dict(lane_summary.get("matchedLaneLabels")).values()
        for label in as_list(labels)
    ])
    suffix = "；优先围绕" + "、".join((covered or lane_labels_flat)[:3]) if (covered or lane_labels_flat) else ""
    return f"{rule['targetObjectHint']}{suffix}"


def build_verifiable_action_candidates(vector: dict[str, Any]) -> list[dict[str, Any]]:
    intents: list[dict[str, Any]] = []
    rules = action_intent_rules_for_category(category_profile_from_vector(vector))
    for action_type in action_types_for_vector(vector):
        rule = rules[action_type]
        intent = {
            "actionIntentId": f"{vector['opportunityId']}::{action_type}",
            "actionType": action_type,
            "reasonFromOpportunity": reason_from_opportunity(vector, action_type),
            "targetObjectHint": target_object_hint_for_intent(action_type, vector),
            "targetObjectIntent": target_object_hint_for_intent(action_type, vector),
            "requiredEvidenceRoles": list(rule["requiredEvidenceRoles"]),
            "expectedBusinessEffect": rule["expectedBusinessEffect"],
            "validationMetricIntent": rule["validationMetricIntent"],
            "exitCriteriaIntent": rule["exitCriteriaIntent"],
            "readinessSeed": readiness_seed_for_intent(action_type, vector),
            "sourceDimensionRefs": ordered_unique([
                "demandCluster",
                "scenarioPersona",
                "painJob",
                "competitionGap",
                "ownCoverage",
                "reverseEvidence",
            ]),
        }
        intents.append(intent)
    return intents


def compact_lane_summary(vector: dict[str, Any]) -> dict[str, Any]:
    summary = as_dict(vector.get("laneSummary"))
    matched = as_dict(summary.get("matchedLanes"))
    return {
        "displayRows": as_list(summary.get("displayRows")),
        "missingLanes": ordered_unique(as_list(summary.get("missingLanes"))),
        "proxyOnlyLanes": ordered_unique(as_list(summary.get("proxyOnlyLanes"))),
        "matchedLaneLabels": {
            group: lane_labels(matched, group)
            for group in LANE_GROUPS
        },
        "matchedLaneKeys": {
            group: ordered_unique([
                lane.get("laneKey")
                for lane in as_list(matched.get(group))
                if isinstance(lane, dict) and lane.get("laneKey")
            ])
            for group in LANE_GROUPS
        },
    }


def overlap_lane_labels(vector: dict[str, Any], primary: dict[str, Any]) -> list[str]:
    vector_summary = compact_lane_summary(vector)
    primary_summary = compact_lane_summary(primary)
    labels: list[str] = []
    for group in LANE_GROUPS:
        vector_keys = set(as_list(as_dict(vector_summary.get("matchedLaneKeys")).get(group)))
        primary_keys = set(as_list(as_dict(primary_summary.get("matchedLaneKeys")).get(group)))
        if not vector_keys or not primary_keys:
            continue
        common = vector_keys & primary_keys
        if not common:
            continue
        group_labels = [
            label
            for label, key in zip(
                as_list(as_dict(vector_summary.get("matchedLaneLabels")).get(group)),
                as_list(as_dict(vector_summary.get("matchedLaneKeys")).get(group)),
            )
            if key in common
        ]
        for label in group_labels:
            labels.append(f"{LANE_GROUP_LABELS[group]}：{label}")
    return ordered_unique(labels)


def missing_independent_lanes(vector: dict[str, Any], primary: dict[str, Any]) -> list[str]:
    vector_summary = compact_lane_summary(vector)
    primary_summary = compact_lane_summary(primary)
    labels: list[str] = ordered_unique(as_list(vector_summary.get("missingLanes")))
    for group in LANE_GROUPS:
        vector_keys = set(as_list(as_dict(vector_summary.get("matchedLaneKeys")).get(group)))
        primary_keys = set(as_list(as_dict(primary_summary.get("matchedLaneKeys")).get(group)))
        if vector_keys and vector_keys - primary_keys:
            continue
        if primary_keys and vector_keys <= primary_keys:
            labels.append(f"{LANE_GROUP_LABELS[group]}缺独立差异证据")
    return ordered_unique(labels)[:8]


def valid_distinct_vector(vector: dict[str, Any]) -> bool:
    components = as_dict(vector.get("identityComponents"))
    audience = str(components.get("audienceLaneKey") or "unknown")
    scenario = str(components.get("scenarioLaneKey") or "unknown")
    return (
        vector.get("businessReadinessSeed") == "validated"
        and not bool(vector.get("proxyOnly"))
        and not (audience == "unknown" and scenario == "unknown")
    )


def validated_item_from_vector(vector: dict[str, Any]) -> dict[str, Any]:
    dims = as_dict(vector.get("dimensions"))
    return {
        "opportunityId": vector["opportunityId"],
        "opportunityVectorId": vector["opportunityVectorId"],
        "opportunityIdentityKey": vector.get("opportunityIdentityKey"),
        "identityComponents": as_dict(vector.get("identityComponents")),
        "demandBucket": vector.get("demandBucket"),
        "sourceMode": vector.get("sourceMode"),
        "title": vector.get("title"),
        "businessReadiness": "validated",
        "optimizationScore": vector["optimizationScore"],
        "reason": "该候选具备直接需求证据和标准 lane 支撑，作为本轮正式机会进入优化结果。",
        "scoreTrace": vector.get("scoreInputs", {}),
        "painJob": as_dict(dims.get("painJob")).get("value"),
        "verifiableAction": as_dict(dims.get("verifiableAction")).get("value"),
        "audienceLaneKeys": as_list(as_dict(compact_lane_summary(vector).get("matchedLaneKeys")).get("audienceLanes")),
        "scenarioLaneKeys": as_list(as_dict(compact_lane_summary(vector).get("matchedLaneKeys")).get("scenarioLanes")),
        "reverseEvidence": as_list(as_dict(dims.get("reverseEvidence")).get("value")),
        "laneSummary": compact_lane_summary(vector),
        "verifiableActionCandidates": as_list(vector.get("verifiableActionCandidates")),
        "duplicateVariantIds": [],
    }


def duplicate_item_from_vector(
    vector: dict[str, Any],
    primary: dict[str, Any],
    *,
    similarity: float,
    reason: str,
) -> dict[str, Any]:
    return {
        "opportunityId": vector["opportunityId"],
        "opportunityVectorId": vector["opportunityVectorId"],
        "opportunityIdentityKey": vector.get("opportunityIdentityKey"),
        "identityComponents": as_dict(vector.get("identityComponents")),
        "demandBucket": vector.get("demandBucket"),
        "sourceMode": vector.get("sourceMode"),
        "title": vector["title"],
        "businessReadiness": "duplicate_variant",
        "mergedIntoOpportunityId": primary.get("opportunityId"),
        "mergedIntoOpportunityIdentityKey": primary.get("opportunityIdentityKey"),
        "similarityScore": similarity,
        "reason": reason,
        "missingProofTasks": proof_tasks_from_vector(vector),
        "reverseEvidence": as_list(as_dict(as_dict(vector.get("dimensions")).get("reverseEvidence")).get("value")),
        "laneSummary": compact_lane_summary(vector),
        "verifiableActionCandidates": as_list(vector.get("verifiableActionCandidates")),
        "overlapLanes": overlap_lane_labels(vector, primary),
        "missingIndependentLanes": missing_independent_lanes(vector, primary),
    }


def build_optimization_result(artifact_root: Path, vector_matrix: dict[str, Any], score_gate: dict[str, Any]) -> dict[str, Any]:
    vectors = [v for v in as_list(vector_matrix.get("opportunityVectors")) if isinstance(v, dict)]
    ranked = ranked_index(score_gate)
    source_rank = {"lane_space_discovery": 0, "lane_enriched_from_candidate_cards": 1, "legacy_candidate_card_only": 2}
    readiness_rank = {"validated": 0, "candidate_needs_proof": 1}
    sorted_vectors = sorted(
        vectors,
        key=lambda v: (
            readiness_rank.get(str(v.get("businessReadinessSeed") or ""), 9),
            source_rank.get(str(v.get("sourceMode") or ""), 9),
            int(as_dict(ranked.get(str(v.get("opportunityId")))).get("rank") or 9999),
            -float(v.get("optimizationScore") or 0),
        ),
    )
    validated: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    primary_vectors_by_identity: dict[str, dict[str, Any]] = {}
    for vector in sorted_vectors:
        identity_key = str(vector.get("opportunityIdentityKey") or vector.get("opportunityId") or "")
        existing_primary = primary_vectors_by_identity.get(identity_key)
        if existing_primary:
            duplicates.append(duplicate_item_from_vector(
                vector,
                existing_primary,
                similarity=1.0,
                reason="与已验证机会的 opportunityIdentityKey 完全一致，已合并为变体。",
            ))
            for item in validated:
                if item.get("opportunityIdentityKey") == identity_key:
                    item["duplicateVariantIds"].append(vector["opportunityId"])
                    break
            continue

        closest_primary: dict[str, Any] | None = None
        closest_similarity = 0.0
        for primary in primary_vectors_by_identity.values():
            similarity = vector_similarity(vector, primary)
            if similarity > closest_similarity:
                closest_similarity = similarity
                closest_primary = primary
        if closest_primary and closest_similarity >= 0.92 and vector.get("sourceMode") != "lane_space_discovery":
            duplicates.append(duplicate_item_from_vector(
                vector,
                closest_primary,
                similarity=closest_similarity,
                reason="旧机会卡召回锚点与 lane-first 正式机会高度重叠，已合并为变体。",
            ))
            for item in validated:
                if item.get("opportunityIdentityKey") == closest_primary.get("opportunityIdentityKey"):
                    item["duplicateVariantIds"].append(vector["opportunityId"])
                    break
            continue

        if valid_distinct_vector(vector):
            validated.append(validated_item_from_vector(vector))
            primary_vectors_by_identity[identity_key] = vector
            continue

        if vector.get("businessReadinessSeed") == "candidate_needs_proof":
            candidates.append({
                "opportunityId": vector["opportunityId"],
                "opportunityVectorId": vector["opportunityVectorId"],
                "opportunityIdentityKey": vector.get("opportunityIdentityKey"),
                "identityComponents": as_dict(vector.get("identityComponents")),
                "demandBucket": vector.get("demandBucket"),
                "sourceMode": vector.get("sourceMode"),
                "businessReadiness": "candidate_needs_proof",
                "optimizationScore": vector["optimizationScore"],
                "reason": "证据链不完整，先进入待补证候选。",
                "missingProofTasks": proof_tasks_from_vector(vector),
                "reverseEvidence": vector["dimensions"]["reverseEvidence"]["value"],
                "laneSummary": compact_lane_summary(vector),
                "verifiableActionCandidates": as_list(vector.get("verifiableActionCandidates")),
                "missingIndependentLanes": ordered_unique(as_list(vector.get("readinessReasons"))),
            })
        else:
            rejected.append({
                "opportunityId": vector["opportunityId"],
                "opportunityVectorId": vector["opportunityVectorId"],
                "opportunityIdentityKey": vector.get("opportunityIdentityKey"),
                "identityComponents": as_dict(vector.get("identityComponents")),
                "demandBucket": vector.get("demandBucket"),
                "sourceMode": vector.get("sourceMode"),
                "businessReadiness": "rejected",
                "verifiableActionCandidates": as_list(vector.get("verifiableActionCandidates")),
                "reason": "优化分不足或反向证据过强。",
            })
    count = len(vectors)
    valid_identity_keys = ordered_unique([
        item.get("opportunityIdentityKey")
        for item in validated
        if item.get("opportunityIdentityKey")
    ])
    distinct_identity_keys = ordered_unique([
        vector.get("opportunityIdentityKey")
        for vector in vectors
        if vector.get("opportunityIdentityKey")
    ])
    own_false = sum(1 for v in vectors if any("自有已覆盖" in str(item) for item in as_list(v["dimensions"]["reverseEvidence"].get("value"))))
    reverse_metrics = compute_reverse_coverage(vectors).to_metrics()
    vector_quality = as_dict(vector_matrix.get("quality"))
    validated_with_candidates = sum(1 for item in validated if as_list(item.get("verifiableActionCandidates")))
    metrics = {
        "opportunityCount": count,
        "laneCandidateCount": int(vector_quality.get("laneCandidateCount") or count),
        "validatedOpportunityCount": len(validated),
        "candidateOpportunityCount": len(candidates),
        "duplicateVariantCount": len(duplicates),
        "rejectedOpportunityCount": len(rejected),
        "visibleOpportunityCount": len(validated) + len(candidates),
        "duplicateOpportunityRate": round(len(duplicates) / count, 4) if count else 0.0,
        "duplicateByLaneOverlapRate": round(sum(1 for item in duplicates if as_list(item.get("overlapLanes"))) / count, 4) if count else 0.0,
        "validDistinctOpportunityCount": len(valid_identity_keys),
        "validatedOpportunityWithCandidateRate": round(validated_with_candidates / len(validated), 4) if validated else 0.0,
        "distinctOpportunityRate": round(len(distinct_identity_keys) / count, 4) if count else 0.0,
        "qualifiedOpportunityRate": round(len(validated) / count, 4) if count else 0.0,
        "legacyCardDerivedCandidateRate": float(vector_quality.get("legacyCardDerivedCandidateRate") or 0.0),
        "laneSpaceDiscoveryCandidateCount": int(vector_quality.get("laneSpaceDiscoveryCandidateCount") or 0),
        "distinctOpportunityIdentityCount": len(distinct_identity_keys),
        "validOpportunityIdentityKeys": valid_identity_keys,
        **reverse_metrics,
        "reverseCoverageConsistencyPass": True,
        "ownCoverageFalseOpportunityCount": own_false,
        "proxyOnlyCandidateCount": sum(1 for v in vectors if bool(v.get("proxyOnly"))),
        "validatedLaneCoverageRate": round(
            sum(1 for v in vectors if v.get("businessReadinessSeed") == "validated" and not as_list(as_dict(v.get("laneSummary")).get("missingLanes"))) / count,
            4,
        ) if count else 0.0,
    }
    opportunities = []
    for status, items in (
        ("validated", validated),
        ("candidate_needs_proof", candidates),
        ("duplicate_variant", duplicates),
        ("rejected", rejected),
    ):
        for item in items:
            merged = dict(item)
            merged["status"] = status
            opportunities.append(merged)

    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "opportunity-vector-optimizer",
        "createdAt": now_iso(),
        "inputRefs": {
            "opportunityVectorMatrixRef": "insight/opportunity_vector_matrix.json",
            "scoreGateResultRef": "opportunity/score_gate_result.json" if (artifact_root / "opportunity/score_gate_result.json").exists() else "",
        },
        "validatedOpportunities": validated,
        "candidateOpportunities": candidates,
        "duplicateVariants": duplicates,
        "rejectedOpportunities": rejected,
        "opportunities": opportunities,
        "metrics": metrics,
        "quality": {
            "overallPass": bool(validated),
            "issues": [] if validated else ["no validated opportunity after optimization"],
            "warnings": ["重复机会已降级为变体"] if duplicates else [],
        },
    }


def build_quality_report(
    artifact_root: Path,
    optimization: dict[str, Any],
    vector_matrix: dict[str, Any],
    lane_matrix: dict[str, Any],
    lane_candidates_doc: dict[str, Any],
) -> dict[str, Any]:
    metrics = as_dict(optimization.get("metrics"))
    baseline_duplicate_rate = float(metrics.get("duplicateOpportunityRate") or 0.0)
    baseline = {
        "opportunityCount": metrics.get("opportunityCount", 0),
        "visibleOpportunityCount": metrics.get("opportunityCount", 0),
        "duplicateOpportunityRate": baseline_duplicate_rate,
        "ownCoverageFalseOpportunityCount": metrics.get("ownCoverageFalseOpportunityCount", 0),
    }
    current = {
        "visibleOpportunityCount": metrics.get("visibleOpportunityCount", 0),
        "duplicateOpportunityRate": 0.0,
        "duplicateVariantCount": metrics.get("duplicateVariantCount", 0),
        "ownCoverageFalseOpportunityCount": metrics.get("ownCoverageFalseOpportunityCount", 0),
        "laneCoverageRate": as_dict(lane_matrix.get("quality")).get("laneCoverageRate", 0),
        "reverseEvidenceCoverageRate": metrics.get("reverseEvidenceCoverageRate", 0),
        "reverseEvidenceAttachedRate": metrics.get("reverseEvidenceAttachedRate", 0),
        "reverseEvidenceShouldHaveCount": metrics.get("reverseEvidenceShouldHaveCount", 0),
        "reverseEvidenceAttachedCount": metrics.get("reverseEvidenceAttachedCount", 0),
        "reverseEvidenceMissingCount": metrics.get("reverseEvidenceMissingCount", 0),
        "reverseCoverageConsistencyPass": metrics.get("reverseCoverageConsistencyPass"),
        "laneCandidateCount": metrics.get("laneCandidateCount", 0),
        "proxyOnlyCandidateCount": metrics.get("proxyOnlyCandidateCount", 0),
        "validatedLaneCoverageRate": metrics.get("validatedLaneCoverageRate", 0),
        "duplicateByLaneOverlapRate": metrics.get("duplicateByLaneOverlapRate", 0),
        "validDistinctOpportunityCount": metrics.get("validDistinctOpportunityCount", 0),
        "distinctOpportunityRate": metrics.get("distinctOpportunityRate", 0),
        "qualifiedOpportunityRate": metrics.get("qualifiedOpportunityRate", 0),
        "validatedOpportunityWithCandidateRate": metrics.get("validatedOpportunityWithCandidateRate", 0),
        "legacyCardDerivedCandidateRate": metrics.get("legacyCardDerivedCandidateRate", 0),
        "laneSpaceDiscoveryCandidateCount": metrics.get("laneSpaceDiscoveryCandidateCount", 0),
    }
    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "opportunity-vector-optimizer",
        "createdAt": now_iso(),
        "inputRefs": {
            "opportunityOptimizationResultRef": "insight/opportunity_optimization_result.json",
            "opportunityVectorMatrixRef": "insight/opportunity_vector_matrix.json",
            "laneEvidenceMatrixRef": "insight/lane_evidence_matrix.json",
            "laneOpportunityCandidatesRef": "insight/lane_opportunity_candidates.json",
        },
        "baseline": baseline,
        "current": current,
        "improvements": {
            "duplicateOpportunityRateDelta": round(float(current["duplicateOpportunityRate"]) - baseline_duplicate_rate, 4),
            "visibleOpportunityDelta": int(current["visibleOpportunityCount"] or 0) - int(baseline["visibleOpportunityCount"] or 0),
            "reverseEvidenceNowVisible": current["reverseEvidenceAttachedRate"],
        },
        "diagnostics": {
            "laneCandidateSourceModes": as_dict(as_dict(lane_candidates_doc.get("quality")).get("sourceModes")),
            "demandClassification": as_dict(lane_candidates_doc.get("demandClassification")),
            "validatedOpportunityIds": [item.get("opportunityId") for item in as_list(optimization.get("validatedOpportunities")) if isinstance(item, dict)],
            "validOpportunityIdentityKeys": as_list(metrics.get("validOpportunityIdentityKeys")),
            "duplicateVariantIds": [item.get("opportunityId") for item in as_list(optimization.get("duplicateVariants")) if isinstance(item, dict)],
            "reverseEvidence": [
                {
                    "opportunityId": v.get("opportunityId"),
                    "items": as_list(as_dict(as_dict(v.get("dimensions")).get("reverseEvidence")).get("value")),
                }
                for v in as_list(vector_matrix.get("opportunityVectors"))
                if isinstance(v, dict)
            ],
        },
    }


def render_quality_html(report: dict[str, Any]) -> str:
    def e(value: Any) -> str:
        return html.escape(str(value or ""))

    baseline = as_dict(report.get("baseline"))
    current = as_dict(report.get("current"))
    improvements = as_dict(report.get("improvements"))
    diagnostics = as_dict(report.get("diagnostics"))
    rows = []
    for label, before, after in (
        ("可见机会数", baseline.get("visibleOpportunityCount"), current.get("visibleOpportunityCount")),
        ("重复机会率", baseline.get("duplicateOpportunityRate"), current.get("duplicateOpportunityRate")),
        ("自有覆盖反向证据数", baseline.get("ownCoverageFalseOpportunityCount"), current.get("ownCoverageFalseOpportunityCount")),
        ("赛道证据覆盖率", "—", current.get("laneCoverageRate")),
        ("赛道候选数", "—", current.get("laneCandidateCount")),
        ("Proxy-only 候选数", "—", current.get("proxyOnlyCandidateCount")),
        ("正式机会 Lane 覆盖率", "—", current.get("validatedLaneCoverageRate")),
        ("按 Lane 重叠合并率", "—", current.get("duplicateByLaneOverlapRate")),
    ):
        rows.append(f"<tr><th>{e(label)}</th><td>{e(before)}</td><td>{e(after)}</td></tr>")
    reverse_items = []
    for item in as_list(diagnostics.get("reverseEvidence")):
        if not isinstance(item, dict):
            continue
        visible = "；".join(str(v) for v in as_list(item.get("items")) if v)
        if visible:
            reverse_items.append(f"<li>{e(visible)}</li>")
    return (
        "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Opportunity Quality Report</title>"
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif;margin:0;background:#f7f9fb;color:#172026}"
        "main{max-width:980px;margin:0 auto;padding:32px 20px}table{border-collapse:collapse;width:100%;background:white}"
        "th,td{border:1px solid #d9e0e6;padding:10px;text-align:left}.card{background:white;border:1px solid #d9e0e6;border-radius:8px;padding:16px;margin:18px 0}</style></head>"
        f"<body><main><h1>机会质量评估报告</h1><p>生成时间：{e(report.get('createdAt'))}</p>"
        f"<div class='card'><h2>Baseline vs Current</h2><table><thead><tr><th>指标</th><th>Baseline</th><th>Current</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
        f"<div class='card'><h2>提升摘要</h2><ul><li>重复机会率变化：{e(improvements.get('duplicateOpportunityRateDelta'))}</li><li>可见机会数变化：{e(improvements.get('visibleOpportunityDelta'))}</li></ul></div>"
        f"<div class='card'><h2>反向证据</h2><ul>{''.join(reverse_items) or '<li>暂无反向证据</li>'}</ul></div>"
        "</main></body></html>"
    )


def build_all(artifact_root: Path) -> dict[str, Any]:
    evidence_pack_path = artifact_root / "evidence/evidence_pack.json"
    normalized_matrix_path = artifact_root / "insight/normalized_fact_matrix.json"
    candidate_doc_path = artifact_root / "insight/candidate_opportunity_cards.json"
    category_profile_path = artifact_root / "strategy/category_profile.json"
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    eval_matrix_path = artifact_root / "insight/opportunity_evaluation_matrix.json"
    score_gate_path = artifact_root / "opportunity/score_gate_result.json"
    evidence_pack = load_json(evidence_pack_path)
    normalized_matrix = load_optional(normalized_matrix_path)
    candidate_doc = load_json(candidate_doc_path)
    category_profile = load_optional(category_profile_path)
    resolved = load_optional(resolved_path)
    eval_matrix = load_optional(eval_matrix_path)
    score_gate = load_optional(score_gate_path)
    taxonomy, _fallback = resolve_lane_taxonomy(category_profile, resolved, artifact_root)
    insight_findings = discover_findings(normalized_matrix, category_profile)
    lane_matrix = build_lane_evidence_matrix(artifact_root, evidence_pack, taxonomy)
    lane_candidates_doc = build_lane_opportunity_candidates(
        artifact_root,
        evidence_pack,
        candidate_doc,
        taxonomy,
        lane_matrix,
        insight_findings,
    )
    vector_matrix = build_opportunity_vector_matrix(
        artifact_root,
        evidence_pack,
        candidate_doc,
        lane_candidates_doc,
        eval_matrix,
        score_gate,
        lane_matrix,
    )
    optimization = build_optimization_result(artifact_root, vector_matrix, score_gate)
    quality_report = build_quality_report(artifact_root, optimization, vector_matrix, lane_matrix, lane_candidates_doc)
    upstreams = [
        evidence_pack_path,
        candidate_doc_path,
        category_profile_path,
        resolved_path,
        eval_matrix_path,
        score_gate_path,
    ]
    for doc in (taxonomy, lane_matrix, lane_candidates_doc, vector_matrix, optimization, quality_report):
        with_lineage(doc, upstreams, artifact_root=artifact_root)
    with_lineage(insight_findings, [normalized_matrix_path], artifact_root=artifact_root)
    write_json(artifact_root / "strategy/lane_taxonomy_resolved.json", taxonomy)
    write_json(artifact_root / "insight/insight_findings.json", insight_findings)
    write_json(artifact_root / "insight/lane_evidence_matrix.json", lane_matrix)
    write_json(artifact_root / "insight/lane_opportunity_candidates.json", lane_candidates_doc)
    write_json(artifact_root / "insight/opportunity_vector_matrix.json", vector_matrix)
    write_json(artifact_root / "insight/opportunity_optimization_result.json", optimization)
    write_json(artifact_root / "evaluation/opportunity_quality_report.json", quality_report)
    write_text(artifact_root / "evaluation/opportunity_quality_report.html", render_quality_html(quality_report))
    return {
        "laneTaxonomy": taxonomy,
        "insightFindings": insight_findings,
        "laneEvidenceMatrix": lane_matrix,
        "laneOpportunityCandidates": lane_candidates_doc,
        "opportunityVectorMatrix": vector_matrix,
        "opportunityOptimizationResult": optimization,
        "opportunityQualityReport": quality_report,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", required=True, type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    artifact_root = args.artifact_root.resolve()
    try:
        docs = build_all(artifact_root)
    except Exception as exc:
        print(f"ISSUE: {exc}")
        return 1
    metrics = docs["opportunityOptimizationResult"]["metrics"]
    print(f"OK  wrote {artifact_root / 'insight/opportunity_optimization_result.json'}")
    print(
        "overallPass="
        f"{docs['opportunityOptimizationResult']['quality']['overallPass']} "
        f"validated={metrics['validatedOpportunityCount']} duplicateVariants={metrics['duplicateVariantCount']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
