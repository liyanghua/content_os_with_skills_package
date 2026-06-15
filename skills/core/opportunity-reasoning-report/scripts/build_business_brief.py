#!/usr/bin/env python3
"""Build the standalone business-facing opportunity brief.

This renderer consumes structured artifacts only. It does not parse the
engineering HTML reports and it does not change score/gate/action semantics.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0.0"
MIN_VISIBLE_OPPORTUNITY_SCORE = 70
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
CONTENT_OS_ROOT = SKILL_DIR.parents[2]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage

DEFAULT_LABEL_MAP = SKILL_DIR / "business_label_map.json"
DEFAULT_GAP_LABELS = CONTENT_OS_ROOT / "skills/shared/gap_type_labels.json"

SCORE_ORDER = {"high": 0, "medium": 1, "low": 2}
SCORE_DIMENSION_LABELS = {
    "demandStrength": "需求强度",
    "trendStrength": "趋势确定性",
    "contentPotential": "内容潜力",
    "shelfFit": "货架承接",
    "competitionGap": "竞争差异",
    "visualConsistency": "视觉一致性",
    "dataQuality": "数据质量",
    "executionFeasibility": "执行可行性",
}
OPTIMIZER_SCORE_LABELS = {
    "demand": "需求",
    "trend": "趋势",
    "keywordProxy": "关键词代理",
    "competitionGap": "竞争空白",
    "ownDifferentiationUpside": "我方差异化上升空间",
    "actionFeasibility": "动作可行性",
    "reverseEvidencePenalty": "反向证据惩罚",
}
OPPORTUNITY_DETAIL_SECTION_TITLES = {"一句话决策", "5 维业务进度", "补证待办"}
ACTION_DETAIL_SECTION_EXCLUDE_TITLES = {"核心判断", "代表事实"}
SYNC_PROOF_STATUS = "可先启动（需同步补证）"
PROOF_FIRST_STATUS = "需先补证据"
OPPORTUNITY_FRAMEWORK_LABELS = (
    "痛点陈述",
    "需求证据",
    "趋势信号",
    "竞争空白",
    "我方承接现状",
    "优化后承接",
    "先验证什么",
)
LINK_DIMENSION_LABELS = {
    "dim_keyword": "词",
    "keyword": "词",
    "dim_price": "价",
    "price": "价",
    "dim_image": "图",
    "image": "图",
    "dim_audience": "人",
    "audience": "人",
    "dim_scene": "场",
    "scene": "场",
    "dim_selling_point": "性",
    "selling_point": "性",
}
LINK_DIMENSION_DEFAULTS = ["词", "价", "图", "人", "场", "性"]
VISUAL_PROOF_TASKS = [
    "真人试戴前后对比",
    "发缝/网底近景",
    "厚薄/透气孔近景",
    "发色匹配和自然过渡",
    "真实评价/买家秀",
    "购买顾虑回答",
]
VISIBLE_ACTION_READINESS = {"action_ready", "proof_ready"}
LEGACY_ACTION_READINESS = "legacy_no_action_quality_match"
ACTION_READINESS_LABELS = {
    "action_ready": "可立即行动",
    "proof_ready": "可先验证",
    "data_needed": "需补数据",
    "blocked": "暂不行动",
    LEGACY_ACTION_READINESS: "旧链路动作卡（待 P2 评估同构）",
}
ACTION_SKILL_TO_TYPE = {
    "title-optimizer": "title_optimizer",
    "main-image-spec": "main_image_spec",
    "detail-page-builder": "detail_page_builder",
    "content-script": "content_script",
    "link-fission-planner": "link_fission",
    "new-product-validation": "modify_product",
}
ACTION_TYPE_TITLES = {
    "title_optimizer": "动作卡：标题与首屏表达优化",
    "main_image_spec": "动作卡：补视觉证明素材",
    "detail_page_builder": "动作卡：货架详情页证明顺序",
    "content_script": "动作卡：内容种草脚本",
    "link_fission": "动作卡：链接分流测试",
    "new_product_validation": "动作卡：新品/改品验证",
    "modify_product": "动作卡：新品/改品验证",
}
VISIBLE_FORBIDDEN_RE = re.compile(
    r"handoffId|gapId|sourceRef|scenarioRef|signalIds|scoreBand=|qualityStatus=|"
    r"materialGapRefs|fiveDimensionTrace|hook_|shot_|detail_block_|"
    r"\b(?:ds|vp|ts|sf)_\d+\b|\bdim_[A-Za-z0-9_]+\b|\*\*"
)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_json_if_exists(path: Path) -> Any:
    return load_json(path) if path.exists() else {}


def file_is_current(output_path: Path, dependency_paths: list[Path]) -> bool:
    if not output_path.exists():
        return False
    output_mtime = output_path.stat().st_mtime
    dependency_mtimes = [
        path.stat().st_mtime
        for path in dependency_paths
        if path.exists()
    ]
    return output_mtime >= max(dependency_mtimes, default=0.0)


def score_gate_references_optimizer(score_gate: dict[str, Any]) -> bool:
    if not isinstance(score_gate, dict):
        return False
    for card in as_list(score_gate.get("rankedOpportunityCards")):
        if not isinstance(card, dict):
            continue
        refs = card.get("traceRefs") if isinstance(card.get("traceRefs"), dict) else {}
        if refs.get("opportunityOptimizationResultRef"):
            return True
    return False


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


def first_text(*values: Any, default: str = "") -> str:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
        if value is not None and not isinstance(value, (dict, list, tuple, set)):
            text = str(value).strip()
            if text:
                return text
    return default


def unique_strings(values: Any) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in as_list(values):
        text = str(value or "").strip()
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return out


def category_keyword_seeds(category_profile: dict[str, Any] | None) -> list[str]:
    profile = category_profile if isinstance(category_profile, dict) else {}
    seeds = unique_strings(profile.get("keywordSeeds"))
    category = profile.get("category") if isinstance(profile.get("category"), dict) else {}
    category_name = first_text(category.get("categoryName"))
    if category_name:
        seeds.insert(0, category_name)
    return unique_strings(seeds)


def category_proof_standards(category_profile: dict[str, Any] | None) -> list[dict[str, Any]]:
    profile = category_profile if isinstance(category_profile, dict) else {}
    return [item for item in as_list(profile.get("proofStandards")) if isinstance(item, dict)]


def category_old_forbidden_terms(category_profile: dict[str, Any] | None) -> list[str]:
    profile = category_profile if isinstance(category_profile, dict) else {}
    boundaries = profile.get("riskBoundaries") if isinstance(profile.get("riskBoundaries"), dict) else {}
    return unique_strings(boundaries.get("oldCategoryForbiddenTerms"))


def category_profile_has_rendering_config(category_profile: dict[str, Any] | None) -> bool:
    return bool(
        category_keyword_seeds(category_profile)
        or category_proof_standards(category_profile)
        or category_old_forbidden_terms(category_profile)
    )


def strip_old_category_terms(text: str, category_profile: dict[str, Any] | None) -> str:
    cleaned = str(text or "")
    for forbidden in category_old_forbidden_terms(category_profile):
        cleaned = cleaned.replace(forbidden, "")
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = cleaned.replace("、、", "、").replace("，、", "，").replace("、，", "，")
    return cleaned.strip(" ，、；;")


def category_visual_proof_tasks(category_profile: dict[str, Any] | None) -> list[str]:
    standards = category_proof_standards(category_profile)
    if not standards:
        return list(VISUAL_PROOF_TASKS)
    tasks: list[str] = []
    for standard in standards:
        label = first_text(standard.get("label"), standard.get("proofKey"))
        if label:
            tasks.append(f"{label}证明")
        tasks.extend(first_text(item) for item in as_list(standard.get("requiredEvidence")))
    return unique_strings([task for task in tasks if task])[:8]


def category_link_terms(category_profile: dict[str, Any] | None) -> dict[str, list[str]]:
    seeds = category_keyword_seeds(category_profile)
    standards = category_proof_standards(category_profile)
    proof_labels = unique_strings([first_text(item.get("label"), item.get("proofKey")) for item in standards])
    proof_evidence = unique_strings([
        evidence
        for item in standards
        for evidence in as_list(item.get("requiredEvidence"))
        if first_text(evidence)
    ])
    keyword_values = seeds[:4] or ["核心关键词", "高意向关键词"]
    image_values = proof_evidence[:3] or category_visual_proof_tasks(category_profile)[:3]
    selling_values = proof_labels[:4] or keyword_values[:4]
    audience_values = ["家用入户/玄关人群", "雨雪泥水清洁人群", "尺寸适配敏感人群"]
    scene_values = ["评论区询问链接", "规格/尺寸咨询", "购买入口"]
    price_values = ["自有低价承接款", "榜单标杆价格款"]
    return {
        "词": keyword_values,
        "价": price_values,
        "图": image_values,
        "人": audience_values,
        "场": scene_values,
        "性": selling_values,
    }


def load_label_map(path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    payload = load_json(path)
    return payload.get("translations") or {}, payload.get("businessPhrases") or {}


def load_gap_labels(path: Path = DEFAULT_GAP_LABELS) -> dict[str, str]:
    payload = load_json_if_exists(path)
    out: dict[str, str] = {}
    for key, value in (payload.get("labels") or {}).items():
        if not isinstance(value, dict):
            continue
        label = first_text(value.get("humanLabel"), value.get("zh"), value.get("label"))
        if label:
            out[str(key)] = label
    return out


def walk_dicts(value: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if isinstance(value, dict):
        out.append(value)
        for child in value.values():
            out.extend(walk_dicts(child))
    elif isinstance(value, list):
        for child in value:
            out.extend(walk_dicts(child))
    return out


def product_image_indexes(artifact_root: Path) -> tuple[dict[str, str], dict[str, str]]:
    by_id: dict[str, str] = {}
    by_title: dict[str, str] = {}
    candidate_paths = [
        artifact_root / "shelf/raw/own_goods.json",
        artifact_root / "shelf/raw/weekly_top_goods.json",
        CONTENT_OS_ROOT / "shelf/raw/own_goods.json",
        CONTENT_OS_ROOT / "shelf/raw/weekly_top_goods.json",
    ]
    seen: set[Path] = set()
    for path in candidate_paths:
        path = path.resolve()
        if path in seen or not path.exists():
            continue
        seen.add(path)
        payload = load_json_if_exists(path)
        for item in walk_dicts(payload):
            image_url = business_clean(first_text(
                item.get("imageUrl"),
                item.get("mainImageUrl"),
                item.get("goods_img"),
                item.get("pic"),
                item.get("image"),
                item.get("url"),
            ))
            if not image_url:
                continue
            for key in ("goodsId", "goods_id", "i_id", "id"):
                value = business_clean(item.get(key))
                if value:
                    by_id.setdefault(value, image_url)
            title = business_clean(first_text(item.get("title"), item.get("goodsName"), item.get("goods_name"), item.get("name")))
            if title:
                by_title.setdefault(title, image_url)
    return by_id, by_title


def tr(translations: dict[str, Any], group: str, key: Any, default: str = "") -> str:
    text = str(key or "")
    mapping = translations.get(group) if isinstance(translations.get(group), dict) else {}
    return str(mapping.get(text) or default or text)


def score_value(ranked_card: dict[str, Any]) -> int | None:
    value = ranked_card.get("clientAdjustedWeightedScore")
    if not isinstance(value, (int, float)):
        value = ranked_card.get("baseWeightedScore")
    if isinstance(value, (int, float)):
        return int(round(float(value) * 100))
    return None


def score_percent(value: Any) -> int | None:
    if isinstance(value, (int, float)):
        return int(round(float(value) * 100))
    return None


def score_display(value: Any) -> str:
    percent = score_percent(value)
    return f"{percent}分" if percent is not None else ""


def visible_in_business_brief(score: Any) -> bool:
    return isinstance(score, int) and score >= MIN_VISIBLE_OPPORTUNITY_SCORE


def apply_visibility_fields(item: dict[str, Any]) -> dict[str, Any]:
    score = item.get("score")
    visible = visible_in_business_brief(score)
    item["visibleInBusinessBrief"] = visible
    if visible:
        item.pop("hiddenReason", None)
    else:
        item["hiddenReason"] = "score_below_threshold"
    return item


def opportunity_group_visible(group: dict[str, Any]) -> bool:
    if group.get("visibleInBusinessBrief") is False:
        return False
    conclusion = group.get("conclusion") if isinstance(group.get("conclusion"), dict) else {}
    if conclusion.get("visibleInBusinessBrief") is False:
        return False
    return True


def business_clean(text: Any) -> str:
    value = str(text or "").strip()
    value = value.replace("**", "")
    value = re.sub(
        r"Own product goods_id=[^。；;\n]*",
        "自有商品存在货架转化弱项：仍需补充退款、评价和购买决策原因，判断优化优先级",
        value,
        flags=re.IGNORECASE,
    )
    value = re.sub(r"\bgoods_id=\d+\b", "自有商品", value, flags=re.IGNORECASE)
    value = value.replace("视觉承诺信号未能绑定到候选机会卡证据链", "缺视觉证明")
    value = value.replace("货架适配信号未能绑定到候选机会卡证据链", "缺货架承接证据")
    value = value.replace("趋势信号未能绑定到候选机会卡证据链", "缺趋势信号")
    value = value.replace("需求信号未能绑定到候选机会卡证据链", "缺需求信号")
    value = value.replace("需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断", "缺需求信号")
    value = re.sub(r"speedType\s*=\s*1\s*商品\s*MoM\s*超过\s*30%", "月环比增速超过30%的商品", value)
    value = re.sub(r"speedType\s*=\s*1\s*商品", "月环比高增商品", value)
    value = value.replace("MoM", "月环比").replace("counter", "反向反馈")
    value = re.sub(r"\b(?:ds|vp|ts|sf|dg|ev)_\d+\b", "相关证据", value)
    value = re.sub(r"\b(?:hook|shot|detail_block)_[A-Za-z0-9_]+\b", "业务素材", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value


def short_phrase(text: str, fallback: str, max_len: int = 16) -> str:
    text = business_clean(text)
    if not text:
        return fallback
    for sep in ("，", "；", "。", ",", ";"):
        if sep in text:
            text = text.split(sep, 1)[0]
            break
    text = text.strip()
    return text[:max_len] if len(text) > max_len else text


def card_by_type(chain: dict[str, Any], card_type: str) -> dict[str, Any]:
    for card in as_list(chain.get("cards")):
        if isinstance(card, dict) and card.get("type") == card_type:
            return card
    return {}


def card_takeaway(card: dict[str, Any]) -> str:
    view = card.get("businessView") if isinstance(card.get("businessView"), dict) else {}
    return business_clean(first_text(view.get("takeaway"), card.get("summary")))


def presentation(chain: dict[str, Any]) -> dict[str, Any]:
    view = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
    return view


def category_label(chain: dict[str, Any]) -> str:
    view = presentation(chain)
    opportunity = view.get("opportunityCard") if isinstance(view.get("opportunityCard"), dict) else {}
    title = first_text(opportunity.get("what"), chain.get("title"), chain.get("summary"))
    base = business_clean(title.split("：", 1)[0]) if "：" in title else short_phrase(title, "本品类", 12)
    provenance = chain.get("themeProvenance") if isinstance(chain.get("themeProvenance"), dict) else {}
    label = str(provenance.get("label") or "").strip()
    if label and label not in base:
        return f"{base}·{label}"
    return base


def business_blob(chain: dict[str, Any]) -> str:
    parts: list[str] = []
    view = presentation(chain)
    for value in (view.get("scenarioCard"), view.get("opportunityCard")):
        if isinstance(value, dict):
            parts.append(json.dumps(value, ensure_ascii=False))
    for card in as_list(chain.get("cards")):
        if isinstance(card, dict):
            bv = card.get("businessView") if isinstance(card.get("businessView"), dict) else {}
            parts.append(json.dumps(bv, ensure_ascii=False))
    return business_clean(" ".join(parts))


def card_business_facts(chain: dict[str, Any], card_type: str) -> list[str]:
    card = card_by_type(chain, card_type)
    view = card.get("businessView") if isinstance(card.get("businessView"), dict) else {}
    return unique_strings([business_clean(item) for item in as_list(view.get("concreteFacts"))])


def first_fact_containing(facts: list[str], *needles: str) -> str:
    for fact in facts:
        if all(needle in fact for needle in needles):
            return fact
    for fact in facts:
        if any(needle in fact for needle in needles):
            return fact
    return ""


def detailed_scene_persona_and_pain(chain: dict[str, Any]) -> tuple[str, str, str]:
    view = presentation(chain)
    scenario = view.get("scenarioCard") if isinstance(view.get("scenarioCard"), dict) else {}
    blob = business_blob(chain)
    channel = "抖音内容评论区" if "抖音" in blob else short_phrase(first_text(scenario.get("useContext"), scenario.get("summary")), "内容评论区", 12)

    provenance = chain.get("themeProvenance") if isinstance(chain.get("themeProvenance"), dict) else {}
    linked_signal_refs = provenance.get("linkedSignalRefs") if isinstance(provenance.get("linkedSignalRefs"), dict) else {}
    fingerprint_label = business_clean(str(provenance.get("label") or ""))
    demand_card = card_by_type(chain, "demand")
    demand_facts_all = card_business_facts(chain, "demand")
    demand_takeaway_all = card_takeaway(demand_card)
    demand_owned = bool(((demand_card.get("details") or {}) if isinstance(demand_card, dict) else {}).get("owned"))
    demand_has_bound_signal = bool(as_list(linked_signal_refs.get("demand")))
    demand_usable_for_brief = demand_owned or (demand_has_bound_signal and bool(demand_facts_all or demand_takeaway_all))
    demand_facts_list = demand_facts_all if demand_usable_for_brief else []
    demand_takeaway_text = demand_takeaway_all if demand_usable_for_brief else ""

    if demand_usable_for_brief:
        action_bits: list[str] = []
        if any("链接" in fact for fact in demand_facts_list):
            action_bits.append("询问购买链接")
        if any(("价格" in fact) or any(t in fact for t in ("色号", "摩卡色", "自然色", "浅棕色")) for fact in demand_facts_list):
            action_bits.append("价格/色号")
        if not action_bits:
            action_bits.append("询问购买入口")
        outcome = "后想顺利下单" if any(("下单" in f) or ("购买" in f) for f in demand_facts_list) else "后想完成购买决策"
        scene = f"{channel}{'、'.join(action_bits)}{outcome}"

        persona_bits: list[str] = []
        if any(("购买意愿" in f) or ("想买" in f) or ("询问购买" in f) for f in demand_facts_list):
            persona_bits.append("有购买意愿")
        if "抖音" in blob:
            persona_bits.append("活跃在抖音内容评论区")
        if any(("链接" in f) or ("价格" in f) or ("色号" in f) for f in demand_facts_list):
            persona_bits.append("正在询问链接/价格/色号")
        persona_base = "女性用户" if any("女性" in f for f in demand_facts_list) else short_phrase(first_text(scenario.get("who")), "目标用户", 18)
        persona = "、".join(unique_strings([*persona_bits, persona_base]))

        pain_candidates = []
        for fact in demand_facts_list:
            if any(needle in fact for needle in ("找不到", "买不到", "看不出", "不自然", "假发感", "厚")):
                pain_candidates.append(fact)
        pain_blob = " ".join([*demand_facts_list, demand_takeaway_text])
        if any(needle in pain_blob for needle in ("很厚", "厚重", "不自然", "假发感", "主播")) and any(needle in pain_blob for needle in ("找不到", "链接", "购买入口", "品牌/款式")):
            pain_text = "担心厚重不自然、到手效果和博主展示不一致，同时找不到合适款式或购买入口"
        else:
            pain_text = first_text(*pain_candidates)
        if not pain_text:
            pain_text = first_text(demand_takeaway_text, fingerprint_label, "购买前缺少自然轻薄效果证明")
        pain = short_phrase(pain_text, "购买前缺少自然轻薄效果证明", 60)
        return scene, persona, pain

    fallback_label = fingerprint_label or "本机会未独占需求信号"
    scene = f"待补场景（指纹：{fallback_label}；本机会未独占需求场景）"
    persona = f"待补人群画像（指纹：{fallback_label}；本机会未直接关联具体用户画像）"
    pain_seed = fingerprint_label or first_text(
        chain.get("title"),
        chain.get("summary"),
        "本机会未独占需求信号，痛点暂以指纹标签作为占位",
    )
    pain = f"待补痛点（本机会未独占需求信号，指纹标签：{fallback_label}）"
    if pain_seed and fallback_label and pain_seed != fallback_label:
        pain = f"待补痛点（指纹：{fallback_label}；线索：{short_phrase(pain_seed, '', 40)}）"
    return scene, persona, pain


def detailed_scene_and_persona(chain: dict[str, Any]) -> tuple[str, str]:
    scene, persona, _ = detailed_scene_persona_and_pain(chain)
    return scene, persona


def scenario_info(chain: dict[str, Any]) -> tuple[str, str]:
    view = presentation(chain)
    scenario = view.get("scenarioCard") if isinstance(view.get("scenarioCard"), dict) else {}
    detailed_scene, detailed_persona = detailed_scene_and_persona(chain)
    if detailed_scene and detailed_persona:
        return detailed_scene, detailed_persona
    who = short_phrase(first_text(scenario.get("who"), scenario.get("summary")), "目标用户", 18)
    text = first_text(scenario.get("trigger"), scenario.get("useContext"), scenario.get("summary"))
    category = category_label(chain)
    if "买" in text or "购买" in text or "下单" in text:
        scene = f"购买{category}"
    elif "通勤" in text:
        scene = "通勤前快速修饰"
    else:
        scene = f"{category}验证场景"
    return scene, who


def opportunity_takeaway(chain: dict[str, Any]) -> str:
    view = presentation(chain)
    opportunity = view.get("opportunityCard") if isinstance(view.get("opportunityCard"), dict) else {}
    return business_clean(first_text(opportunity.get("what"), opportunity.get("whyWorthDoing"), chain.get("summary")))


def detect_side(handoff: dict[str, Any], skill: str) -> str:
    blob = " ".join(
        str(handoff.get(key) or "")
        for key in ("scenarioRef", "handoffId", "executionStage", "sliceKey")
    )
    if "content_side" in blob or skill in {"content-script", "video-storyboard"} and "shelf_side" not in blob:
        return "contentSide"
    if "shelf_side" in blob:
        return "shelfSide"
    if skill in {"content-script", "video-storyboard"}:
        return "contentSide"
    return "shelfSide"


def explicit_gap_key(value: str) -> str:
    text = str(value or "")
    text = re.sub(r"^gap_", "", text)
    text = re.sub(r"__[0-9a-f]{6,}$", "", text)
    return text


def gap_label(
    gap_type: str,
    translations: dict[str, Any],
    gap_labels: dict[str, str],
) -> str:
    key = explicit_gap_key(gap_type)
    explicit = tr(translations, "gapType", key, "")
    if explicit and explicit != key:
        return explicit
    explicit_with_prefix = tr(translations, "gapType", f"gap_{key}", "")
    if explicit_with_prefix and explicit_with_prefix != f"gap_{key}":
        return explicit_with_prefix
    return gap_labels.get(key) or "等待补料"


def flatten_handoffs(action_plan: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for group in as_list(action_plan.get("opportunityHandoffs")):
        if not isinstance(group, dict):
            continue
        for handoff in as_list(group.get("executionHandoffs")):
            if isinstance(handoff, dict):
                item = dict(handoff)
                item.setdefault("opportunityId", group.get("opportunityId"))
                out.append(item)
    return out


def gap_entries_for_handoff(action_plan: dict[str, Any], handoff: dict[str, Any]) -> list[dict[str, Any]]:
    refs = [ref for ref in as_list(handoff.get("materialGapRefs")) if isinstance(ref, dict)]
    if refs:
        return refs
    hid = str(handoff.get("handoffId") or "")
    return [
        edge for edge in as_list(action_plan.get("gapImpactGraph"))
        if isinstance(edge, dict) and edge.get("handoffId") == hid
    ]


def build_ready_todos(
    handoffs: list[dict[str, Any]],
    chains: dict[str, dict[str, Any]],
    translations: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {"shelfSide": [], "contentSide": []}
    seen: set[tuple[str, str, str, str]] = set()
    for handoff in handoffs:
        status = str(handoff.get("status") or "")
        if status not in {"ready", "ready_with_gaps"}:
            continue
        skill = str(handoff.get("executionSkill") or "")
        side = detect_side(handoff, skill)
        opp_id = str(handoff.get("opportunityId") or "")
        scene, _ = scenario_info(chains.get(opp_id, {}))
        action_label = tr(translations, "executionSkill", skill, skill)
        side_label = tr(translations, "side", side, side)
        text = f"{action_label}·{side_label}·{scene}"
        key = (opp_id, action_label, side_label, scene)
        if key in seen:
            continue
        seen.add(key)
        groups[side].append({
            "opportunityId": opp_id,
            "actionLabel": action_label,
            "side": side,
            "sideLabel": side_label,
            "scenarioShortName": scene,
            "statusLabel": tr(translations, "status", status, status),
            "text": text,
        })
    return groups


def build_blocked_todos(
    handoffs: list[dict[str, Any]],
    action_plan: dict[str, Any],
    chains: dict[str, dict[str, Any]],
    translations: dict[str, Any],
    gap_labels: dict[str, str],
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for handoff in handoffs:
        if handoff.get("status") != "blocked":
            continue
        skill = str(handoff.get("executionSkill") or "")
        side = detect_side(handoff, skill)
        opp_id = str(handoff.get("opportunityId") or "")
        scene, _ = scenario_info(chains.get(opp_id, {}))
        action_label = tr(translations, "executionSkill", skill, skill)
        side_label = tr(translations, "side", side, side)
        counts: Counter[str] = Counter()
        for gap in gap_entries_for_handoff(action_plan, handoff):
            gap_type = first_text(gap.get("gapType"), gap.get("gapId"))
            counts[gap_label(gap_type, translations, gap_labels)] += 1
        if not counts:
            counts["等待补料"] = 1
        waiting_on = [
            {"label": label, "count": count, "text": f"{label} ×{count}"}
            for label, count in sorted(counts.items())
        ]
        wait_text = "、".join(item["text"] for item in waiting_on)
        out.append({
            "opportunityId": opp_id,
            "actionLabel": action_label,
            "side": side,
            "sideLabel": side_label,
            "scenarioShortName": scene,
            "waitingOn": waiting_on,
            "statusLabel": tr(translations, "status", "blocked", "暂不可启动 / 等待补料"),
            "text": f"{action_label}·{side_label}·{scene} 等待：{wait_text}",
        })
    return out


def blueprint_by_opportunity(blueprint_doc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(bp.get("opportunityId")): bp
        for bp in as_list(blueprint_doc.get("blueprints"))
        if isinstance(bp, dict) and bp.get("opportunityId")
    }


def visual_gap_labels(
    opportunity_id: str,
    action_plan: dict[str, Any],
    translations: dict[str, Any],
    gap_labels: dict[str, str],
) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for gap in as_list(action_plan.get("materialGapsRollup")):
        if not isinstance(gap, dict) or gap.get("opportunityId") != opportunity_id:
            continue
        label = gap_label(first_text(gap.get("gapType"), gap.get("gapId")), translations, gap_labels)
        if "视觉" in label and label not in seen:
            seen.add(label)
            labels.append(label)
    return labels


def canvas_by_opportunity(canvas_view: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(canvas.get("opportunityId")): canvas
        for canvas in as_list(canvas_view.get("opportunityCanvases"))
        if isinstance(canvas, dict) and canvas.get("opportunityId")
    }


def optimization_hints_index(candidate_cards_doc: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for card in as_list(candidate_cards_doc.get("candidateOpportunityCards")):
        if not isinstance(card, dict):
            continue
        opp_id = str(card.get("opportunityId") or "")
        hints = [h for h in as_list(card.get("optimizationHints")) if isinstance(h, dict)]
        if opp_id and hints:
            out[opp_id] = hints
    return out


def optimization_direction_text(hints: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for hint in hints[:2]:
        text = business_clean(first_text(hint.get("text")))
        if text:
            parts.append(text)
    return "；".join(parts)


def stage_cards(canvas: dict[str, Any], stage_id: str) -> list[dict[str, Any]]:
    for stage in as_list(canvas.get("presentationStages")):
        if isinstance(stage, dict) and stage.get("stageId") == stage_id:
            return [card for card in as_list(stage.get("cards")) if isinstance(card, dict)]
    return []


def clean_detail_sections(sections: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for section in as_list(sections):
        if not isinstance(section, dict):
            continue
        title = business_clean(section.get("title"))
        if not title or title in {"来源", "技术溯源"}:
            continue
        rows = [
            {
                "label": business_clean(row.get("label")),
                "value": business_clean(row.get("value")),
            }
            for row in as_list(section.get("rows"))
            if isinstance(row, dict) and first_text(row.get("label"), row.get("value"))
        ]
        items = [
            business_clean(item)
            for item in as_list(section.get("items"))
            if business_clean(item)
        ]
        if rows or items:
            out.append({"title": title, "rows": rows, "items": items})
    return out


def keep_sections(
    sections: list[dict[str, Any]],
    *,
    allowed_titles: set[str] | None = None,
    excluded_titles: set[str] | None = None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for section in sections:
        title = str(section.get("title") or "")
        if allowed_titles is not None and title not in allowed_titles:
            continue
        if excluded_titles is not None and title in excluded_titles:
            continue
        out.append(section)
    return out


def section_text(sections: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for section in sections:
        parts.append(str(section.get("title") or ""))
        for row in as_list(section.get("rows")):
            if isinstance(row, dict):
                parts.append(str(row.get("label") or ""))
                parts.append(str(row.get("value") or ""))
        parts.extend(str(item or "") for item in as_list(section.get("items")))
    return " ".join(parts)


def make_section(title: str, rows: dict[str, Any] | None = None, items: list[Any] | None = None) -> dict[str, Any]:
    return {
        "title": business_clean(title),
        "rows": [
            {"label": business_clean(label), "value": business_clean(value)}
            for label, value in (rows or {}).items()
            if first_text(label, value)
        ],
        "items": [business_clean(item) for item in (items or []) if business_clean(item)],
    }


def section_row_value(sections: list[dict[str, Any]], label: str) -> str:
    for section in sections:
        if not isinstance(section, dict):
            continue
        for row in as_list(section.get("rows")):
            if isinstance(row, dict) and business_clean(row.get("label")) == label:
                return business_clean(row.get("value"))
    return ""


def remove_sections(card: dict[str, Any], titles: set[str]) -> None:
    card["sections"] = [
        section for section in as_list(card.get("sections"))
        if isinstance(section, dict) and section.get("title") not in titles
    ]


def replace_section(card: dict[str, Any], title: str, new_section: dict[str, Any]) -> None:
    sections = [section for section in as_list(card.get("sections")) if isinstance(section, dict)]
    for index, section in enumerate(sections):
        if section.get("title") == title:
            sections[index] = new_section
            card["sections"] = sections
            return
    sections.append(new_section)
    card["sections"] = sections


def strip_row_label_from_section(card: dict[str, Any], section_title: str, row_label: str) -> None:
    sections = [section for section in as_list(card.get("sections")) if isinstance(section, dict)]
    for section in sections:
        if section.get("title") != section_title:
            continue
        section["rows"] = [
            row for row in as_list(section.get("rows"))
            if isinstance(row, dict) and business_clean(row.get("label")) != row_label
        ]
    card["sections"] = sections


def parse_metric_summary(metric: Any) -> tuple[str, str, str]:
    text = business_clean(metric)
    sales = ""
    price = ""
    rank = ""
    sales_match = re.search(r"销售额\s*¥?[\d.]+万?", text)
    if sales_match:
        sales = sales_match.group(0)
    price_match = re.search(r"客单价\s*¥?[\d.]+", text)
    if price_match:
        price = price_match.group(0)
    rank_match = re.search(r"榜单第\s*\d+", text)
    if rank_match:
        rank = rank_match.group(0)
    return sales, price, rank


def normalize_product(raw: dict[str, Any]) -> dict[str, Any]:
    title = business_clean(first_text(raw.get("title"), raw.get("goodsName"), raw.get("name")))
    metric = business_clean(first_text(raw.get("metricSummary"), raw.get("metric"), raw.get("salesText")))
    sales, price, rank = parse_metric_summary(metric)
    sales = business_clean(first_text(raw.get("salesText"), sales))
    price = business_clean(first_text(raw.get("priceText"), price))
    rank = business_clean(first_text(raw.get("rankText"), rank))
    goods_id = business_clean(first_text(raw.get("goodsId"), raw.get("goods_id"), raw.get("i_id"), raw.get("id")))
    return {
        "goodsId": goods_id,
        "title": title,
        "brandName": business_clean(raw.get("brandName")),
        "salesText": sales,
        "priceText": price,
        "rankText": rank,
        "roleLabel": business_clean(first_text(raw.get("roleLabel"), raw.get("source"), default="承接商品")),
        "imageUrl": business_clean(first_text(
            raw.get("imageUrl"),
            raw.get("mainImageUrl"),
            raw.get("goods_img"),
            raw.get("pic"),
            raw.get("image"),
            raw.get("url"),
        )),
    }


def product_metric_from_raw(raw: dict[str, Any], source_path: str = "") -> tuple[str, str, str]:
    sales = first_text(raw.get("salesText"))
    price = first_text(raw.get("priceText"))
    rank = first_text(raw.get("rankText"))
    revenue = first_text(raw.get("sales_revenue"), raw.get("gmv"), raw.get("salesAmount"))
    if not sales and revenue:
        try:
            value = float(str(revenue).replace(",", ""))
            sales = f"销售额 ¥{value / 10000:.1f}万" if value >= 10000 else f"销售额 ¥{value:g}"
        except ValueError:
            sales = f"销售额 {revenue}"
    if not sales and first_text(raw.get("num_payers_interval")):
        sales = f"付款人数 {first_text(raw.get('num_payers_interval'))}"
    if not sales and "own_goods" in source_path:
        sales = "当前自有款"
    unit_price = first_text(raw.get("unit_price"), raw.get("customer_unit_price"), raw.get("previous_customer_unit_price"))
    if not price and unit_price:
        price = f"客单价 ¥{unit_price}"
    raw_rank = first_text(raw.get("rank"), raw.get("last_week_rank"), raw.get("last_month_rank"))
    if not rank and raw_rank:
        rank = f"榜单第{raw_rank}"
    return business_clean(sales), business_clean(price), business_clean(rank)


def product_catalog_index(artifact_root: Path) -> dict[str, dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    candidate_paths = [
        artifact_root / "shelf/raw/own_goods.json",
        artifact_root / "shelf/raw/weekly_top_goods.json",
        artifact_root / "shelf/raw/monthly_top_goods.json",
        CONTENT_OS_ROOT / "shelf/raw/own_goods.json",
        CONTENT_OS_ROOT / "shelf/raw/weekly_top_goods.json",
        CONTENT_OS_ROOT / "shelf/raw/monthly_top_goods.json",
    ]
    seen: set[Path] = set()
    for path in candidate_paths:
        path = path.resolve()
        if path in seen or not path.exists():
            continue
        seen.add(path)
        payload = load_json_if_exists(path)
        for item in walk_dicts(payload):
            goods_id = business_clean(first_text(item.get("goodsId"), item.get("goods_id"), item.get("i_id"), item.get("id")))
            if not goods_id:
                continue
            sales, price, rank = product_metric_from_raw(item, str(path))
            role = "自有商品" if "own_goods" in str(path) else "竞品参照"
            product = normalize_product({
                **item,
                "goodsId": goods_id,
                "title": first_text(item.get("title"), item.get("goodsName"), item.get("goods_name"), item.get("name")),
                "brandName": first_text(item.get("brandName"), item.get("brand_name")),
                "salesText": sales,
                "priceText": price,
                "rankText": rank,
                "roleLabel": role,
                "imageUrl": first_text(item.get("imageUrl"), item.get("mainImageUrl"), item.get("goods_img"), item.get("pic"), item.get("image"), item.get("url")),
            })
            existing = by_id.get(goods_id)
            if not existing or (not existing.get("title") and product.get("title")) or ("own_goods" in str(path) and existing.get("roleLabel") != "自有商品"):
                by_id[goods_id] = product
    return by_id


def parse_target_products(text: Any) -> list[dict[str, Any]]:
    products: list[dict[str, Any]] = []
    for chunk in re.split(r"[；;]\s*", business_clean(text)):
        if not chunk.strip():
            continue
        parts = [part.strip() for part in chunk.split("|") if part.strip()]
        if not parts:
            continue
        title = parts[0]
        metric_parts = [part for part in parts[1:] if any(key in part for key in ("销售额", "客单价", "榜单"))]
        role_parts = [part for part in parts[1:] if any(key in part for key in ("自有", "竞品", "高销款"))]
        metric = "，".join(metric_parts)
        products.append(normalize_product({
            "title": title,
            "metricSummary": metric,
            "roleLabel": role_parts[-1] if role_parts else "承接商品",
        }))
    return [product for product in products if product.get("title")]


def enrich_product_images(
    products: list[dict[str, Any]],
    image_by_id: dict[str, str],
    image_by_title: dict[str, str],
) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for product in products:
        next_product = dict(product)
        image_url = business_clean(next_product.get("imageUrl"))
        goods_id = business_clean(next_product.get("goodsId"))
        title = business_clean(next_product.get("title"))
        if not image_url:
            image_url = image_by_id.get(goods_id, "") or image_by_title.get(title, "")
        next_product["imageUrl"] = image_url
        enriched.append(next_product)
    return enriched


def target_products_from_specs(
    spec: dict[str, Any],
    fallback_text: str,
    image_by_id: dict[str, str],
    image_by_title: dict[str, str],
) -> list[dict[str, Any]]:
    products = [
        normalize_product(item)
        for item in as_list(spec.get("targetObjects"))
        if isinstance(item, dict)
    ]
    products = [product for product in products if product.get("title")]
    return enrich_product_images(products or parse_target_products(fallback_text), image_by_id, image_by_title)


def source_products_for_opportunity(
    opp_id: str,
    action_specs: dict[tuple[str, str], dict[str, Any]],
    image_by_id: dict[str, str],
    image_by_title: dict[str, str],
) -> list[dict[str, Any]]:
    products: list[dict[str, Any]] = []
    for (spec_opp_id, _skill), spec in action_specs.items():
        if spec_opp_id != opp_id:
            continue
        products.extend(target_products_from_specs(spec, "", image_by_id, image_by_title))
    return unique_products(products)


def product_role(product: dict[str, Any]) -> str:
    return business_clean(product.get("roleLabel"))


def is_competitor_product(product: dict[str, Any]) -> bool:
    return "竞品" in product_role(product)


def is_own_benchmark_product(product: dict[str, Any]) -> bool:
    role = product_role(product)
    return "自有" in role and any(token in role for token in ("高销", "标杆", "榜单"))


def is_own_execution_product(product: dict[str, Any]) -> bool:
    role = product_role(product)
    return "自有" in role and not is_own_benchmark_product(product)


def unique_products(products: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for product in products:
        key = first_text(product.get("goodsId"), product.get("title"))
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(product)
    return out


def product_metric_text(product: dict[str, Any]) -> str:
    parts = [
        first_text(product.get("salesText")),
        first_text(product.get("priceText")),
        first_text(product.get("rankText")),
    ]
    return "，".join(part for part in parts if part)


def brief_product_text(product: dict[str, Any]) -> str:
    title = first_text(product.get("title"), default="未命名商品")
    metric = product_metric_text(product)
    return f"{title}（{metric}）" if metric else title


def split_action_targets_for_brief(card: dict[str, Any], products: list[dict[str, Any]]) -> dict[str, Any]:
    title = str(card.get("title") or "")
    own_execution = [product for product in products if is_own_execution_product(product)]
    own_benchmarks = [product for product in products if is_own_benchmark_product(product)]
    competitors = [product for product in products if is_competitor_product(product)]
    fallback_own = [product for product in products if "自有" in product_role(product) and not is_competitor_product(product)]
    execution = own_execution or fallback_own or [product for product in products if not is_competitor_product(product)]
    benchmarks = unique_products([*own_benchmarks, *competitors])
    scope_label = "执行对象：自有商品"

    if "标题与首屏" in title:
        scope_label = "执行对象：低销售自有商品"
        targets = execution[:2]
    elif "补视觉证明素材" in title:
        scope_label = "执行对象：需要补拍视觉证明的自有商品"
        targets = execution[:2]
    elif "详情页" in title:
        scope_label = "执行对象：待重排详情页的自有商品"
        targets = execution[:2]
    elif "内容种草" in title:
        scope_label = "执行对象：内容脚本与主推自有商品"
        targets = execution[:1]
    elif "链接分流" in title:
        scope_label = "执行对象：链接测试组（词/价/图/人/场/性变量）"
        targets = unique_products([*(execution[:1]), *(own_benchmarks[:1])]) or execution[:1]
    elif "新品" in title or "改品" in title:
        scope_label = "执行对象：改品假设与待验证自有款"
        targets = execution[:1]
    else:
        targets = execution[:2]

    return {
        "targetScopeLabel": scope_label,
        "targetProducts": unique_products(targets),
        "benchmarkProducts": benchmarks,
    }


def concrete_visual_proof_text() -> str:
    return "、".join(VISUAL_PROOF_TASKS)


def build_optimization_direction_summary(products: list[dict[str, Any]], hints: list[dict[str, Any]]) -> str:
    own_execution = [product for product in products if is_own_execution_product(product)]
    own_benchmarks = [product for product in products if is_own_benchmark_product(product)]
    competitors = [product for product in products if is_competitor_product(product)]
    if not products:
        return optimization_direction_text(hints)

    parts: list[str] = []
    if own_execution:
        parts.append("自有已覆盖：" + "；".join(brief_product_text(product) for product in own_execution[:2]))
    if own_execution:
        comparison = "承接弱项：低销售自有款 " + "；".join(brief_product_text(product) for product in own_execution[:2])
        benchmarks: list[str] = []
        if own_benchmarks:
            benchmarks.append("自有高销款 " + "；".join(brief_product_text(product) for product in own_benchmarks[:1]))
        if competitors:
            benchmarks.append("竞品参照 " + "；".join(brief_product_text(product) for product in competitors[:1]))
        if benchmarks:
            comparison += "，与" + "、".join(benchmarks) + "差距明显"
        parts.append(comparison)
    parts.append("缺失判断：仍缺退款、评价、购买决策原因等诊断数据，暂不能判断弱项来自标题、首图、详情页、评价证明还是价格")
    parts.append("优化方向：先做低销售自有款 vs 自有高销款 vs 竞品参照的标题、首图、详情页和评价证明对照")
    return "；".join(business_clean(part).rstrip("。；") for part in parts if business_clean(part))


def _card_owned(chain: dict[str, Any], card_type: str) -> bool:
    card = card_by_type(chain, card_type)
    if not isinstance(card, dict):
        return False
    details = card.get("details") if isinstance(card.get("details"), dict) else {}
    return bool(details.get("owned"))


def build_business_context(chain: dict[str, Any]) -> dict[str, Any]:
    scene, persona, pain = detailed_scene_persona_and_pain(chain)
    demand_owned = _card_owned(chain, "demand")
    trend_owned = _card_owned(chain, "trend")
    visual_owned = _card_owned(chain, "visual_promise")
    demand_facts = card_business_facts(chain, "demand") if demand_owned else []
    trend_facts = card_business_facts(chain, "trend") if trend_owned else []
    visual_facts = card_business_facts(chain, "visual_promise") if visual_owned else []
    competitor_facts = card_business_facts(chain, "competitor_fact")
    own_facts = card_business_facts(chain, "own_fact") or card_business_facts(chain, "metric_fact")
    opportunity_facts = card_business_facts(chain, "opportunity")
    provenance = chain.get("themeProvenance") if isinstance(chain.get("themeProvenance"), dict) else {}
    fingerprint_label = business_clean(str(provenance.get("label") or ""))

    if demand_owned:
        demand_evidence = first_fact_containing(demand_facts, "47条评论") or card_takeaway(card_by_type(chain, "demand"))
    else:
        demand_evidence = f"本机会未独占需求信号（指纹：{fingerprint_label or '未标注'}）；需求证据沿用品类层背景，不计入本机会独占证据。"
    if trend_owned:
        trend_signal = first_fact_containing(trend_facts, "月环比") or card_takeaway(card_by_type(chain, "trend"))
    else:
        trend_signal = f"本机会未独占趋势信号（指纹：{fingerprint_label or '未标注'}）；趋势仅作为品类层背景。"
    competitor_gap = (
        first_fact_containing(competitor_facts, "差异化")
        or first_fact_containing(opportunity_facts, "供给承接缺口")
        or "轻薄自然方向已有竞品验证，但自有商品还需要把轻薄工艺和真实试戴证明讲清楚。"
    )
    own_current = (
        first_fact_containing(own_facts, "自有市场高销款")
        or first_fact_containing(own_facts, "自有商品")
        or first_fact_containing(opportunity_facts, "我方可执行性")
        or "已有自有商品可作为改品和表达优化对象。"
    )
    if demand_owned:
        validated_demand = (
            first_fact_containing(opportunity_facts, "已验证需求")
            or first_fact_containing(demand_facts, "想购买到")
            or pain
        )
    else:
        validated_demand = f"本机会未独占需求信号；当前以指纹标签作为占位（{fingerprint_label or '未标注'}）。"
    if visual_owned:
        proof_gap = (
            first_fact_containing(opportunity_facts, "供给承接缺口")
            or first_fact_containing(visual_facts, "缺少")
            or "需要补齐真人试戴、发缝/网底近景和真实评价证明。"
        )
    else:
        proof_gap = "本机会未独占视觉承诺信号；先确认是否值得为该指纹单独立项，再决定补什么证明。"
    validation_action = (
        first_fact_containing(opportunity_facts, "可验证动作")
        or "补齐真人近景证明素材"
    )
    optimized = (
        "把现有免发网/高颅顶/遮白发商品升级为“免发网+超薄+真人近景证明”的承接表达，"
        "用发缝/网底近景、真人试戴前后对比和买家秀补上自然轻薄可信度。"
    )
    return {
        "scene": scene,
        "persona": persona,
        "pain": pain,
        "validatedDemand": validated_demand,
        "demandEvidence": demand_evidence,
        "trendSignal": trend_signal,
        "competitorGap": competitor_gap,
        "ownCurrent": own_current,
        "optimizedSupport": optimized,
        "proofGap": proof_gap,
        "validationAction": validation_action,
        "demandOwned": demand_owned,
        "trendOwned": trend_owned,
        "visualOwned": visual_owned,
        "fingerprintLabel": fingerprint_label,
    }


def build_opportunity_framework(
    conclusion: dict[str, Any],
    market: dict[str, Any],
    detail: dict[str, Any],
    context: dict[str, Any],
) -> list[dict[str, str]]:
    trend = strip_business_prefix(market.get("trend"), "趋势：") or context.get("trendSignal")
    proof_gap = first_opportunity_decision_item(detail, "但还要补齐：") or context.get("proofGap")
    rows = [
        ("痛点陈述", context.get("pain")),
        ("需求证据", context.get("demandEvidence")),
        ("趋势信号", trend),
        ("竞争空白", context.get("competitorGap")),
        ("我方承接现状", context.get("ownCurrent")),
        ("优化后承接", context.get("optimizedSupport")),
        ("先验证什么", context.get("validationAction") or proof_gap or conclusion.get("takeaway")),
    ]
    return [
        {"label": label, "value": business_clean(value)}
        for label, value in rows
        if label in OPPORTUNITY_FRAMEWORK_LABELS and business_clean(value)
    ]


def opportunity_theme_description(conclusion: dict[str, Any], context: dict[str, Any]) -> str:
    """Short executive headline (≤ 30 chars). Pain / support / validation 已经在
    conclusion-card 内的 detail-row 单独展示，h3 只承担「这是什么机会」一句话主张。"""
    category = business_clean(conclusion.get("category"))
    if category:
        return category
    pain = business_clean(first_text(conclusion.get("painStatement"), context.get("pain")))
    if pain:
        return business_clean(sentence_part(pain))
    return "机会主题"


def opportunity_theme_subline(
    conclusion: dict[str, Any],
    context: dict[str, Any],
    detail: dict[str, Any] | None = None,
) -> str:
    """h3 下方的「现在补 X / 验证 Y」副标，让高管 5 秒抓到当前轮次要做什么。"""

    def _short(text: Any, limit: int = 26, max_segments: int = 2) -> str:
        cleaned = sentence_part(text)
        for prefix in (
            "可验证动作：",
            "建议动作：",
            "但还要补齐：",
            "具体补什么：",
            "提升项：",
            "现在补：",
            "验证：",
        ):
            if cleaned.startswith(prefix):
                cleaned = cleaned[len(prefix):]
        for sep in ("（", "(", "；", ";", "。"):
            idx = cleaned.find(sep)
            if 0 < idx <= limit + 6:
                cleaned = cleaned[:idx]
                break
        if "、" in cleaned:
            segments = [seg for seg in cleaned.split("、") if seg]
            picked: list[str] = []
            for seg in segments[:max_segments]:
                picked.append(seg)
                if sum(len(s) for s in picked) + len(picked) - 1 > limit:
                    break
            cleaned = "、".join(picked)
        if len(cleaned) > limit:
            cleaned = cleaned[:limit].rstrip("，,；; 、")
        return cleaned

    detail_dict = detail if isinstance(detail, dict) else {}
    fix_source = first_text(
        first_opportunity_decision_item(detail_dict, "具体补什么：")
        or first_opportunity_decision_item(detail_dict, "但还要补齐："),
        context.get("optimizedSupport"),
        conclusion.get("optimizedSupportSummary"),
    )
    verify_source = first_text(
        context.get("validationAction"),
        context.get("proofGap"),
        conclusion.get("takeaway"),
    )
    fix = _short(fix_source)
    verify = _short(verify_source)
    parts: list[str] = []
    if fix:
        parts.append(f"现在补：{fix}")
    if verify and verify != fix:
        parts.append(f"验证：{verify}")
    return " / ".join(parts)


def action_rationale_for_card(
    card: dict[str, Any],
    context: dict[str, Any],
    category_profile: dict[str, Any] | None = None,
) -> dict[str, str]:
    title = str(card.get("title") or "")
    pain = business_clean(context.get("pain")) or "用户购买顾虑和承接不确定性"
    competitor_gap = business_clean(context.get("competitorGap")) or "竞品已有成交承接，但证明、表达或价格带仍有可对照空间。"
    own_current = business_clean(context.get("ownCurrent")) or "已有自有商品可承接，但需进一步拆解标题、首图、详情和评价证明。"
    optimized = business_clean(context.get("optimizedSupport")) or "优化现有商品的标题、主图、详情和内容承接。"
    keywords = category_keyword_seeds(category_profile)
    keyword_labels = "、".join(keywords[:4])
    proof_tasks = category_visual_proof_tasks(category_profile)
    proof_labels = "、".join(proof_tasks[:4])
    rationale = {
        "解决痛点": pain,
        "竞争空白": competitor_gap,
        "我方承接现状": own_current,
        "优化后承接": optimized,
    }
    if "标题与首屏" in title:
        rationale["标题表达依据"] = "标题与首屏动作只解决进店前 3 秒的识别问题：已覆盖的关键词不能再当新机会，必须把痛点回答、购买入口和证明素材放到首屏优先级。"
        rationale["解决痛点"] = f"标题和首屏先回应{pain}，让用户在搜索/进店第一屏看到购买入口、价格/规格和关键证明。"
        rationale["竞争空白"] = f"{keyword_labels or '核心需求词'}等词在现有商品集合中已出现，真正差距是首屏有没有把痛点回答和证明素材讲清楚。"
        rationale["我方承接现状"] = f"{own_current}；需要把低销售自有款与自有高销款、竞品参照的标题和首图放在一起对照。"
        rationale["优化后承接"] = "不是简单新增关键词，而是重排标题优先级和首屏利益点：关键词覆盖 + 痛点回答 + 证明入口。"
    if "补视觉证明素材" in title:
        rationale["视觉证明依据"] = "补素材动作只解决证明缺口：先补可复用到主图、详情页和短视频的场景与近景证据，再让其他动作进入正式放大。"
        rationale["解决痛点"] = f"用{proof_labels or '真实场景、结构近景和评价'}直接证明{pain}不是空口承诺。"
        rationale["竞争空白"] = "如果竞品只讲卖点但缺少近景证明，自有商品可用真实素材补强可信度；若竞品已有证明，则作为拍摄标准参照。"
        rationale["我方承接现状"] = f"{own_current}；当前缺可复用到主图、详情页和短视频的强证明素材。"
        rationale["优化后承接"] = "先补视觉证明素材，再进入主图、详情页、短视频和内容脚本的正式放大。"
    elif "详情页" in title:
        rationale["详情页顺序依据"] = "详情页动作解决的是证明顺序，不是单张图文案；需要逐图拆自有和竞品详情页，才能决定 9 张图先证明什么、后回答什么顾虑。"
        rationale["解决痛点"] = f"详情页要把{pain}拆成连续证明顺序，而不是只堆卖点图。"
        rationale["竞争空白"] = "需要拆自有详情页和竞品详情页的证明顺序，判断谁先证明核心卖点、谁先回答下单顾虑。"
        rationale["我方承接现状"] = f"{own_current}；当前只能先排框架，缺自有详情页和竞品详情页逐图拆解。"
        rationale["优化后承接"] = f"形成详情页 9张图/9个模块证明顺序：痛点、卖点、{proof_labels or '场景证明、结构近景、评价买家秀'}、适配边界、购买入口。"
    elif "内容种草" in title:
        rationale["脚本结构依据"] = "内容脚本动作只先产出可拍摄框架：没有镜头素材、用户原话和 CTA 证据时，不能把脚本包装成正式投放稿。"
        rationale["解决痛点"] = f"内容脚本要把{pain}拍成可感知的镜头证据，而不是复述商品卖点。"
        rationale["竞争空白"] = "需要判断竞品/达人内容是否已经有开场钩子、证明镜头和购买入口；缺口在可复用脚本框架和证明素材。"
        rationale["我方承接现状"] = f"{own_current}；目前可先写脚本框架，正式拍摄还缺用户原话、证明镜头和 CTA 证据。"
        rationale["优化后承接"] = f"脚本按开场钩子、痛点场景、{proof_labels or '证明镜头'}、评价/买家秀、购买入口/CTA 组织。"
    elif "链接分流" in title:
        rationale["裂变测试依据"] = "链接分流动作解决的是归因问题：把已覆盖的词、价、图、人、场、性拆成独立链接组，验证哪一个变量真正带来点击、加购和成交。"
        rationale["解决痛点"] = f"链接分流不是再造机会，而是验证哪组词、价格、图片、人群、场景和卖点最能承接{pain}。"
        rationale["竞争空白"] = "现有商品已覆盖部分关键词，价值在于用可归因链接验证哪些变量组合比现有承接更有效。"
        rationale["我方承接现状"] = f"{own_current}；需要真实货号/SKU、标题、主图、价格和上架节奏拆开，避免多个变量混在一起。"
        rationale["优化后承接"] = "输出链接裂变清单，每组只改变一个核心依据，观察点击、加购、成交和退款。"
    elif "新品" in title or "改品" in title:
        rationale["验证假设依据"] = "新品/改品动作只解决立项前假设：缺样品、SKU、评价、退款、复购和竞品结构拆解时，只能输出验证计划，不能包装成放大方案。"
        rationale["解决痛点"] = f"新品/改品只能围绕{pain}提出假设，不能在缺样品和交易验证时包装成可放大方案。"
        rationale["竞争空白"] = "需要先确认竞品结构、价格带、评价缺口和自有已覆盖卖点，避免把已覆盖关键词误判为新品机会。"
        rationale["我方承接现状"] = f"{own_current}；当前更适合做改品假设和样品/SKU 验证计划。"
        rationale["优化后承接"] = "补齐样品/SKU、评价、退款、复购、竞品结构拆解后，再判断是优化现有款、改品还是开新品。"
    preferred_order = [
        "标题表达依据",
        "视觉证明依据",
        "详情页顺序依据",
        "脚本结构依据",
        "裂变测试依据",
        "验证假设依据",
        "解决痛点",
        "竞争空白",
        "我方承接现状",
        "优化后承接",
    ]
    cleaned = {
        label: strip_old_category_terms(business_clean(value), category_profile)
        for label, value in rationale.items()
        if strip_old_category_terms(business_clean(value), category_profile)
    }
    return {label: cleaned[label] for label in preferred_order if label in cleaned} | {
        label: value for label, value in cleaned.items() if label not in preferred_order
    }


def action_data_requirements(card: dict[str, Any]) -> list[str]:
    title = str(card.get("title") or "")
    if "标题与首屏" in title:
        return [
            "自有商品标题、首图、价格、销售额、点击/加购/成交数据。",
            "自有高销款与竞品参照的标题、首图、关键词覆盖和主张顺序。",
        ]
    if "补视觉证明素材" in title:
        return [
            "真人试戴前后对比、发缝/网底近景、厚薄/透气孔近景、发色过渡素材。",
            "真实评价/买家秀、到手反馈和购买顾虑回答。",
        ]
    if "详情页" in title:
        return [
            "自有详情页逐图素材与当前顺序，至少覆盖详情页 9张图。",
            "竞品详情页逐图拆解、证明顺序、评价/买家秀和下单顾虑承接。",
        ]
    if "内容种草" in title:
        return [
            "用户原话、评论场景、互动指标和购买入口反馈。",
            "可拍摄内容素材、开场钩子、证明镜头、评价/买家秀和 CTA 证据。",
        ]
    if "链接分流" in title:
        return [
            "SKU/货号、标题变量、主图变量、价格变量、上架时间和链接归因数据。",
            "每组链接的点击、收藏、加购、成交、退款和评价反馈。",
        ]
    if "新品" in title or "改品" in title:
        return [
            "样品/SKU、可改工艺、成本、价格带、库存和履约约束。",
            "评价、退款、复购、客服咨询和竞品结构拆解。",
        ]
    return ["自有商品、竞品、内容和交易指标的动作相关数据。"]


def action_analysis_needed(card: dict[str, Any]) -> list[str]:
    title = str(card.get("title") or "")
    if "标题与首屏" in title:
        return [
            "对照低销售自有款、自有高销款和竞品参照的标题关键词、首图主张和首屏痛点回答。",
            "分析哪些词是已覆盖，哪些词仍缺证明或购买入口承接。",
        ]
    if "补视觉证明素材" in title:
        return [
            "拆解竞品和自有素材里是否已有真人前后、网底近景、评价买家秀等证明。",
            "按主图、详情页、短视频和内容脚本复用场景排拍摄优先级。",
        ]
    if "详情页" in title:
        return [
            "拆自有详情页 9张图：每张图承担痛点、卖点、证明、评价还是购买入口。",
            "拆竞品详情页 9张图/9模块，比较证明顺序和缺失模块。",
        ]
    if "内容种草" in title:
        return [
            "拆解高互动内容的开场钩子、痛点铺垫、证明镜头、口播和购买入口。",
            "判断哪些镜头可由自有商品素材承接，哪些需要补拍。",
        ]
    if "链接分流" in title:
        return [
            "按词/价/图/人/场/性建立链接裂变清单，每组只改变一个核心依据。",
            "用点击、加购、成交和退款分析每组变量是否值得放大。",
        ]
    if "新品" in title or "改品" in title:
        return [
            "对比现有自有款、竞品标杆和价格带空白，判断是表达优化、改品还是新品。",
            "设计样品/SKU 验证计划，跟踪成交、评价、退款和复购。",
        ]
    return ["分析该动作相关的自有承接、竞品参照和验证指标。"]


def action_execution_boundary(card: dict[str, Any]) -> str:
    title = str(card.get("title") or "")
    if "标题与首屏" in title:
        return "可先改低销售自有款标题和首屏表达；不能把现有商品已覆盖的关键词当成新机会，必须用点击、加购和成交验证。"
    if "补视觉证明素材" in title:
        return "这是补证动作；补齐前不输出主图、详情页、短视频或内容脚本的正式放大方案。"
    if "详情页" in title:
        return "可先做详情页 9张图/9模块框架；未拆自有详情页和竞品详情页前，不能宣称完整详情页方案。"
    if "内容种草" in title:
        return "可先做脚本框架；未补开场钩子、证明镜头、购买入口/CTA 和素材证据前，不进入正式拍摄或放大投放。"
    if "链接分流" in title:
        return "可先输出链接裂变清单；真实上线前必须保证货号/SKU 分开、标题/主图/价格依据清晰、上架错峰并可归因。"
    if "新品" in title or "改品" in title:
        return "当前只做改品假设和验证计划；缺样品/SKU、评价、退款、复购和竞品结构拆解前，不作为新品立项或放大动作。"
    return "只表达当前证据支持的动作范围；缺数据部分作为待补任务，不包装成已完成方案。"


def finalize_action_card_for_brief(
    card: dict[str, Any],
    context: dict[str, Any],
    action_spec: dict[str, Any],
    image_by_id: dict[str, str],
    image_by_title: dict[str, str],
) -> dict[str, Any]:
    fallback_text = section_row_value(as_list(card.get("sections")), "针对对象")
    source_products = target_products_from_specs(action_spec, fallback_text, image_by_id, image_by_title)
    if source_products:
        target_view = split_action_targets_for_brief(card, source_products)
        card["targetScopeLabel"] = target_view.get("targetScopeLabel", "")
        card["targetProducts"] = as_list(target_view.get("targetProducts"))
        card["benchmarkProducts"] = as_list(target_view.get("benchmarkProducts"))
        strip_row_label_from_section(card, "动作定义", "针对对象")
        replace_section(
            card,
            "针对对象",
            make_section("针对对象", items=[first_text(card.get("targetScopeLabel"), default="见下方商品卡")]),
        )
        if card.get("benchmarkProducts"):
            replace_section(card, "参照对象", make_section("参照对象", items=["见下方参照商品卡"]))
    card["summary"] = ""
    remove_sections(card, {"为什么要做"})
    replace_section(card, "行动依据", make_section("行动依据", rows=action_rationale_for_card(card, context)))
    data_requirements = action_data_requirements(card)
    analysis_needed = action_analysis_needed(card)
    execution_boundary = action_execution_boundary(card)
    card["dataRequirements"] = data_requirements
    card["analysisNeeded"] = analysis_needed
    card["executionBoundary"] = execution_boundary
    replace_section(card, "需补数据", make_section("需补数据", items=data_requirements))
    replace_section(card, "需要分析", make_section("需要分析", items=analysis_needed))
    replace_section(card, "执行边界", make_section("执行边界", items=[execution_boundary]))
    return card


def handoff_by_skill(handoffs: list[dict[str, Any]]) -> dict[tuple[str, str], list[dict[str, Any]]]:
    out: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for handoff in handoffs:
        opp_id = str(handoff.get("opportunityId") or "")
        skill = str(handoff.get("executionSkill") or "")
        if opp_id and skill:
            out.setdefault((opp_id, skill), []).append(handoff)
    return out


def action_skill_for_card(card: dict[str, Any]) -> str:
    title = str(card.get("title") or "")
    if "标题与首屏" in title:
        return "title-optimizer"
    if "补视觉证明素材" in title:
        return "main-image-spec"
    if "详情页" in title:
        return "detail-page-builder"
    if "内容种草" in title:
        return "content-script"
    if "链接分流" in title:
        return "link-fission-planner"
    if "新品" in title or "改品" in title:
        return "new-product-validation"
    return ""


def action_type_for_card(card: dict[str, Any]) -> str:
    return ACTION_SKILL_TO_TYPE.get(action_skill_for_card(card), "")


def action_quality_index(action_quality_report: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    indexed: dict[tuple[str, str], dict[str, Any]] = {}
    for action in as_list(action_quality_report.get("actions")):
        if not isinstance(action, dict):
            continue
        opp_id = first_text(action.get("opportunityId"))
        action_type = first_text(action.get("actionType"))
        if not opp_id or not action_type:
            continue
        indexed.setdefault((opp_id, action_type), action)
    return indexed


def action_quality_index_by_id(action_quality_report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for action in as_list(action_quality_report.get("actions")):
        if isinstance(action, dict) and first_text(action.get("actionId")):
            out[first_text(action.get("actionId"))] = action
    return out


def append_or_replace_simple_section(card: dict[str, Any], title: str, items: list[Any]) -> None:
    clean_items = [business_clean(item) for item in items if business_clean(item)]
    if clean_items:
        replace_section(card, title, make_section(title, items=clean_items))


def align_action_cards_with_action_quality(
    action_cards: list[dict[str, Any]],
    action_quality_report: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if not isinstance(action_quality_report, dict) or not as_list(action_quality_report.get("actions")):
        return action_cards, []

    indexed = action_quality_index(action_quality_report)
    visible_cards: list[dict[str, Any]] = []
    hidden_cards: list[dict[str, Any]] = []
    for card in action_cards:
        if not isinstance(card, dict):
            continue
        next_card = dict(card)
        opp_id = first_text(next_card.get("opportunityId"))
        action_type = action_type_for_card(next_card)
        if not opp_id:
            next_card["actionReadiness"] = "blocked"
            next_card["hiddenReason"] = "standalone_without_opportunity"
            hidden_cards.append(next_card)
            continue

        quality_action = indexed.get((opp_id, action_type)) if action_type else None
        if not isinstance(quality_action, dict):
            next_card["actionReadiness"] = LEGACY_ACTION_READINESS
            next_card["readinessSource"] = "legacy_canvas_or_reasoning_card"
            visible_cards.append(next_card)
            continue

        readiness = first_text(quality_action.get("readiness"), default="data_needed")
        next_card["actionId"] = first_text(quality_action.get("actionId"))
        next_card["actionType"] = first_text(quality_action.get("actionType"))
        next_card["actionReadiness"] = readiness
        next_card["actionReadinessLabel"] = ACTION_READINESS_LABELS.get(readiness, readiness)
        next_card["readinessReasons"] = unique_strings(quality_action.get("readinessReasons"))
        next_card["actionSpecificityStatus"] = first_text(quality_action.get("actionSpecificityStatus"))
        next_card["validationMetric"] = quality_action.get("validationMetric") if isinstance(quality_action.get("validationMetric"), dict) else {}
        next_card["exitCriteria"] = quality_action.get("exitCriteria") if isinstance(quality_action.get("exitCriteria"), dict) else {}
        next_card["missingProofTasks"] = unique_strings(quality_action.get("missingProofTasks"))
        if as_list(quality_action.get("dataRequirements")):
            next_card["dataRequirements"] = unique_strings(quality_action.get("dataRequirements"))
            append_or_replace_simple_section(next_card, "需补数据", next_card["dataRequirements"])
        if as_list(quality_action.get("analysisNeeded")):
            next_card["analysisNeeded"] = unique_strings(quality_action.get("analysisNeeded"))
            append_or_replace_simple_section(next_card, "需要分析", next_card["analysisNeeded"])
        validation_intent = first_text(
            (next_card.get("validationMetric") or {}).get("intent")
            if isinstance(next_card.get("validationMetric"), dict)
            else ""
        )
        exit_intent = first_text(
            (next_card.get("exitCriteria") or {}).get("intent")
            if isinstance(next_card.get("exitCriteria"), dict)
            else ""
        )
        append_or_replace_simple_section(
            next_card,
            "验证指标",
            [item for item in (validation_intent, f"停止条件：{exit_intent}" if exit_intent else "") if item],
        )

        if readiness in VISIBLE_ACTION_READINESS:
            visible_cards.append(next_card)
        else:
            next_card["hiddenReason"] = first_text(quality_action.get("hiddenReason"), default=readiness)
            next_card["status"] = ACTION_READINESS_LABELS.get(readiness, next_card.get("status") or readiness)
            hidden_cards.append(next_card)
    return visible_cards, hidden_cards


def product_from_action_object(
    obj: dict[str, Any],
    product_by_id: dict[str, dict[str, Any]],
    *,
    role_label: str,
) -> dict[str, Any]:
    join_keys = obj.get("joinKeys") if isinstance(obj.get("joinKeys"), dict) else {}
    goods_id = business_clean(first_text(join_keys.get("goodsId"), obj.get("goodsId"), obj.get("label"), obj.get("objectRef")))
    product = dict(product_by_id.get(goods_id, {}))
    if not product:
        product = normalize_product({
            "goodsId": goods_id,
            "title": first_text(obj.get("title"), obj.get("label"), goods_id, default="商品"),
            "roleLabel": role_label,
        })
    product["goodsId"] = first_text(product.get("goodsId"), goods_id)
    product["roleLabel"] = role_label
    if not product.get("title"):
        product["title"] = first_text(obj.get("label"), goods_id, default="商品")
    return product


def products_from_action_objects(
    objects: list[Any],
    product_by_id: dict[str, dict[str, Any]],
    *,
    role_label: str,
    limit: int,
) -> list[dict[str, Any]]:
    products = [
        product_from_action_object(obj, product_by_id, role_label=role_label)
        for obj in objects
        if isinstance(obj, dict)
    ]
    return unique_products(products)[:limit]


def select_target_products_for_action(products: list[dict[str, Any]], action_type: str) -> list[dict[str, Any]]:
    products = unique_products(products)
    if not products:
        return []
    if action_type == "content_script":
        return products[:1]
    if action_type == "main_image_spec":
        return products[2:4] or products[:2]
    if action_type in {"modify_product", "new_product_validation"}:
        return products[-2:] if len(products) >= 2 else products[:1]
    if action_type == "link_fission":
        return unique_products([products[0], *(products[4:5] or products[1:2])])
    return products[:2]


def direct_action_status(readiness: str) -> str:
    if readiness == "action_ready":
        return "可执行"
    if readiness == "proof_ready":
        return "可先验证"
    return ACTION_READINESS_LABELS.get(readiness, readiness)


def direct_action_now_items(action: dict[str, Any], quality_action: dict[str, Any]) -> list[str]:
    action_type = first_text(action.get("actionType"), quality_action.get("actionType"))
    reason = first_text(action.get("reasonFromOpportunity"))
    target_intent = first_text(action.get("targetObjectIntent"))
    effect = first_text(action.get("expectedBusinessEffect"))
    items: list[str] = []
    if reason:
        items.append(reason)
    if target_intent:
        items.append(f"执行对象：{target_intent}")
    if effect:
        items.append(f"预期业务效果：{effect}")
    if action_type == "link_fission":
        items.append("按词/价/图/人/场/性建立链接裂变清单，每组只改变一个核心依据，观察点击、加购、成交和退款。")
    elif action_type == "detail_page_builder":
        items.append("先输出详情页 9张图/9模块证明顺序，再用自有和竞品逐图拆解校准。")
    elif action_type == "content_script":
        items.append("先形成脚本框架：开场钩子、痛点场景、证明镜头、购买入口和 CTA。")
    elif action_type == "main_image_spec":
        items.append("先明确主图/素材证明任务：真人前后对比、发缝网底近景、评价买家秀。")
    elif action_type == "title_optimizer":
        items.append("先重排标题和首屏利益点：关键词覆盖、痛点回答、购买入口和真实证明。")
    elif action_type in {"modify_product", "new_product_validation"}:
        items.append("先形成改品假设和验证计划，补齐样品/SKU 与交易反馈后再判断是否放大。")
    return unique_strings(items)


def direct_action_card_from_p2(
    action: dict[str, Any],
    quality_action: dict[str, Any],
    context: dict[str, Any],
    product_by_id: dict[str, dict[str, Any]],
    category_profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    action_type = first_text(action.get("actionType"), quality_action.get("actionType"))
    title = ACTION_TYPE_TITLES.get(action_type, f"动作卡：{action_type or '执行动作'}")
    readiness = first_text(quality_action.get("readiness"), default="data_needed")
    target_products = select_target_products_for_action(
        products_from_action_objects(as_list(action.get("targetObjects")), product_by_id, role_label="自有商品", limit=8),
        action_type,
    )
    benchmark_products = products_from_action_objects(as_list(action.get("benchmarkObjects")), product_by_id, role_label="竞品参照", limit=3)
    data_requirements = unique_strings(quality_action.get("dataRequirements")) or unique_strings(action.get("dataRequirements"))
    analysis_needed = unique_strings(quality_action.get("analysisNeeded")) or unique_strings(action.get("analysisNeeded"))
    missing_tasks = unique_strings(quality_action.get("missingProofTasks"))
    validation_metric = (
        quality_action.get("validationMetric")
        if isinstance(quality_action.get("validationMetric"), dict)
        else action.get("validationMetric") if isinstance(action.get("validationMetric"), dict) else {}
    )
    exit_criteria = (
        quality_action.get("exitCriteria")
        if isinstance(quality_action.get("exitCriteria"), dict)
        else action.get("exitCriteria") if isinstance(action.get("exitCriteria"), dict) else {}
    )
    boundary = action.get("executionBoundary")
    if isinstance(boundary, dict):
        execution_boundary = first_text(boundary.get("businessBoundary"), boundary.get("value"), boundary.get("text"))
    else:
        execution_boundary = first_text(boundary)
    target_scope_label = first_text(action.get("targetObjectIntent"), default="执行对象：自有商品")
    if action_type == "link_fission" and "链接测试组" not in target_scope_label:
        target_scope_label = f"链接测试组：{target_scope_label}"
    base_card: dict[str, Any] = {
        "opportunityId": first_text(action.get("opportunityId"), quality_action.get("opportunityId")),
        "actionId": first_text(action.get("actionId"), quality_action.get("actionId")),
        "actionType": action_type,
        "title": title,
        "summary": "",
        "status": direct_action_status(readiness),
        "actionReadiness": readiness,
        "actionReadinessLabel": ACTION_READINESS_LABELS.get(readiness, readiness),
        "readinessSource": "action_quality_report",
        "readinessReasons": unique_strings(quality_action.get("readinessReasons")),
        "actionSpecificityStatus": first_text(quality_action.get("actionSpecificityStatus")),
        "targetScopeLabel": target_scope_label,
        "targetProducts": target_products,
        "benchmarkProducts": benchmark_products,
        "dataRequirements": data_requirements or action_data_requirements({"title": title}),
        "analysisNeeded": analysis_needed or action_analysis_needed({"title": title}),
        "executionBoundary": execution_boundary or action_execution_boundary({"title": title}),
        "validationMetric": validation_metric,
        "exitCriteria": exit_criteria,
        "missingProofTasks": missing_tasks,
        "sections": [],
    }
    rationale = action_rationale_for_card(base_card, context, category_profile=category_profile)
    if first_text(action.get("reasonFromOpportunity")):
        rationale["P2动作依据"] = first_text(action.get("reasonFromOpportunity"))
    if base_card["readinessReasons"]:
        rationale["评估状态"] = "；".join(base_card["readinessReasons"])
    base_card["sections"] = [
        make_section("动作定义", rows={
            "动作类型": title.replace("动作卡：", ""),
            "动作意图": first_text(action.get("reasonFromOpportunity"), default="验证该机会下的动作假设"),
        }),
        make_section("针对对象", items=[base_card["targetScopeLabel"]]),
        make_section("行动依据", rows=rationale),
        make_section("现在怎么做", items=direct_action_now_items(action, quality_action)),
        make_section(
            "先补什么",
            items=(
                missing_tasks
                or (VISUAL_PROOF_TASKS if action_type == "main_image_spec" else [])
                or base_card["dataRequirements"][:2]
            ),
        ),
        make_section("做完看什么", rows={
            "验证指标": first_text(validation_metric.get("intent") if isinstance(validation_metric, dict) else ""),
            "停止条件": first_text(exit_criteria.get("intent") if isinstance(exit_criteria, dict) else ""),
        }),
        make_section("需补数据", items=base_card["dataRequirements"]),
        make_section("需要分析", items=base_card["analysisNeeded"]),
        make_section("执行边界", items=[base_card["executionBoundary"]]),
    ]
    if benchmark_products:
        base_card["sections"].insert(2, make_section("参照对象", items=["见下方参照商品卡"]))
    if action_type == "link_fission":
        base_card["linkVariantPlan"] = link_variant_plan(LINK_DIMENSION_DEFAULTS[:2], category_profile=category_profile)
        replace_section(base_card, "链接裂变方案", make_section("链接裂变方案", items=link_fission_items({}, {}, category_profile=category_profile)))
        replace_section(base_card, "链接裂变做法", make_section("链接裂变做法", items=link_variant_items(base_card["linkVariantPlan"])))
    return base_card


def build_action_cards_from_p2(
    action_candidate_matrix: dict[str, Any],
    action_quality_report: dict[str, Any],
    contexts: dict[str, dict[str, Any]],
    product_by_id: dict[str, dict[str, Any]],
    category_profile: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if not isinstance(action_candidate_matrix, dict) or not as_list(action_candidate_matrix.get("actions")):
        return [], []
    quality_by_id = action_quality_index_by_id(action_quality_report)
    quality_by_key = action_quality_index(action_quality_report)
    visible_cards: list[dict[str, Any]] = []
    hidden_cards: list[dict[str, Any]] = []
    handled_quality_ids: set[str] = set()

    for action in as_list(action_candidate_matrix.get("actions")):
        if not isinstance(action, dict):
            continue
        action_id = first_text(action.get("actionId"))
        key = (first_text(action.get("opportunityId")), first_text(action.get("actionType")))
        quality_action = quality_by_id.get(action_id) or quality_by_key.get(key) or {}
        if not quality_action:
            continue
        handled_quality_ids.add(first_text(quality_action.get("actionId"), action_id))
        context = contexts.get(first_text(action.get("opportunityId")), {})
        card = direct_action_card_from_p2(action, quality_action, context, product_by_id, category_profile=category_profile)
        if not first_text(card.get("opportunityId")):
            card["hiddenReason"] = "standalone_without_opportunity"
            hidden_cards.append(card)
        elif card.get("actionReadiness") in VISIBLE_ACTION_READINESS:
            visible_cards.append(card)
        else:
            card["hiddenReason"] = first_text(quality_action.get("hiddenReason"), default=card.get("actionReadiness"))
            hidden_cards.append(card)

    for quality_action in as_list(action_quality_report.get("actions")):
        if not isinstance(quality_action, dict):
            continue
        action_id = first_text(quality_action.get("actionId"))
        if not action_id or action_id in handled_quality_ids:
            continue
        if not first_text(quality_action.get("opportunityId")):
            continue
        if quality_action.get("readiness") in VISIBLE_ACTION_READINESS and first_text(quality_action.get("opportunityId")):
            continue
        card = direct_action_card_from_p2(
            quality_action,
            quality_action,
            contexts.get(first_text(quality_action.get("opportunityId")), {}),
            product_by_id,
            category_profile=category_profile,
        )
        card["hiddenReason"] = first_text(quality_action.get("hiddenReason"), default=card.get("actionReadiness"))
        hidden_cards.append(card)

    return visible_cards, hidden_cards


def action_specs_by_opportunity(chains: dict[str, dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    specs: dict[tuple[str, str], dict[str, Any]] = {}
    for opp_id, chain in chains.items():
        view = presentation(chain)
        for group_name in ("actionCards", "secondaryActionCards"):
            for card in as_list(view.get(group_name)):
                if not isinstance(card, dict):
                    continue
                skill = action_skill_for_card({"title": card.get("title")})
                if skill:
                    specs[(opp_id, skill)] = card
    return specs


def has_handoff_gaps(card: dict[str, Any], handoffs: dict[tuple[str, str], list[dict[str, Any]]]) -> bool:
    opp_id = str(card.get("opportunityId") or "")
    skill = action_skill_for_card(card)
    return any(as_list(handoff.get("materialGapRefs")) for handoff in handoffs.get((opp_id, skill), []))


def link_split_policy(resolved_pack: dict[str, Any]) -> dict[str, Any]:
    policy = resolved_pack.get("clientOpportunityPolicy") if isinstance(resolved_pack.get("clientOpportunityPolicy"), dict) else {}
    method = policy.get("linkSplitMethod") if isinstance(policy.get("linkSplitMethod"), dict) else {}
    return method


def link_dimension_label(value: Any) -> str:
    key = str(value or "").strip()
    return LINK_DIMENSION_LABELS.get(key, business_clean(key))


def link_dimensions_from_blueprint(blueprint: dict[str, Any]) -> list[str]:
    hints = blueprint.get("linkFissionHints") if isinstance(blueprint.get("linkFissionHints"), dict) else {}
    labels = [
        link_dimension_label(item.get("dimensionKey"))
        for item in as_list(hints.get("recommendedDimensions"))
        if isinstance(item, dict)
    ]
    labels = [label for label in labels if label and not re.search(r"\bdim_", label)]
    return unique_strings(labels)


def link_dimensions_from_policy(resolved_pack: dict[str, Any]) -> list[str]:
    method = link_split_policy(resolved_pack)
    labels = [
        first_text(item.get("label"), link_dimension_label(item.get("key")))
        for item in as_list(method.get("dimensions"))
        if isinstance(item, dict)
    ]
    return unique_strings([business_clean(label) for label in labels if label])


def link_recommended_dimensions(
    resolved_pack: dict[str, Any],
    blueprint: dict[str, Any],
) -> list[str]:
    return (
        link_dimensions_from_blueprint(blueprint)
        or link_dimensions_from_policy(resolved_pack)
        or LINK_DIMENSION_DEFAULTS
    )


def link_fission_items(
    resolved_pack: dict[str, Any],
    blueprint: dict[str, Any],
    *,
    category_profile: dict[str, Any] | None = None,
) -> list[str]:
    use_category_profile = category_profile if category_profile_has_rendering_config(category_profile) else None
    method = link_split_policy(resolved_pack)
    recommended_dimensions = link_recommended_dimensions(resolved_pack, blueprint)
    selected_guardrails = [
        "标题至少 2 个关键词不同",
        "主图/详情错开",
        "SKU 命名不同",
        "真实货号分开",
        "上架错峰",
    ]
    priority_dims = recommended_dimensions[:2]
    secondary_dims = recommended_dimensions[2:]
    priority_label = " / ".join(priority_dims) if priority_dims else "（待补）"
    items: list[str] = []
    items.append(f"本机会推荐拆分维度：{' / '.join(recommended_dimensions) if recommended_dimensions else '（待补）'}。")
    items.append(
        f"先测：{priority_label}（首轮只跑这 2 个维度，避免变量爆炸）。"
    )
    if secondary_dims:
        items.append(
            f"后续：" + " / ".join(secondary_dims) + "（首轮收敛后再排期，不与首轮混跑）。"
        )
    if use_category_profile:
        link_terms = category_link_terms(use_category_profile)
        for dimension in LINK_DIMENSION_DEFAULTS:
            values = link_terms.get(dimension) or []
            if not values:
                continue
            suffix = "做价格带对照" if dimension == "价" else ""
            items.append(f"{dimension}：{'、'.join(values)}{('，' + suffix) if suffix else ''}。")
    else:
        items.extend([
            "词：高颅顶、遮白发、裸感无边、轻薄自然。",
            "价：自有低价承接款与榜单约 ¥199 标杆款做价格带对照。",
            "图：真人试戴前后对比、发缝/网底近景、真实评价/买家秀。",
            "人：发量焦虑、遮白发、担心假发感的女性用户。",
            "场：抖音种草后询问链接/色号/购买入口。",
            "性：高颅顶、遮白发、轻薄透明、自然无感。",
        ])
    items.append("客户策略约束：" + "；".join(selected_guardrails) + "。")
    return [strip_old_category_terms(item, use_category_profile) for item in items if strip_old_category_terms(item, use_category_profile)]


def link_variant_plan(
    priority_dims: list[str] | None = None,
    *,
    category_profile: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """首轮链接裂变变体计划。

    只渲染 priority_dims 内的维度（默认前 2 个），避免在低销款上一次性铺 19 个变量组。
    其余维度收入下方「待排期」清单（由调用层渲染）。
    """
    use_category_profile = category_profile if category_profile_has_rendering_config(category_profile) else None
    if use_category_profile:
        terms = category_link_terms(use_category_profile)
        all_variants: list[tuple[str, str, str]] = []
        for dimension, values in terms.items():
            for value in values[:4]:
                if dimension == "词":
                    instruction = f"标题/链接名突出{value}，其他价格、主图和商品保持一致。"
                elif dimension == "价":
                    instruction = f"用{value}承接，和其他价格组做价格带对照。"
                elif dimension == "图":
                    instruction = f"主图或首屏突出{value}，标题和价格保持一致。"
                elif dimension == "人":
                    instruction = f"链接文案面向{value}，其他变量保持一致。"
                elif dimension == "场":
                    instruction = f"承接{value}场景，链接名和首屏突出对应下单路径。"
                else:
                    instruction = f"卖点突出{value}，其他变量保持一致。"
                all_variants.append((dimension, value, instruction))
    else:
        all_variants = [
            ("词", "高颅顶", "标题/链接名突出高颅顶，其他价格、主图和商品保持一致。"),
            ("词", "遮白发", "标题/链接名突出遮白发，其他价格、主图和商品保持一致。"),
            ("词", "裸感无边", "标题/链接名突出裸感无边，其他价格、主图和商品保持一致。"),
            ("词", "轻薄自然", "标题/链接名突出轻薄自然，其他价格、主图和商品保持一致。"),
            ("价", "自有低价承接款", "用自有低价款承接，和约 ¥199 标杆款做价格带对照。"),
            ("价", "约 ¥199 标杆款", "用榜单约 ¥199 标杆价格做对照，主图和标题变量尽量保持一致。"),
            ("图", "真人前后对比", "主图使用真人试戴前后对比，标题和价格保持一致。"),
            ("图", "发缝网底近景", "主图使用发缝/网底近景，标题和价格保持一致。"),
            ("图", "买家秀评价", "主图或首屏突出真实评价/买家秀，标题和价格保持一致。"),
            ("人", "发量焦虑", "链接文案面向发量焦虑用户，其他变量保持一致。"),
            ("人", "遮白发", "链接文案面向遮白发用户，其他变量保持一致。"),
            ("人", "担心假发感", "链接文案面向担心厚重不自然/假发感用户，其他变量保持一致。"),
            ("场", "评论区询问链接", "承接抖音内容评论区询问链接的购买入口。"),
            ("场", "色号咨询", "承接色号/发色匹配咨询，链接首屏先回答色号选择。"),
            ("场", "购买入口", "承接找不到购买入口的问题，链接名和首屏突出下单路径。"),
            ("性", "高颅顶", "卖点突出高颅顶效果，其他变量保持一致。"),
            ("性", "遮白发", "卖点突出遮白发效果，其他变量保持一致。"),
            ("性", "轻薄透明", "卖点突出轻薄透明和网底近景证明，其他变量保持一致。"),
            ("性", "自然无感", "卖点突出自然无感和真人前后对比，其他变量保持一致。"),
        ]
    allowed = set(priority_dims or LINK_DIMENSION_DEFAULTS[:2])
    return [
        {
            "dimension": dimension,
            "variableValue": strip_old_category_terms(value, use_category_profile),
            "linkListInstruction": strip_old_category_terms(instruction, use_category_profile),
        }
        for dimension, value, instruction in all_variants
        if dimension in allowed and strip_old_category_terms(value, use_category_profile)
    ]


def link_variant_backlog(secondary_dims: list[str]) -> list[str]:
    """次要维度的折叠提示，首轮不展开变体行，避免 19 维爆炸。"""
    if not secondary_dims:
        return []
    dim_label = "、".join(secondary_dims)
    return [
        f"待排期维度：{dim_label}（首轮收敛、出归因结论后再排期，不与首轮混跑）。",
    ]


def link_variant_items(plan: list[dict[str, str]]) -> list[str]:
    return [
        f"裂变依据：{item['variableValue']}（{item['dimension']}）；做法：{item['linkListInstruction']}"
        for item in plan
        if item.get("dimension") and item.get("variableValue")
    ]


def normalize_action_card_for_brief(
    card: dict[str, Any],
    handoffs: dict[tuple[str, str], list[dict[str, Any]]],
    resolved_pack: dict[str, Any],
    blueprints: dict[str, dict[str, Any]],
    contexts: dict[str, dict[str, Any]],
    action_specs: dict[tuple[str, str], dict[str, Any]],
    image_by_id: dict[str, str],
    image_by_title: dict[str, str],
) -> dict[str, Any]:
    card = dict(card)
    title = str(card.get("title") or "")
    text = section_text(as_list(card.get("sections")))
    has_gaps = has_handoff_gaps(card, handoffs) or "暂时做不了" in text or "先补证据" in text
    opp_id = str(card.get("opportunityId") or "")
    skill = action_skill_for_card(card)
    context = contexts.get(opp_id, {})
    action_spec = action_specs.get((opp_id, skill), {})

    if "补视觉证明素材" in title:
        card["status"] = PROOF_FIRST_STATUS
        replace_section(
            card,
            "具体动作",
            make_section(
                "具体动作",
                items=[
                    "主图：补拍真人试戴前后对比、发缝/网底近景、真实评价/买家秀和材质/轻薄工艺细节。",
                    "短视频：补拍真实使用场景、真人试戴前后对比、发缝/网底近景和评价证明素材，再输出正式分镜。",
                ],
            ),
        )
        replace_section(
            card,
            "缺什么/阻断原因",
            make_section(
                "缺什么/阻断原因",
                items=["缺少真人试戴前后对比、发缝/网底近景、真实评价/买家秀证明；补齐前不输出主图或短视频正式方案。"],
            ),
        )
        return finalize_action_card_for_brief(card, context, action_spec, image_by_id, image_by_title)

    if "详情页" in title and has_gaps:
        card["status"] = SYNC_PROOF_STATUS
        replace_section(
            card,
            "为什么要做",
            make_section("为什么要做", items=["详情页证明顺序可以先搭好：先讲用户购买任务，再讲高颅顶、遮白发、轻薄自然卖点，最后承接评价和购买顾虑。"]),
        )
        replace_section(
            card,
            "现在怎么做",
            make_section("现在怎么做", items=["可先做详情页结构和文案顺序，形成可执行页面框架；视觉证明素材补齐后再上线或放大。"]),
        )
        replace_section(
            card,
            "先补什么",
            make_section("先补什么", items=["视觉证明素材补齐后发布强证明版本：真人试戴前后对比、发缝/网底近景、真实评价/买家秀。"]),
        )
        return finalize_action_card_for_brief(card, context, action_spec, image_by_id, image_by_title)

    if "内容种草" in title and has_gaps:
        card["status"] = SYNC_PROOF_STATUS
        replace_section(
            card,
            "为什么要做",
            make_section("为什么要做", items=["内容种草脚本可以先确定叙事结构：从发量焦虑和购买顾虑进入，再用真人近景证明承接自然轻薄效果。"]),
        )
        replace_section(
            card,
            "现在怎么做",
            make_section("现在怎么做", items=["可先做脚本框架、镜头顺序和口播要点；视觉证明素材补齐后再拍摄发布或放大投放。"]),
        )
        replace_section(
            card,
            "先补什么",
            make_section("先补什么", items=["先补真人试戴前后对比、发缝/网底近景、真实评价/买家秀，再输出正式拍摄版脚本。"]),
        )
        return finalize_action_card_for_brief(card, context, action_spec, image_by_id, image_by_title)

    if "链接分流" in title:
        if has_gaps:
            card["status"] = SYNC_PROOF_STATUS
        blueprint = blueprints.get(str(card.get("opportunityId") or ""), {})
        recommended = link_recommended_dimensions(resolved_pack, blueprint)
        priority_dims = recommended[:2]
        secondary_dims = recommended[2:]
        variants = link_variant_plan(priority_dims)
        card["linkVariantPlan"] = variants
        replace_section(
            card,
            "为什么要做",
            make_section("为什么要做", items=["客户策略强调一品百链接裂变；当前机会适合用同一核心商品拆不同关键词、价格带、主图、人群、场景和卖点，验证哪类承接更能转化。"]),
        )
        replace_section(
            card,
            "现在怎么做",
            make_section("现在怎么做", items=[
                f"首轮只跑：{' / '.join(priority_dims) if priority_dims else '（待补）'}（每组只改这一个变量，其余保持一致），观察点击、加购、成交和退款；首轮收敛后再排期"
                + (f"：{' / '.join(secondary_dims)}。" if secondary_dims else "其余维度。"),
            ]),
        )
        replace_section(
            card,
            "先补什么",
            make_section("先补什么", items=["同步补充跨平台用户原话/评论证据和交易/复购验证证据，用来判断哪组链接值得继续放大。"]),
        )
        replace_section(
            card,
            "链接裂变方案",
            make_section(
                "链接裂变方案",
                items=link_fission_items(resolved_pack, blueprint),
            ),
        )
        backlog_items = link_variant_backlog(secondary_dims)
        variant_items = link_variant_items(variants) + backlog_items
        replace_section(
            card,
            "链接裂变做法",
            make_section("链接裂变做法", items=variant_items),
        )
        remove_sections(card, {"链接变量表"})
        return finalize_action_card_for_brief(card, context, action_spec, image_by_id, image_by_title)

    if ("新品" in title or "改品" in title) and has_gaps:
        card["status"] = SYNC_PROOF_STATUS
        replace_section(
            card,
            "为什么要做",
            make_section("为什么要做", items=["新品/改品验证可先形成小样或 SKU 假设，但是否放大需要补足需求覆盖和交易验证。"]),
        )
        replace_section(
            card,
            "现在怎么做",
            make_section("现在怎么做", items=["可先定义验证对象、卖点和价格带；补齐跨平台用户原话/评论证据后，再决定是否进入正式立项。"]),
        )
        replace_section(
            card,
            "先补什么",
            make_section("先补什么", items=["补跨平台用户原话/评论证据、交易/复购验证证据，避免只凭单平台评论做新品判断。"]),
        )
    return finalize_action_card_for_brief(card, context, action_spec, image_by_id, image_by_title)


def normalize_action_cards_for_brief(
    cards: list[dict[str, Any]],
    handoffs: list[dict[str, Any]],
    resolved_pack: dict[str, Any],
    blueprint_doc: dict[str, Any],
    contexts: dict[str, dict[str, Any]],
    action_specs: dict[tuple[str, str], dict[str, Any]],
    image_by_id: dict[str, str],
    image_by_title: dict[str, str],
) -> list[dict[str, Any]]:
    handoffs_by_skill = handoff_by_skill(handoffs)
    blueprints = blueprint_by_opportunity(blueprint_doc)
    return [
        normalize_action_card_for_brief(
            card,
            handoffs_by_skill,
            resolved_pack,
            blueprints,
            contexts,
            action_specs,
            image_by_id,
            image_by_title,
        )
        for card in cards
    ]


def build_opportunity_details(
    ranked_list: list[dict[str, Any]],
    chains: dict[str, dict[str, Any]],
    canvases: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for ranked in ranked_list:
        opp_id = str(ranked.get("opportunityId") or "")
        cards = stage_cards(canvases.get(opp_id, {}), "opportunity_center")
        if not cards:
            chain = chains.get(opp_id, {})
            pv = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
            opp_card = pv.get("opportunityCard") if isinstance(pv.get("opportunityCard"), dict) else {}
            sections: list[dict[str, Any]] = []
            if opp_card:
                what = business_clean(opp_card.get("what"))
                why = business_clean(opp_card.get("whyWorthDoing"))
                how = business_clean(opp_card.get("howItCame"))
                if what or why or how:
                    rows: list[dict[str, str]] = []
                    if what:
                        rows.append({"label": "机会主题", "value": what})
                    if why:
                        rows.append({"label": "为什么值得做", "value": why})
                    if how:
                        rows.append({"label": "洞察来源", "value": how})
                    sections.append({"title": "机会概览", "rows": rows})
                key_evidence = as_list(opp_card.get("keyEvidence"))
                if key_evidence:
                    sections.append({"title": "关键证据", "items": [business_clean(e) for e in key_evidence if e]})
                gap_summary = business_clean(opp_card.get("gapSummary"))
                if gap_summary:
                    sections.append({"title": "差距分析", "items": [gap_summary]})
            out.append({
                "opportunityId": opp_id,
                "title": business_clean(first_text(chain.get("title"), default="机会卡详情")),
                "summary": opportunity_takeaway(chain),
                "sections": sections,
            })
            continue
        for card in cards:
            sections = keep_sections(
                clean_detail_sections(card.get("detailSections")),
                allowed_titles=OPPORTUNITY_DETAIL_SECTION_TITLES,
            )
            out.append({
                "opportunityId": opp_id,
                "title": business_clean(card.get("title")),
                "summary": business_clean(card.get("summary")),
                "sections": enrich_opportunity_detail_sections(sections),
            })
    return out


def enrich_opportunity_detail_sections(sections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    proof_text = concrete_visual_proof_text()
    for section in sections:
        next_section = {
            "title": section.get("title"),
            "rows": [dict(row) for row in as_list(section.get("rows")) if isinstance(row, dict)],
            "items": list(as_list(section.get("items"))),
        }
        title = str(next_section.get("title") or "")
        if title == "一句话决策":
            for row in next_section["rows"]:
                value = business_clean(row.get("value"))
                if "视觉证明" in value and "具体补" not in value:
                    row["value"] = f"{value}（具体补：{proof_text}）"
            judgment_value = ""
            action_value = ""
            other_rows: list[dict[str, Any]] = []
            for row in next_section["rows"]:
                label = business_clean(row.get("label"))
                value = business_clean(row.get("value"))
                if label == "判断":
                    judgment_value = value
                elif label == "建议动作":
                    action_value = value
                else:
                    other_rows.append(row)
            if judgment_value and action_value:
                action_core = action_value.replace("建议动作：", "").strip()
                if action_core and (action_core in judgment_value or sentence_part(action_core) in judgment_value):
                    conclusion_value = judgment_value
                else:
                    conclusion_value = "；".join(part for part in (sentence_part(judgment_value), sentence_part(action_core)) if part)
                next_section["rows"] = [{"label": "结论", "value": business_clean(conclusion_value)}, *other_rows]
            if not any("具体补什么" in str(item) for item in next_section["items"]):
                next_section["items"].append(f"具体补什么：{proof_text}")
        if title == "补证待办" and not any("厚薄/透气孔" in str(item) for item in next_section["items"]):
            next_section["items"].append(
                "补视觉证明素材：先补：真人试戴前后对比、发缝/网底近景、厚薄/透气孔近景、发色匹配和自然过渡、真实评价/买家秀、购买顾虑回答；补完解锁：主图、详情页、短视频正式放大；建议负责：摄影 + 运营；预计：3-5 天"
            )
        out.append(next_section)
    return out


def build_action_cards_from_canvas(
    ranked_list: list[dict[str, Any]],
    canvases: dict[str, dict[str, Any]],
    chains: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    chains = chains or {}
    for ranked in ranked_list:
        opp_id = str(ranked.get("opportunityId") or "")
        canvas_cards = stage_cards(canvases.get(opp_id, {}), "action_derivation")
        if canvas_cards:
            for card in canvas_cards:
                sections = keep_sections(
                    clean_detail_sections(card.get("detailSections")),
                    excluded_titles=ACTION_DETAIL_SECTION_EXCLUDE_TITLES,
                )
                out.append({
                    "opportunityId": opp_id,
                    "title": business_clean(card.get("title")),
                    "summary": business_clean(card.get("summary")),
                    "status": business_clean(card.get("status")),
                    "sections": sections,
                })
            continue
        chain = chains.get(opp_id, {})
        pv = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
        for action in as_list(pv.get("actionCards")):
            if not isinstance(action, dict):
                continue
            sections = action_sections_from_presentation(action)
            out.append({
                "opportunityId": opp_id,
                "title": business_clean(action.get("title")),
                "summary": business_clean(first_text(action.get("summary"), action.get("actionSummary"))),
                "status": business_clean(action.get("status")),
                "sections": sections,
            })
    return out


def action_sections_from_presentation(action: dict[str, Any]) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    rows: list[dict[str, str]] = []
    for label, key in (
        ("先做什么", "doNow"),
        ("具体步骤", "actionSummary"),
        ("为什么做", "whyDoThis"),
        ("预期影响", "expectedImpact"),
        ("验收指标", "validationMetric"),
        ("解决差距", "gapSolved"),
        ("表达侧重", "expressionFocus"),
    ):
        value = business_clean(action.get(key))
        if value:
            rows.append({"label": label, "value": value})
    if rows:
        sections.append({"title": "动作要点", "rows": rows})
    steps = [business_clean(step) for step in as_list(action.get("concreteSteps")) if step]
    steps = [s for s in steps if s]
    if steps:
        sections.append({"title": "具体动作", "items": steps})
    prereq = [business_clean(p) for p in as_list(action.get("prerequisiteTodo")) if p]
    prereq = [p for p in prereq if p]
    if prereq:
        sections.append({"title": "先补什么", "items": prereq})
    source_facts = [business_clean(f) for f in as_list(action.get("sourcePathFacts")) if f]
    source_facts = [f for f in source_facts if f]
    if source_facts:
        sections.append({"title": "证据路径", "items": source_facts})
    return sections


def concrete_materials_from_text(text: str, category_profile: dict[str, Any] | None = None) -> list[str]:
    materials: list[str] = []
    if "用户原话" in text or "评论" in text or "不同平台" in text:
        materials.append("跨平台用户原话/评论证据")
    if "交易验证" in text or "复购" in text or "成交" in text:
        materials.append("交易/复购验证证据")
    if "前后对比" in text or "试戴" in text:
        materials.append("真人试戴前后对比")
    if "网底" in text or "发缝" in text or "近景" in text:
        materials.append("发缝/网底近景")
    if "买家秀" in text or "评价" in text or "口碑" in text:
        materials.append("真实评价/买家秀")
    if "材质" in text or "轻薄" in text or "工艺" in text:
        materials.append("材质/轻薄工艺细节")
    if "真实使用场景" in text or "使用场景" in text:
        materials.append("真实使用场景")
    if ("缺视觉证据" in text or "视觉证明" in text or "证明素材" in text) and not materials:
        materials.extend(category_visual_proof_tasks(category_profile))
    return unique_strings([strip_old_category_terms(item, category_profile) for item in materials if strip_old_category_terms(item, category_profile)])


def material_source_text(card: dict[str, Any]) -> str:
    parts: list[str] = [str(card.get("status") or "")]
    for section in as_list(card.get("sections")):
        if not isinstance(section, dict):
            continue
        title = str(section.get("title") or "")
        if not any(keyword in title for keyword in ("先补", "缺什么", "具体动作", "具体验收", "解决差距")):
            continue
        parts.append(title)
        for row in as_list(section.get("rows")):
            if isinstance(row, dict):
                parts.append(str(row.get("label") or ""))
                parts.append(str(row.get("value") or ""))
        parts.extend(str(item or "") for item in as_list(section.get("items")))
    return " ".join(parts)


def build_material_todos(
    action_cards: list[dict[str, Any]],
    category_profile: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], dict[str, Any]] = {}
    for card in action_cards:
        text = material_source_text(card)
        materials = concrete_materials_from_text(text, category_profile=category_profile)
        needs_material = (
            "需补" in str(card.get("status") or "")
            or "先补" in text
            or "缺少" in text
            or "补拍" in text
            or "补充" in text
        )
        if not needs_material or not materials:
            continue
        opp_id = str(card.get("opportunityId") or "")
        if "视觉" in text or "主图" in text or "短视频" in text:
            title = "补视觉证明素材"
            proof_labels = "、".join(category_visual_proof_tasks(category_profile)[:4])
            why = f"用于补齐{proof_labels or '核心卖点'}证明，补完后再输出主图或短视频正式方案。"
        elif "需求证据" in text or "口碑" in text:
            title = "补用户口碑和购买决策证据"
            why = "用于补强需求覆盖和购买决策判断，降低动作放大的不确定性。"
        else:
            title = "补动作依赖材料"
            why = "用于补齐该动作执行前缺失的业务证据。"
        key = (opp_id, title)
        item = grouped.setdefault(key, {
            "opportunityId": opp_id,
            "title": title,
            "materials": [],
            "impactActions": [],
            "why": why,
        })
        item["materials"] = unique_strings([*as_list(item.get("materials")), *materials])
        item["impactActions"] = unique_strings([*as_list(item.get("impactActions")), str(card.get("title") or "")])
    out: list[dict[str, Any]] = []
    for item in grouped.values():
        materials = as_list(item.get("materials"))
        actions = as_list(item.get("impactActions"))
        item["text"] = f"{item.get('title')}：补{ '、'.join(materials) }；影响动作：{'、'.join(actions)}"
        out.append(item)
    return out


def material_todos_from_hidden_action_cards(hidden_cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], dict[str, Any]] = {}
    for card in hidden_cards:
        if not isinstance(card, dict):
            continue
        opp_id = first_text(card.get("opportunityId"))
        if not opp_id:
            continue
        action_title = first_text(card.get("title"), default="动作卡")
        materials = unique_strings([
            *as_list(card.get("dataRequirements")),
            *as_list(card.get("missingProofTasks")),
            *concrete_materials_from_text(material_source_text(card)),
        ])
        if not materials:
            materials = ["补齐该动作进入可执行状态所需的数据和证明材料"]
        key = (opp_id, f"{action_title}：补齐后再执行")
        item = grouped.setdefault(key, {
            "opportunityId": opp_id,
            "title": key[1],
            "materials": [],
            "impactActions": [],
            "why": "该动作在动作质量评估中还未达到可立即执行或可先验证，先进入待补材料或基础诊断。",
            "source": "action_quality_report",
            "readiness": first_text(card.get("actionReadiness"), default="data_needed"),
            "readinessReasons": unique_strings(card.get("readinessReasons")),
        })
        item["materials"] = unique_strings([*as_list(item.get("materials")), *materials])
        item["impactActions"] = unique_strings([*as_list(item.get("impactActions")), action_title])

    out: list[dict[str, Any]] = []
    for item in grouped.values():
        materials = as_list(item.get("materials"))
        actions = as_list(item.get("impactActions"))
        item["text"] = f"{item.get('title')}：补{'、'.join(materials)}；补完影响：{'、'.join(actions)}"
        out.append(item)
    return out


def merge_material_todos(*groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[tuple[str, str], dict[str, Any]] = {}
    for group in groups:
        for item in group:
            if not isinstance(item, dict):
                continue
            key = (first_text(item.get("opportunityId")), first_text(item.get("title")))
            if key not in merged:
                merged[key] = dict(item)
                merged[key]["materials"] = unique_strings(item.get("materials"))
                merged[key]["impactActions"] = unique_strings(item.get("impactActions"))
                continue
            merged[key]["materials"] = unique_strings([
                *as_list(merged[key].get("materials")),
                *as_list(item.get("materials")),
            ])
            merged[key]["impactActions"] = unique_strings([
                *as_list(merged[key].get("impactActions")),
                *as_list(item.get("impactActions")),
            ])
    return list(merged.values())


def build_rating_basis(
    ranked_cards: dict[str, dict[str, Any]],
    blueprint_doc: dict[str, Any],
    action_plan: dict[str, Any],
    translations: dict[str, Any],
    gap_labels: dict[str, str],
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    blueprints = blueprint_by_opportunity(blueprint_doc)
    for opp_id, ranked in ranked_cards.items():
        blueprint = blueprints.get(opp_id, {})
        trace = (blueprint.get("sourceTrace") or {}).get("fiveDimensionTrace") or blueprint.get("fiveDimensionTrace") or {}
        dims: list[dict[str, Any]] = []
        for raw_dim in ("demand", "trend", "visual", "shelf", "metric"):
            item = trace.get(raw_dim) if isinstance(trace, dict) else {}
            item = item if isinstance(item, dict) else {}
            q = str(item.get("qualityStatus") or "missing")
            status = tr(translations, "qualityStatus", q, "弱")
            if raw_dim == "metric":
                evidence_count = len(as_list(item.get("metricGroups"))) + len(as_list(item.get("dimensionFactRefs")))
                gaps = [w for w in as_list(item.get("warnings")) if w]
            elif raw_dim == "visual":
                evidence_count = len(as_list(item.get("evidenceIds")))
                gaps = visual_gap_labels(opp_id, action_plan, translations, gap_labels)
            else:
                evidence_count = len(as_list(item.get("evidenceIds")))
                gaps = []
            dims.append({
                "dimension": tr(translations, "dimension", raw_dim, raw_dim),
                "status": status,
                "statusDetail": tr(translations, "qualityStatusDetail", q, status),
                "evidenceCount": evidence_count,
                "gaps": gaps,
            })
        band = str(ranked.get("scoreBand") or "")
        score = score_value(ranked)
        out.append({
            "opportunityId": opp_id,
            "overallLabel": tr(translations, "scoreBand", band, band),
            "score": score if score is not None else 0,
            "scoreText": f"{score}分" if score is not None else "暂无数字分",
            "dimensions": dims,
        })
    return out


def build_score_explanation(
    ranked_card: dict[str, Any],
    optimizer_item: dict[str, Any] | None = None,
) -> dict[str, Any]:
    optimizer_item = optimizer_item if isinstance(optimizer_item, dict) else {}
    base_trace = ranked_card.get("baseScoreTrace") if isinstance(ranked_card.get("baseScoreTrace"), dict) else {}
    dimension_scores = base_trace.get("dimensionScores") if isinstance(base_trace.get("dimensionScores"), dict) else {}
    dimension_weights = base_trace.get("dimensionWeights") if isinstance(base_trace.get("dimensionWeights"), dict) else {}
    score = score_value(ranked_card)
    raw_score = ranked_card.get("clientAdjustedWeightedScore")
    score_source = "clientAdjustedWeightedScore"
    if not isinstance(raw_score, (int, float)):
        raw_score = ranked_card.get("baseWeightedScore")
        score_source = "baseWeightedScore"
    if not isinstance(raw_score, (int, float)):
        raw_score = base_trace.get("weightedScore")
        score_source = "baseScoreTrace.weightedScore"

    dimensions: list[dict[str, Any]] = []
    for key, value in dimension_scores.items():
        if not isinstance(value, (int, float)):
            continue
        weight = dimension_weights.get(key)
        contribution = float(value) * float(weight) if isinstance(weight, (int, float)) else None
        dimensions.append({
            "dimension": key,
            "label": SCORE_DIMENSION_LABELS.get(key, key),
            "score": score_percent(value),
            "weight": weight,
            "contribution": score_percent(contribution) if contribution is not None else None,
            "text": (
                f"{SCORE_DIMENSION_LABELS.get(key, key)}：{score_display(value)}"
                + (f"，权重 {float(weight):.3g}" if isinstance(weight, (int, float)) else "")
            ),
        })

    optimizer_trace = optimizer_item.get("scoreTrace") if isinstance(optimizer_item.get("scoreTrace"), dict) else {}
    optimizer_scores = [
        {
            "dimension": key,
            "label": OPTIMIZER_SCORE_LABELS.get(key, key),
            "score": score_percent(value),
            "text": f"{OPTIMIZER_SCORE_LABELS.get(key, key)}：{score_display(value)}",
        }
        for key, value in optimizer_trace.items()
        if isinstance(value, (int, float))
    ]
    required_evidence = unique_strings([
        *as_list(ranked_card.get("requiredEvidence")),
        *as_list(optimizer_item.get("reverseEvidence")),
    ])
    low_dimensions = [
        item for item in dimensions
        if isinstance(item.get("score"), int) and item.get("score") < MIN_VISIBLE_OPPORTUNITY_SCORE
    ]
    threshold_gap = MIN_VISIBLE_OPPORTUNITY_SCORE - score if isinstance(score, int) else None
    why = ""
    if isinstance(score, int) and score < MIN_VISIBLE_OPPORTUNITY_SCORE:
        low_labels = "、".join(item.get("label") for item in low_dimensions[:4] if item.get("label"))
        proof_gaps = "、".join(required_evidence[:4])
        why = (
            f"本机会当前为{score}分，低于{MIN_VISIBLE_OPPORTUNITY_SCORE}分可见阈值"
            + (f"，差{threshold_gap}分" if isinstance(threshold_gap, int) else "")
            + (f"。主要拉低项：{low_labels}" if low_labels else "")
            + (f"。需补证：{proof_gaps}" if proof_gaps else "")
            + "。"
        )
    elif isinstance(score, int):
        why = f"本机会当前为{score}分，达到{MIN_VISIBLE_OPPORTUNITY_SCORE}分可见阈值。"
    return {
        "displayScore": score,
        "scoreSource": score_source,
        "rawScore": raw_score,
        "visibleThreshold": MIN_VISIBLE_OPPORTUNITY_SCORE,
        "thresholdGap": threshold_gap,
        "scoreBand": ranked_card.get("scoreBand"),
        "scoreBandLabel": ranked_card.get("scoreBandLabel"),
        "recommendationLabel": ranked_card.get("recommendationLabel"),
        "decision": base_trace.get("decision"),
        "rankingReason": business_clean(ranked_card.get("rankingReason")),
        "why": why,
        "dimensionScores": dimensions,
        "optimizerScoreTrace": optimizer_scores,
        "requiredEvidence": required_evidence,
    }


def rating_basis_by_opportunity(rating_basis: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("opportunityId")): item
        for item in rating_basis
        if isinstance(item, dict) and item.get("opportunityId")
    }


def market_by_opportunity(market: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("opportunityId")): item
        for item in market
        if isinstance(item, dict) and item.get("opportunityId")
    }


def opportunity_detail_by_opportunity(details: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("opportunityId")): item
        for item in details
        if isinstance(item, dict) and item.get("opportunityId")
    }


def linked_signal_counts(chain: dict[str, Any]) -> tuple[int, list[str], list[str]]:
    provenance = chain.get("themeProvenance") if isinstance(chain.get("themeProvenance"), dict) else {}
    linked = provenance.get("linkedSignalRefs") if isinstance(provenance.get("linkedSignalRefs"), dict) else {}
    present: list[str] = []
    missing: list[str] = []
    for signal_type in ("demand", "trend", "visual", "shelf"):
        if as_list(linked.get(signal_type)):
            present.append(signal_type)
        else:
            missing.append(signal_type)
    return len(present), present, missing


def weak_dimension_names(rating: dict[str, Any]) -> list[str]:
    return [
        business_clean(dim.get("dimension"))
        for dim in as_list(rating.get("dimensions"))
        if isinstance(dim, dict) and business_clean(dim.get("status")) == "弱"
    ]


def opportunity_readiness(
    conclusion: dict[str, Any],
    rating: dict[str, Any],
    chain: dict[str, Any],
) -> tuple[str, list[str]]:
    provenance = chain.get("themeProvenance") if isinstance(chain.get("themeProvenance"), dict) else {}
    origin = str(provenance.get("origin") or "").strip()
    signal_count, _, missing_signals = linked_signal_counts(chain)
    weak_dims = weak_dimension_names(rating)
    reasons: list[str] = []
    if origin == "emergent":
        reasons.append("本轮涌现主题，仍需补证")
    if signal_count < 3:
        reasons.append("关键证据链不足 3 类")
    if len(weak_dims) > 1:
        reasons.append("五维评级存在多个弱项")
    if missing_signals:
        reasons.extend(signal_missing_label(signal) for signal in missing_signals)
    if origin in {"seed", "mixed"} and signal_count >= 3 and len(weak_dims) <= 1:
        return "validated", unique_strings(reasons)
    return "candidate_needs_proof", unique_strings(reasons)


def signal_missing_label(signal_type: str) -> str:
    return {
        "demand": "缺需求信号",
        "trend": "缺趋势信号",
        "visual": "缺视觉证明",
        "shelf": "缺货架承接证据",
        "metric": "缺我方能力佐证",
    }.get(signal_type, "缺业务证据")


def dimension_missing_label(dimension: str) -> str:
    if "需求" in dimension:
        return "缺需求信号"
    if "趋势" in dimension:
        return "缺趋势信号"
    if "视觉" in dimension:
        return "缺视觉证明"
    if "货架" in dimension:
        return "缺货架承接证据"
    if "适配" in dimension or "我方" in dimension:
        return "缺我方能力佐证"
    return "缺业务证据"


def candidate_title(conclusion: dict[str, Any], chain: dict[str, Any]) -> str:
    provenance = chain.get("themeProvenance") if isinstance(chain.get("themeProvenance"), dict) else {}
    label = business_clean(provenance.get("label"))
    text = business_clean(first_text(label, conclusion.get("category"), conclusion.get("takeaway")))
    if "视觉" in text or "真人" in text or "近景" in text:
        return "真人近景证明候选"
    if "轻薄" in text or "购买" in text or "入口" in text or "品牌" in text:
        return "轻薄自然购买入口候选"
    if "高颅顶" in text or "遮白发" in text:
        return "高颅顶遮白发优化机会"
    return short_phrase(text, "待补证候选机会", 14)


def missing_proof_tasks(
    conclusion: dict[str, Any],
    rating: dict[str, Any],
    chain: dict[str, Any],
    category_profile: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    _, _, missing_signals = linked_signal_counts(chain)
    labels: list[str] = [signal_missing_label(signal) for signal in missing_signals]
    for dim in as_list(rating.get("dimensions")):
        if not isinstance(dim, dict):
            continue
        if business_clean(dim.get("status")) == "弱":
            labels.append(dimension_missing_label(business_clean(dim.get("dimension"))))
        labels.extend(business_clean(gap) for gap in as_list(dim.get("gaps")) if business_clean(gap))
    labels = unique_strings(labels)
    if not labels:
        labels = ["缺业务证据"]

    visual_proof_items = category_visual_proof_tasks(category_profile)
    visual_proof_text = "、".join(visual_proof_items[:3]) if visual_proof_items else "真实场景、结构近景和评价反馈"
    task_templates = {
        "缺视觉证明": {
            "title": "补视觉证明",
            "what": f"补{visual_proof_text}。",
            "verify": "看主图点击、视频完播、收藏加购和咨询转化是否改善。",
            "unlocks": "主图、详情页、短视频和内容脚本的强证明版本。",
        },
        "缺视觉证据": {
            "title": "补视觉证明",
            "what": f"补{visual_proof_text}。",
            "verify": "看主图点击、视频完播、收藏加购和咨询转化是否改善。",
            "unlocks": "主图、详情页、短视频和内容脚本的强证明版本。",
        },
        "缺货架承接证据": {
            "title": "补货架承接证据",
            "what": "补竞品/自有商品标题、主图、价格带、销量和评价承接对照。",
            "verify": "看该主题是否已有成交承接，还是只停留在内容/评论假设。",
            "unlocks": "标题首屏、详情页和链接分流测试。",
        },
        "缺趋势信号": {
            "title": "补趋势信号",
            "what": "补月环比、同比、搜索热度或榜单变化，确认不是单点内容热度。",
            "verify": "看趋势是否连续增长，是否能支撑短周期验证优先级。",
            "unlocks": "内容放大、链接裂变和新品/改品验证。",
        },
        "缺需求信号": {
            "title": "补需求信号",
            "what": "补跨平台评论、客服咨询、购买问答和复购/退货原因。",
            "verify": "看用户是否真的表达购买任务，而不是只被视觉内容吸引。",
            "unlocks": "机会正式评级和动作放大。",
        },
        "缺我方能力佐证": {
            "title": "补我方能力佐证",
            "what": "补自有 SKU、素材、价格带、库存和履约能力对照。",
            "verify": "看现有商品是否能低成本承接，还是需要开新品/改品。",
            "unlocks": "自有商品优化和新品立项判断。",
        },
    }
    tasks: list[dict[str, Any]] = []
    for label in labels:
        template = task_templates.get(label, {
            "title": label,
            "what": "补齐该候选机会缺失的业务证据。",
            "verify": "看补证后五维评级是否提升。",
            "unlocks": "下一轮机会判断。",
        })
        tasks.append({
            "label": label,
            "title": template["title"],
            "what": template["what"],
            "verify": template["verify"],
            "unlocks": template["unlocks"],
        })
    return tasks


def build_opportunity_groups(
    conclusions: list[dict[str, Any]],
    market: list[dict[str, Any]],
    opportunity_details: list[dict[str, Any]],
    action_cards: list[dict[str, Any]],
    material_todos: list[dict[str, Any]],
    blocked_todos: list[dict[str, Any]],
    rating_basis: list[dict[str, Any]],
    chains: dict[str, dict[str, Any]],
    optimization_result: dict[str, Any] | None = None,
    category_profile: dict[str, Any] | None = None,
    ranked_cards: dict[str, dict[str, Any]] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    markets = market_by_opportunity(market)
    details = opportunity_detail_by_opportunity(opportunity_details)
    ratings = rating_basis_by_opportunity(rating_basis)
    conclusions_by_opp = {
        str(item.get("opportunityId") or ""): item
        for item in conclusions
        if isinstance(item, dict) and item.get("opportunityId")
    }

    def by_opp(items: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = {}
        for item in items:
            if isinstance(item, dict):
                grouped.setdefault(str(item.get("opportunityId") or ""), []).append(item)
        return grouped

    action_by_opp = by_opp(action_cards)
    material_by_opp = by_opp(material_todos)
    blocked_by_opp = by_opp(blocked_todos)

    def base_for(opp_id: str) -> dict[str, Any]:
        conclusion = conclusions_by_opp.get(opp_id, {})
        chain = chains.get(opp_id, {})
        rating = ratings.get(opp_id, {})
        ranked = (ranked_cards or {}).get(opp_id, {})
        readiness, reasons = opportunity_readiness(conclusion, rating, chain)
        base = {
            "opportunityId": opp_id,
            "score": conclusion.get("score"),
            "businessReadiness": readiness,
            "readinessReasons": reasons,
            "conclusion": conclusion,
            "marketTrend": markets.get(opp_id, {}),
            "opportunityDetail": details.get(opp_id, {}),
            "ratingBasis": rating,
            "materialTodos": material_by_opp.get(opp_id, []),
            "blockedTodos": blocked_by_opp.get(opp_id, []),
        }
        if ranked:
            base["scoreExplanation"] = build_score_explanation(ranked)
        apply_visibility_fields(base)
        return base

    def proof_tasks_from_optimization(item: dict[str, Any], conclusion: dict[str, Any], rating: dict[str, Any], chain: dict[str, Any]) -> list[dict[str, Any]]:
        tasks = [task for task in as_list(item.get("missingProofTasks")) if isinstance(task, dict)]
        if tasks:
            return tasks
        return missing_proof_tasks(conclusion, rating, chain, category_profile)

    if isinstance(optimization_result, dict) and (
        optimization_result.get("validatedOpportunities")
        or optimization_result.get("candidateOpportunities")
        or optimization_result.get("duplicateVariants")
    ):
        validated: list[dict[str, Any]] = []
        candidates: list[dict[str, Any]] = []
        duplicates: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []

        for item in as_list(optimization_result.get("validatedOpportunities")):
            if not isinstance(item, dict):
                continue
            opp_id = str(item.get("opportunityId") or "")
            if not opp_id or opp_id not in conclusions_by_opp:
                continue
            base = base_for(opp_id)
            is_visible_formal = base.get("visibleInBusinessBrief") is True
            base["businessReadiness"] = "validated" if is_visible_formal else "candidate_needs_proof"
            base["readinessReasons"] = unique_strings([item.get("reason"), *as_list(base.get("readinessReasons"))])
            base["title"] = business_clean(first_text(base["conclusion"].get("opportunityThemeDescription"), base["conclusion"].get("takeaway"), default="机会主题"))
            base["actionCards"] = action_by_opp.get(opp_id, [])
            lane_summary = compact_lane_summary_for_brief(item.get("laneSummary"))
            if lane_summary:
                base["laneSummary"] = lane_summary
                base["conclusion"] = dict(base["conclusion"])
                base["conclusion"]["laneSummary"] = lane_summary
            base["optimization"] = {
                "opportunityVectorId": item.get("opportunityVectorId"),
                "optimizationScore": item.get("optimizationScore"),
                "scoreTrace": item.get("scoreTrace") if isinstance(item.get("scoreTrace"), dict) else {},
                "reverseEvidence": unique_strings(item.get("reverseEvidence")),
                "duplicateVariantIds": unique_strings(item.get("duplicateVariantIds")),
            }
            ranked = (ranked_cards or {}).get(opp_id, {})
            if ranked:
                base["scoreExplanation"] = build_score_explanation(ranked, item)
            if is_visible_formal:
                validated.append(base)
            else:
                base["title"] = business_clean(first_text(base["title"], item.get("title"), default="待补证候选机会"))
                base["readinessReasons"] = unique_strings([
                    "低于70分可见阈值，暂不进入正式机会",
                    *as_list(base.get("readinessReasons")),
                    *unique_strings(item.get("reverseEvidence")),
                ])
                base["missingProofTasks"] = proof_tasks_from_optimization(item, base["conclusion"], base["ratingBasis"], chains.get(opp_id, {}))
                base["reverseEvidence"] = unique_strings(item.get("reverseEvidence"))
                base["actionCards"] = []
                candidates.append(base)

        for item in as_list(optimization_result.get("candidateOpportunities")):
            if not isinstance(item, dict):
                continue
            opp_id = str(item.get("opportunityId") or "")
            if not opp_id or opp_id not in conclusions_by_opp:
                continue
            base = base_for(opp_id)
            base["businessReadiness"] = "candidate_needs_proof"
            base["readinessReasons"] = unique_strings([item.get("reason"), *as_list(base.get("readinessReasons"))])
            base["title"] = candidate_title(base["conclusion"], chains.get(opp_id, {}))
            base["missingProofTasks"] = proof_tasks_from_optimization(item, base["conclusion"], base["ratingBasis"], chains.get(opp_id, {}))
            base["reverseEvidence"] = unique_strings(item.get("reverseEvidence"))
            lane_summary = compact_lane_summary_for_brief(item.get("laneSummary"))
            if lane_summary:
                base["laneSummary"] = lane_summary
                base["conclusion"] = dict(base["conclusion"])
                base["conclusion"]["laneSummary"] = lane_summary
            base["missingIndependentLanes"] = unique_strings(item.get("missingIndependentLanes"))
            base["actionCards"] = []
            candidates.append(base)

        for item in as_list(optimization_result.get("duplicateVariants")):
            if not isinstance(item, dict):
                continue
            opp_id = str(item.get("opportunityId") or "")
            if not opp_id or opp_id not in conclusions_by_opp:
                continue
            base = base_for(opp_id)
            base["businessReadiness"] = "duplicate_variant"
            base["readinessReasons"] = unique_strings([item.get("reason"), *as_list(base.get("readinessReasons"))])
            base["title"] = candidate_title(base["conclusion"], chains.get(opp_id, {}))
            base["mergedIntoOpportunityId"] = item.get("mergedIntoOpportunityId")
            base["similarityScore"] = item.get("similarityScore")
            base["missingProofTasks"] = proof_tasks_from_optimization(item, base["conclusion"], base["ratingBasis"], chains.get(opp_id, {}))
            base["reverseEvidence"] = unique_strings(item.get("reverseEvidence"))
            lane_summary = compact_lane_summary_for_brief(item.get("laneSummary"))
            if lane_summary:
                base["laneSummary"] = lane_summary
                base["conclusion"] = dict(base["conclusion"])
                base["conclusion"]["laneSummary"] = lane_summary
            base["overlapLanes"] = unique_strings(item.get("overlapLanes"))
            base["missingIndependentLanes"] = unique_strings(item.get("missingIndependentLanes"))
            base["actionCards"] = []
            duplicates.append(base)

        for item in as_list(optimization_result.get("rejectedOpportunities")):
            if not isinstance(item, dict):
                continue
            opp_id = str(item.get("opportunityId") or "")
            if not opp_id or opp_id not in conclusions_by_opp:
                continue
            base = base_for(opp_id)
            base["businessReadiness"] = "rejected"
            base["readinessReasons"] = unique_strings([item.get("reason"), *as_list(base.get("readinessReasons"))])
            base["title"] = candidate_title(base["conclusion"], chains.get(opp_id, {}))
            base["actionCards"] = []
            rejected.append(base)

        return {
            "validatedOpportunities": validated,
            "candidateOpportunities": candidates,
            "duplicateVariants": duplicates,
            "rejectedOpportunities": rejected,
        }

    validated: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    for conclusion in conclusions:
        if not isinstance(conclusion, dict):
            continue
        opp_id = str(conclusion.get("opportunityId") or "")
        chain = chains.get(opp_id, {})
        rating = ratings.get(opp_id, {})
        readiness, reasons = opportunity_readiness(conclusion, rating, chain)
        base = {
            "opportunityId": opp_id,
            "businessReadiness": readiness,
            "readinessReasons": reasons,
            "conclusion": conclusion,
            "marketTrend": markets.get(opp_id, {}),
            "opportunityDetail": details.get(opp_id, {}),
            "ratingBasis": rating,
            "materialTodos": material_by_opp.get(opp_id, []),
            "blockedTodos": blocked_by_opp.get(opp_id, []),
        }
        ranked = (ranked_cards or {}).get(opp_id, {})
        if ranked:
            base["scoreExplanation"] = build_score_explanation(ranked)
        if readiness == "validated":
            base["title"] = business_clean(first_text(conclusion.get("opportunityThemeDescription"), conclusion.get("takeaway"), default="机会主题"))
            base["actionCards"] = action_by_opp.get(opp_id, [])
            apply_visibility_fields(base)
            if base.get("visibleInBusinessBrief") is True:
                validated.append(base)
            else:
                base["businessReadiness"] = "candidate_needs_proof"
                base["readinessReasons"] = unique_strings(["低于70分可见阈值，暂不进入正式机会", *as_list(base.get("readinessReasons"))])
                base["missingProofTasks"] = missing_proof_tasks(conclusion, rating, chain, category_profile)
                base["actionCards"] = []
                candidates.append(base)
        else:
            base["title"] = candidate_title(conclusion, chain)
            base["missingProofTasks"] = missing_proof_tasks(conclusion, rating, chain, category_profile)
            base["actionCards"] = []
            apply_visibility_fields(base)
            candidates.append(base)
    return {
        "validatedOpportunities": validated,
        "candidateOpportunities": candidates,
        "duplicateVariants": [],
        "rejectedOpportunities": [],
    }


def strip_business_prefix(text: Any, prefix: str) -> str:
    value = business_clean(text)
    return value[len(prefix):].strip() if value.startswith(prefix) else value


def first_opportunity_decision_item(detail: dict[str, Any], prefix: str) -> str:
    for section in as_list(detail.get("sections")):
        if not isinstance(section, dict) or section.get("title") != "一句话决策":
            continue
        for item in as_list(section.get("items")):
            text = business_clean(item)
            if text.startswith(prefix):
                return text
        for row in as_list(section.get("rows")):
            if isinstance(row, dict) and business_clean(row.get("label")) == prefix.rstrip("："):
                return business_clean(row.get("value"))
    return ""


def sentence_part(text: Any) -> str:
    return business_clean(text).strip("。；; ")


def join_reason_phrases(values: Any) -> str:
    return "；".join(unique_strings([sentence_part(value) for value in as_list(values)]))


def business_visible_lane_value(label: str, value: str) -> str:
    if label != "场景" or "、" not in value:
        return value
    parts = [part.strip() for part in value.split("、") if part.strip()]
    strong_scene_parts = [
        part for part in parts
        if any(marker in part for marker in ("购买", "链接", "评论区", "下单", "入口", "色号", "价格", "咨询"))
    ]
    if strong_scene_parts:
        return "、".join(strong_scene_parts)
    return value


def compact_lane_summary_for_brief(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    rows: list[dict[str, str]] = []
    for row in as_list(value.get("displayRows")):
        if not isinstance(row, dict):
            continue
        label = business_clean(row.get("label"))
        row_value = business_clean(row.get("value"))
        row_value = business_visible_lane_value(label, row_value)
        if label and row_value:
            rows.append({"label": label, "value": row_value})
    out: dict[str, Any] = {}
    if rows:
        out["displayRows"] = rows
    missing = unique_strings(value.get("missingLanes"))
    proxy_only = unique_strings(value.get("proxyOnlyLanes"))
    if missing:
        out["missingLanes"] = missing
    if proxy_only:
        out["proxyOnlyLanes"] = proxy_only
    return out


def build_opportunity_description(
    conclusion: dict[str, Any],
    market: dict[str, Any],
    detail: dict[str, Any],
) -> str:
    framework = [
        item for item in as_list(conclusion.get("opportunityFramework"))
        if isinstance(item, dict) and business_clean(item.get("label")) and business_clean(item.get("value"))
    ]
    if framework:
        values = {business_clean(item.get("label")): business_clean(item.get("value")) for item in framework}
        def join_parts(*parts: str) -> str:
            return "；".join(part for part in (sentence_part(part) for part in parts) if part)

        sentences = [
            values.get("痛点陈述", ""),
            join_parts(values.get("需求证据", ""), values.get("趋势信号", "")),
            join_parts(values.get("竞争空白", ""), values.get("优化后承接", ""), values.get("先验证什么", "")),
        ]
        clean_sentences = [sentence_part(sentence) for sentence in sentences if sentence_part(sentence)]
        return "。".join(clean_sentences).strip() + ("。" if clean_sentences else "")

    sentences: list[str] = []
    takeaway = sentence_part(conclusion.get("takeaway"))
    if takeaway:
        sentences.append(takeaway)

    scenario_demand = sentence_part(strip_business_prefix(market.get("scenarioDemand"), "场景："))
    trend = sentence_part(strip_business_prefix(market.get("trend"), "趋势："))
    context_parts = [part for part in (scenario_demand, trend) if part]
    if context_parts:
        sentences.append("；".join(context_parts))

    proof_gap = sentence_part(first_opportunity_decision_item(detail, "但还要补齐："))
    if proof_gap:
        sentences.append(proof_gap)
    else:
        action = sentence_part(first_opportunity_decision_item(detail, "建议动作："))
        if action:
            sentences.append(f"建议动作：{action}")

    clean_sentences = [sentence_part(sentence) for sentence in sentences[:3] if sentence_part(sentence)]
    return "。".join(clean_sentences).strip() + ("。" if clean_sentences else "")


def enrich_structured_conclusions(
    conclusions: list[dict[str, Any]],
    rating_basis: list[dict[str, Any]],
    market: list[dict[str, Any]],
    opportunity_details: list[dict[str, Any]],
    contexts: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    ratings = rating_basis_by_opportunity(rating_basis)
    markets = market_by_opportunity(market)
    details = opportunity_detail_by_opportunity(opportunity_details)
    out: list[dict[str, Any]] = []
    for item in conclusions:
        if not isinstance(item, dict):
            continue
        enriched = dict(item)
        opp_id = str(enriched.get("opportunityId") or "")
        context = contexts.get(opp_id, {})
        rating = ratings.get(opp_id, {})
        score_text = first_text(rating.get("scoreText"), f"{enriched.get('score')}分" if enriched.get("score") is not None else "")
        label = first_text(enriched.get("scoreBandLabel"), rating.get("overallLabel"), default="待评估")
        enriched["opportunityStrength"] = f"{label}等级机会（{score_text}）" if score_text else f"{label}等级机会"
        enriched["ratingBasisSummary"] = [
            {
                "dimension": business_clean(dim.get("dimension")),
                "status": business_clean(dim.get("status")),
                "evidenceCount": int(dim.get("evidenceCount") or 0),
                "gaps": unique_strings(dim.get("gaps")),
                "text": (
                    f"{business_clean(dim.get('dimension'))}：{business_clean(dim.get('status'))}"
                    f"（证据 {int(dim.get('evidenceCount') or 0)} 条）"
                    + (f"；缺：{'、'.join(unique_strings(dim.get('gaps')))}" if unique_strings(dim.get("gaps")) else "")
                ),
            }
            for dim in as_list(rating.get("dimensions"))
            if isinstance(dim, dict) and business_clean(dim.get("dimension"))
        ]
        enriched["personaSegment"] = business_clean(first_text(context.get("persona"), enriched.get("personaDescription")))
        enriched["painStatement"] = business_clean(first_text(context.get("pain"), default="待补痛点陈述"))
        enriched["personaDescription"] = enriched["personaSegment"]
        enriched["persona"] = enriched["personaSegment"]
        enriched["opportunityFramework"] = build_opportunity_framework(
            enriched,
            markets.get(opp_id, {}),
            details.get(opp_id, {}),
            context,
        )
        enriched["opportunityThemeDescription"] = opportunity_theme_description(enriched, context)
        enriched["opportunityThemeSubline"] = opportunity_theme_subline(enriched, context, details.get(opp_id, {}))
        enriched["opportunityDescription"] = build_opportunity_description(
            enriched,
            markets.get(opp_id, {}),
            details.get(opp_id, {}),
        )
        out.append(enriched)
    return out


def sorted_ranked_cards(score_gate: dict[str, Any]) -> list[dict[str, Any]]:
    cards = [card for card in as_list(score_gate.get("rankedOpportunityCards")) if isinstance(card, dict)]
    return sorted(
        cards,
        key=lambda card: (
            SCORE_ORDER.get(str(card.get("scoreBand") or ""), 99),
            -(score_value(card) or -1),
            int(card.get("rank") or 9999),
        ),
    )


def build_business_brief(artifact_root: Path, translations: dict[str, Any]) -> dict[str, Any]:
    score_gate_path = artifact_root / "opportunity/score_gate_result.json"
    card_report_path = artifact_root / "opportunity/reasoning_card_report.json"
    action_plan_path = artifact_root / "opportunity/opportunity_action_plan.json"
    blueprint_path = artifact_root / "blueprints/execution_blueprint.json"
    canvas_graph_path = artifact_root / "opportunity/reasoning_canvas_graph.json"
    canvas_view_path = artifact_root / "opportunity/reasoning_canvas_view.json"
    resolved_pack_path = artifact_root / "strategy/resolved_parameter_pack.json"
    category_profile_path = artifact_root / "strategy/category_profile.json"
    candidate_cards_path = artifact_root / "insight/candidate_opportunity_cards.json"
    optimization_result_path = artifact_root / "insight/opportunity_optimization_result.json"
    lane_candidates_path = artifact_root / "insight/lane_opportunity_candidates.json"
    vector_matrix_path = artifact_root / "insight/opportunity_vector_matrix.json"
    lane_matrix_path = artifact_root / "insight/lane_evidence_matrix.json"
    quality_report_path = artifact_root / "evaluation/opportunity_quality_report.json"
    action_quality_report_path = artifact_root / "opportunity/action_quality_report.json"
    action_candidate_matrix_path = artifact_root / "opportunity/action_candidate_matrix.json"
    score_gate = load_json_if_exists(score_gate_path)
    optimization_is_current = bool(
        optimization_result_path.exists()
        and (
            score_gate_references_optimizer(score_gate if isinstance(score_gate, dict) else {})
            or file_is_current(
                optimization_result_path,
                [
                    vector_matrix_path,
                ],
            )
        )
    )
    card_report = load_json_if_exists(card_report_path)
    action_plan = load_json_if_exists(action_plan_path)
    blueprint_doc = load_json_if_exists(blueprint_path)
    canvas_view = load_json_if_exists(canvas_view_path)
    resolved_pack = load_json_if_exists(resolved_pack_path)
    category_profile = load_json_if_exists(category_profile_path)
    candidate_cards_doc = load_json_if_exists(candidate_cards_path)
    optimization_result = load_json_if_exists(optimization_result_path) if optimization_is_current else {}
    action_quality_report = load_json_if_exists(action_quality_report_path)
    action_candidate_matrix = load_json_if_exists(action_candidate_matrix_path)
    gap_labels = load_gap_labels()
    image_by_id, image_by_title = product_image_indexes(artifact_root)
    product_by_id = product_catalog_index(artifact_root)

    ranked_list = sorted_ranked_cards(score_gate)
    ranked_by_id = {str(card.get("opportunityId")): card for card in ranked_list if card.get("opportunityId")}
    canvases = canvas_by_opportunity(canvas_view if isinstance(canvas_view, dict) else {})
    chains = {
        str(chain.get("opportunityId")): chain
        for chain in as_list(card_report.get("opportunityChains"))
        if isinstance(chain, dict) and chain.get("opportunityId")
    }
    optimization_hints_by_opp = optimization_hints_index(candidate_cards_doc if isinstance(candidate_cards_doc, dict) else {})
    contexts = {
        opp_id: build_business_context(chain)
        for opp_id, chain in chains.items()
    }
    action_specs = action_specs_by_opportunity(chains)
    handoffs = flatten_handoffs(action_plan)
    opportunity_details = build_opportunity_details(ranked_list, chains, canvases)
    action_cards, hidden_action_cards = build_action_cards_from_p2(
        action_candidate_matrix if isinstance(action_candidate_matrix, dict) else {},
        action_quality_report if isinstance(action_quality_report, dict) else {},
        contexts,
        product_by_id,
        category_profile if isinstance(category_profile, dict) else {},
    )
    if not action_cards and not hidden_action_cards:
        action_cards = normalize_action_cards_for_brief(
            build_action_cards_from_canvas(ranked_list, canvases, chains),
            handoffs,
            resolved_pack if isinstance(resolved_pack, dict) else {},
            blueprint_doc if isinstance(blueprint_doc, dict) else {},
            contexts,
            action_specs,
            image_by_id,
            image_by_title,
        )
        action_cards, hidden_action_cards = align_action_cards_with_action_quality(
            action_cards,
            action_quality_report if isinstance(action_quality_report, dict) else {},
        )
    material_todos = merge_material_todos(
        build_material_todos(action_cards, category_profile if isinstance(category_profile, dict) else {}),
        material_todos_from_hidden_action_cards(hidden_action_cards),
    )

    one_line: list[dict[str, Any]] = []
    market: list[dict[str, Any]] = []
    for card in ranked_list:
        opp_id = str(card.get("opportunityId") or "")
        chain = chains.get(opp_id, {})
        context = contexts.get(opp_id, {})
        category = category_label(chain)
        scene = business_clean(first_text(context.get("scene"), scenario_info(chain)[0]))
        persona = business_clean(first_text(context.get("persona"), scenario_info(chain)[1]))
        pain = business_clean(first_text(context.get("pain"), default="待补痛点陈述"))
        band = str(card.get("scoreBand") or "")
        band_label = tr(translations, "scoreBand", band, band)
        takeaway = opportunity_takeaway(chain)
        conclusion = f"{category}·{scene}·{persona} 是{band_label}等级机会，{takeaway}"
        opt_hints = optimization_hints_by_opp.get(opp_id, [])
        source_products = source_products_for_opportunity(opp_id, action_specs, image_by_id, image_by_title)
        opt_direction = build_optimization_direction_summary(source_products, opt_hints)
        one_line.append({
            "opportunityId": opp_id,
            "category": category,
            "scenarioShortName": scene,
            "scenarioDescription": scene,
            "persona": persona,
            "personaDescription": persona,
            "personaSegment": persona,
            "painStatement": pain,
            "scoreBand": band,
            "scoreBandLabel": band_label,
            "score": score_value(card),
            "rank": card.get("rank"),
            "takeaway": takeaway,
            "text": conclusion,
            "optimizationDirection": opt_direction,
            "optimizationHints": opt_hints,
        })

        demand = card_takeaway(card_by_type(chain, "demand"))
        trend = card_takeaway(card_by_type(chain, "trend"))
        visual = card_takeaway(card_by_type(chain, "visual_promise"))
        provenance = chain.get("themeProvenance") if isinstance(chain.get("themeProvenance"), dict) else {}
        linked_signal_refs = provenance.get("linkedSignalRefs") if isinstance(provenance.get("linkedSignalRefs"), dict) else {}
        theme_label = business_clean(provenance.get("label"))
        has_demand = bool(as_list(linked_signal_refs.get("demand")))
        has_trend = bool(as_list(linked_signal_refs.get("trend")))
        has_visual = bool(as_list(linked_signal_refs.get("visual")))
        theme_hint = f"（主题：{theme_label}）" if theme_label else ""
        if has_trend and trend:
            trend_text = f"趋势：{trend}{theme_hint}"
        elif theme_label:
            trend_text = f"趋势：本主题（{theme_label}）暂未关联趋势信号，沿用品类层趋势作为背景"
        else:
            trend_text = "趋势：待补趋势判断"
        if has_demand and demand:
            scenario_text = f"场景：在{scene}时，{demand}{theme_hint}"
        elif theme_label:
            scenario_text = f"场景：本主题（{theme_label}）暂未关联具体需求信号，沿用品类层场景作为背景"
        else:
            scenario_text = f"场景：在{scene}时，待补需求判断"
        if has_visual and visual:
            visual_text = f"视觉吸引点：{visual}{theme_hint}"
        elif theme_label and visual:
            visual_text = f"视觉吸引点：本主题（{theme_label}）暂未关联视觉证据，参考品类层：{visual}"
        elif visual:
            visual_text = f"视觉吸引点：{visual}"
        else:
            visual_text = ""
        market.append({
            "opportunityId": opp_id,
            "trend": trend_text,
            "scenarioDemand": scenario_text,
            "visualAttraction": visual_text,
        })

    rating_basis = build_rating_basis(ranked_by_id, blueprint_doc, action_plan, translations, gap_labels)
    one_line = enrich_structured_conclusions(one_line, rating_basis, market, opportunity_details, contexts)
    one_line = [apply_visibility_fields(item) for item in one_line if isinstance(item, dict)]
    if optimization_is_current and isinstance(optimization_result, dict):
        lane_summary_by_opp: dict[str, dict[str, Any]] = {}
        for group_key in ("validatedOpportunities", "candidateOpportunities", "duplicateVariants"):
            for item in as_list(optimization_result.get(group_key)):
                if not isinstance(item, dict):
                    continue
                opp_id = str(item.get("opportunityId") or "")
                lane_summary = compact_lane_summary_for_brief(item.get("laneSummary"))
                if opp_id and lane_summary:
                    lane_summary_by_opp[opp_id] = lane_summary
        if lane_summary_by_opp:
            one_line = [
                {
                    **item,
                    **({"laneSummary": lane_summary_by_opp[str(item.get("opportunityId"))]} if str(item.get("opportunityId")) in lane_summary_by_opp else {}),
                }
                for item in one_line
                if isinstance(item, dict)
            ]
            one_line = [apply_visibility_fields(item) for item in one_line if isinstance(item, dict)]
    blocked_todos = build_blocked_todos(handoffs, action_plan, chains, translations, gap_labels)
    opportunity_groups = build_opportunity_groups(
        one_line,
        market,
        opportunity_details,
        action_cards,
        material_todos,
        blocked_todos,
        rating_basis,
        chains,
        optimization_result if isinstance(optimization_result, dict) else {},
        category_profile if isinstance(category_profile, dict) else {},
        ranked_by_id,
    )

    source_refs = {
        "scoreGateRef": "opportunity/score_gate_result.json",
        "reasoningCardReportRef": "opportunity/reasoning_card_report.json",
        "actionPlanRef": "opportunity/opportunity_action_plan.json",
        "blueprintRef": "blueprints/execution_blueprint.json",
        "canvasGraphRef": "opportunity/reasoning_canvas_graph.json" if canvas_graph_path.exists() else "",
        "canvasViewRef": "opportunity/reasoning_canvas_view.json" if canvas_view_path.exists() else "",
        "resolvedParameterPackRef": "strategy/resolved_parameter_pack.json" if resolved_pack_path.exists() else "",
    }
    if optimization_is_current:
        source_refs["opportunityOptimizationResultRef"] = "insight/opportunity_optimization_result.json"
    if optimization_is_current and vector_matrix_path.exists():
        source_refs["opportunityVectorMatrixRef"] = "insight/opportunity_vector_matrix.json"
    if optimization_is_current and lane_matrix_path.exists():
        source_refs["laneEvidenceMatrixRef"] = "insight/lane_evidence_matrix.json"
    if optimization_is_current and lane_candidates_path.exists():
        source_refs["laneOpportunityCandidatesRef"] = "insight/lane_opportunity_candidates.json"
    if optimization_is_current and quality_report_path.exists():
        source_refs["opportunityQualityReportRef"] = "evaluation/opportunity_quality_report.json"
    if action_quality_report_path.exists():
        source_refs["actionQualityReportRef"] = "opportunity/action_quality_report.json"
    if action_candidate_matrix_path.exists():
        source_refs["actionCandidateMatrixRef"] = "opportunity/action_candidate_matrix.json"

    doc = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": first_text(card_report.get("taskId"), score_gate.get("taskId"), default=artifact_root.name),
        "createdAt": now_iso(),
        "sourceRefs": source_refs,
        "visibilityPolicy": {
            "minVisibleOpportunityScore": MIN_VISIBLE_OPPORTUNITY_SCORE,
            "hiddenReason": "score_below_threshold",
        },
        "oneLineConclusions": one_line,
        "opportunityGroups": opportunity_groups,
        "marketTrendBrief": market,
        "opportunityDetails": opportunity_details,
        "readyTodos": build_ready_todos(handoffs, chains, translations),
        "actionCards": action_cards,
        "hiddenActionCards": hidden_action_cards,
        "blockedTodos": blocked_todos,
        "materialTodos": material_todos,
        "ratingBasis": rating_basis,
    }
    return doc


def render_markdown(doc: dict[str, Any], phrases: dict[str, Any]) -> str:
    groups = doc.get("opportunityGroups") if isinstance(doc.get("opportunityGroups"), dict) else {}
    validated_groups = [
        item for item in as_list(groups.get("validatedOpportunities"))
        if isinstance(item, dict) and opportunity_group_visible(item)
    ]
    candidate_groups = [
        item for item in as_list(groups.get("candidateOpportunities"))
        if isinstance(item, dict)
    ]
    duplicate_groups = [
        item for item in as_list(groups.get("duplicateVariants"))
        if isinstance(item, dict) and opportunity_group_visible(item)
    ]
    conclusion_items = [
        item.get("conclusion") for item in validated_groups
        if isinstance(item.get("conclusion"), dict)
    ] or [
        item for item in as_list(doc.get("oneLineConclusions"))
        if isinstance(item, dict) and item.get("visibleInBusinessBrief") is not False
    ]

    def rating_summary_lines(item: dict[str, Any]) -> list[str]:
        lines: list[str] = []
        for dim in as_list(item.get("ratingBasisSummary")):
            if not isinstance(dim, dict):
                continue
            text = first_text(dim.get("text"))
            if text:
                lines.append(f"- {text}")
        return lines

    def lane_summary_lines(item: dict[str, Any]) -> list[str]:
        summary = item.get("laneSummary") if isinstance(item.get("laneSummary"), dict) else {}
        rows = [row for row in as_list(summary.get("displayRows")) if isinstance(row, dict)]
        lines: list[str] = []
        for row in rows:
            label = first_text(row.get("label"))
            value = first_text(row.get("value"))
            if label and value and value != "未命中":
                lines.append(f"- {label}：{value}")
        missing = "、".join(str(item) for item in as_list(summary.get("missingLanes")) if item)
        proxy_only = "、".join(str(item) for item in as_list(summary.get("proxyOnlyLanes")) if item)
        if missing:
            lines.append(f"- 缺失赛道：{missing}")
        if proxy_only:
            lines.append(f"- 仅代理信号：{proxy_only}")
        return lines

    def append_detail_card(lines: list[str], card: dict[str, Any]) -> None:
        title = first_text(card.get("title"), default="业务卡片")
        lines.append(f"### {title}")
        if card.get("status"):
            lines.append(f"状态：{card.get('status')}")
        if card.get("summary"):
            lines.append(f"摘要：{card.get('summary')}")
        products = [product for product in as_list(card.get("targetProducts")) if isinstance(product, dict)]
        benchmarks = [product for product in as_list(card.get("benchmarkProducts")) if isinstance(product, dict)]
        if products:
            lines.append("#### 针对对象")
            if card.get("targetScopeLabel"):
                lines.append(f"- {card.get('targetScopeLabel')}")
            for product in products:
                meta = "；".join(
                    part for part in (
                        first_text(product.get("roleLabel")),
                        first_text(product.get("salesText")),
                        first_text(product.get("priceText")),
                        first_text(product.get("rankText")),
                    )
                    if part
                )
                lines.append(f"- {product.get('title')}" + (f"（{meta}）" if meta else ""))
        if benchmarks:
            lines.append("#### 参照对象")
            for product in benchmarks:
                meta = "；".join(
                    part for part in (
                        first_text(product.get("roleLabel")),
                        first_text(product.get("salesText")),
                        first_text(product.get("priceText")),
                        first_text(product.get("rankText")),
                    )
                    if part
                )
                lines.append(f"- {product.get('title')}" + (f"（{meta}）" if meta else ""))
        for section in as_list(card.get("sections")):
            if not isinstance(section, dict):
                continue
            section_title = first_text(section.get("title"), default="详情")
            if products and section_title == "针对对象":
                continue
            if benchmarks and section_title == "参照对象":
                continue
            lines.append(f"#### {section_title}")
            for row in as_list(section.get("rows")):
                if isinstance(row, dict) and first_text(row.get("label"), row.get("value")):
                    label = first_text(row.get("label"), default="说明")
                    value = first_text(row.get("value"), default="待补")
                    lines.append(f"- {label}：{value}")
            for item in as_list(section.get("items")):
                if item:
                    lines.append(f"- {item}")
        lines.append("")

    def append_candidate_group(
        lines: list[str],
        group: dict[str, Any],
        *,
        title_fallback: str = "待补证候选机会",
        reason_label: str = "为什么先放候选",
    ) -> None:
        conclusion = group.get("conclusion") if isinstance(group.get("conclusion"), dict) else {}
        rating = group.get("ratingBasis") if isinstance(group.get("ratingBasis"), dict) else {}
        lines.append(f"### {first_text(group.get('title'), default=title_fallback)}")
        lines.append(f"- 机会强度：{first_text(conclusion.get('opportunityStrength'), rating.get('scoreText'), default='待评估')}")
        reasons = join_reason_phrases(group.get("readinessReasons"))
        if reasons:
            lines.append(f"- {reason_label}：{reasons}")
        overlaps = "、".join(str(item) for item in as_list(group.get("overlapLanes")) if item)
        missing_lanes = "、".join(str(item) for item in as_list(group.get("missingIndependentLanes")) if item)
        if overlaps:
            lines.append(f"- 重叠赛道：{overlaps}")
        if missing_lanes:
            lines.append(f"- 缺独立证据：{missing_lanes}")
        lane_lines = lane_summary_lines(conclusion)
        if lane_lines:
            lines.append("#### 标准赛道命中")
            lines.extend(lane_lines)
        explanation = group.get("scoreExplanation") if isinstance(group.get("scoreExplanation"), dict) else {}
        if explanation:
            lines.append("#### 评分为什么是 36 分")
            display_score = explanation.get("displayScore")
            threshold = explanation.get("visibleThreshold")
            if isinstance(display_score, int) and isinstance(threshold, int):
                lines.append(f"- 当前分数：{display_score}分，低于{threshold}分可见阈值。")
            if explanation.get("why"):
                lines.append(f"- 评分解释：{explanation.get('why')}")
            score_source = first_text(explanation.get("scoreSource"))
            if score_source:
                raw_score = explanation.get("rawScore")
                raw_text = f"{float(raw_score):.4f}" if isinstance(raw_score, (int, float)) else first_text(raw_score)
                lines.append(f"- 分数来源：{score_source}" + (f" = {raw_text}" if raw_text else ""))
            dimension_lines = [item.get("text") for item in as_list(explanation.get("dimensionScores")) if isinstance(item, dict) and item.get("text")]
            if dimension_lines:
                lines.append("- 维度分：")
                for item in dimension_lines:
                    lines.append(f"  - {item}")
            optimizer_lines = [item.get("text") for item in as_list(explanation.get("optimizerScoreTrace")) if isinstance(item, dict) and item.get("text")]
            if optimizer_lines:
                lines.append("- Optimizer 评分轨迹：")
                for item in optimizer_lines:
                    lines.append(f"  - {item}")
            required = unique_strings(explanation.get("requiredEvidence"))
            if required:
                lines.append("- 拉低/待补证项：" + "、".join(required[:6]))
        framework = [row for row in as_list(conclusion.get("opportunityFramework")) if isinstance(row, dict)]
        if framework:
            focus_rows = [row for row in framework if row.get("label") in {"痛点陈述", "需求证据", "先验证什么"}]
            for row in focus_rows:
                lines.append(f"- {row.get('label')}：{row.get('value')}")
        tasks = [task for task in as_list(group.get("missingProofTasks")) if isinstance(task, dict)]
        if tasks:
            lines.append("#### 下一步补证")
            for task in tasks:
                lines.append(
                    f"- {task.get('title')}："
                    f"先补什么：{sentence_part(task.get('what'))}；"
                    f"补完验证什么：{sentence_part(task.get('verify'))}；"
                    f"可能解锁动作：{sentence_part(task.get('unlocks'))}。"
                )
        lines.append("")

    lines = [
        f"# {phrases.get('title', '商机洞察业务简报')}",
        "",
        f"_生成时间：{doc.get('createdAt')}_",
        "",
        f"## {phrases.get('oneLineConclusions', '一句话结论')}",
        "",
    ]
    for index, item in enumerate(conclusion_items, start=1):
        if not isinstance(item, dict):
            continue
        theme = first_text(item.get("opportunityThemeDescription"), item.get("takeaway"), default=f"机会 {index}")
        lines.append(f"### 机会主题：{theme}")
        lines.append("#### 品类 / 适用场景 / 人群")
        lines.append(f"- 品类：{item.get('category')}")
        lines.append(f"- 适用场景：{item.get('scenarioDescription')}")
        lines.append(f"- 人群：{item.get('personaSegment') or item.get('personaDescription')}")
        lines.append(f"- 痛点陈述：{item.get('painStatement')}")
        lane_lines = lane_summary_lines(item)
        if lane_lines:
            lines.append("#### 标准赛道命中")
            lines.extend(lane_lines)
        lines.append("#### 机会强度")
        lines.append(f"- {item.get('opportunityStrength')}")
        lines.extend(rating_summary_lines(item))
        framework = [row for row in as_list(item.get("opportunityFramework")) if isinstance(row, dict)]
        if framework:
            lines.append("#### 机会框架")
            for row in framework:
                lines.append(f"- {row.get('label')}：{row.get('value')}")
        lines.append("")
    if not conclusion_items and candidate_groups:
        lines.append("- 暂无达到 70 分可见阈值的正式机会；本轮已有待补证候选机会，见下方候选区。")
        lines.append("")
    if candidate_groups:
        lines.extend(["", "## 待补证候选机会", ""])
        for group in candidate_groups:
            append_candidate_group(lines, group)
    if duplicate_groups:
        lines.extend(["", "## 被合并变体", ""])
        for group in duplicate_groups:
            append_candidate_group(
                lines,
                group,
                title_fallback="被合并变体",
                reason_label="为什么已合并",
            )
    lines.extend(["", f"## {phrases.get('marketTrendBrief', '市场趋势')}", ""])
    market_items = [
        group.get("marketTrend") for group in validated_groups
        if isinstance(group.get("marketTrend"), dict)
    ] or [item for item in as_list(doc.get("marketTrendBrief")) if isinstance(item, dict)]
    for item in market_items:
        for key in ("trend", "scenarioDemand", "visualAttraction"):
            text = item.get(key)
            if text:
                lines.append(f"- {text}")
        lines.append("")
    lines.extend(["", "## 机会卡详情", ""])
    opportunity_details = [
        group.get("opportunityDetail") for group in validated_groups
        if isinstance(group.get("opportunityDetail"), dict)
    ] or as_list(doc.get("opportunityDetails"))
    if not opportunity_details:
        lines.append("- 暂无机会卡详情")
        lines.append("")
    for card in opportunity_details:
        if isinstance(card, dict):
            append_detail_card(lines, card)
    lines.extend(["", f"## {phrases.get('readyTodos', '可立即行动')}", ""])
    action_cards = [
        card
        for group in validated_groups
        for card in as_list(group.get("actionCards"))
        if isinstance(card, dict)
    ] or as_list(doc.get("actionCards"))
    if not action_cards:
        lines.append("- 暂无动作卡")
        lines.append("")
    for card in action_cards:
        if isinstance(card, dict):
            append_detail_card(lines, card)
    lines.extend([f"## {phrases.get('materialTodos', '待补充材料')}", ""])
    material_todos = [
        item
        for group in validated_groups
        for item in as_list(group.get("materialTodos"))
        if isinstance(item, dict)
    ] or as_list(doc.get("materialTodos"))
    if material_todos:
        for item in material_todos:
            if not isinstance(item, dict):
                continue
            materials = "、".join(str(material) for material in as_list(item.get("materials")) if material)
            actions = "、".join(str(action) for action in as_list(item.get("impactActions")) if action)
            lines.append(f"### {first_text(item.get('title'), default='补充材料')}")
            if item.get("why"):
                lines.append(f"- 为什么要补：{item.get('why')}")
            if materials:
                lines.append(f"- 具体补什么：{materials}")
            if actions:
                lines.append(f"- 补完影响：{actions}")
            lines.append("")
    else:
        blocked = as_list(doc.get("blockedTodos"))
        if not blocked:
            lines.append("- 暂无待补充材料")
        for item in blocked:
            if isinstance(item, dict):
                lines.append(f"- {item.get('text')}")
    return "\n".join(lines).rstrip() + "\n"


def render_html(doc: dict[str, Any], phrases: dict[str, Any]) -> str:
    groups = doc.get("opportunityGroups") if isinstance(doc.get("opportunityGroups"), dict) else {}
    validated_groups = [
        item for item in as_list(groups.get("validatedOpportunities"))
        if isinstance(item, dict) and opportunity_group_visible(item)
    ]
    candidate_groups = [
        item for item in as_list(groups.get("candidateOpportunities"))
        if isinstance(item, dict)
    ]
    duplicate_groups = [
        item for item in as_list(groups.get("duplicateVariants"))
        if isinstance(item, dict) and opportunity_group_visible(item)
    ]
    conclusion_items = [
        item.get("conclusion") for item in validated_groups
        if isinstance(item.get("conclusion"), dict)
    ] or [
        item for item in as_list(doc.get("oneLineConclusions"))
        if isinstance(item, dict) and item.get("visibleInBusinessBrief") is not False
    ]

    def e(value: Any) -> str:
        return html.escape(str(value or ""))

    def render_bullets(items: list[Any], empty: str = "暂无") -> str:
        clean_items = [str(item) for item in items if str(item or "").strip()]
        if not clean_items:
            clean_items = [empty]
        return "<ul class=\"brief-list\">" + "".join(f"<li>{e(item)}</li>" for item in clean_items) + "</ul>"

    def render_lane_summary(item: dict[str, Any]) -> str:
        summary = item.get("laneSummary") if isinstance(item.get("laneSummary"), dict) else {}
        rows = [row for row in as_list(summary.get("displayRows")) if isinstance(row, dict)]
        missing = [value for value in as_list(summary.get("missingLanes")) if str(value or "").strip()]
        proxy_only = [value for value in as_list(summary.get("proxyOnlyLanes")) if str(value or "").strip()]
        if not rows and not missing and not proxy_only:
            return ""
        parts = ["<section class=\"detail-row-card\"><h4 class=\"detail-row-title\">标准赛道命中</h4><div class=\"detail-row-body\"><dl class=\"field-list\">"]
        for row in rows:
            label = first_text(row.get("label"))
            value = first_text(row.get("value"))
            if label and value and value != "未命中":
                parts.append(f"<div class=\"field-row\"><dt>{e(label)}</dt><dd>{e(value)}</dd></div>")
        if missing:
            parts.append(f"<div class=\"field-row\"><dt>缺失赛道</dt><dd>{e('、'.join(str(value) for value in missing))}</dd></div>")
        if proxy_only:
            parts.append(f"<div class=\"field-row\"><dt>仅代理信号</dt><dd>{e('、'.join(str(value) for value in proxy_only))}</dd></div>")
        parts.append("</dl></div></section>")
        return "".join(parts)

    def render_conclusion_card(item: dict[str, Any], index: int) -> str:
        parts = ["<article class=\"business-card conclusion-card\">"]
        theme = first_text(item.get("opportunityThemeDescription"), item.get("takeaway"), default=f"机会 {index}")
        parts.append(f"<h3>机会主题：{e(theme)}</h3>")
        subline = business_clean(item.get("opportunityThemeSubline"))
        if subline:
            parts.append(f"<p class=\"conclusion-subline\">{e(subline)}</p>")
        parts.append("<div class=\"detail-row-list\">")
        parts.append("<section class=\"detail-row-card\"><h4 class=\"detail-row-title\">品类 / 适用场景 / 人群</h4><div class=\"detail-row-body\"><dl class=\"field-list\">")
        for label, key in (
            ("品类", "category"),
            ("适用场景", "scenarioDescription"),
            ("人群", "personaSegment"),
            ("痛点陈述", "painStatement"),
        ):
            parts.append(f"<div class=\"field-row\"><dt>{e(label)}</dt><dd>{e(item.get(key))}</dd></div>")
        parts.append("</dl></div></section>")
        parts.append(render_lane_summary(item))
        parts.append("<section class=\"detail-row-card\"><h4 class=\"detail-row-title\">机会强度</h4><div class=\"detail-row-body\">")
        parts.append(f"<p class=\"strength-line\">{e(item.get('opportunityStrength'))}</p>")
        rating_items = [dim.get("text") for dim in as_list(item.get("ratingBasisSummary")) if isinstance(dim, dict)]
        parts.append(render_bullets(rating_items, "暂无评级依据"))
        parts.append("</div></section>")
        parts.append("<section class=\"detail-row-card\"><h4 class=\"detail-row-title\">机会框架</h4><div class=\"detail-row-body\">")
        framework = [row for row in as_list(item.get("opportunityFramework")) if isinstance(row, dict)]
        if framework:
            parts.append("<dl class=\"field-list framework-list\">")
            for row in framework:
                parts.append("<div class=\"field-row\">")
                parts.append(f"<dt>{e(row.get('label'))}</dt><dd>{e(row.get('value'))}</dd>")
                parts.append("</div>")
            parts.append("</dl>")
        parts.append("</div></section>")
        parts.append("</div></article>")
        return "".join(parts)

    def render_candidate_card(
        group: dict[str, Any],
        *,
        title_fallback: str = "待补证候选机会",
        reason_label: str = "为什么先放候选",
    ) -> str:
        conclusion = group.get("conclusion") if isinstance(group.get("conclusion"), dict) else {}
        rating = group.get("ratingBasis") if isinstance(group.get("ratingBasis"), dict) else {}
        parts = ["<article class=\"business-card candidate-card\">"]
        parts.append(f"<h3>{e(first_text(group.get('title'), default=title_fallback))}</h3>")
        parts.append("<div class=\"detail-row-list\">")
        parts.append("<section class=\"detail-row-card\"><h4 class=\"detail-row-title\">候选判断</h4><div class=\"detail-row-body\"><dl class=\"field-list\">")
        for label, value in (
            ("机会强度", first_text(conclusion.get("opportunityStrength"), rating.get("scoreText"), default="待评估")),
            (reason_label, join_reason_phrases(group.get("readinessReasons"))),
            ("重叠赛道", "、".join(str(value) for value in as_list(group.get("overlapLanes")) if value)),
            ("缺独立证据", "、".join(str(value) for value in as_list(group.get("missingIndependentLanes")) if value)),
        ):
            if value:
                parts.append(f"<div class=\"field-row\"><dt>{e(label)}</dt><dd>{e(value)}</dd></div>")
        parts.append("</dl></div></section>")
        parts.append(render_lane_summary(conclusion))
        explanation = group.get("scoreExplanation") if isinstance(group.get("scoreExplanation"), dict) else {}
        if explanation:
            parts.append("<section class=\"detail-row-card\"><h4 class=\"detail-row-title\">评分为什么是 36 分</h4><div class=\"detail-row-body\">")
            parts.append("<dl class=\"field-list\">")
            display_score = explanation.get("displayScore")
            threshold = explanation.get("visibleThreshold")
            if isinstance(display_score, int) and isinstance(threshold, int):
                parts.append(f"<div class=\"field-row\"><dt>当前分数</dt><dd>{e(display_score)}分，低于{e(threshold)}分可见阈值。</dd></div>")
            if explanation.get("why"):
                parts.append(f"<div class=\"field-row\"><dt>评分解释</dt><dd>{e(explanation.get('why'))}</dd></div>")
            score_source = first_text(explanation.get("scoreSource"))
            if score_source:
                raw_score = explanation.get("rawScore")
                raw_text = f"{float(raw_score):.4f}" if isinstance(raw_score, (int, float)) else first_text(raw_score)
                parts.append(f"<div class=\"field-row\"><dt>分数来源</dt><dd>{e(score_source + (' = ' + raw_text if raw_text else ''))}</dd></div>")
            dimension_lines = [item.get("text") for item in as_list(explanation.get("dimensionScores")) if isinstance(item, dict) and item.get("text")]
            if dimension_lines:
                parts.append(f"<div class=\"field-row\"><dt>维度分</dt><dd>{e('；'.join(str(item) for item in dimension_lines))}</dd></div>")
            optimizer_lines = [item.get("text") for item in as_list(explanation.get("optimizerScoreTrace")) if isinstance(item, dict) and item.get("text")]
            if optimizer_lines:
                parts.append(f"<div class=\"field-row\"><dt>Optimizer 轨迹</dt><dd>{e('；'.join(str(item) for item in optimizer_lines))}</dd></div>")
            required = unique_strings(explanation.get("requiredEvidence"))
            if required:
                parts.append(f"<div class=\"field-row\"><dt>拉低/待补证项</dt><dd>{e('、'.join(required[:6]))}</dd></div>")
            parts.append("</dl></div></section>")
        framework = [row for row in as_list(conclusion.get("opportunityFramework")) if isinstance(row, dict)]
        focus_rows = [row for row in framework if row.get("label") in {"痛点陈述", "需求证据", "先验证什么"}]
        if focus_rows:
            parts.append("<section class=\"detail-row-card\"><h4 class=\"detail-row-title\">候选命题</h4><div class=\"detail-row-body\"><dl class=\"field-list\">")
            for row in focus_rows:
                parts.append(f"<div class=\"field-row\"><dt>{e(row.get('label'))}</dt><dd>{e(row.get('value'))}</dd></div>")
            parts.append("</dl></div></section>")
        tasks = [task for task in as_list(group.get("missingProofTasks")) if isinstance(task, dict)]
        if tasks:
            parts.append("<section class=\"detail-row-card\"><h4 class=\"detail-row-title\">下一步补证</h4><div class=\"detail-row-body\"><dl class=\"field-list\">")
            for task in tasks:
                value = (
                    f"先补什么：{sentence_part(task.get('what'))}；"
                    f"补完验证什么：{sentence_part(task.get('verify'))}；"
                    f"可能解锁动作：{sentence_part(task.get('unlocks'))}。"
                )
                parts.append(f"<div class=\"field-row\"><dt>{e(task.get('title'))}</dt><dd>{e(value)}</dd></div>")
            parts.append("</dl></div></section>")
        parts.append("</div></article>")
        return "".join(parts)

    def render_product_cards(products: list[dict[str, Any]]) -> str:
        parts = ["<div class=\"product-card-grid\">"]
        for product in products:
            title = first_text(product.get("title"), default="商品")
            image_url = first_text(product.get("imageUrl"))
            parts.append("<article class=\"product-card\">")
            if image_url:
                parts.append(f"<img class=\"product-image\" src=\"{e(image_url)}\" alt=\"{e(title)}\">")
            else:
                parts.append("<div class=\"product-image product-image-placeholder\">暂无首图</div>")
            parts.append("<div class=\"product-info\">")
            parts.append(f"<strong class=\"product-title\">{e(title)}</strong>")
            meta = [
                first_text(product.get("roleLabel")),
                first_text(product.get("brandName")),
                first_text(product.get("salesText")),
                first_text(product.get("priceText")),
                first_text(product.get("rankText")),
            ]
            parts.append("<div class=\"product-meta\">")
            for item in meta:
                if item:
                    parts.append(f"<span>{e(item)}</span>")
            parts.append("</div></div></article>")
        parts.append("</div>")
        return "".join(parts)

    def render_detail_card(card: dict[str, Any], kind: str) -> str:
        classes = f"business-card {kind}-card"
        parts = [f"<article class=\"{classes}\">", "<header class=\"card-head\">"]
        parts.append(f"<h3>{e(first_text(card.get('title'), default='业务卡片'))}</h3>")
        if card.get("status"):
            parts.append(f"<span class=\"status-pill\">{e(card.get('status'))}</span>")
        if card.get("summary"):
            parts.append(f"<p class=\"card-summary\">{e(card.get('summary'))}</p>")
        parts.append("</header>")
        sections = [section for section in as_list(card.get("sections")) if isinstance(section, dict)]
        products = [product for product in as_list(card.get("targetProducts")) if isinstance(product, dict)]
        benchmarks = [product for product in as_list(card.get("benchmarkProducts")) if isinstance(product, dict)]
        if sections:
            parts.append("<div class=\"detail-row-list\">")
            for section in sections:
                title = first_text(section.get("title"), default="详情")
                rows = [row for row in as_list(section.get("rows")) if isinstance(row, dict)]
                items = [item for item in as_list(section.get("items")) if str(item or "").strip()]
                if products and title == "针对对象":
                    rows = []
                    items = []
                if benchmarks and title == "参照对象":
                    rows = []
                    items = []
                if not rows and not items and not (products and title == "针对对象") and not (benchmarks and title == "参照对象"):
                    continue
                parts.append("<section class=\"detail-row-card\">")
                parts.append(f"<h4 class=\"detail-row-title\">{e(title)}</h4>")
                parts.append("<div class=\"detail-row-body\">")
                if products and title == "针对对象":
                    if card.get("targetScopeLabel"):
                        parts.append(f"<p class=\"target-scope\">{e(card.get('targetScopeLabel'))}</p>")
                    parts.append(render_product_cards(products))
                if benchmarks and title == "参照对象":
                    parts.append(render_product_cards(benchmarks))
                if rows:
                    parts.append("<dl class=\"field-list\">")
                    for row in rows:
                        label = first_text(row.get("label"), default="说明")
                        value = first_text(row.get("value"), default="待补")
                        parts.append("<div class=\"field-row\">")
                        parts.append(f"<dt>{e(label)}</dt><dd>{e(value)}</dd>")
                        parts.append("</div>")
                    parts.append("</dl>")
                if items:
                    parts.append("<ul class=\"detail-items\">")
                    for item in items:
                        parts.append(f"<li>{e(item)}</li>")
                    parts.append("</ul>")
                parts.append("</div></section>")
            parts.append("</div>")
        parts.append("</article>")
        return "".join(parts)

    body: list[str] = [
        f"<h1>{e(phrases.get('title', '商机洞察业务简报'))}</h1>",
        f"<p class=\"meta\">生成时间：{e(doc.get('createdAt'))}</p>",
        f"<section class=\"brief-section\"><h2>{e(phrases.get('oneLineConclusions', '一句话结论'))}</h2>",
    ]
    if conclusion_items:
        body.extend(render_conclusion_card(item, index) for index, item in enumerate(conclusion_items, start=1))
    elif candidate_groups:
        body.append(render_bullets(["暂无达到 70 分可见阈值的正式机会；本轮已有待补证候选机会，见下方候选区。"]))
    else:
        body.append(render_bullets([], "暂无结论"))
    body.append("</section>")
    if candidate_groups:
        body.append("<section class=\"brief-section\"><h2>待补证候选机会</h2>")
        body.extend(render_candidate_card(group) for group in candidate_groups)
        body.append("</section>")
    if duplicate_groups:
        body.append("<section class=\"brief-section\"><h2>被合并变体</h2>")
        body.extend(
            render_candidate_card(
                group,
                title_fallback="被合并变体",
                reason_label="为什么已合并",
            )
            for group in duplicate_groups
        )
        body.append("</section>")
    body.extend([
        f"<section class=\"brief-section\"><h2>{e(phrases.get('marketTrendBrief', '市场趋势'))}</h2>",
    ])
    market_items = [
        group.get("marketTrend") for group in validated_groups
        if isinstance(group.get("marketTrend"), dict)
    ] or [item for item in as_list(doc.get("marketTrendBrief")) if isinstance(item, dict)]
    for item in market_items:
        if not isinstance(item, dict):
            continue
        body.append(render_bullets([item.get("trend"), item.get("scenarioDemand"), item.get("visualAttraction")]))
    body.append("</section>")

    body.append("<section class=\"brief-section\"><h2>机会卡详情</h2>")
    opportunity_cards = [
        group.get("opportunityDetail") for group in validated_groups
        if isinstance(group.get("opportunityDetail"), dict)
    ] or [card for card in as_list(doc.get("opportunityDetails")) if isinstance(card, dict)]
    if opportunity_cards:
        body.extend(render_detail_card(card, "opportunity") for card in opportunity_cards)
    else:
        body.append(render_bullets([], "暂无机会卡详情"))
    body.append("</section>")

    body.append(f"<section class=\"brief-section\"><h2>{e(phrases.get('readyTodos', '可立即行动'))}</h2>")
    action_cards = [
        card
        for group in validated_groups
        for card in as_list(group.get("actionCards"))
        if isinstance(card, dict)
    ] or [card for card in as_list(doc.get("actionCards")) if isinstance(card, dict)]
    if action_cards:
        body.extend(render_detail_card(card, "action") for card in action_cards)
    else:
        body.append(render_bullets([], "暂无动作卡"))
    body.append("</section>")

    body.append(f"<section class=\"brief-section\"><h2>{e(phrases.get('materialTodos', '待补充材料'))}</h2>")
    material_todos = [
        item
        for group in validated_groups
        for item in as_list(group.get("materialTodos"))
        if isinstance(item, dict)
    ] or [item for item in as_list(doc.get("materialTodos")) if isinstance(item, dict)]
    if material_todos:
        for item in material_todos:
            body.append("<article class=\"business-card material-card\">")
            body.append(f"<h3>{e(first_text(item.get('title'), default='补充材料'))}</h3>")
            rows = [
                ("为什么要补", item.get("why")),
                ("具体补什么", "、".join(str(material) for material in as_list(item.get("materials")) if material)),
                ("补完影响", "、".join(str(action) for action in as_list(item.get("impactActions")) if action)),
            ]
            body.append("<dl>")
            for label, value in rows:
                if value:
                    body.append(f"<div class=\"field-row\"><dt>{e(label)}</dt><dd>{e(value)}</dd></div>")
            body.append("</dl></article>")
    else:
        body.append(render_bullets([], "暂无待补充材料"))
    body.append("</section>")

    css = (
        "body{margin:0;background:#f7f9fb;color:#172026;font-family:-apple-system,BlinkMacSystemFont,"
        "'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;line-height:1.62}"
        "main{max-width:1120px;margin:0 auto;padding:32px 20px 72px}"
        "h1{font-size:30px;margin:0 0 10px}h2{font-size:22px;margin:30px 0 12px;padding-top:18px;"
        "border-top:1px solid #d9e0e6}h3{font-size:17px;margin:18px 0 8px;color:#2f3f4a}"
        "h4{font-size:15px;margin:0 0 10px;color:#172026}.meta{color:#65717c}.brief-section{margin-top:18px}"
        ".brief-list{background:#fff;border:1px solid #d9e0e6;border-radius:8px;margin:0 0 14px;padding:14px 18px 14px 34px}"
        "li{margin:6px 0}.business-card{background:#fff;border:1px solid #d9e0e6;border-radius:8px;margin:14px 0;padding:18px}"
        ".card-head{display:grid;grid-template-columns:1fr auto;gap:8px 12px;align-items:start}.card-head h3{margin:0;color:#172026}"
        ".card-summary{grid-column:1/-1;margin:2px 0 0;color:#4f5d66}.status-pill{border:1px solid #b8c4cc;border-radius:999px;padding:2px 10px;font-size:13px;color:#344650;background:#f7fafc}"
        ".detail-row-list{display:grid;gap:10px;margin-top:16px}"
        ".detail-row-card{display:grid;grid-template-columns:180px 1fr;gap:16px;border:1px solid #e3e8ed;border-radius:8px;padding:14px;background:#fbfcfd}"
        ".detail-row-title{margin:0;color:#2f3f4a}.detail-row-body{min-width:0}"
        "dl{margin:0}.field-row{display:grid;grid-template-columns:minmax(88px,150px) 1fr;gap:10px;padding:8px 0;border-top:1px solid #edf1f4}"
        ".field-row:first-child{border-top:0}.field-row dt{font-weight:650;color:#2f3f4a}.field-row dd{margin:0;color:#172026}"
        ".detail-items{margin:0;padding-left:20px}.material-card,.rating-card,.conclusion-card{padding:16px}"
        ".conclusion-subline{margin:6px 0 12px;color:#4f5d66;font-size:14px;line-height:1.5}"
        ".product-card-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}"
        ".product-card{display:grid;grid-template-columns:72px 1fr;gap:10px;border:1px solid #dfe6eb;border-radius:8px;background:#fff;padding:10px;min-width:0}"
        ".product-image{width:72px;height:72px;border-radius:6px;object-fit:cover;background:#eef3f6;color:#74828d;display:flex;align-items:center;justify-content:center;font-size:12px;text-align:center}"
        ".product-title{display:block;font-size:13px;line-height:1.45;color:#172026}.product-meta{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}"
        ".product-meta span{border:1px solid #d7e0e6;border-radius:999px;padding:1px 8px;font-size:12px;color:#42515a;background:#f7fafc}"
        ".strength-line{font-weight:700;margin:0 0 10px;color:#172026}"
        "@media(max-width:720px){.detail-row-card{grid-template-columns:1fr}.card-head{grid-template-columns:1fr}.status-pill{justify-self:start}}"
    )
    return (
        "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{html.escape(phrases.get('title', '商机洞察业务简报'))}</title><style>{css}</style></head>"
        f"<body><main>{''.join(body)}</main></body></html>"
    )


def assert_no_visible_tokens(text: str) -> None:
    match = VISIBLE_FORBIDDEN_RE.search(text)
    if match:
        raise ValueError(f"business brief visible copy leaked engineering token: {match.group(0)}")


def build_brief_readability_report(doc: dict[str, Any]) -> dict[str, Any]:
    action_cards = [card for card in as_list(doc.get("actionCards")) if isinstance(card, dict)]
    groups = doc.get("opportunityGroups") if isinstance(doc.get("opportunityGroups"), dict) else {}
    rendered_action_cards = [
        card
        for group in as_list(groups.get("validatedOpportunities"))
        if isinstance(group, dict) and opportunity_group_visible(group)
        for card in as_list(group.get("actionCards"))
        if isinstance(card, dict)
    ] or action_cards
    hidden_cards = [card for card in as_list(doc.get("hiddenActionCards")) if isinstance(card, dict)]
    material_todos = [item for item in as_list(doc.get("materialTodos")) if isinstance(item, dict)]
    readiness_values = [
        first_text(card.get("actionReadiness"), default="unclassified")
        for card in [*rendered_action_cards, *hidden_cards]
        if isinstance(card, dict)
    ]
    distribution = dict(Counter(readiness_values))
    legacy_count = int(distribution.get(LEGACY_ACTION_READINESS) or 0)
    blocked_or_data_visible = [
        card for card in rendered_action_cards
        if card.get("actionReadiness") in {"data_needed", "blocked"}
    ]
    standalone_visible = [
        card for card in rendered_action_cards
        if not first_text(card.get("opportunityId"))
    ]
    material_from_quality = [
        item for item in material_todos
        if item.get("source") == "action_quality_report"
    ]
    warnings: list[str] = []
    if not doc.get("sourceRefs", {}).get("actionQualityReportRef"):
        warnings.append("action_quality_report missing; business brief used legacy action-card rendering.")
    if legacy_count:
        warnings.append("Some action cards could not be matched to action quality report and remain in legacy compatibility mode.")

    overall_pass = not blocked_or_data_visible and not standalone_visible
    return {
        "schemaVersion": SCHEMA_VERSION,
        "phase": "TP-P2-5a-direct-p2-action-rendering",
        "createdAt": now_iso(),
        "sourceRefs": {
            "businessBriefRef": "opportunity/business_brief.json",
            **({"actionQualityReportRef": doc.get("sourceRefs", {}).get("actionQualityReportRef")} if doc.get("sourceRefs", {}).get("actionQualityReportRef") else {}),
            **({"actionCandidateMatrixRef": doc.get("sourceRefs", {}).get("actionCandidateMatrixRef")} if doc.get("sourceRefs", {}).get("actionCandidateMatrixRef") else {}),
        },
        "visibleActionCardCount": len(rendered_action_cards),
        "jsonActionCardCount": len(action_cards),
        "hiddenActionCardCount": len(hidden_cards),
        "blockedOrDataNeededInActionCardsCount": len(blocked_or_data_visible),
        "standaloneActionLeakageCount": len(standalone_visible),
        "materialTodoFromActionQualityCount": len(material_from_quality),
        "actionReadinessDistribution": distribution,
        "legacyNoActionQualityMatchCount": legacy_count,
        "overallPass": overall_pass,
        "warnings": warnings,
    }


def render_brief_readability_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Business Brief Readability Report",
        "",
        f"- phase: `{report.get('phase')}`",
        f"- overallPass: `{report.get('overallPass')}`",
        f"- visibleActionCardCount: `{report.get('visibleActionCardCount')}`",
        f"- jsonActionCardCount: `{report.get('jsonActionCardCount')}`",
        f"- hiddenActionCardCount: `{report.get('hiddenActionCardCount')}`",
        f"- blockedOrDataNeededInActionCardsCount: `{report.get('blockedOrDataNeededInActionCardsCount')}`",
        f"- standaloneActionLeakageCount: `{report.get('standaloneActionLeakageCount')}`",
        f"- materialTodoFromActionQualityCount: `{report.get('materialTodoFromActionQualityCount')}`",
        f"- legacyNoActionQualityMatchCount: `{report.get('legacyNoActionQualityMatchCount')}`",
        "",
        "## Readiness Distribution",
        "",
    ]
    distribution = report.get("actionReadinessDistribution") if isinstance(report.get("actionReadinessDistribution"), dict) else {}
    if distribution:
        for key, value in distribution.items():
            lines.append(f"- `{key}`: `{value}`")
    else:
        lines.append("- No classified action cards.")
    warnings = as_list(report.get("warnings"))
    if warnings:
        lines.extend(["", "## Warnings", ""])
        for warning in warnings:
            lines.append(f"- {warning}")
    return "\n".join(lines).rstrip() + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", required=True, type=Path)
    parser.add_argument("--label-map", type=Path, default=DEFAULT_LABEL_MAP)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    artifact_root = args.artifact_root.resolve()
    translations, phrases = load_label_map(args.label_map)
    doc = build_business_brief(artifact_root, translations)
    md = render_markdown(doc, phrases)
    html_text = render_html(doc, phrases)
    assert_no_visible_tokens(md + "\n" + html_text)
    readability_report = build_brief_readability_report(doc)
    readability_md = render_brief_readability_markdown(readability_report)
    out_dir = artifact_root / "opportunity"
    with_lineage(
        doc,
        [
            artifact_root / "opportunity/score_gate_result.json",
            artifact_root / "opportunity/reasoning_card_report.json",
            artifact_root / "opportunity/opportunity_action_plan.json",
            artifact_root / "blueprints/execution_blueprint.json",
            artifact_root / "opportunity/reasoning_canvas_graph.json",
            artifact_root / "opportunity/reasoning_canvas_view.json",
            artifact_root / "strategy/resolved_parameter_pack.json",
            artifact_root / "insight/candidate_opportunity_cards.json",
            artifact_root / "insight/opportunity_optimization_result.json",
            artifact_root / "insight/lane_opportunity_candidates.json",
            artifact_root / "insight/opportunity_vector_matrix.json",
            artifact_root / "insight/lane_evidence_matrix.json",
            artifact_root / "evaluation/opportunity_quality_report.json",
            artifact_root / "opportunity/action_quality_report.json",
            artifact_root / "opportunity/action_candidate_matrix.json",
            args.label_map,
        ],
        artifact_root=artifact_root,
    )
    with_lineage(
        readability_report,
        [
            artifact_root / "opportunity/action_quality_report.json",
            args.label_map,
        ],
        artifact_root=artifact_root,
    )
    write_json(out_dir / "business_brief.json", doc)
    write_text(out_dir / "business_brief.md", md)
    write_text(out_dir / "business_brief.html", html_text)
    write_json(out_dir / "business_brief_readability_report.json", readability_report)
    write_text(out_dir / "business_brief_readability_report.md", readability_md)
    print(f"OK  wrote {out_dir / 'business_brief.json'}")
    print(f"OK  wrote {out_dir / 'business_brief.md'}")
    print(f"OK  wrote {out_dir / 'business_brief.html'}")
    print(f"OK  wrote {out_dir / 'business_brief_readability_report.json'}")
    print(f"OK  wrote {out_dir / 'business_brief_readability_report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
