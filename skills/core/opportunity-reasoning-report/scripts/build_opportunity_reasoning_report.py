#!/usr/bin/env python3
"""Build a static opportunity reasoning card report.

This skill is a deterministic presentation/composition layer. It reads the
existing post-score-gate chain and emits a card graph plus Markdown/HTML
reports. It does not rescore, re-rank, or infer new facts.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DIMENSION_LABELS = {
    "demand": "需求卡",
    "trend": "趋势卡",
    "visual": "视觉承诺卡",
    "shelf": "货架承接",
    "metric": "关键指标",
}

STATUS_LABELS = {
    "ready": "可执行",
    "blocked": "需补证据",
    "skipped": "暂不执行",
    "supported": "证据充分",
    "partial": "证据部分覆盖",
    "hypothesis": "待验证假设",
    "deprecated": "已废弃",
}

SKILL_LABELS = {
    "title-optimizer": "标题与首屏文案",
    "main-image-spec": "主图方案",
    "detail-page-builder": "详情页模块",
    "video-storyboard": "短视频分镜",
    "content-script": "内容脚本",
    "link-fission-planner": "链接分流方案",
    "new-product-validation": "新品验证方案",
}

PATH_LABELS = {
    "modify_existing_product": "优化现有商品",
    "link_fission_test": "链接分流测试",
    "content_validation": "内容验证",
    "new_product_validation": "新品验证",
    "new_product_or_sku_validation": "新品或 SKU 验证",
    "shelf_repair": "货架修复",
    "observe": "观察",
}

ENGINEERING_TOKEN_RE = re.compile(
    r"\b(?:hook|shot|scene|voice|register|claim|detail_block|dim|frame|caption|forbidden)_[A-Za-z0-9_]+\b"
    r"|\b(?:demand|trend|visual|shelf|metric):[A-Za-z0-9_+.-]+\b"
    r"|\b(?:ds|ts|vp|sf|dg|ev)_\d+\b"
)

DEFAULT_REPORT_RENDER_MAP = {
    "status": {
        "ready": "可执行",
        "blocked": "需补证据",
        "skipped": "暂不执行",
        "ready_with_gaps": "可先推进，但依赖补证据",
    },
    "actionGroups": {
        "title_first_screen": {"title": "标题与首屏表达优化", "order": 1, "primary": True},
        "visual_proof_assets": {"title": "补视觉证明素材", "order": 2, "primary": True},
        "detail_page": {"title": "详情页证明顺序优化", "order": 3, "primary": True},
        "content_script": {"title": "内容种草脚本", "order": 4, "primary": False},
        "link_fission": {"title": "链接分流验证", "order": 5, "primary": False},
        "product_validation_secondary": {"title": "备选改品/新品验证", "order": 6, "primary": False},
    },
    "tokenLabels": {},
    "phrases": {
        "sourcePath": "场景 -> 需求 -> 趋势 -> 竞品/我方事实 -> 差距 -> 动作",
        "multiEvidenceSupport": "由需求、趋势、视觉证明和货架承接信号共同支撑",
        "technicalRefHidden": "原始证据编号已保留在技术溯源中",
        "secondaryActionsTitle": "更多备选动作",
    },
}

ALLOWED_EDGE_TYPES = {
    "supports",
    "validates",
    "contradicts",
    "reveals_gap",
    "can_carry",
    "blocks",
    "degrades",
    "converts_to_action",
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def load_json_if_exists(path: Path) -> dict[str, Any]:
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


def first_text(*values: Any) -> str:
    for value in values:
        text = str(value or "").strip()
        if text:
            return text
    return ""


def opportunity_chain_summary(candidate: dict[str, Any], thesis: dict[str, Any], title: str) -> str:
    """Business-facing opportunity summary for default visible reports."""
    if thesis:
        parts = [
            f"需求：{thesis.get('validatedDemand')}" if thesis.get("validatedDemand") else "",
            f"趋势/增长：{thesis.get('trendOrGrowthSignal')}" if thesis.get("trendOrGrowthSignal") else "",
            f"供给缺口：{thesis.get('supplyGap')}" if thesis.get("supplyGap") else "",
            f"我方承接：{thesis.get('ownFeasibility')}" if thesis.get("ownFeasibility") else "",
            f"验证动作：{thesis.get('verifiableAction')}" if thesis.get("verifiableAction") else "",
        ]
        summary = "；".join(part for part in parts if part)
        if summary:
            return summary
    return first_text(candidate.get("oneLineOpportunity"), title)


def compact_refs(refs: Any, limit: int = 4) -> str:
    values = [str(ref) for ref in as_list(refs) if str(ref).strip()]
    if not values:
        return "暂无可展示来源"
    if len(values) <= limit:
        return "、".join(values)
    return "、".join(values[:limit]) + f" 等 {len(values)} 条"


def unique_strings(values: Any) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in as_list(values):
        text = str(value or "").strip()
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return out


def detect_content_os_root(start: Path) -> Path:
    for parent in [start.resolve(), *start.resolve().parents]:
        if parent.name == "content_os" and (parent / "skills").is_dir():
            return parent
    return Path(__file__).resolve().parents[4]


def load_gap_labels(content_os_root: Path) -> dict[str, dict[str, str]]:
    path = content_os_root / "skills/shared/gap_type_labels.json"
    if not path.exists():
        return {}
    try:
        payload = load_json(path)
    except (json.JSONDecodeError, ValueError):
        return {}
    labels = payload.get("labels")
    return labels if isinstance(labels, dict) else {}


def _deep_merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge_dict(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_visual_token_labels(content_os_root: Path) -> dict[str, str]:
    path = content_os_root / "skills/shared/visual_expression_render_map.json"
    if not path.exists():
        return {}
    try:
        payload = load_json(path)
    except (json.JSONDecodeError, ValueError):
        return {}
    labels: dict[str, str] = {}
    for entry in as_list(payload.get("entries")):
        if not isinstance(entry, dict):
            continue
        key = str(entry.get("key") or "").strip()
        label = str(entry.get("label") or "").strip()
        if key and label:
            labels[key] = label
    return labels


def load_report_render_map(content_os_root: Path) -> dict[str, Any]:
    report_map = _deep_merge_dict({}, DEFAULT_REPORT_RENDER_MAP)
    visual_labels = load_visual_token_labels(content_os_root)
    if visual_labels:
        report_map["tokenLabels"] = {
            **visual_labels,
            **(report_map.get("tokenLabels") if isinstance(report_map.get("tokenLabels"), dict) else {}),
        }
    path = content_os_root / "skills/shared/opportunity_report_render_map.json"
    if path.exists():
        try:
            payload = load_json(path)
        except (json.JSONDecodeError, ValueError):
            payload = {}
        report_map = _deep_merge_dict(report_map, payload)
    return report_map


def render_phrase(report_map: dict[str, Any], key: str, default: str = "") -> str:
    phrases = report_map.get("phrases") if isinstance(report_map.get("phrases"), dict) else {}
    return str(phrases.get(key) or default)


def token_label(report_map: dict[str, Any], token: str) -> str:
    labels = report_map.get("tokenLabels") if isinstance(report_map.get("tokenLabels"), dict) else {}
    return str(labels.get(token) or labels.get(str(token)) or "")


def normalize_business_copy(text: Any) -> str:
    value = flatten_text(text, limit=0)
    if not value:
        return ""
    value = re.sub(r"speedType\s*=\s*1\s*商品\s*MoM\s*超过\s*30%", "月环比增速超过30%的商品", value)
    value = re.sub(r"speedType\s*=\s*1\s*商品", "月环比高增商品", value)
    value = value.replace("MoM", "月环比")
    value = value.replace("counter", "反向反馈")
    return value


def translate_tokens(text: Any, report_map: dict[str, Any]) -> str:
    raw = normalize_business_copy(text)
    if not raw:
        return ""

    def replace(match: re.Match[str]) -> str:
        token = match.group(0)
        if ":" in token:
            return render_phrase(report_map, "multiEvidenceSupport", "由多维证据共同支撑")
        if token.startswith("ev_"):
            return "相关事实片段"
        if token.startswith(("ds_", "ts_", "vp_", "sf_", "dg_")):
            return "相关业务信号"
        label = token_label(report_map, token)
        if label:
            return label
        return "待补充可读映射"

    translated = ENGINEERING_TOKEN_RE.sub(replace, raw)
    translated = re.sub(r"\s+", " ", translated).strip()
    return translated


def has_engineering_token(value: Any) -> bool:
    return bool(ENGINEERING_TOKEN_RE.search(flatten_text(value, limit=0)))


def label_gap(gap_labels: dict[str, dict[str, str]], gap_type: str | None) -> str:
    if not gap_type:
        return "待确认缺口"
    entry = gap_labels.get(gap_type)
    if isinstance(entry, dict) and entry.get("zh"):
        return str(entry["zh"])
    return str(gap_type)


def status_from_quality(quality_status: str | None) -> str:
    if quality_status == "supported":
        return "supported"
    if quality_status in {"partial", "gap"}:
        return "partial"
    if quality_status == "missing":
        return "blocked"
    return "hypothesis"


def confidence_from_status(status: str) -> str:
    if status == "supported":
        return "high"
    if status == "blocked":
        return "low"
    return "medium"


def confidence_from_score_band(score_band: str | None) -> str:
    if score_band == "high":
        return "high"
    if score_band == "low":
        return "low"
    return "medium"


def evidence_chain_refs(card: dict[str, Any], dimension: str) -> tuple[list[str], list[str]]:
    chain = card.get("evidenceChain") if isinstance(card.get("evidenceChain"), dict) else {}
    node = chain.get(dimension) if isinstance(chain.get(dimension), dict) else {}
    signal_refs = unique_strings(node.get("signalIds") or node.get("promiseIds"))
    evidence_refs = unique_strings(node.get("evidenceIds") or node.get("sourceEvidenceRefs"))
    return signal_refs, evidence_refs


def dimension_trace_refs(node: dict[str, Any]) -> tuple[list[str], list[str]]:
    signals = unique_strings(
        (node.get("signalIds") or [])
        + (node.get("promiseIds") or [])
        + (node.get("sourceMetricRefs") or [])
        + (node.get("metricGroups") or [])
    )
    evidence = unique_strings(
        (node.get("evidenceIds") or [])
        + (node.get("dimensionFactRefs") or [])
        + (node.get("missingEvidenceRefs") or [])
    )
    return signals, evidence


def fact_summary(card: dict[str, Any], dimension: str, default: str) -> str:
    chain = card.get("evidenceChain") if isinstance(card.get("evidenceChain"), dict) else {}
    node = chain.get(dimension) if isinstance(chain.get(dimension), dict) else {}
    details: list[str] = []
    for item in as_list(node.get("detailFacts")):
        if not isinstance(item, dict):
            continue
        label = str(item.get("label") or "").strip()
        value = str(item.get("value") or "").strip()
        if label and value and label not in {"信号", "证据"}:
            details.append(f"{label}：{value}")
    return first_text(node.get("summary"), "；".join(details[:2]), default)


def load_expression_index(artifact_root: Path) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    expression_dir = artifact_root / "expression"
    if not expression_dir.exists():
        return index
    for path in sorted(expression_dir.glob("*_expression.json")):
        try:
            doc = load_json(path)
        except (json.JSONDecodeError, ValueError):
            continue
        for item in as_list(doc.get("items")):
            if isinstance(item, dict) and item.get("handoffId"):
                index[str(item["handoffId"])] = {
                    "skillName": doc.get("skillName"),
                    "status": item.get("status"),
                    "expressionRef": f"expression/{path.name}#items/{item.get('handoffId')}",
                    "promptReady": bool((item.get("draftPrompt") or {}).get("user")),
                    "resolvedSlots": item.get("resolvedSlots") if isinstance(item.get("resolvedSlots"), dict) else {},
                    "activePathSummary": str(item.get("activePathSummary") or "").strip(),
                }
    return index


def index_by_key(items: Any, *keys: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for item in as_list(items):
        if not isinstance(item, dict):
            continue
        for key in keys:
            value = item.get(key)
            if value:
                out[str(value)] = item
                break
    return out


def load_evidence_index(artifact_root: Path) -> dict[str, dict[str, Any]]:
    doc = load_json_if_exists(artifact_root / "evidence/evidence_pack.json")
    return index_by_key(doc.get("evidenceBlocks"), "evidenceId", "id")


def load_signal_indices(artifact_root: Path) -> dict[str, dict[str, dict[str, Any]]]:
    demand = load_json_if_exists(artifact_root / "reasoning/demand_signals.json")
    visual = load_json_if_exists(artifact_root / "reasoning/visual_hypotheses.json")
    shelf = load_json_if_exists(artifact_root / "reasoning/shelf_fit_report.json")
    trend = load_json_if_exists(artifact_root / "reasoning/trend_signals.json")
    return {
        "demand": index_by_key(demand.get("demandSignals"), "signalId"),
        "visual": index_by_key(visual.get("visualPromises"), "promiseId", "signalId"),
        "shelf": index_by_key(shelf.get("shelfFitSignals"), "signalId"),
        "trend": index_by_key(trend.get("trendSignals"), "signalId"),
    }


def load_metric_index(artifact_root: Path) -> dict[str, Any]:
    return load_json_if_exists(artifact_root / "metrics/metric_matrix.json")


def load_social_persona_segments(artifact_root: Path) -> list[dict[str, Any]]:
    doc = load_json_if_exists(artifact_root / "insight/social_persona_segments.json")
    return [item for item in as_list(doc.get("segments")) if isinstance(item, dict)]


def persona_display_name(persona: dict[str, Any]) -> str:
    return first_text(persona.get("name"), persona.get("personaName"), persona.get("personaId"), "社媒人群")


def persona_profile_line(persona: dict[str, Any]) -> str:
    parts = [
        persona.get("genderRatio"),
        persona.get("ageRange"),
        "、".join(str(item) for item in as_list(persona.get("regions"))[:3]),
        f"人群占比 {persona.get('share')}" if persona.get("share") else "",
    ]
    return " · ".join(str(part) for part in parts if str(part or "").strip())


def persona_business_facts(persona: dict[str, Any]) -> list[str]:
    facts = [
        f"画像：{persona_profile_line(persona)}" if persona_profile_line(persona) else "",
        f"核心需求：{'、'.join(str(item) for item in as_list(persona.get('coreNeeds'))[:4])}",
        f"典型场景：{'；'.join(str(item) for item in as_list(persona.get('scenes'))[:3])}",
        f"购买障碍：{'、'.join(str(item) for item in as_list(persona.get('purchaseBarriers'))[:4])}",
        f"精准词：{'、'.join(str(item) for item in as_list(persona.get('keywords'))[:5])}",
        f"价格带：{'、'.join(str(item) for item in as_list(persona.get('priceBands'))[:4])}",
        f"行动提示：{'；'.join(str(item) for item in as_list(persona.get('actionHints'))[:3])}",
    ]
    return unique_strings([fact for fact in facts if fact and not fact.endswith("：")])


def choose_persona_segments(persona_segments: list[dict[str, Any]], candidate: dict[str, Any]) -> list[dict[str, Any]]:
    if not persona_segments:
        return []
    opportunity_id = str(candidate.get("opportunityId") or "")
    matched = [
        segment for segment in persona_segments
        if opportunity_id and opportunity_id in {str(item) for item in as_list(segment.get("opportunityIds"))}
    ]
    return matched or persona_segments[:1]


def flatten_text(value: Any, limit: int = 160) -> str:
    if value is None:
        return ""
    if isinstance(value, (str, int, float, bool)):
        text = str(value).strip()
    elif isinstance(value, list):
        parts = [flatten_text(item, limit=80) for item in value]
        text = "、".join(part for part in parts if part)
    elif isinstance(value, dict):
        for key in ("value", "rawExcerpt", "content", "goodsName", "title", "summary", "businessMeaning"):
            if value.get(key):
                text = flatten_text(value.get(key), limit=limit)
                break
        else:
            parts = [flatten_text(item, limit=60) for item in value.values()]
            text = "、".join(part for part in parts if part)
    else:
        text = str(value).strip()
    if limit > 0 and len(text) > limit:
        return text[: limit - 1] + "…"
    return text


def format_money(value: Any) -> str:
    if value in (None, ""):
        return ""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if abs(number) >= 10000:
        return f"¥{number / 10000:.1f}万"
    return f"¥{number:,.0f}" if number == int(number) else f"¥{number:,.2f}"


def normalize_goods(item: dict[str, Any], source_label: str) -> dict[str, Any]:
    sales = first_text(format_money(item.get("realAmount")), format_money(item.get("salesRevenue")))
    price = format_money(item.get("unitPrice"))
    facts = []
    if sales:
        facts.append(f"销售额 {sales}")
    if price:
        facts.append(f"客单价 {price}")
    if item.get("rank") not in (None, ""):
        facts.append(f"榜单第 {item.get('rank')}")
    return {
        "goodsName": str(item.get("goodsName") or item.get("title") or "未命名商品"),
        "goodsId": str(item.get("goodsId") or item.get("id") or ""),
        "brandName": str(item.get("brandName") or ""),
        "source": source_label,
        "metricSummary": "，".join(facts),
        "sellingPoint": str(item.get("sellingPoint") or ""),
    }


def select_target_objects(candidate: dict[str, Any], metric_index: dict[str, Any]) -> list[dict[str, Any]]:
    support = candidate.get("metricSupport") if isinstance(candidate.get("metricSupport"), dict) else {}
    metric_support = support if support else metric_index
    targets: list[dict[str, Any]] = []

    own = metric_support.get("ownProductPerformance") if isinstance(metric_support.get("ownProductPerformance"), dict) else {}
    for item in as_list(own.get("topGoods"))[:2]:
        if isinstance(item, dict):
            targets.append(normalize_goods(item, "自有商品"))

    market = metric_support.get("marketCompetition") if isinstance(metric_support.get("marketCompetition"), dict) else {}
    own_market = market.get("ownMarketPerformance") if isinstance(market.get("ownMarketPerformance"), dict) else {}
    for item in as_list(own_market.get("topRevenueGoods"))[:1]:
        if isinstance(item, dict):
            targets.append(normalize_goods(item, "自有市场高销款"))

    competitors = market.get("trueCompetitors") if isinstance(market.get("trueCompetitors"), dict) else {}
    for item in as_list(competitors.get("topRevenueGoods"))[:1]:
        if isinstance(item, dict):
            targets.append(normalize_goods(item, "竞品参照"))

    if not targets:
        targets.append(
            {
                "goodsName": first_text(candidate.get("title"), candidate.get("oneLineOpportunity"), "机会对应商品组"),
                "goodsId": str(candidate.get("opportunityId") or ""),
                "brandName": "",
                "source": "机会商品组",
                "metricSummary": "",
                "sellingPoint": "",
            }
        )
    return targets


def evidence_texts(evidence_refs: list[str], evidence_index: dict[str, dict[str, Any]], limit: int = 3) -> list[str]:
    texts: list[str] = []
    for ref in evidence_refs:
        evidence_id = str(ref).split("#")[-1].split("/")[-1]
        item = evidence_index.get(evidence_id)
        if not item:
            continue
        text = first_text(
            item.get("rawExcerpt"),
            (item.get("facts") or {}).get("content") if isinstance(item.get("facts"), dict) else "",
            (item.get("facts") or {}).get("title") if isinstance(item.get("facts"), dict) else "",
            (item.get("facts") or {}).get("goodsName") if isinstance(item.get("facts"), dict) else "",
        )
        if text:
            texts.append(text)
        if len(texts) >= limit:
            break
    return unique_strings(texts)


def evidence_snippet(evidence_id: str, evidence_index: dict[str, dict[str, Any]]) -> str:
    item = evidence_index.get(evidence_id)
    if not item:
        return ""
    facts = item.get("facts") if isinstance(item.get("facts"), dict) else {}
    metrics = item.get("metrics") if isinstance(item.get("metrics"), dict) else {}
    text = first_text(
        item.get("rawExcerpt"),
        facts.get("content"),
        facts.get("comment"),
        facts.get("title"),
        facts.get("goodsName"),
    )
    if not text:
        return ""
    like_count = metrics.get("likeCount")
    if like_count not in (None, ""):
        return f"{text}（点赞 {like_count}）"
    return text


def replace_evidence_ids_with_snippets(text: Any, evidence_index: dict[str, dict[str, Any]]) -> str:
    raw = flatten_text(text, limit=0)
    if not raw:
        return ""

    def replace(match: re.Match[str]) -> str:
        token = match.group(0)
        snippet = evidence_snippet(token, evidence_index)
        return f"“{snippet}”" if snippet else "相关事实片段"

    return re.sub(r"\bev_[0-9A-Za-z_]+\b", replace, raw)


def details_to_facts(card: dict[str, Any], dimension: str, limit: int = 4) -> list[str]:
    chain = card.get("evidenceChain") if isinstance(card.get("evidenceChain"), dict) else {}
    node = chain.get(dimension) if isinstance(chain.get(dimension), dict) else {}
    facts = [flatten_text(item) for item in as_list(node.get("keyFacts")) if flatten_text(item)]
    if not facts:
        for item in as_list(node.get("detailFacts")):
            if not isinstance(item, dict):
                continue
            label = str(item.get("label") or "").strip()
            value = flatten_text(item.get("value"))
            if label and value and label not in {"信号", "证据"}:
                facts.append(f"{label}：{value}")
    return unique_strings(facts)[:limit]


def business_view(
    *,
    headline: str,
    takeaway: str,
    concrete_facts: list[Any] | None = None,
    business_meaning: str = "",
    boundary: str = "",
    explain_trace: list[Any] | None = None,
) -> dict[str, Any]:
    facts = [flatten_text(item) for item in (concrete_facts or []) if flatten_text(item)]
    return {
        "headline": headline or "待补业务标题",
        "takeaway": takeaway or "当前只能基于已闭环证据做保守判断。",
        "concreteFacts": unique_strings(facts)[:8],
        "businessMeaning": business_meaning or "用于把上游证据转成业务可读判断。",
        "boundary": boundary or "该判断只使用已进入链路的事实，不补写未证明信息。",
        "explainTrace": as_list(explain_trace),
    }


def default_business_view(title: str, summary: str, source_refs: list[str] | None) -> dict[str, Any]:
    return business_view(
        headline=title,
        takeaway=summary,
        concrete_facts=[summary],
        business_meaning="这是机会链中的一个中间判断或事实节点。",
        boundary="默认视图隐藏工程字段；技术字段只进入折叠溯源。",
        explain_trace=[{"step": "引用上游产物", "refs": unique_strings(source_refs or [])}],
    )


class ChainBuilder:
    def __init__(self, opportunity_id: str) -> None:
        self.opportunity_id = opportunity_id
        self.cards: list[dict[str, Any]] = []
        self.edges: list[dict[str, Any]] = []
        self._ids: set[str] = set()
        self._edge_count = 0

    def _unique_id(self, raw: str) -> str:
        safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in raw)
        if safe not in self._ids:
            self._ids.add(safe)
            return safe
        i = 2
        while f"{safe}_{i}" in self._ids:
            i += 1
        out = f"{safe}_{i}"
        self._ids.add(out)
        return out

    def card(
        self,
        *,
        card_type: str,
        layer: str,
        title: str,
        summary: str,
        source_refs: list[str] | None,
        confidence: str = "medium",
        status: str = "supported",
        suffix: str | None = None,
        details: dict[str, Any] | None = None,
        business_view: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        cid = self._unique_id(f"{self.opportunity_id}__{card_type}__{suffix or len(self.cards) + 1}")
        clean_refs = unique_strings(source_refs or [])
        card = {
            "id": cid,
            "opportunityId": self.opportunity_id,
            "layer": layer,
            "type": card_type,
            "title": title,
            "summary": summary or "待补充",
            "sourceRefs": clean_refs,
            "confidence": confidence,
            "status": status,
            "businessView": business_view or default_business_view(title, summary or "待补充", clean_refs),
        }
        if details:
            card["details"] = details
        self.cards.append(card)
        return card

    def edge(
        self,
        from_id: str,
        to_id: str,
        relation_type: str,
        *,
        weight: float,
        evidence_refs: list[str] | None = None,
        rule_id: str,
    ) -> dict[str, Any]:
        self._edge_count += 1
        edge = {
            "id": f"{self.opportunity_id}__edge_{self._edge_count:03d}",
            "opportunityId": self.opportunity_id,
            "from": from_id,
            "to": to_id,
            "relationType": relation_type,
            "weight": weight,
            "evidenceRefs": unique_strings(evidence_refs or []),
            "ruleId": rule_id,
        }
        self.edges.append(edge)
        return edge


def scenario_id_from_ref(ref: Any) -> str:
    text = str(ref or "").strip()
    if not text:
        return ""
    return text.rsplit("/", 1)[-1].split("#")[-1]


def scenario_scope_label(skill_id: str, scenario: dict[str, Any] | None) -> str:
    scenario_type = str((scenario or {}).get("scenarioType") or "")
    if skill_id == "title-optimizer":
        return "内容标题与首屏文案" if scenario_type == "content_side" else "货架标题与首屏文案"
    if skill_id == "video-storyboard":
        return "内容短视频分镜" if scenario_type == "content_side" else "货架短视频分镜"
    if skill_id == "main-image-spec":
        return "货架主图证明素材"
    if skill_id == "detail-page-builder":
        return "货架详情页证明顺序"
    if skill_id == "content-script":
        return "内容种草脚本"
    if skill_id == "link-fission-planner":
        return "链接分流测试"
    if skill_id == "new-product-validation":
        return "新品/改品验证"
    return SKILL_LABELS.get(skill_id, skill_id)


def dimension_card_ids(
    trace_coverage: dict[str, Any],
    *,
    demand: dict[str, Any],
    trend: dict[str, Any],
    visual: dict[str, Any],
    competitor_fact: dict[str, Any],
    own_fact: dict[str, Any],
    metric_fact: dict[str, Any],
) -> list[dict[str, str]]:
    mapping = {
        "demand": (demand, "需求依据"),
        "trend": (trend, "趋势时机"),
        "visual": (visual, "视觉承诺/证明素材"),
        "shelf": (competitor_fact, "货架与竞品事实"),
        "metric": (metric_fact, "关键指标事实"),
    }
    items: list[dict[str, str]] = []
    for dim in unique_strings(as_list(trace_coverage.get("requiredDimensions")) + as_list(trace_coverage.get("contextDimensions"))):
        pair = mapping.get(dim)
        if not pair:
            continue
        card, label = pair
        items.append({"cardId": str(card.get("id")), "reason": label, "dimension": dim})
        if dim == "shelf":
            items.append({"cardId": str(own_fact.get("id")), "reason": "我方承接事实", "dimension": dim})
    return items


def pointer_value(node: Any) -> str:
    if isinstance(node, dict):
        return flatten_text(node.get("value") if "value" in node else node.get("pattern"))
    return flatten_text(node)


def resolved_first_screen(resolved_slots: dict[str, Any], scenario: dict[str, Any] | None) -> dict[str, Any]:
    first = resolved_slots.get("firstScreen") if isinstance(resolved_slots.get("firstScreen"), dict) else {}
    if not first and any(key in resolved_slots for key in ("headlinePtr", "sublinePtr", "objectionHookPtr", "keyTerms", "renderEnums")):
        first = resolved_slots
    if not first and isinstance(scenario, dict):
        first = scenario.get("firstScreen") if isinstance(scenario.get("firstScreen"), dict) else {}
    return first


def detail_blocks_from(resolved_slots: dict[str, Any], scenario: dict[str, Any] | None) -> list[dict[str, Any]]:
    blocks = as_list(resolved_slots.get("detailPageBlocks"))
    if not blocks and isinstance(scenario, dict):
        blocks = as_list(scenario.get("detailPageBlocks"))
    return [block for block in blocks if isinstance(block, dict)]


def shot_tasks_from(scenario: dict[str, Any] | None) -> list[str]:
    out: list[str] = []
    for shot in as_list((scenario or {}).get("shotList")):
        if not isinstance(shot, dict):
            continue
        mandatory = "必拍" if shot.get("mandatory") else "可选补强"
        out.append(f"{shot.get('order') or len(out) + 1}. {shot.get('shotKey')}（{mandatory}）")
    return out


def material_gap_descriptions(
    material_gap_refs: Any,
    gap_labels: dict[str, dict[str, str]],
) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for gap in as_list(material_gap_refs):
        if not isinstance(gap, dict):
            continue
        gap_type = str(gap.get("gapType") or "")
        label = label_gap(gap_labels, gap_type)
        if gap_type == "visual_proof_missing":
            desc = f"缺少真实视觉证明素材：{label}"
        elif gap_type == "demand_evidence_coverage_gap":
            desc = f"需求证据覆盖仍需补强：{label}"
        else:
            desc = f"{label}"
        out.append(
            {
                "gapId": str(gap.get("gapId") or ""),
                "gapType": gap_type,
                "severity": str(gap.get("severity") or "medium"),
                "description": desc,
                "evidenceTask": gap_evidence_task(gap_type, gap_labels),
            }
        )
    return out


def gap_evidence_task(gap_type: str, gap_labels: dict[str, dict[str, str]] | None = None) -> str:
    if gap_labels:
        entry = gap_labels.get(gap_type)
        if isinstance(entry, dict):
            text = entry.get("evidenceTaskZh") or entry.get("evidenceTask")
            if text:
                return str(text)
    if gap_type.endswith("_signal_unresolved"):
        return "回到上游信号抽取，补齐该维度可解析的 signalId。"
    return "补齐该动作依赖的上游证据。"


def action_validation_metric(skill_id: str, status: str) -> str:
    if status == "blocked":
        return "先验收补证据完成度：证明素材、买家秀、评价或信号解析完成后再进入动作验证。"
    return {
        "title-optimizer": "观察搜索点击率、商品访客、咨询转化和关键词进入率。",
        "main-image-spec": "观察主图点击率、停留时长、收藏加购和视觉证明素材完成度。",
        "detail-page-builder": "观察详情页停留、咨询问题减少、加购率和评价证明点击。",
        "video-storyboard": "观察完播率、评论购买意向、收藏和私信/进店。",
        "content-script": "观察互动率、评论需求表达、收藏、进店点击和内容转化。",
        "link-fission-planner": "按链接维度比较点击、收藏、加购、成交和退款表现。",
        "new-product-validation": "观察小样/新 SKU 点击、咨询、预售或收藏加购，验证是否值得立项。",
    }.get(skill_id, "用短周期点击、咨询、收藏、加购和成交指标验证。")


def build_action_spec(
    *,
    handoff: dict[str, Any],
    expression: dict[str, Any],
    candidate: dict[str, Any],
    blueprint: dict[str, Any],
    scenario: dict[str, Any] | None,
    target_objects: list[dict[str, Any]],
    evidence_basis: list[dict[str, str]],
    gap_labels: dict[str, dict[str, str]],
) -> dict[str, Any]:
    skill_id = str(handoff.get("executionSkill") or "action")
    status = str(handoff.get("status") or "ready")
    scope = scenario_scope_label(skill_id, scenario)
    resolved_slots = expression.get("resolvedSlots") if isinstance(expression.get("resolvedSlots"), dict) else {}
    first_screen = resolved_first_screen(resolved_slots, scenario)
    target_name = first_text((target_objects[0] or {}).get("goodsName") if target_objects else "", candidate.get("title"))
    desired = first_text(
        pointer_value(first_screen.get("headlinePtr")),
        (candidate.get("evidenceChain") or {}).get("demand", {}).get("summary") if isinstance(candidate.get("evidenceChain"), dict) else "",
        candidate.get("oneLineOpportunity"),
    )
    pain = pointer_value(first_screen.get("sublinePtr"))
    key_terms = unique_strings(
        resolved_slots.get("keyTerms")
        or first_screen.get("keyTerms")
        or candidate.get("keyTerms")
        or []
    )
    blocked_by = material_gap_descriptions(handoff.get("materialGapRefs"), gap_labels)

    objective = f"针对「{target_name}」把{scope}转成可被点击和验证的承接表达。"
    concrete_changes: list[str] = []
    display_sequence: list[str] = []

    if skill_id == "title-optimizer":
        objective = f"针对「{target_name}」优化{scope}，让用户先看到“{desired}”。"
        if key_terms:
            concrete_changes.append(f"标题加入业务关键词：{'、'.join(key_terms[:6])}。")
        if desired:
            concrete_changes.append(f"首屏主张围绕：{desired}。")
        if pain:
            concrete_changes.append(f"副标题/首评先回应痛点：{pain}。")
        render_enums = resolved_slots.get("renderEnums") if isinstance(resolved_slots.get("renderEnums"), dict) else {}
        if render_enums.get("hookPatterns"):
            concrete_changes.append(f"钩子方向使用：{'、'.join(str(x) for x in as_list(render_enums.get('hookPatterns'))[:3])}。")
        display_sequence = ["标题关键词", "首屏利益点", "痛点副标题", "首评承接问题"]
    elif skill_id == "main-image-spec":
        objective = f"针对「{target_name}」补齐{scope}，证明轻薄、自然、遮白发等卖点不是空口承诺。"
        if status == "blocked":
            concrete_changes.append("先不定稿主图，先补齐真实视觉证明素材后再进入主图优化。")
            concrete_changes.extend(shot_tasks_from(scenario) or [gap.get("evidenceTask", "") for gap in blocked_by])
        else:
            concrete_changes.extend(shot_tasks_from(scenario))
        display_sequence = shot_tasks_from(scenario)
    elif skill_id == "detail-page-builder":
        objective = f"针对「{target_name}」重排详情页，让证明顺序从需求、卖点、异议到评价逐步闭环。"
        blocks = detail_blocks_from(resolved_slots, scenario)
        for block in sorted(blocks, key=lambda item: item.get("blockOrder") or 999)[:8]:
            seq = f"{block.get('blockOrder')}. {block.get('moduleKey') or block.get('blockType')}：{flatten_text((block.get('contentPtr') or {}).get('value'))}"
            assets = ", ".join(str(asset) for asset in as_list(block.get("requiredAssets")))
            if assets:
                seq += f"；所需素材：{assets}"
            display_sequence.append(seq)
        concrete_changes = display_sequence or ["按需求证明、材质结构、异议回答、评价证明重排详情页。"]
    elif skill_id == "video-storyboard":
        objective = f"针对「{target_name}」规划{scope}，用可验证镜头证明视觉承诺。"
        if status == "blocked":
            concrete_changes.append("先不定稿短视频分镜，先补真人前后对比、近景和评价证明素材。")
        concrete_changes.extend(shot_tasks_from(scenario))
        display_sequence = shot_tasks_from(scenario)
    elif skill_id == "content-script":
        objective = f"针对「{target_name}」生成内容种草脚本，先讲真实场景，再讲证明素材。"
        variants = as_list(resolved_slots.get("contentVariants"))
        for variant in variants[:4]:
            if not isinstance(variant, dict):
                continue
            display_sequence.append(
                f"{variant.get('variantId')}：{variant.get('hookPatternKey')} / {variant.get('sceneKey')} / {variant.get('voiceKey')}，依据：{flatten_text((variant.get('contentPtr') or {}).get('value'))}"
            )
        concrete_changes = display_sequence or ["围绕用户场景、痛点、视觉证明和购买入口组织脚本。"]
    elif skill_id == "link-fission-planner":
        objective = f"针对「{target_name}」拆分链接测试维度，验证哪类承接表达更能转化。"
        hints = resolved_slots.get("linkFissionHints") if isinstance(resolved_slots.get("linkFissionHints"), dict) else blueprint.get("linkFissionHints")
        dims = [str(item.get("dimensionKey")) for item in as_list((hints or {}).get("recommendedDimensions")) if isinstance(item, dict)]
        concrete_changes.append(f"按维度拆分：{'、'.join(dims) if dims else '关键词、价格、主图、人群、场景、卖点'}。")
        guardrails = pointer_value((hints or {}).get("guardrailsPtr"))
        if guardrails:
            concrete_changes.append(f"守则：{guardrails}")
        display_sequence = concrete_changes
    elif skill_id == "new-product-validation":
        objective = f"把「{target_name}」作为现有货架优化后的备选新品/改品验证，不抢当前主路径。"
        hypothesis = resolved_slots.get("newProductHypothesis") if isinstance(resolved_slots.get("newProductHypothesis"), dict) else blueprint.get("newProductHypothesis")
        direction = pointer_value((hypothesis or {}).get("directionPtr"))
        basis = pointer_value((hypothesis or {}).get("demandBasisPtr"))
        path = PATH_LABELS.get(str(resolved_slots.get("recommendedPath") or blueprint.get("recommendedPath")), str(resolved_slots.get("recommendedPath") or blueprint.get("recommendedPath") or ""))
        concrete_changes = [
            f"方向：{direction or candidate.get('title')}",
            f"需求依据：{basis or desired}",
            f"路径定位：{path or '备选验证'}",
        ]
        display_sequence = concrete_changes
    else:
        concrete_changes = [f"基于机会卡和动作 handoff 执行：{SKILL_LABELS.get(skill_id, skill_id)}。"]

    if status == "blocked" and not blocked_by:
        blocked_by = [{"gapId": "", "gapType": "unknown", "severity": "high", "description": "存在阻断但上游未给出结构化 GAP", "evidenceTask": "回查 action-plan materialGapsRollup。"}]
    if status == "blocked" and "缺少真实视觉证明素材" not in json.dumps(blocked_by, ensure_ascii=False):
        concrete_changes.append("阻断期间不输出假执行稿；如涉及主图、视频或视觉证明，必须先处理缺少真实视觉证明素材的问题。")

    return {
        "targetScope": scope,
        "targetObjects": target_objects[:4],
        "objective": objective,
        "concreteChanges": unique_strings(concrete_changes),
        "displaySequence": unique_strings(display_sequence)[:8],
        "evidenceBasis": evidence_basis,
        "blockedBy": blocked_by,
        "validationMetric": action_validation_metric(skill_id, status),
    }


def build_reasoning_path(
    *,
    scenario_card: dict[str, Any],
    opportunity: dict[str, Any],
    evidence_basis: list[dict[str, str]],
    gap_cards: dict[str, dict[str, Any]],
    material_gap_refs: Any,
) -> list[dict[str, str]]:
    path: list[dict[str, str]] = [
        {"cardId": str(scenario_card.get("id")), "relation": "先确定执行场景"},
    ]
    seen = {str(scenario_card.get("id"))}
    for item in evidence_basis:
        cid = str(item.get("cardId") or "")
        if cid and cid not in seen:
            path.append({"cardId": cid, "relation": str(item.get("reason") or "证据支撑")})
            seen.add(cid)
    oid = str(opportunity.get("id") or "")
    if oid and oid not in seen:
        path.append({"cardId": oid, "relation": "汇总成机会判断"})
        seen.add(oid)
    for gap in as_list(material_gap_refs):
        if not isinstance(gap, dict):
            continue
        gap_card = gap_cards.get(str(gap.get("gapId") or ""))
        gid = str((gap_card or {}).get("id") or "")
        if gid and gid not in seen:
            path.append({"cardId": gid, "relation": "暴露执行缺口"})
            seen.add(gid)
    return path


def build_chain(
    *,
    candidate: dict[str, Any],
    blueprint: dict[str, Any],
    action_handoff: dict[str, Any],
    score_meta: dict[str, Any],
    expression_index: dict[str, dict[str, Any]],
    evidence_index: dict[str, dict[str, Any]],
    signal_indices: dict[str, dict[str, dict[str, Any]]],
    metric_index: dict[str, Any],
    gap_labels: dict[str, dict[str, str]],
    report_map: dict[str, Any],
    persona_segments: list[dict[str, Any]],
) -> dict[str, Any]:
    oid = str(blueprint.get("opportunityId") or action_handoff.get("opportunityId") or candidate.get("opportunityId"))
    chain = ChainBuilder(oid)
    thesis = candidate.get("businessOpportunityThesis") if isinstance(candidate.get("businessOpportunityThesis"), dict) else {}
    title = first_text(thesis.get("title"), candidate.get("title"), candidate.get("oneLineOpportunity"), blueprint.get("opportunityTitle"), oid)
    target_objects = select_target_objects(candidate, metric_index)

    scenario_cards: list[dict[str, Any]] = []
    scenario_docs_by_id: dict[str, dict[str, Any]] = {}
    scenario_cards_by_id: dict[str, dict[str, Any]] = {}
    for scenario in as_list(blueprint.get("scenarios")):
        if not isinstance(scenario, dict):
            continue
        sid = str(scenario.get("scenarioId") or len(scenario_cards) + 1)
        scenario_docs_by_id[sid] = scenario
        scenario_type = str(scenario.get("scenarioType") or "scenario")
        label = "货架承接场景" if scenario_type == "shelf_side" else "内容种草场景" if scenario_type == "content_side" else "业务验证场景"
        first_screen = scenario.get("firstScreen") if isinstance(scenario.get("firstScreen"), dict) else {}
        key_terms = unique_strings(first_screen.get("keyTerms"))
        card = chain.card(
            card_type="scenario",
            layer="reasoning",
            title=f"场景卡：{label}",
            summary=(
                "把机会拆到具体执行侧："
                f"{label}需要回答谁在什么任务里需要证明、承接和转化。"
            ),
            source_refs=[f"blueprints/execution_blueprint.json#blueprints/{blueprint.get('blueprintId')}/scenarios/{sid}"],
            confidence="medium",
            status="supported",
            suffix=sid,
            details={"scenarioType": scenario_type, "scenarioId": sid},
            business_view=business_view(
                headline=f"{label}：{title}",
                takeaway=f"这张机会需要在{label}里验证，而不是直接泛化为全渠道动作。",
                concrete_facts=[
                    f"关键词：{'、'.join(key_terms)}" if key_terms else "",
                    f"镜头任务：{len(as_list(scenario.get('shotList')))} 个",
                    f"详情页模块：{len(as_list(scenario.get('detailPageBlocks')))} 个",
                    f"内容变体：{len(as_list(scenario.get('contentVariants')))} 个",
                ],
                business_meaning="场景决定动作的语气、素材形态和验收指标，避免同一机会在货架和内容侧混用同一动作。",
                boundary="场景卡只定义执行语境，不单独证明需求真实。",
                explain_trace=[{"step": "来自 execution blueprint 的 scenario 拆分", "refs": [sid]}],
            ),
        )
        scenario_cards.append(card)
        scenario_cards_by_id[sid] = card
    if not scenario_cards:
        fallback = chain.card(
            card_type="scenario",
            layer="reasoning",
            title="场景卡：待补场景",
            summary="上游蓝图未提供具体场景，报告只能保留机会级判断。",
            source_refs=["blueprints/execution_blueprint.json"],
            confidence="low",
            status="partial",
            suffix="fallback",
            business_view=business_view(
                headline="待补执行场景",
                takeaway="当前只能按机会级动作解释，无法区分货架侧和内容侧。",
                concrete_facts=["上游蓝图没有提供 scenarios。"],
                business_meaning="缺少场景会降低动作具体性。",
                boundary="不能据此生成渠道专属动作。",
                explain_trace=[{"step": "读取 blueprint.scenarios 为空", "refs": []}],
            ),
        )
        scenario_cards.append(fallback)
        scenario_cards_by_id["fallback"] = fallback

    source_trace = blueprint.get("sourceTrace") if isinstance(blueprint.get("sourceTrace"), dict) else {}
    fdt = source_trace.get("fiveDimensionTrace") if isinstance(source_trace.get("fiveDimensionTrace"), dict) else {}

    demand_signal_refs, demand_evidence_refs = evidence_chain_refs(candidate, "demand")
    demand_node = fdt.get("demand") if isinstance(fdt.get("demand"), dict) else {}
    demand_owned = bool(demand_signal_refs)
    if demand_owned:
        demand_signal = signal_indices.get("demand", {}).get(demand_signal_refs[0]) or {}
        demand_facts = [
            demand_signal.get("customer") if isinstance(demand_signal, dict) else "",
            demand_signal.get("scenario") if isinstance(demand_signal, dict) else "",
            demand_signal.get("painOrJob") if isinstance(demand_signal, dict) else "",
            demand_signal.get("desiredOutcome") if isinstance(demand_signal, dict) else "",
            *details_to_facts(candidate, "demand"),
            *evidence_texts(demand_evidence_refs, evidence_index),
        ]
        demand_status = status_from_quality(str(demand_node.get("qualityStatus") or ""))
        demand_summary = fact_summary(candidate, "demand", "需求证据已进入五维追踪，但仍需按来源边界解释。")
        demand_headline = "用户是否真的有这个购买/使用任务"
        demand_takeaway = first_text(
            demand_signal.get("whyThisIsDemand") if isinstance(demand_signal, dict) else "",
            fact_summary(candidate, "demand", "需求证据已进入五维追踪。"),
        )
        demand_source_refs = [*demand_signal_refs, *demand_evidence_refs]
        demand_explain_refs = [*demand_signal_refs, *demand_evidence_refs[:3]]
    else:
        demand_signal = {}
        demand_evidence_refs = []
        category_demand_summary = first_text(
            demand_node.get("summary") if isinstance(demand_node, dict) else "",
            "本机会未直接关联用户需求信号，需求维度沿用品类层背景作为说明。",
        )
        demand_facts = [
            "本机会未独占需求信号：candidate.evidenceChain.demand.signalIds 为空。",
            f"品类层背景（不计入本机会独占证据）：{category_demand_summary}",
        ]
        demand_status = "partial"
        demand_summary = "本机会未直接关联用户需求信号；该维度仅用品类层背景作为参考，不计入本机会独占证据。"
        demand_headline = "本机会未独占需求信号"
        demand_takeaway = demand_summary
        demand_source_refs = [
            f"blueprints/execution_blueprint.json#blueprints/{blueprint.get('blueprintId')}/sourceTrace/fiveDimensionTrace/demand"
        ]
        demand_explain_refs = ["candidate.evidenceChain.demand.signalIds=∅"]
    demand = chain.card(
        card_type="demand",
        layer="reasoning",
        title="需求卡：需求是否真实",
        summary=demand_summary,
        source_refs=demand_source_refs,
        confidence=confidence_from_status(demand_status),
        status=demand_status,
        suffix="primary",
        details={
            "boundary": "需求必须由用户事实或交易/评价等证据支持，不能由趋势或内容热度替代。",
            "owned": demand_owned,
        },
        business_view=business_view(
            headline=demand_headline,
            takeaway=demand_takeaway,
            concrete_facts=demand_facts,
            business_meaning="需求卡决定动作是不是在解决真实用户任务，而不是只追热点或复刻竞品。",
            boundary="需求必须来自用户原话、评价、交易或明确行为；趋势和视觉承诺不能替代需求。",
            explain_trace=[{"step": "demand signal + evidence chain" if demand_owned else "本机会未独占该维度", "refs": demand_explain_refs}],
        ),
    )

    trend_node = fdt.get("trend") if isinstance(fdt.get("trend"), dict) else {}
    trend_signal_refs, trend_evidence_refs = evidence_chain_refs(candidate, "trend")
    trend_owned = bool(trend_signal_refs)
    if trend_owned:
        trend_signal = signal_indices.get("trend", {}).get(trend_signal_refs[0]) or {}
        trend_status = status_from_quality(str(trend_node.get("qualityStatus") or ""))
        trend_summary = fact_summary(candidate, "trend", "趋势信号用于解释变化速度和时机，不直接证明购买动机。")
        trend_headline = "为什么现在值得验证"
        trend_takeaway = first_text(
            trend_signal.get("businessMeaning") if isinstance(trend_signal, dict) else "",
            trend_signal.get("whyThisIsTrend") if isinstance(trend_signal, dict) else "",
            fact_summary(candidate, "trend", "趋势信号用于解释变化速度和时机。"),
        )
        trend_facts = [
            trend_signal.get("trendName") if isinstance(trend_signal, dict) else "",
            trend_signal.get("description") if isinstance(trend_signal, dict) else "",
            f"趋势方向：{trend_signal.get('trendDirection')}" if isinstance(trend_signal, dict) and trend_signal.get("trendDirection") else "",
            *details_to_facts(candidate, "trend"),
        ]
        trend_source_refs = [*trend_signal_refs, *trend_evidence_refs]
        trend_explain_refs = [*trend_signal_refs, *trend_evidence_refs[:3]]
    else:
        trend_signal = {}
        trend_evidence_refs = []
        category_trend_summary = first_text(
            trend_node.get("summary") if isinstance(trend_node, dict) else "",
            "本机会未直接关联趋势信号，趋势维度沿用品类层背景作为说明。",
        )
        trend_status = "partial"
        trend_summary = "本机会未直接关联趋势信号；该维度仅用品类层背景作为参考，不计入本机会独占证据。"
        trend_headline = "本机会未独占趋势信号"
        trend_takeaway = trend_summary
        trend_facts = [
            "本机会未独占趋势信号：candidate.evidenceChain.trend.signalIds 为空。",
            f"品类层背景（不计入本机会独占证据）：{category_trend_summary}",
        ]
        trend_source_refs = [
            f"blueprints/execution_blueprint.json#blueprints/{blueprint.get('blueprintId')}/sourceTrace/fiveDimensionTrace/trend"
        ]
        trend_explain_refs = ["candidate.evidenceChain.trend.signalIds=∅"]
    trend = chain.card(
        card_type="trend",
        layer="reasoning",
        title="趋势卡：为什么现在值得看",
        summary=trend_summary,
        source_refs=trend_source_refs,
        confidence=confidence_from_status(trend_status),
        status=trend_status,
        suffix="primary",
        details={"boundary": "趋势不是需求，只能支持机会时机判断。", "owned": trend_owned},
        business_view=business_view(
            headline=trend_headline,
            takeaway=trend_takeaway,
            concrete_facts=trend_facts,
            business_meaning="趋势卡用于判断验证优先级和窗口期。",
            boundary="趋势不是需求，不能直接转成动作；必须经过机会卡和动作依赖。",
            explain_trace=[{"step": "trend signal + metric evidence" if trend_owned else "本机会未独占该维度", "refs": trend_explain_refs}],
        ),
    )

    visual_signal_refs, visual_evidence_refs = evidence_chain_refs(candidate, "visual")
    visual_node = fdt.get("visual") if isinstance(fdt.get("visual"), dict) else {}
    visual_owned = bool(visual_signal_refs)
    if visual_owned:
        visual_signal = signal_indices.get("visual", {}).get(visual_signal_refs[0]) or {}
        visual_status = status_from_quality(str(visual_node.get("qualityStatus") or ""))
        visual_summary = fact_summary(candidate, "visual", "视觉承诺提出可被验证的证明假设，需要真实素材或评价闭环。")
        visual_headline = "需要被证明的视觉承诺"
        visual_takeaway = first_text(
            visual_signal.get("businessMeaning") if isinstance(visual_signal, dict) else "",
            visual_signal.get("whyThisIsVisualPromise") if isinstance(visual_signal, dict) else "",
            fact_summary(candidate, "visual", "视觉承诺提出可被验证的证明假设。"),
        )
        visual_facts = [
            visual_signal.get("promise") if isinstance(visual_signal, dict) else "",
            visual_signal.get("proofPattern") if isinstance(visual_signal, dict) else "",
            *(as_list(visual_signal.get("visualElements")) if isinstance(visual_signal, dict) else []),
            *(as_list(visual_signal.get("missingEvidence")) if isinstance(visual_signal, dict) else []),
            *details_to_facts(candidate, "visual"),
            *evidence_texts(visual_evidence_refs, evidence_index),
        ]
        visual_boundary = first_text(
            replace_evidence_ids_with_snippets(
                visual_signal.get("whyThisIsNotDemand") if isinstance(visual_signal, dict) else "",
                evidence_index,
            ),
            "视觉承诺不是需求，只能形成证明假设或证明缺口。",
        )
        visual_source_refs = [*visual_signal_refs, *visual_evidence_refs]
        visual_explain_refs = [*visual_signal_refs, *visual_evidence_refs[:3]]
    else:
        visual_signal = {}
        visual_evidence_refs = []
        category_visual_summary = first_text(
            visual_node.get("summary") if isinstance(visual_node, dict) else "",
            "本机会未直接关联视觉承诺信号，视觉维度沿用品类层背景作为说明。",
        )
        visual_status = "partial"
        visual_summary = "本机会未直接关联视觉承诺信号；该维度仅用品类层背景作为参考，不计入本机会独占证据。"
        visual_headline = "本机会未独占视觉承诺信号"
        visual_takeaway = visual_summary
        visual_facts = [
            "本机会未独占视觉承诺信号：candidate.evidenceChain.visual.signalIds 为空。",
            f"品类层背景（不计入本机会独占证据）：{category_visual_summary}",
        ]
        visual_boundary = "视觉承诺不是需求，只能形成证明假设或证明缺口。"
        visual_source_refs = [
            f"blueprints/execution_blueprint.json#blueprints/{blueprint.get('blueprintId')}/sourceTrace/fiveDimensionTrace/visual"
        ]
        visual_explain_refs = ["candidate.evidenceChain.visual.signalIds=∅"]
    visual = chain.card(
        card_type="visual_promise",
        layer="reasoning",
        title="视觉承诺卡：内容和货架承诺了什么",
        summary=visual_summary,
        source_refs=visual_source_refs,
        confidence=confidence_from_status(visual_status),
        status=visual_status,
        suffix="primary",
        details={"boundary": "视觉承诺不是需求，只能形成证明假设或证明缺口。", "owned": visual_owned},
        business_view=business_view(
            headline=visual_headline,
            takeaway=visual_takeaway,
            concrete_facts=visual_facts,
            business_meaning="视觉承诺决定主图、视频和详情页需要证明什么。",
            boundary=visual_boundary,
            explain_trace=[{"step": "visual promise + proof evidence" if visual_owned else "本机会未独占该维度", "refs": visual_explain_refs}],
        ),
    )

    opportunity = chain.card(
        card_type="opportunity",
        layer="reasoning",
        title=f"机会卡：{title}",
        summary=first_text(thesis.get("title"), candidate.get("businessMeaning"), candidate.get("oneLineOpportunity"), "该机会已进入评分后验证链路。"),
        source_refs=[
            f"insight/candidate_opportunity_cards.json#{oid}",
            source_trace.get("scoreSnapshotRef") or "",
        ],
        confidence=confidence_from_score_band(blueprint.get("scoreBand") or score_meta.get("scoreBand")),
        status="supported" if (blueprint.get("scoreBand") or score_meta.get("scoreBand")) in {"high", "medium"} else "partial",
        suffix="primary",
        details={
            "scoreBand": blueprint.get("scoreBand") or score_meta.get("scoreBand"),
            "recommendedPath": blueprint.get("recommendedPath") or score_meta.get("recommendedPath"),
            "businessOpportunityThesis": thesis,
            "themeProvenance": candidate.get("themeProvenance") if isinstance(candidate.get("themeProvenance"), dict) else {},
            "businessBoundary": "机会卡用于验证，不代表正式立项、放量或投放决策。",
        },
        business_view=business_view(
            headline=f"{title}",
            takeaway=first_text(thesis.get("title"), candidate.get("businessMeaning"), candidate.get("oneLineOpportunity"), "该机会已进入评分后验证链路。"),
            concrete_facts=[
                f"已验证需求：{thesis.get('validatedDemand')}" if thesis.get("validatedDemand") else "",
                f"趋势/增长信号：{thesis.get('trendOrGrowthSignal')}" if thesis.get("trendOrGrowthSignal") else "",
                f"供给承接缺口：{thesis.get('supplyGap')}" if thesis.get("supplyGap") else "",
                f"我方可执行性：{thesis.get('ownFeasibility')}" if thesis.get("ownFeasibility") else "",
                f"可验证动作：{thesis.get('verifiableAction')}" if thesis.get("verifiableAction") else "",
                f"评分档位：{blueprint.get('scoreBand') or score_meta.get('scoreBand') or '未标注'}",
                f"建议路径：{PATH_LABELS.get(str(blueprint.get('recommendedPath') or score_meta.get('recommendedPath')), str(blueprint.get('recommendedPath') or score_meta.get('recommendedPath') or '未标注'))}",
                f"关键词：{'、'.join(unique_strings(candidate.get('keyTerms')))}" if unique_strings(candidate.get("keyTerms")) else "",
                *[f"{item.get('source')}：{item.get('goodsName')} {item.get('metricSummary')}".strip() for item in target_objects[:3]],
            ],
            business_meaning="机会卡把需求、趋势、视觉承诺、货架和指标合成一个可验证命题。",
            boundary="机会卡是执行验证入口，不等于已经证明可以放量。",
            explain_trace=[{"step": "candidate card + score gate + blueprint", "refs": [source_trace.get("scoreSnapshotRef") or "", oid]}],
        ),
    )

    for scenario in scenario_cards:
        chain.edge(scenario["id"], demand["id"], "supports", weight=0.7, evidence_refs=demand_evidence_refs, rule_id="scenario_frames_demand")
        chain.edge(scenario["id"], visual["id"], "supports", weight=0.5, evidence_refs=visual_evidence_refs, rule_id="scenario_frames_visual_promise")
    chain.edge(demand["id"], opportunity["id"], "validates", weight=0.9, evidence_refs=demand_evidence_refs, rule_id="demand_validates_opportunity")
    chain.edge(trend["id"], opportunity["id"], "supports", weight=0.55, evidence_refs=trend_evidence_refs, rule_id="trend_supports_timing")
    chain.edge(visual["id"], opportunity["id"], "supports", weight=0.45, evidence_refs=visual_evidence_refs, rule_id="visual_promise_supports_expression_hypothesis")

    persona_cards: list[dict[str, Any]] = []
    for persona in choose_persona_segments(persona_segments, candidate):
        persona_id = str(persona.get("personaId") or persona.get("id") or len(persona_cards) + 1)
        source_refs = unique_strings(
            persona.get("sourceRefs")
            or [f"insight/social_persona_segments.json#segments/{persona_id}"]
        )
        persona_name = persona_display_name(persona)
        persona_summary = first_text(
            persona.get("summary"),
            f"{persona_name}：{persona_profile_line(persona)}",
            persona_name,
        )
        persona_card = chain.card(
            card_type="persona_fact",
            layer="fact",
            title=f"社媒人群画像：{persona_name}",
            summary=persona_summary,
            source_refs=source_refs,
            confidence=str(persona.get("confidence") or "medium"),
            status="supported",
            suffix=persona_id,
            details=persona,
            business_view=business_view(
                headline=f"社媒人群画像：{persona_name}",
                takeaway=persona_summary,
                concrete_facts=persona_business_facts(persona),
                business_meaning="社媒人群画像帮助把抽象需求落到具体人群、场景、购买障碍和表达重点。",
                boundary="画像是聚合事实，不直接改变机会评分或 gate 结论。",
                explain_trace=[{"step": "social persona segment", "refs": source_refs}],
            ),
        )
        persona_cards.append(persona_card)
        chain.edge(persona_card["id"], opportunity["id"], "supports", weight=0.45, evidence_refs=source_refs, rule_id="persona_fact_supports_opportunity")
        for scenario_card in scenario_cards[:2]:
            chain.edge(persona_card["id"], scenario_card["id"], "supports", weight=0.4, evidence_refs=source_refs, rule_id="persona_fact_frames_scenario")

    user_fact = chain.card(
        card_type="user_fact",
        layer="fact",
        title="用户事实卡",
        summary=fact_summary(candidate, "demand", f"用户侧证据：{compact_refs(demand_evidence_refs)}"),
        source_refs=demand_evidence_refs,
        confidence=confidence_from_status(demand_status),
        status=demand_status,
        suffix="demand",
        business_view=business_view(
            headline="用户事实：原话和需求行为",
            takeaway=fact_summary(candidate, "demand", "用户事实已进入需求判断。"),
            concrete_facts=[*evidence_texts(demand_evidence_refs, evidence_index, limit=5), *details_to_facts(candidate, "demand", limit=3)],
            business_meaning="用户事实只说明用户说了什么、问了什么、表现出什么任务。",
            boundary="事实卡不直接给动作建议，需要进入需求卡和机会卡后再转译。",
            explain_trace=[{"step": "comment/user evidence", "refs": demand_evidence_refs[:5]}],
        ),
    )
    shelf_signal_refs, shelf_evidence_refs = evidence_chain_refs(candidate, "shelf")
    shelf_node = fdt.get("shelf") if isinstance(fdt.get("shelf"), dict) else {}
    if not shelf_signal_refs and not shelf_evidence_refs:
        shelf_signal_refs, shelf_evidence_refs = dimension_trace_refs(shelf_node)
    competitor_source_refs = shelf_evidence_refs or shelf_signal_refs or [
        f"blueprints/execution_blueprint.json#blueprints/{blueprint.get('blueprintId')}/sourceTrace/fiveDimensionTrace/shelf"
    ]
    competitor_fact = chain.card(
        card_type="competitor_fact",
        layer="fact",
        title="竞品事实卡",
        summary=fact_summary(candidate, "shelf", "竞品和货架事实用于判断供给承接方式。"),
        source_refs=competitor_source_refs,
        confidence="medium",
        status="supported",
        suffix="shelf",
        business_view=business_view(
            headline="货架/竞品事实：谁已经在承接",
            takeaway=fact_summary(candidate, "shelf", "竞品和货架事实用于判断供给承接方式。"),
            concrete_facts=[
                *details_to_facts(candidate, "shelf", limit=4),
                *[f"{item.get('source')}：{item.get('goodsName')} {item.get('metricSummary')} {item.get('sellingPoint')}".strip() for item in target_objects if item.get("source") in {"自有市场高销款", "竞品参照"}],
            ],
            business_meaning="货架事实告诉我们市场上已有哪类商品在验证该方向，以及差异化空间在哪里。",
            boundary="竞品高销不等于我方能直接复制，需要看自有承接和证明素材。",
            explain_trace=[{"step": "shelf signal + market metrics", "refs": competitor_source_refs[:5]}],
        ),
    )
    own_fact = chain.card(
        card_type="own_fact",
        layer="fact",
        title="我方事实卡",
        summary=own_fact_summary(candidate),
        source_refs=unique_strings((candidate.get("traceRefs") or {}).get("sourceMetricRefs") if isinstance(candidate.get("traceRefs"), dict) else []),
        confidence="medium",
        status="partial",
        suffix="own",
        business_view=business_view(
            headline="我方事实：当前哪些商品可承接",
            takeaway=own_fact_summary(candidate),
            concrete_facts=[f"{item.get('source')}：{item.get('goodsName')} {item.get('metricSummary')}".strip() for item in target_objects if item.get("source") in {"自有商品", "自有市场高销款"}],
            business_meaning="我方事实用于判断动作是改现有货架，还是另起新品验证。",
            boundary="自有商品表现只说明承接基础，不证明需求真实性。",
            explain_trace=[{"step": "own product metrics", "refs": unique_strings(candidate.get('sourceMetricRefs'))[:3]}],
        ),
    )
    metric_node = fdt.get("metric") if isinstance(fdt.get("metric"), dict) else {}
    metric_signal_refs, metric_evidence_refs = dimension_trace_refs(metric_node)
    metric_source_refs = unique_strings(candidate.get("sourceMetricRefs")) or [*metric_signal_refs, *metric_evidence_refs]
    if not metric_source_refs:
        metric_source_refs = [
            f"blueprints/execution_blueprint.json#blueprints/{blueprint.get('blueprintId')}/sourceTrace/fiveDimensionTrace/metric"
        ]
    metric_fact = chain.card(
        card_type="metric_fact",
        layer="fact",
        title="关键指标事实卡",
        summary=metric_fact_summary(candidate),
        source_refs=metric_source_refs,
        confidence="medium",
        status=status_from_quality(str(metric_node.get("qualityStatus") or "")) if metric_node else "partial",
        suffix="metric",
        business_view=business_view(
            headline="关键指标事实：热度、成交和承接效率",
            takeaway=metric_fact_summary(candidate),
            concrete_facts=metric_business_facts(candidate, target_objects),
            business_meaning="关键指标用于判断优先级、验证周期和动作成效。",
            boundary="指标支持机会时机和承接效率，但不能替代用户需求判断。",
            explain_trace=[{"step": "metric matrix + score dimension facts", "refs": metric_source_refs[:5]}],
        ),
    )
    chain.edge(user_fact["id"], demand["id"], "validates", weight=0.8, evidence_refs=demand_evidence_refs, rule_id="user_fact_validates_demand")
    chain.edge(competitor_fact["id"], opportunity["id"], "supports", weight=0.5, evidence_refs=competitor_fact["sourceRefs"], rule_id="shelf_fact_supports_opportunity")
    chain.edge(own_fact["id"], opportunity["id"], "can_carry", weight=0.45, evidence_refs=own_fact["sourceRefs"], rule_id="own_fact_can_carry_opportunity")
    chain.edge(metric_fact["id"], opportunity["id"], "supports", weight=0.45, evidence_refs=metric_fact["sourceRefs"], rule_id="metric_fact_supports_opportunity")

    gap_cards: dict[str, dict[str, Any]] = {}
    gaps = [
        gap for gap in as_list(action_handoff.get("materialGapsRollup"))
        if isinstance(gap, dict) and str(gap.get("opportunityId") or oid) == oid
    ]
    if not gaps:
        gaps = [
            gap for gap in as_list(blueprint.get("materialGaps"))
            if isinstance(gap, dict)
        ]
    for idx, gap in enumerate(gaps, start=1):
        gap_id = str(gap.get("gapId") or f"gap_{idx}")
        severity = str(gap.get("severity") or "medium")
        status = "blocked" if severity == "high" else "partial"
        gap_card = chain.card(
            card_type="gap",
            layer="reasoning",
            title=f"GAP 卡：{label_gap(gap_labels, gap.get('gapType'))}",
            summary=gap_summary(gap, gap_labels),
            source_refs=unique_strings([gap.get("sourceRef"), gap.get("missingFieldPath")]),
            confidence="high" if severity == "high" else "medium",
            status=status,
            suffix=gap_id,
            details=gap,
            business_view=business_view(
                headline=f"缺口：{label_gap(gap_labels, gap.get('gapType'))}",
                takeaway=gap_summary(gap, gap_labels),
                concrete_facts=[
                    f"严重度：{ {'high': '高', 'medium': '中', 'low': '低'}.get(str(gap.get('severity')), str(gap.get('severity') or '中')) }",
                    gap_evidence_task(str(gap.get("gapType") or ""), gap_labels),
                    "会阻断主图/视频等需要真实视觉证明的动作。" if str(gap.get("gapType") or "") == "visual_proof_missing" else "",
                ],
                business_meaning="GAP 卡决定动作是直接执行、降级执行，还是先补证据。",
                boundary="GAP 只说明证据缺口，不允许反向编造缺失素材。",
                explain_trace=[{"step": "material gap rollup", "refs": unique_strings([gap.get("gapType"), gap.get("severity")])}],
            ),
        )
        gap_cards[gap_id] = gap_card
        source_fact = visual if str(gap.get("gapType") or "").startswith("visual") else demand if str(gap.get("gapType") or "").startswith("demand") else opportunity
        chain.edge(source_fact["id"], gap_card["id"], "reveals_gap", weight=0.75 if severity == "high" else 0.45, evidence_refs=gap_card["sourceRefs"], rule_id="dimension_trace_reveals_gap")

    if not gap_cards:
        gap_card = chain.card(
            card_type="gap",
            layer="reasoning",
            title="GAP 卡：暂无关键阻断",
            summary="当前动作链未发现会阻断执行的关键证据缺口，仍需用短周期指标验证结果。",
            source_refs=["opportunity/opportunity_action_plan.json"],
            confidence="medium",
            status="supported",
            suffix="none",
            business_view=business_view(
                headline="暂无关键阻断",
                takeaway="当前动作链没有高严重度证据缺口，但仍需用短周期指标验证。",
                concrete_facts=["未发现会阻断执行的 material gap。"],
                business_meaning="允许动作进入 ready，但不代表最终效果已被证明。",
                boundary="没有阻断不等于无需复盘。",
                explain_trace=[{"step": "action-plan materialGapsRollup 为空", "refs": []}],
            ),
        )
        gap_cards[gap_card["id"]] = gap_card
        chain.edge(opportunity["id"], gap_card["id"], "supports", weight=0.35, evidence_refs=[], rule_id="no_material_gap_recorded")

    impact_by_handoff: dict[str, list[dict[str, Any]]] = {}
    for edge in as_list(action_handoff.get("gapImpactGraph")):
        if not isinstance(edge, dict) or str(edge.get("opportunityId") or "") != oid:
            continue
        impact_by_handoff.setdefault(str(edge.get("handoffId") or ""), []).append(edge)

    for ho in as_list(action_handoff.get("executionHandoffs")):
        if not isinstance(ho, dict):
            continue
        skill_id = str(ho.get("executionSkill") or "action")
        handoff_id = str(ho.get("handoffId") or skill_id)
        status = str(ho.get("status") or "ready")
        expr = expression_index.get(handoff_id) or {}
        scenario_id = scenario_id_from_ref(ho.get("scenarioRef"))
        scenario_doc = scenario_docs_by_id.get(scenario_id)
        scenario_card = scenario_cards_by_id.get(scenario_id) or scenario_cards[0]
        trace_coverage = ho.get("traceCoverage") if isinstance(ho.get("traceCoverage"), dict) else {}
        evidence_basis = dimension_card_ids(
            trace_coverage,
            demand=demand,
            trend=trend,
            visual=visual,
            competitor_fact=competitor_fact,
            own_fact=own_fact,
            metric_fact=metric_fact,
        )
        if not any(item.get("cardId") == demand.get("id") for item in evidence_basis):
            evidence_basis.insert(0, {"cardId": str(demand.get("id")), "reason": "默认需求依据", "dimension": "demand"})
        action_spec = build_action_spec(
            handoff=ho,
            expression=expr,
            candidate=candidate,
            blueprint=blueprint,
            scenario=scenario_doc,
            target_objects=target_objects,
            evidence_basis=evidence_basis,
            gap_labels=gap_labels,
        )
        scope = str(action_spec.get("targetScope") or scenario_scope_label(skill_id, scenario_doc))
        reasoning_path = build_reasoning_path(
            scenario_card=scenario_card,
            opportunity=opportunity,
            evidence_basis=evidence_basis,
            gap_cards=gap_cards,
            material_gap_refs=ho.get("materialGapRefs"),
        )
        action = chain.card(
            card_type="action",
            layer="expression",
            title=f"动作卡：{scope}",
            summary=action_summary(ho, expr),
            source_refs=unique_strings([
                f"opportunity/opportunity_action_plan.json#handoffs/{handoff_id}",
                expr.get("expressionRef"),
            ]),
            confidence="low" if status == "blocked" else "medium",
            status=status if status in {"ready", "blocked", "skipped"} else "hypothesis",
            suffix=handoff_id,
            details={
                "handoffId": handoff_id,
                "executionSkill": skill_id,
                "traceCoverage": ho.get("traceCoverage") or {},
                "materialGapRefs": ho.get("materialGapRefs") or [],
                "blockedReasons": ho.get("blockedReasons") or [],
                "activePathSummary": expr.get("activePathSummary") or "",
            },
            business_view=business_view(
                headline=scope,
                takeaway=str(action_spec.get("objective") or action_summary(ho, expr)),
                concrete_facts=[
                    f"{item.get('source')}：{item.get('goodsName')} {item.get('metricSummary')}".strip()
                    for item in as_list(action_spec.get("targetObjects"))[:2]
                    if isinstance(item, dict)
                ],
                business_meaning="动作卡把机会判断翻译成可以交给执行 skill 的具体任务。",
                boundary="动作卡不生成未被证明的最终创意稿；缺素材时必须先补证据。",
                explain_trace=[{"step": "scenario + opportunity handoff + expression slots", "refs": [scope]}],
            ),
        )
        action["actionSpec"] = action_spec
        action["reasoningPath"] = reasoning_path
        chain.edge(opportunity["id"], action["id"], "converts_to_action", weight=0.65, evidence_refs=action["sourceRefs"], rule_id="opportunity_converts_to_execution_handoff")
        chain.edge(scenario_card["id"], action["id"], "supports", weight=0.35, evidence_refs=[], rule_id="scenario_context_supports_action")
        for impact in impact_by_handoff.get(handoff_id, []):
            gap_id = str(impact.get("gapId") or "")
            gap_card = gap_cards.get(gap_id)
            if not gap_card:
                continue
            relation = str(impact.get("mode") or "degrades")
            if relation not in {"blocks", "degrades"}:
                relation = "degrades"
            chain.edge(
                gap_card["id"],
                action["id"],
                relation,
                weight=0.9 if relation == "blocks" else 0.55,
                evidence_refs=unique_strings([impact.get("gapSourceRef"), impact.get("gapId")]),
                rule_id="gap_impact_graph_to_action",
            )

    layer_counts = {
        "fact": sum(1 for card in chain.cards if card.get("layer") == "fact"),
        "reasoning": sum(1 for card in chain.cards if card.get("layer") == "reasoning"),
        "expression": sum(1 for card in chain.cards if card.get("layer") == "expression"),
    }
    result = {
        "opportunityId": oid,
        "title": title,
        "summary": opportunity_chain_summary(candidate, thesis, title),
        "layerCounts": layer_counts,
        "activePath": [scenario_cards[0]["id"], demand["id"], opportunity["id"]],
        "cards": chain.cards,
        "edges": chain.edges,
    }
    result["presentationViewV2"] = build_presentation_view_v2(result, report_map)
    counter_hints = [h for h in as_list(candidate.get("optimizationHints")) if isinstance(h, dict)]
    if counter_hints:
        presentation = result.get("presentationViewV2") if isinstance(result.get("presentationViewV2"), dict) else None
        opp_card = presentation.get("opportunityCard") if isinstance(presentation, dict) and isinstance(presentation.get("opportunityCard"), dict) else None
        if isinstance(opp_card, dict):
            summary_lines: list[str] = []
            for hint in counter_hints[:3]:
                text = first_text(hint.get("text"))
                if text:
                    summary_lines.append(text)
            if summary_lines:
                opp_card["counterEvidenceSummary"] = summary_lines
    return result


def own_fact_summary(candidate: dict[str, Any]) -> str:
    support = candidate.get("metricSupport") if isinstance(candidate.get("metricSupport"), dict) else {}
    own = support.get("ownProductPerformance") if isinstance(support.get("ownProductPerformance"), dict) else {}
    summary = own.get("summary") if isinstance(own.get("summary"), dict) else {}
    own_count = summary.get("ownGoodsCount")
    amount = summary.get("realAmount")
    if own_count not in (None, "") or amount not in (None, ""):
        return f"我方当前可参考商品 {own_count or 0} 个，成交金额 {amount or 0}，用于判断是否能承接该机会。"
    return "我方承接事实来自自有商品、货架表现或企业配置，当前只作为承接能力判断，不替代需求证据。"


def metric_fact_summary(candidate: dict[str, Any]) -> str:
    support = candidate.get("metricSupport") if isinstance(candidate.get("metricSupport"), dict) else {}
    content = support.get("contentEngagement") if isinstance(support.get("contentEngagement"), dict) else {}
    content_summary = content.get("summary") if isinstance(content.get("summary"), dict) else {}
    interactions = content_summary.get("interactionCount")
    content_count = content_summary.get("contentCount")
    if interactions not in (None, "") or content_count not in (None, ""):
        return f"内容互动 {interactions or 0}，内容数 {content_count or 0}；指标只说明热度和承接效率，不直接证明需求。"
    refs = unique_strings(candidate.get("sourceMetricRefs"))
    return f"关键指标已进入评分事实链：{compact_refs(refs)}。"


def metric_business_facts(candidate: dict[str, Any], target_objects: list[dict[str, Any]]) -> list[str]:
    facts: list[str] = []
    support = candidate.get("metricSupport") if isinstance(candidate.get("metricSupport"), dict) else {}
    own = support.get("ownProductPerformance") if isinstance(support.get("ownProductPerformance"), dict) else {}
    summary = own.get("summary") if isinstance(own.get("summary"), dict) else {}
    if summary:
        facts.append(f"自有商品数：{summary.get('ownGoodsCount', 0)}")
        if summary.get("realAmount") not in (None, ""):
            facts.append(f"自有成交金额：{format_money(summary.get('realAmount'))}")
        if summary.get("conversionRate") not in (None, ""):
            try:
                facts.append(f"转化率：{float(summary.get('conversionRate')) * 100:.2f}%")
            except (TypeError, ValueError):
                facts.append(f"转化率：{summary.get('conversionRate')}")
    for item in target_objects[:4]:
        text = f"{item.get('source')}：{item.get('goodsName')}"
        if item.get("metricSummary"):
            text += f"（{item.get('metricSummary')}）"
        facts.append(text)
    return unique_strings(facts)


def first_card(cards: list[dict[str, Any]], card_type: str) -> dict[str, Any]:
    for card in cards:
        if isinstance(card, dict) and card.get("type") == card_type:
            return card
    return {}


def card_takeaway(card: dict[str, Any]) -> str:
    bv = card.get("businessView") if isinstance(card.get("businessView"), dict) else {}
    return first_text(bv.get("takeaway"), card.get("summary"), card.get("title"))


def card_facts(card: dict[str, Any], limit: int = 4) -> list[str]:
    bv = card.get("businessView") if isinstance(card.get("businessView"), dict) else {}
    return [flatten_text(item) for item in as_list(bv.get("concreteFacts")) if flatten_text(item)][:limit]


_GAP_LABELS_CACHE: dict[str, dict[str, str]] | None = None


def _resolve_gap_labels() -> dict[str, dict[str, str]]:
    global _GAP_LABELS_CACHE
    if _GAP_LABELS_CACHE is None:
        _GAP_LABELS_CACHE = load_gap_labels(detect_content_os_root(Path(__file__).resolve()))
    return _GAP_LABELS_CACHE


def _build_gap_phrase_normalizer(gap_labels: dict[str, dict[str, str]] | None):
    """Build a (matcher, replacement) list driven by gap_type_labels registry."""
    if not gap_labels:
        return []
    rules: list[tuple[tuple[str, ...], str]] = []
    visual = gap_labels.get("visual_proof_missing") or {}
    if visual:
        v_label = str(visual.get("zh") or "").strip()
        v_task = str(visual.get("evidenceTaskZh") or visual.get("evidenceTask") or "").strip()
        if v_label and v_task:
            rules.append((("缺少真实视觉证明素材", "视觉承诺缺少"),
                         f"证明差距：{v_label}；{v_task}"))
    demand = gap_labels.get("demand_evidence_coverage_gap") or {}
    if demand:
        d_label = str(demand.get("zh") or "").strip()
        d_task = str(demand.get("evidenceTaskZh") or demand.get("evidenceTask") or "").strip()
        if d_label and d_task:
            rules.append((("需求证据覆盖",),
                         f"需求证据覆盖风险：{d_label}；{d_task}"))
    return rules


def dedupe_gap_phrases(values: list[str], gap_labels: dict[str, dict[str, str]] | None = None) -> list[str]:
    rules = _build_gap_phrase_normalizer(gap_labels if gap_labels is not None else _resolve_gap_labels())
    normalized: list[str] = []
    for value in values:
        text = flatten_text(value, limit=180)
        if not text:
            continue
        for triggers, replacement in rules:
            if any(t in text for t in triggers):
                text = replacement
                break
        normalized.append(text)
    return unique_strings(normalized)


def action_group_key(action: dict[str, Any]) -> str:
    details = action.get("details") if isinstance(action.get("details"), dict) else {}
    skill = str(details.get("executionSkill") or "")
    spec = action.get("actionSpec") if isinstance(action.get("actionSpec"), dict) else {}
    blocked_text = json.dumps(spec.get("blockedBy") or [], ensure_ascii=False)
    if skill == "title-optimizer":
        return "title_first_screen"
    if skill in {"main-image-spec", "video-storyboard"} and "视觉" in blocked_text:
        return "visual_proof_assets"
    if skill == "detail-page-builder":
        return "detail_page"
    if skill == "content-script":
        return "content_script"
    if skill == "link-fission-planner":
        return "link_fission"
    if skill == "new-product-validation":
        return "product_validation_secondary"
    return skill or str(action.get("id") or "action")


def action_group_config(report_map: dict[str, Any], key: str) -> dict[str, Any]:
    groups = report_map.get("actionGroups") if isinstance(report_map.get("actionGroups"), dict) else {}
    config = groups.get(key)
    return config if isinstance(config, dict) else {}


def action_group_title(key: str, actions: list[dict[str, Any]], report_map: dict[str, Any]) -> str:
    config = action_group_config(report_map, key)
    if config.get("title"):
        return str(config["title"])
    first = actions[0] if actions else {}
    return str(first.get("title") or "动作建议").removeprefix("动作卡：")


def business_status_label(statuses: set[str], gap_solved: list[str], report_map: dict[str, Any]) -> str:
    status_key = "blocked" if statuses == {"blocked"} else "ready_with_gaps" if any(gap_solved) else "ready"
    status_map = report_map.get("status") if isinstance(report_map.get("status"), dict) else {}
    return str(status_map.get(status_key) or STATUS_LABELS.get(status_key, status_key))


def visible_step(text: Any, report_map: dict[str, Any]) -> str:
    translated = translate_tokens(text, report_map)
    if not translated:
        return ""
    support_phrase = render_phrase(report_map, "multiEvidenceSupport", "由需求、趋势、视觉证明和货架承接信号共同支撑")
    if translated.count(support_phrase) > 1:
        translated = re.sub(rf"(?:{re.escape(support_phrase)}[,，、;；\s]*){{2,}}", support_phrase, translated)
    translated = translated.replace("待补充可读映射 counter", "反向反馈")
    translated = translated.replace("(反向反馈)", "（反向反馈）")
    if "钩子方向使用" in translated:
        translated = translated.replace("钩子方向使用：", "开场方式：")
    if "按维度拆分" in translated:
        translated = translated.replace("词、价、图、人、场、性", "关键词、价格带、主图、人群、场景、卖点")
    return translated


def persona_focus_text(persona_card: dict[str, Any]) -> str:
    if not persona_card:
        return ""
    facts = card_facts(persona_card, limit=8)
    needs = [fact for fact in facts if fact.startswith("核心需求：")]
    barriers = [fact for fact in facts if fact.startswith("购买障碍：")]
    if needs or barriers:
        return "；".join([*needs[:1], *barriers[:1]])
    return card_takeaway(persona_card)


def merge_action_group(
    key: str,
    actions: list[dict[str, Any]],
    report_map: dict[str, Any],
    persona_card: dict[str, Any],
    business_context: dict[str, str] | None = None,
) -> dict[str, Any]:
    context = business_context or {}
    specs = [action.get("actionSpec") for action in actions if isinstance(action.get("actionSpec"), dict)]
    first_spec = specs[0] if specs else {}
    targets: list[dict[str, Any]] = []
    for spec in specs:
        targets.extend([item for item in as_list(spec.get("targetObjects")) if isinstance(item, dict)])
    target = targets[0] if targets else {}
    target_text = " | ".join(
        str(part)
        for part in [target.get("goodsName"), target.get("metricSummary"), target.get("source")]
        if part
    )
    concrete_steps: list[str] = []
    gap_values: list[str] = []
    source_path: list[str] = []
    channel_notes: list[str] = []
    validation_metrics: list[str] = []
    source_action_ids: list[str] = []
    statuses = {str(action.get("status") or "") for action in actions}
    for action, spec in zip(actions, specs):
        source_action_ids.append(str(action.get("id") or ""))
        if spec.get("targetScope"):
            channel_notes.append(str(spec.get("targetScope")))
        concrete_steps.extend(visible_step(item, report_map) for item in as_list(spec.get("concreteChanges")) if item)
        if key == "detail_page":
            concrete_steps.extend(visible_step(item, report_map) for item in as_list(spec.get("displaySequence")) if item)
        for item in as_list(spec.get("blockedBy")):
            if isinstance(item, dict):
                gap_values.append(first_text(item.get("description"), item.get("evidenceTask")))
        if spec.get("validationMetric"):
            validation_metrics.append(str(spec.get("validationMetric")))
        for basis in as_list(spec.get("evidenceBasis")):
            if isinstance(basis, dict) and basis.get("reason"):
                source_path.append(visible_step(basis.get("reason"), report_map))
    gap_solved = dedupe_gap_phrases(gap_values)
    if key != "visual_proof_assets":
        gap_solved = [
            "证明素材风险：需复用补拍结果后再放大执行。"
            if "缺少真实视觉证明素材" in item
            else item
            for item in gap_solved
        ]
    if key == "title_first_screen" and channel_notes:
        concrete_steps.append(f"分别保留渠道语气：{'、'.join(unique_strings(channel_notes))}。")
    if key == "visual_proof_assets" and not gap_solved:
        gap_solved = ["证明差距：缺少可复用的主图/短视频视觉证明素材。"]
    if not gap_solved:
        gap_solved = [default_gap_focus(key, context)]
    if key == "product_validation_secondary":
        concrete_steps.insert(0, "作为备选验证，不抢当前现有商品优化主路径。")
    title = action_group_title(key, actions, report_map)
    summary = first_text(
        first_spec.get("objective"),
        card_takeaway(actions[0]) if actions else "",
        title,
    )
    summary = visible_step(summary, report_map)
    if key == "visual_proof_assets":
        summary = f"围绕「{target.get('goodsName') or '目标商品'}」补齐主图和视频共用的真实证明素材。"
    target_audience = card_takeaway(persona_card) if persona_card else default_target_audience(context)
    expression_focus = persona_focus_text(persona_card) or default_expression_focus(key, context, concrete_steps)
    rendered_gaps = [visible_step(item, report_map) for item in gap_solved if item]
    validation_metric = visible_step(first_text(*validation_metrics, default_validation_metric(key)), report_map)
    if "blocked" in statuses or key == "visual_proof_assets":
        prerequisite = first_text(*rendered_gaps, "先补关键证据后再执行。")
        why_do_this = f"暂时做不了：{prerequisite}"
        do_now = "先补证据，不输出未被证明的正式方案。"
    else:
        prerequisite = first_text(*rendered_gaps)
        why_do_this = first_text(summary, expression_focus)
        do_now = "；".join(unique_strings(concrete_steps)[:3]) or summary
    return {
        "groupId": key,
        "title": title,
        "status": business_status_label(statuses, gap_solved, report_map),
        "targetObject": target_text or str(target.get("goodsName") or "机会对应商品组"),
        "targetObjects": targets[:4],
        "targetAudience": target_audience,
        "expressionFocus": expression_focus,
        "actionSummary": summary,
        "concreteSteps": unique_strings(concrete_steps)[:8],
        "sourcePath": render_phrase(report_map, "sourcePath", "场景 -> 需求 -> 趋势 -> 竞品/我方事实 -> 差距 -> 动作"),
        "sourcePathFacts": unique_strings(source_path)[:6],
        "gapSolved": rendered_gaps,
        "validationMetric": validation_metric,
        "whyDoThis": why_do_this,
        "doNow": do_now,
        "prerequisiteTodo": f"先补：{prerequisite}" if prerequisite else "",
        "expectedImpact": validation_metric,
        "sourceActionCardIds": unique_strings(source_action_ids),
    }


def default_target_audience(context: dict[str, str]) -> str:
    who = first_text(context.get("who"), "有明确购买意愿的用户")
    trigger = first_text(context.get("trigger"), context.get("constraints"))
    if trigger:
        return f"面向{who}，尤其是{trigger}的人群。"
    return f"面向{who}。"


def action_keywords(context: dict[str, str], concrete_steps: list[str]) -> str:
    for step in concrete_steps:
        if "业务关键词：" in step:
            return step.split("业务关键词：", 1)[1].strip("。 ")
    return first_text(context.get("keyTerms"), "产品核心卖点A、功能特性B、目标场景C")


def default_expression_focus(key: str, context: dict[str, str], concrete_steps: list[str]) -> str:
    keywords = action_keywords(context, concrete_steps)
    constraints = first_text(context.get("constraints"), "表达不清晰、视觉不吸引或转化路径不明确")
    desired = first_text(context.get("desired"), "自然轻薄、适配发色和脸型")
    proof = first_text(context.get("proof"), "真人试戴前后对比和发缝近景")
    if key == "title_first_screen":
        return f"优先强调{keywords}，先回应用户对{constraints}的顾虑。"
    if key == "visual_proof_assets":
        return f"围绕{proof}补齐可被看见的证明素材，避免先承诺未证明效果。"
    if key == "detail_page":
        return f"把{desired}拆成首屏卖点证明、材质结构说明、顾虑回答和评价证明。"
    if key == "content_script":
        return f"先讲用户真实场景，再用{proof}承接效果证明。"
    if key == "link_fission":
        return f"围绕{keywords}拆分承接表达，观察哪类入口更能转化。"
    if key == "product_validation_secondary":
        return f"把{desired}作为改品验证方向，不抢当前货架优化主路径。"
    return f"围绕{desired}表达，优先补齐{proof}。"


def default_gap_focus(key: str, context: dict[str, str]) -> str:
    keywords = first_text(context.get("keyTerms"), "产品核心卖点、功能特性、目标场景")
    proof = first_text(context.get("proof"), "真实使用前后对比和细节证明")
    if key == "title_first_screen":
        return f"表达差距：标题与首屏需要更直接承接{keywords}和购买决策顾虑。"
    if key == "detail_page":
        return "承接差距：详情页需要按卖点证明、材质说明、顾虑回答、评价证明形成闭环。"
    if key == "content_script":
        return f"内容承接差距：脚本需要先讲真实场景，再用{proof}证明效果。"
    if key == "link_fission":
        return "转化验证差距：需要拆分不同入口表达，判断哪类承接更能转化。"
    if key == "product_validation_secondary":
        return "改品验证差距：需要先完成现有商品优化验证，再判断是否进入新品或改品立项。"
    return f"证明差距：需要补齐{proof}。"


def default_validation_metric(key: str) -> str:
    if key == "title_first_screen":
        return "看搜索点击率、商品访客、咨询转化和关键词进入率。"
    if key == "visual_proof_assets":
        return "先看真人近景、前后对比、评价证明素材是否补齐，再进入主图/视频效果验证。"
    if key == "detail_page":
        return "看详情页停留、咨询问题减少、加购率和评价证明点击。"
    if key == "content_script":
        return "看互动率、收藏率、评论购买意向和进店点击。"
    if key == "link_fission":
        return "看不同链接的人群点击、咨询、加购和成交差异。"
    if key == "product_validation_secondary":
        return "看小样或新 SKU 点击、咨询、收藏加购和预售反馈。"
    return ""


def score_band_label(value: Any) -> str:
    return {
        "high": "优先做",
        "medium": "中等机会",
        "low": "先观察",
    }.get(str(value or "").lower(), "中等机会")


def dimension_status(value: Any) -> tuple[str, int]:
    status = str(value or "").lower()
    if status in {"supported", "ready", "high"}:
        return "强", 80
    if status in {"partial", "ready_with_gaps", "medium", "blocked"}:
        return "中", 50
    return "弱", 20


def progress_bar(progress: int) -> str:
    filled = max(1, min(10, round(progress / 10)))
    return "█" * filled + "░" * (10 - filled)


def build_dimension_bars(cards_by_type: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    specs = [
        ("需求强度", "demand"),
        ("趋势确定性", "trend"),
        ("视觉证明", "visual_promise"),
        ("货架承接", "competitor_fact"),
        ("我方适配", "own_fact"),
    ]
    bars: list[dict[str, Any]] = []
    for label, card_type in specs:
        card = cards_by_type.get(card_type) or {}
        business_status, progress = dimension_status(card.get("status") or card.get("confidence"))
        bars.append({
            "label": label,
            "businessStatus": business_status,
            "progress": progress,
            "bar": progress_bar(progress),
            "evidenceSummary": card_takeaway(card) or "待补业务证据",
            "sourceCardId": str(card.get("id") or ""),
        })
    return bars


def todo_from_gap(card: dict[str, Any], action_groups: list[dict[str, Any]]) -> dict[str, Any]:
    text = card_takeaway(card)
    payload = json.dumps(card, ensure_ascii=False)
    if "视觉" in payload or "证明" in payload or "visual_proof" in payload:
        task = "拍真人试戴前后对比图"
        owner = "摄影 + 模特联系"
        estimate = "3-5 天"
        why = "用户决策时最看自然不自然；我们承诺自然，但缺可验证的真人证明素材。"
        unlocks = [
            action.get("title")
            for action in action_groups
            if any(key in str(action.get("title") or "") for key in ("视觉", "主图", "详情", "内容", "短视频"))
        ]
    elif "需求" in payload:
        task = "补用户口碑和购买决策证据"
        owner = "运营 + 客服/内容"
        estimate = "3-5 天"
        why = "需求已经有苗头，但还需要更多用户原话或交易反馈来降低放大风险。"
        unlocks = [action.get("title") for action in action_groups if action.get("title")]
    else:
        task = str(card.get("title") or "补关键业务证据").removeprefix("GAP 卡：")
        owner = "业务负责人"
        estimate = "待补"
        why = text or "该证据会影响后续动作是否能稳定执行。"
        unlocks = [action.get("title") for action in action_groups if action.get("title")]
    return {
        "title": task,
        "priority": "高" if "阻断" in text or "需补" in str(card.get("status") or "") else "中",
        "why": why,
        "todo": f"先补：{task}",
        "unlocks": unique_strings(unlocks)[:4],
        "ownerHint": owner,
        "estimate": estimate,
        "sourceCardId": str(card.get("id") or ""),
    }


def build_evidence_todos(gap_cards: list[dict[str, Any]], action_groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    todos: list[dict[str, Any]] = []
    seen: set[str] = set()
    for card in gap_cards:
        todo = todo_from_gap(card, action_groups)
        if todo["title"] in seen:
            continue
        seen.add(todo["title"])
        todos.append(todo)
    if not todos:
        todos.append({
            "title": "短周期验证数据",
            "priority": "中",
            "why": "当前没有关键阻断，但仍需要用点击、咨询、收藏、加购和成交验证动作效果。",
            "todo": "先补：短周期验证数据",
            "unlocks": [action.get("title") for action in action_groups if action.get("title")][:3],
            "ownerHint": "运营负责人",
            "estimate": "3-7 天",
            "sourceCardId": "",
        })
    return todos


def build_decision_view(
    opportunity: dict[str, Any],
    opportunity_thesis: dict[str, Any],
    dimension_bars: list[dict[str, Any]],
    evidence_todos: list[dict[str, Any]],
) -> dict[str, Any]:
    details = opportunity.get("details") if isinstance(opportunity.get("details"), dict) else {}
    score_label = score_band_label(details.get("scoreBand"))
    weak = [bar["label"] for bar in dimension_bars if bar.get("businessStatus") == "弱"]
    partial = [bar["label"] for bar in dimension_bars if bar.get("businessStatus") == "中"]
    if evidence_todos and any("证明" in todo.get("title", "") or "真人" in todo.get("title", "") for todo in evidence_todos):
        next_step = "建议先补视觉证明再放大"
    elif weak or partial:
        next_step = f"建议先补{(weak or partial)[0]}再放大"
    else:
        next_step = "建议直接进入短周期验证"
    demand = normalize_business_copy(first_text(opportunity_thesis.get("validatedDemand"), "需求已有证据支撑"))
    trend = normalize_business_copy(first_text(opportunity_thesis.get("trendOrGrowthSignal"), "趋势信号可用于判断时机"))
    gap = normalize_business_copy(first_text(opportunity_thesis.get("supplyGap"), evidence_todos[0].get("why") if evidence_todos else ""))
    return {
        "oneLineDecision": f"{score_label} · {next_step}",
        "decisionLevel": score_label,
        "recommendedNextStep": next_step,
        "explanation": [
            f"需求是真的：{demand}",
            f"现在值得看：{trend}",
            f"但还要补齐：{gap}",
        ],
    }


def channel_label_from_card(card: dict[str, Any]) -> str:
    details = card.get("details") if isinstance(card.get("details"), dict) else {}
    scenario_type = str(details.get("scenarioType") or "")
    if scenario_type == "shelf_side":
        return "货架承接路径"
    if scenario_type == "content_side":
        return "内容种草路径"
    return "业务验证路径"


def build_channel_paths(scenario_cards: list[dict[str, Any]]) -> list[dict[str, str]]:
    paths: list[dict[str, str]] = []
    for card in scenario_cards:
        details = card.get("details") if isinstance(card.get("details"), dict) else {}
        scenario_type = str(details.get("scenarioType") or "")
        if scenario_type == "shelf_side":
            focus = "用于标题、主图、详情页和链接承接，重点验证点击、咨询、加购和成交。"
        elif scenario_type == "content_side":
            focus = "用于内容种草和短视频脚本，重点验证互动、收藏、评论购买意向和进店。"
        else:
            focus = "用于把同一机会拆成可验证动作。"
        paths.append(
            {
                "channel": channel_label_from_card(card),
                "focus": focus,
                "sourceCardId": str(card.get("id") or ""),
            }
        )
    return paths


def first_fact_containing(facts: list[str], needles: tuple[str, ...], fallback: str = "") -> str:
    for fact in facts:
        if any(needle in fact for needle in needles):
            return fact
    return fallback


def build_business_scenario_summary(
    *,
    who: str,
    trigger: str,
    constraints: str,
    desired: str,
    proof: str,
) -> str:
    parts = []
    if who:
        parts.append(who)
    if trigger:
        parts.append(trigger if trigger.startswith(("在", "当", "因")) else f"在{trigger}")
    if desired:
        parts.append(f"想要{desired}")
    if constraints:
        parts.append(f"当前限制是：{constraints}")
    if proof:
        parts.append(f"需要用{proof}来证明")
    return "，".join(parts) + "。" if parts else "待补具体业务场景。"


def build_opportunity_thesis(
    *,
    demand_text: str,
    trend_text: str,
    competitor_text: str,
    own_text: str,
    gap_summaries: list[str],
    action_titles: list[str],
) -> str:
    gap_text = "；".join(gap_summaries[:2]) if gap_summaries else "暂无关键阻断，进入短周期验证"
    action_text = "、".join(action_titles[:3]) if action_titles else "短周期动作验证"
    return (
        f"机会在于：围绕已验证的用户需求“{demand_text}”，借助“{trend_text}”的增长窗口，"
        f"对比市场承接“{competitor_text}”和我方承接“{own_text}”，优先解决{gap_text}，"
        f"并用{action_text}验证是否值得继续放大。"
    )


def build_why_worth_doing(
    *,
    demand_text: str,
    trend_text: str,
    competitor_text: str,
    own_text: str,
    metric_text: str,
    action_titles: list[str],
) -> str:
    action_text = "、".join(action_titles[:3]) if action_titles else "标题、主图、详情页等短周期动作"
    return (
        f"真实需求来自用户明确询问和负向评价：{demand_text}；"
        f"增长信号说明现在值得测：{trend_text}；"
        f"竞品/爆品已经证明方向可被承接，但仍有证明或表达缺口：{competitor_text}；"
        f"我方已有可借鉴或可优化基础：{own_text}；"
        f"指标侧用于判断热度和承接效率：{metric_text}；"
        f"下一步可用{action_text}做低成本验证。"
    )


def build_presentation_view_v2(chain: dict[str, Any], report_map: dict[str, Any]) -> dict[str, Any]:
    cards = [card for card in as_list(chain.get("cards")) if isinstance(card, dict)]
    scenario_cards = [card for card in cards if card.get("type") == "scenario"]
    scenario = scenario_cards[0] if scenario_cards else {}
    persona = first_card(cards, "persona_fact")
    demand = first_card(cards, "demand")
    trend = first_card(cards, "trend")
    visual = first_card(cards, "visual_promise")
    opportunity = first_card(cards, "opportunity")
    user_fact = first_card(cards, "user_fact")
    competitor = first_card(cards, "competitor_fact")
    own = first_card(cards, "own_fact")
    metric = first_card(cards, "metric_fact")
    gap_cards = [card for card in cards if card.get("type") == "gap"]
    action_cards = [card for card in cards if card.get("type") == "action"]

    scenario_facts = card_facts(demand, limit=6) + card_facts(visual, limit=3)
    demand_facts = card_facts(demand, limit=8)
    visual_facts = card_facts(visual, limit=8)
    desired = first_text(*[fact for fact in card_facts(demand, limit=6) if "期待" in fact or "找到" in fact], card_takeaway(demand))
    proof = first_text(*[fact for fact in card_facts(visual, limit=6) if "证明" in fact or "对比" in fact or "缺少" in fact], card_takeaway(visual))
    gap_summaries = dedupe_gap_phrases([card_takeaway(card) for card in gap_cards])
    persona_facts = card_facts(persona, limit=8)
    persona_line = first_text(
        card_takeaway(persona),
        "社媒人群画像暂未接入",
    )
    who = first_fact_containing(demand_facts, ("用户", "人群"), card_takeaway(demand))
    trigger = first_fact_containing(demand_facts, ("浏览", "主动询问", "询问购买", "评论"), card_takeaway(demand))
    if trigger == who:
        trigger = first_fact_containing(demand_facts[1:], ("浏览", "主动询问", "询问购买", "评论"), card_takeaway(demand))
    constraints = first_fact_containing(demand_facts, ("找不到", "不能", "厚", "不自然", "颜色"), "")
    scenario_summary = build_business_scenario_summary(
        who=who,
        trigger=trigger,
        constraints=constraints,
        desired=desired,
        proof=proof,
    )
    channel_paths = build_channel_paths(scenario_cards)
    key_terms = first_text(
        first_fact_containing(card_facts(opportunity, limit=12), ("关键词：",), ""),
        first_fact_containing(card_facts(demand, limit=12), ("关键词：",), ""),
    )
    if key_terms.startswith("关键词："):
        key_terms = key_terms.split("关键词：", 1)[1].strip()
    business_context = {
        "who": who,
        "trigger": trigger,
        "constraints": constraints,
        "desired": desired,
        "proof": proof,
        "keyTerms": key_terms,
    }

    grouped: dict[str, list[dict[str, Any]]] = {}
    for action in action_cards:
        grouped.setdefault(action_group_key(action), []).append(action)
    action_groups = [merge_action_group(key, grouped[key], report_map, persona, business_context) for key in grouped]
    action_groups.sort(key=lambda item: int(action_group_config(report_map, str(item.get("groupId"))).get("order") or 99))
    primary_actions = [
        item for item in action_groups
        if action_group_config(report_map, str(item.get("groupId"))).get("primary") is True
    ]
    secondary_actions = [item for item in action_groups if item not in primary_actions]
    action_titles = [str(action.get("title") or "") for action in primary_actions]

    user_fact_text = first_text(*card_facts(user_fact, limit=4), card_takeaway(user_fact))
    demand_text = first_text(user_fact_text, card_takeaway(demand))
    trend_text = card_takeaway(trend)
    competitor_text = card_takeaway(competitor)
    own_text = card_takeaway(own)
    metric_text = card_takeaway(metric)
    opportunity_what = visible_step(
        build_opportunity_thesis(
            demand_text=demand_text,
            trend_text=trend_text,
            competitor_text=competitor_text,
            own_text=own_text,
            gap_summaries=gap_summaries,
            action_titles=action_titles,
        ),
        report_map,
    )
    opportunity_why = visible_step(
        build_why_worth_doing(
            demand_text=demand_text,
            trend_text=trend_text,
            competitor_text=competitor_text,
            own_text=own_text,
            metric_text=metric_text,
            action_titles=action_titles,
        ),
        report_map,
    )
    opportunity_details = opportunity.get("details") if isinstance(opportunity.get("details"), dict) else {}
    opportunity_thesis = (
        opportunity_details.get("businessOpportunityThesis")
        if isinstance(opportunity_details.get("businessOpportunityThesis"), dict)
        else {}
    )
    if opportunity_thesis:
        opportunity_what = visible_step(str(opportunity_thesis.get("title") or opportunity_what), report_map)
        thesis_lines = [
            f"已验证需求：{opportunity_thesis.get('validatedDemand')}" if opportunity_thesis.get("validatedDemand") else "",
            f"趋势/增长信号：{opportunity_thesis.get('trendOrGrowthSignal')}" if opportunity_thesis.get("trendOrGrowthSignal") else "",
            f"供给承接缺口：{opportunity_thesis.get('supplyGap')}" if opportunity_thesis.get("supplyGap") else "",
            f"我方可执行性：{opportunity_thesis.get('ownFeasibility')}" if opportunity_thesis.get("ownFeasibility") else "",
            f"可验证动作：{opportunity_thesis.get('verifiableAction')}" if opportunity_thesis.get("verifiableAction") else "",
        ]
        opportunity_why = visible_step("；".join(item for item in thesis_lines if item), report_map)
    cards_by_type = {str(card.get("type") or ""): card for card in cards}
    dimension_bars = build_dimension_bars(cards_by_type)
    evidence_todos = build_evidence_todos(gap_cards, primary_actions)
    decision_view = build_decision_view(
        opportunity=opportunity,
        opportunity_thesis=opportunity_thesis,
        dimension_bars=dimension_bars,
        evidence_todos=evidence_todos,
    )

    reasoning_lines = [
        f"人群画像：{persona_line}" if persona else "",
        f"场景：{scenario_summary}",
        f"需求：{card_takeaway(demand)}",
        f"趋势：{card_takeaway(trend)}",
        f"视觉承诺：{card_takeaway(visual)}",
        f"竞品事实：{card_takeaway(competitor)}",
        f"我方事实：{card_takeaway(own)}",
        f"差距：{'；'.join(gap_summaries) if gap_summaries else '暂无关键阻断，进入短周期验证'}",
    ]
    reasoning_lines = [visible_step(item, report_map) for item in reasoning_lines if item]
    why_parts = unique_strings([
        card_takeaway(opportunity),
        card_takeaway(metric),
        *card_facts(competitor, limit=2),
        *card_facts(own, limit=2),
        *[fact for fact in persona_facts if fact.startswith(("精准词：", "价格带："))],
    ])
    why_parts = [visible_step(item, report_map) for item in why_parts]
    return {
        "version": "v2_scene_opportunity_action",
        "scenarioCard": {
            "title": "场景卡",
            "summary": scenario_summary,
            "personaSummary": persona_line if persona else "",
            "personaFacts": persona_facts,
            "who": who,
            "trigger": trigger,
            "useContext": first_text(*[fact for fact in scenario_facts if "场景" in fact or "浏览" in fact or "评论" in fact], trigger),
            "constraints": constraints,
            "desiredOutcome": desired,
            "proofStandard": proof,
            "sourceCardIds": unique_strings([*[card.get("id") for card in scenario_cards], demand.get("id"), visual.get("id")]),
        },
        "decisionView": decision_view,
        "dimensionBars": dimension_bars,
        "evidenceTodos": evidence_todos,
        "opportunityCard": {
            "title": "机会卡",
            "what": opportunity_what,
            "howItCame": "场景 -> 需求 -> 趋势 -> 视觉承诺 -> 竞品/我方事实 -> 差距",
            "whyWorthDoing": opportunity_why or "；".join(why_parts[:4]),
            "reasoningLines": reasoning_lines,
            "keyEvidence": unique_strings([
                visible_step(item, report_map)
                for item in (card_facts(demand, 6) + card_facts(user_fact, 6) + card_facts(persona, 6) + card_facts(competitor, 2) + card_facts(own, 2) + card_facts(metric, 2))
            ]),
            "gapSummary": gap_summaries,
            "sourceCardIds": unique_strings([opportunity.get("id"), demand.get("id"), trend.get("id"), visual.get("id"), competitor.get("id"), own.get("id"), metric.get("id")]),
        },
        "channelPaths": channel_paths,
        "actionCards": primary_actions,
        "secondaryActionCards": secondary_actions,
    }


def apply_multi_theme_presentation_overlay(chain: dict[str, Any], candidate: dict[str, Any]) -> None:
    """Patch chain.presentationViewV2 with theme-specific anchors when multi-card.

    Only invoked when len(chains) > 1; single-card path bypasses this entirely
    so g1 remains byte-stable. Adds:
      - opportunityCard.whyWorthDoing: prepend "主题：{label}；"
      - scenarioCard.summary: append "主题方向：{label}。"
    chain.title and opportunityCard.what already inherit thesis.title which is
    differentiated by build_business_opportunity_thesis(multi_theme=True).
    """
    if not isinstance(chain, dict) or not isinstance(candidate, dict):
        return
    provenance = candidate.get("themeProvenance") if isinstance(candidate.get("themeProvenance"), dict) else {}
    label = str(provenance.get("label") or "").strip()
    if not label:
        return
    presentation = chain.get("presentationViewV2")
    if not isinstance(presentation, dict):
        return
    opp_card = presentation.get("opportunityCard")
    if isinstance(opp_card, dict):
        why = str(opp_card.get("whyWorthDoing") or "")
        prefix = f"主题：{label}；"
        if why and not why.startswith(prefix):
            opp_card["whyWorthDoing"] = prefix + why
        elif not why:
            opp_card["whyWorthDoing"] = f"主题：{label}。"
    sce_card = presentation.get("scenarioCard")
    if isinstance(sce_card, dict):
        summary = str(sce_card.get("summary") or "")
        suffix = f"主题方向：{label}。"
        if summary and suffix not in summary:
            sce_card["summary"] = summary.rstrip("。 ") + "。" + suffix
        elif not summary:
            sce_card["summary"] = suffix


def gap_summary(gap: dict[str, Any], gap_labels: dict[str, dict[str, str]]) -> str:
    label = label_gap(gap_labels, gap.get("gapType"))
    severity = {"high": "高", "medium": "中", "low": "低"}.get(str(gap.get("severity")), str(gap.get("severity") or "中"))
    if str(gap.get("severity")) == "high":
        return f"{label}，严重度 {severity}，会阻断依赖该证据的动作。"
    return f"{label}，严重度 {severity}，会降低动作确定性但不一定阻断执行。"


def action_summary(handoff: dict[str, Any], expression: dict[str, Any]) -> str:
    """动作卡简版摘要（单行），完整版在 action_detail_lines 生成。"""
    skill_id = str(handoff.get("executionSkill") or "action")
    status = str(handoff.get("status") or "ready")
    coverage = handoff.get("traceCoverage") if isinstance(handoff.get("traceCoverage"), dict) else {}
    required = [DIMENSION_LABELS.get(str(dim), str(dim)) for dim in as_list(coverage.get("requiredDimensions"))]
    req_text = "、".join(required) if required else "机会证据"
    if status == "blocked":
        reasons = "；".join(str(item) for item in as_list(handoff.get("blockedReasons")) if item)
        return f"{SKILL_LABELS.get(skill_id, skill_id)}暂不能直接执行，需要先补齐：{reasons or req_text}。"
    expr_text = "表达草稿已生成" if expression.get("promptReady") else "表达草稿待生成"
    return f"{SKILL_LABELS.get(skill_id, skill_id)}可基于{req_text}推进，{expr_text}，并用短周期指标验证。"


def build_report(artifact_root: Path) -> dict[str, Any]:
    content_os_root = detect_content_os_root(artifact_root)
    candidates = load_json(artifact_root / "insight/candidate_opportunity_cards.json")
    score_gate = load_json_if_exists(artifact_root / "opportunity/score_gate_result.json")
    blueprint_doc = load_json(artifact_root / "blueprints/execution_blueprint.json")
    action_plan = load_json(artifact_root / "opportunity/opportunity_action_plan.json")
    expression_index = load_expression_index(artifact_root)
    evidence_index = load_evidence_index(artifact_root)
    signal_indices = load_signal_indices(artifact_root)
    metric_index = load_metric_index(artifact_root)
    gap_labels = load_gap_labels(content_os_root)
    report_map = load_report_render_map(content_os_root)
    persona_segments = load_social_persona_segments(artifact_root)

    candidates_by_id = {
        str(card.get("opportunityId")): card
        for card in as_list(candidates.get("candidateOpportunityCards"))
        if isinstance(card, dict) and card.get("opportunityId")
    }
    score_by_id = {
        str(card.get("opportunityId")): card
        for card in as_list(score_gate.get("rankedOpportunityCards"))
        if isinstance(card, dict) and card.get("opportunityId")
    }
    action_by_id = {
        str(opp.get("opportunityId")): opp
        for opp in as_list(action_plan.get("opportunityHandoffs"))
        if isinstance(opp, dict) and opp.get("opportunityId")
    }

    chains: list[dict[str, Any]] = []
    issues: list[str] = []
    multi_theme_chains = len(candidates_by_id) > 1
    for blueprint in as_list(blueprint_doc.get("blueprints")):
        if not isinstance(blueprint, dict):
            continue
        oid = str(blueprint.get("opportunityId") or "")
        if not oid:
            issues.append("blueprint missing opportunityId")
            continue
        candidate = candidates_by_id.get(oid) or {"opportunityId": oid}
        action_handoff = dict(action_by_id.get(oid) or {"opportunityId": oid, "executionHandoffs": []})
        action_handoff["materialGapsRollup"] = [
            gap for gap in as_list(action_plan.get("materialGapsRollup"))
            if isinstance(gap, dict) and str(gap.get("opportunityId") or oid) == oid
        ]
        action_handoff["gapImpactGraph"] = [
            edge for edge in as_list(action_plan.get("gapImpactGraph"))
            if isinstance(edge, dict) and str(edge.get("opportunityId") or "") == oid
        ]
        chain = build_chain(
            candidate=candidate,
            blueprint=blueprint,
            action_handoff=action_handoff,
            score_meta=score_by_id.get(oid) or {},
            expression_index=expression_index,
            evidence_index=evidence_index,
            signal_indices=signal_indices,
            metric_index=metric_index,
            gap_labels=gap_labels,
            report_map=report_map,
            persona_segments=persona_segments,
        )
        if multi_theme_chains:
            apply_multi_theme_presentation_overlay(chain, candidate)
            provenance = candidate.get("themeProvenance") if isinstance(candidate.get("themeProvenance"), dict) else {}
            if provenance:
                chain["themeProvenance"] = provenance
        chains.append(chain)

    if not chains:
        issues.append("no opportunity chains built")

    quality_eval = {
        "overallPass": not issues,
        "score": 100 if not issues else max(0, 100 - 25 * len(issues)),
        "issueCount": len(issues),
        "warningCount": 0,
        "issues": issues,
        "warnings": [],
        "derivation": "static_card_graph_contract",
    }
    return {
        "taskId": artifact_root.name,
        "skillName": "opportunity-reasoning-report",
        "createdAt": now_iso(),
        "inputRefs": {
            "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json",
            "scoreGateRef": "opportunity/score_gate_result.json",
            "executionBlueprintRef": "blueprints/execution_blueprint.json",
            "opportunityActionPlanRef": "opportunity/opportunity_action_plan.json",
            "expressionDirRef": "expression/",
            "socialPersonaSegmentsRef": "insight/social_persona_segments.json",
        },
        "opportunityCount": len(chains),
        "opportunityChains": chains,
        "qualityEval": quality_eval,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# 机会洞察报告 — {report.get('taskId')}",
        "",
    ]
    for chain in as_list(report.get("opportunityChains")):
        if not isinstance(chain, dict):
            continue
        lines.extend([
            f"## {chain.get('title')}",
            "",
            f"机会 ID：{chain.get('opportunityId')}",
            "",
        ])
        lines.extend(render_chain_markdown(chain))
        lines.append("")
    return "\n".join(lines)


def render_chain_markdown(chain: dict[str, Any]) -> list[str]:
    presentation = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
    if presentation:
        scenario = presentation.get("scenarioCard") if isinstance(presentation.get("scenarioCard"), dict) else {}
        opportunity = presentation.get("opportunityCard") if isinstance(presentation.get("opportunityCard"), dict) else {}
        decision = presentation.get("decisionView") if isinstance(presentation.get("decisionView"), dict) else {}
        dimension_bars = as_list(presentation.get("dimensionBars"))
        evidence_todos = as_list(presentation.get("evidenceTodos"))
        actions = as_list(presentation.get("actionCards"))
        secondary_actions = as_list(presentation.get("secondaryActionCards"))
        lines = [
            "### 场景卡",
            "",
            f"- **场景**：{scenario.get('summary') or '待补场景'}",
            f"- **社媒人群画像**：{scenario.get('personaSummary') or '待补'}",
            f"- **期望结果**：{scenario.get('desiredOutcome') or '待补'}",
            f"- **证明标准**：{scenario.get('proofStandard') or '待补'}",
            "",
            "### 一句话决策",
            "",
            f"- **{decision.get('oneLineDecision') or '待补决策'}**",
        ]
        for item in as_list(decision.get("explanation")):
            lines.append(f"- {flatten_text(item)}")
        lines.extend([
            "",
            "### 5 维业务进度",
            "",
        ])
        for bar in dimension_bars:
            if not isinstance(bar, dict):
                continue
            lines.append(
                f"- **{bar.get('label')}**：{bar.get('bar')} {bar.get('businessStatus')}（{bar.get('evidenceSummary')}）"
            )
        lines.extend([
            "",
            "### 补证待办",
            "",
        ])
        for todo in evidence_todos:
            if not isinstance(todo, dict):
                continue
            unlocks = "、".join(str(item) for item in as_list(todo.get("unlocks")) if item) or "后续动作"
            lines.append(f"- **{todo.get('title')}**：{todo.get('todo')}；补完解锁：{unlocks}；建议负责：{todo.get('ownerHint')}；预计：{todo.get('estimate')}")
        lines.extend([
            "",
            "### 机会卡",
            "",
            f"- **机会是什么**：{opportunity.get('what') or chain.get('summary')}",
            f"- **怎么来的**：{opportunity.get('howItCame') or '场景 -> 需求 -> 趋势 -> 事实 -> 差距'}",
            f"- **为什么值得做**：{opportunity.get('whyWorthDoing') or '待补'}",
        ])
        for item in as_list(opportunity.get("reasoningLines")):
            lines.append(f"- {flatten_text(item)}")
        lines.extend(["", "### 动作卡", ""])
        for action in actions:
            if not isinstance(action, dict):
                continue
            lines.append(f"- **{action.get('title')}**：{action.get('actionSummary')}")
            lines.append(f"  - 针对对象：{action.get('targetObject')}")
            audience = first_text(action.get("targetAudience"), action.get("expressionFocus"))
            if audience:
                lines.append(f"  - 适用人群/表达重点：{audience}")
            if action.get("whyDoThis"):
                lines.append(f"  - 为什么要做：{action.get('whyDoThis')}")
            if action.get("doNow"):
                lines.append(f"  - 现在怎么做：{action.get('doNow')}")
            if action.get("prerequisiteTodo"):
                lines.append(f"  - 先补什么：{action.get('prerequisiteTodo')}")
            if action.get("validationMetric"):
                lines.append(f"  - 怎么看效果：{action.get('validationMetric')}")
        if secondary_actions:
            lines.extend(["", "<details>", "<summary>更多备选动作</summary>", ""])
            for action in secondary_actions:
                if not isinstance(action, dict):
                    continue
                lines.append(f"- **{action.get('title')}**：{action.get('actionSummary')}")
            lines.extend(["", "</details>"])
        lines.append("")
        return lines

    cards = as_list(chain.get("cards"))

    def cards_by_type(*types: str) -> list[dict[str, Any]]:
        return [card for card in cards if isinstance(card, dict) and card.get("type") in types]

    lines: list[str] = []
    sections = [
        ("场景卡", cards_by_type("scenario")),
        ("需求卡", cards_by_type("demand")),
        ("趋势卡", cards_by_type("trend")),
        ("视觉承诺卡", cards_by_type("visual_promise")),
        ("机会卡", cards_by_type("opportunity")),
        ("事实卡", cards_by_type("user_fact", "competitor_fact", "own_fact", "metric_fact")),
        ("GAP 卡", cards_by_type("gap")),
        ("动作卡", cards_by_type("action")),
    ]
    for heading, items in sections:
        lines.append(f"### {heading}")
        if not items:
            lines.append("")
            lines.append("暂无。")
            lines.append("")
            continue
        for card in items:
            bv = card.get("businessView") if isinstance(card.get("businessView"), dict) else {}
            is_action = card.get("type") == "action"
            lines.append(f"- **{card.get('title')}**：{bv.get('takeaway') or card.get('summary')}（{STATUS_LABELS.get(str(card.get('status')), card.get('status'))}）")
            if not is_action:
                for fact in as_list(bv.get("concreteFacts"))[:4]:
                    lines.append(f"  - {flatten_text(fact)}")
            if is_action and isinstance(card.get("actionSpec"), dict):
                spec = card["actionSpec"]
                for target in as_list(spec.get("targetObjects"))[:2]:
                    if isinstance(target, dict):
                        line = f"{target.get('source') or ''}：{target.get('goodsName') or ''} {target.get('metricSummary') or ''}".strip(" ：")
                        if line:
                            lines.append(f"  - 目标商品 · {line}")
                for change in as_list(spec.get("concreteChanges"))[:6]:
                    lines.append(f"  - 改动 · {flatten_text(change)}")
                for blocked in as_list(spec.get("blockedBy"))[:3]:
                    if isinstance(blocked, dict):
                        lines.append(f"  - 阻断 · {blocked.get('description')}；补证据：{blocked.get('evidenceTask')}")
                details = card.get("details") if isinstance(card.get("details"), dict) else {}
                active_path = str(details.get("activePathSummary") or "").strip()
                if active_path:
                    lines.append(f"  - 推理链 · {active_path}")
                elif as_list(card.get("reasoningPath")):
                    lines.append("  - 推理链 · " + " → ".join(str(step.get("relation") or "") for step in as_list(card.get("reasoningPath")) if isinstance(step, dict)))
        lines.append("")
    return lines


def render_html(report: dict[str, Any]) -> str:
    def esc(value: Any) -> str:
        return html.escape(str(value or ""), quote=True)

    def list_html(items: Any, class_name: str = "") -> str:
        values = [flatten_text(item) for item in as_list(items) if flatten_text(item)]
        if not values:
            return ""
        cls = f' class="{esc(class_name)}"' if class_name else ""
        return f"<ul{cls}>" + "".join(f"<li>{esc(item)}</li>" for item in values[:8]) + "</ul>"

    def action_spec_html(card: dict[str, Any], cards_by_id: dict[str, dict[str, Any]]) -> str:
        spec = card.get("actionSpec") if isinstance(card.get("actionSpec"), dict) else {}
        if not spec:
            return ""
        target_items = []
        for target in as_list(spec.get("targetObjects"))[:4]:
            if not isinstance(target, dict):
                continue
            parts = [target.get("goodsName"), target.get("metricSummary"), target.get("source")]
            target_items.append(" | ".join(str(part) for part in parts if part))
        blocked_items = []
        for blocked in as_list(spec.get("blockedBy"))[:4]:
            if not isinstance(blocked, dict):
                continue
            severity = {"high": "高", "medium": "中", "low": "低"}.get(str(blocked.get("severity")), str(blocked.get("severity") or ""))
            blocked_items.append(f"{blocked.get('description')}（严重度：{severity}）。补证据：{blocked.get('evidenceTask')}")
        path_items = []
        for step in as_list(card.get("reasoningPath")):
            if not isinstance(step, dict):
                continue
            upstream = cards_by_id.get(str(step.get("cardId") or "")) or {}
            label = upstream.get("title") or step.get("cardId")
            path_items.append(f"{step.get('relation')}：{label}")
        blocks = [
            f'<div class="action-block"><b>针对对象</b>{list_html(target_items)}</div>' if target_items else "",
            f'<div class="action-block"><b>动作目标</b><p>{esc(spec.get("objective"))}</p></div>' if spec.get("objective") else "",
            f'<div class="action-block"><b>具体改动</b>{list_html(spec.get("concreteChanges"))}</div>' if as_list(spec.get("concreteChanges")) else "",
            f'<div class="action-block"><b>展示顺序</b>{list_html(spec.get("displaySequence"))}</div>' if as_list(spec.get("displaySequence")) else "",
            f'<div class="action-block blocked-list"><b>需补证据</b>{list_html(blocked_items)}</div>' if blocked_items else "",
            f'<div class="action-block"><b>怎么看效果</b><p>{esc(spec.get("validationMetric"))}</p></div>' if spec.get("validationMetric") else "",
            f'<div class="action-block reasoning-path"><b>推理链</b>{list_html(path_items)}</div>' if path_items else "",
        ]
        return "".join(block for block in blocks if block)

    def card_html(card: dict[str, Any], cards_by_id: dict[str, dict[str, Any]]) -> str:
        status = str(card.get("status") or "supported")
        bv = card.get("businessView") if isinstance(card.get("businessView"), dict) else {}
        facts = list_html(bv.get("concreteFacts"), "fact-list")
        meaning = f'<p class="business-meaning">{esc(bv.get("businessMeaning"))}</p>' if bv.get("businessMeaning") else ""
        boundary = f'<p class="boundary">{esc(bv.get("boundary"))}</p>' if bv.get("boundary") else ""
        action_html = action_spec_html(card, cards_by_id) if card.get("type") == "action" else ""
        return (
            f'<article class="card {esc(card.get("layer"))} {esc(status)}">'
            f'<div class="card-kicker">{esc(layer_label(card.get("layer")))} · {esc(STATUS_LABELS.get(status, status))}</div>'
            f'<h3>{esc(card.get("title"))}</h3>'
            f'<p class="takeaway">{esc(bv.get("takeaway") or card.get("summary"))}</p>'
            f'{facts}{meaning}{boundary}{action_html}'
            "</article>"
        )

    def section_html(title: str, items: list[dict[str, Any]], intro: str = "", cards_by_id: dict[str, dict[str, Any]] | None = None) -> str:
        lookup = cards_by_id or {}
        body = "".join(card_html(item, lookup) for item in items) or '<p class="empty">暂无。</p>'
        intro_html = f'<p class="section-intro">{esc(intro)}</p>' if intro else ""
        return (
            f'<section class="report-section"><h2>{esc(title)}</h2>'
            f'{intro_html}'
            f'<div class="card-grid">{body}</div></section>'
        )

    def simple_list(items: Any, limit: int = 8) -> str:
        values = [flatten_text(item) for item in as_list(items) if flatten_text(item)]
        if not values:
            return ""
        return "<ul>" + "".join(f"<li>{esc(item)}</li>" for item in values[:limit]) + "</ul>"

    def presentation_html(chain: dict[str, Any]) -> str:
        presentation = chain.get("presentationViewV2") if isinstance(chain.get("presentationViewV2"), dict) else {}
        scenario = presentation.get("scenarioCard") if isinstance(presentation.get("scenarioCard"), dict) else {}
        opportunity = presentation.get("opportunityCard") if isinstance(presentation.get("opportunityCard"), dict) else {}
        decision = presentation.get("decisionView") if isinstance(presentation.get("decisionView"), dict) else {}
        dimension_bars = [item for item in as_list(presentation.get("dimensionBars")) if isinstance(item, dict)]
        evidence_todos = [item for item in as_list(presentation.get("evidenceTodos")) if isinstance(item, dict)]
        actions = [item for item in as_list(presentation.get("actionCards")) if isinstance(item, dict)]
        secondary_actions = [item for item in as_list(presentation.get("secondaryActionCards")) if isinstance(item, dict)]

        def css_status(value: Any) -> str:
            text = str(value or "")
            if "需补" in text:
                return "blocked"
            if "依赖" in text or "补证据" in text:
                return "partial"
            return "ready"

        def secondary_html() -> str:
            if not secondary_actions:
                return ""
            body = ""
            for action in secondary_actions:
                body += (
                    '<article class="secondary-action">'
                    f'<h3>{esc(action.get("title"))}</h3>'
                    f'<p>{esc(action.get("actionSummary"))}</p>'
                    f'<p><strong>针对对象：</strong>{esc(action.get("targetObject"))}</p>'
                    "</article>"
                )
            return (
                '<details class="secondary-actions"><summary>更多备选动作</summary>'
                f'<div class="secondary-grid">{body}</div></details>'
            )

        action_html = ""
        for action in actions:
            audience_focus = first_text(action.get("targetAudience"), action.get("expressionFocus"))
            audience_html = (
                f'<div class="action-block"><b>适用人群/表达重点</b><p>{esc(audience_focus)}</p></div>'
                if audience_focus else ""
            )
            gap_html = (
                f'<div class="action-block"><b>解决差距</b>{simple_list(action.get("gapSolved"), 4)}</div>'
                if as_list(action.get("gapSolved")) else ""
            )
            metric_html = (
                f'<div class="action-block"><b>怎么看效果</b><p>{esc(action.get("validationMetric"))}</p></div>'
                if action.get("validationMetric") else ""
            )
            why_html = f'<div class="action-block"><b>为什么要做</b><p>{esc(action.get("whyDoThis"))}</p></div>' if action.get("whyDoThis") else ""
            now_html = f'<div class="action-block"><b>现在怎么做</b><p>{esc(action.get("doNow"))}</p></div>' if action.get("doNow") else ""
            todo_html = f'<div class="action-block"><b>先补什么</b><p>{esc(action.get("prerequisiteTodo"))}</p></div>' if action.get("prerequisiteTodo") else ""
            action_html += (
                f'<article class="action-card {esc(css_status(action.get("status")))}">'
                f'<div class="card-kicker">动作建议 · {esc(action.get("status"))}</div>'
                f'<h3>{esc(action.get("title"))}</h3>'
                f'<p class="takeaway">{esc(action.get("actionSummary"))}</p>'
                f'<div class="action-block"><b>针对对象</b><p>{esc(action.get("targetObject"))}</p></div>'
                f'{audience_html}'
                f'{why_html}'
                f'{now_html}'
                f'<div class="action-block"><b>具体怎么做</b>{simple_list(action.get("concreteSteps"), 8)}</div>'
                f'{gap_html}'
                f'{todo_html}'
                f'{metric_html}'
                "</article>"
            )
        action_body = action_html or '<p class="empty">暂无。</p>'
        dimension_html = "".join(
            '<li>'
            f'<b>{esc(bar.get("label"))}</b> '
            f'<span class="bar">{esc(bar.get("bar"))}</span> '
            f'{esc(bar.get("businessStatus"))} · {esc(bar.get("evidenceSummary"))}'
            '</li>'
            for bar in dimension_bars
        )
        todo_html = "".join(
            '<li>'
            f'<b>{esc(todo.get("title"))}</b>：{esc(todo.get("todo"))}；'
            f'补完解锁：{esc("、".join(str(item) for item in as_list(todo.get("unlocks")) if item) or "后续动作")}；'
            f'建议负责：{esc(todo.get("ownerHint"))}；预计：{esc(todo.get("estimate"))}'
            '</li>'
            for todo in evidence_todos
        )
        decision_html = (
            '<section class="report-section hero-section"><h2>一句话决策</h2>'
            f'<article class="summary-card"><h3>{esc(decision.get("oneLineDecision") or "待补决策")}</h3>'
            f'{simple_list(decision.get("explanation"), 4)}</article></section>'
            '<section class="report-section hero-section"><h2>5 维业务进度</h2>'
            f'<article class="summary-card"><ul class="dimension-bars">{dimension_html}</ul></article></section>'
            '<section class="report-section hero-section"><h2>补证待办</h2>'
            f'<article class="summary-card"><ul>{todo_html}</ul></article></section>'
        )
        return (
            '<section class="report-section hero-section"><h2>场景卡</h2>'
            f'<article class="summary-card"><h3>{esc(scenario.get("summary") or "待补场景")}</h3>'
            f'<dl><dt>谁/触发</dt><dd>{esc(first_text(scenario.get("who"), scenario.get("trigger")))}</dd>'
            f'<dt>社媒人群画像</dt><dd>{esc(first_text(scenario.get("personaSummary"), "待补"))}</dd>'
            f'<dt>期望结果</dt><dd>{esc(scenario.get("desiredOutcome"))}</dd>'
            f'<dt>证明标准</dt><dd>{esc(scenario.get("proofStandard"))}</dd></dl></article></section>'
            f'{decision_html}'
            '<section class="report-section hero-section"><h2>机会卡</h2>'
            f'<article class="summary-card"><h3>{esc(opportunity.get("what") or chain.get("summary"))}</h3>'
            f'<p class="takeaway">{esc(opportunity.get("whyWorthDoing"))}</p>'
            f'{simple_list(opportunity.get("reasoningLines"), 8)}'
            f'<div class="action-block"><b>关键证据</b>{simple_list(opportunity.get("keyEvidence"), 6)}</div>'
            '</article></section>'
            '<section class="report-section"><h2>动作卡</h2>'
            f'<div class="action-grid">{action_body}</div>{secondary_html()}</section>'
        )

    chain_parts: list[str] = []
    for chain in as_list(report.get("opportunityChains")):
        if not isinstance(chain, dict):
            continue
        chain_parts.extend([
            '<article class="opportunity-chain">',
            f'<header class="chain-header"><span>机会</span><h1>{esc(chain.get("title"))}</h1></header>',
            presentation_html(chain),
            "</article>",
        ])

    return (
        "<!doctype html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>机会洞察报告 — {esc(report.get('taskId'))}</title>\n"
        "<style>\n"
        ":root{--ink:#172026;--muted:#61707d;--line:#dbe3ea;--paper:#f7f9fb;--panel:#fff;--accent:#1f6f5b;--warn:#925b00;--bad:#b42318;--blue:#2457c5}"
        "*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;line-height:1.58}"
        "main{max-width:1220px;margin:0 auto;padding:28px 20px 64px}.top{padding:22px 0 18px;border-bottom:1px solid var(--line);margin-bottom:22px}"
        ".top h1{font-size:30px;margin:0 0 8px}.top p{max-width:880px;color:#384652;margin:0}.opportunity-chain{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:22px;margin:22px 0}"
        ".chain-header{border-bottom:1px solid var(--line);padding-bottom:16px;margin-bottom:18px}.chain-header span{color:var(--accent);font-weight:700;font-size:13px}.chain-header h1{font-size:26px;margin:4px 0 8px}.chain-header p{color:#40505b;margin:0}"
        ".report-section{margin:20px 0}.report-section h2{font-size:20px;margin:0 0 8px}.section-intro{color:var(--muted);margin:0 0 10px}.card-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}"
        ".three-cols{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.three-cols .card-grid{grid-template-columns:1fr}"
        ".card{border:1px solid var(--line);border-radius:8px;padding:14px;background:#fff;min-width:0}.card.fact{background:#fbfdfc}.card.reasoning{background:#fff}.card.expression{background:#fcfbf7}"
        ".card-kicker{font-size:12px;color:var(--muted);font-weight:700}.card h3{font-size:16px;margin:6px 0 8px}.card p{margin:0;color:#34434e}.card.blocked{border-color:#f0b5ae}.card.partial{border-color:#ead49f}"
        ".summary-card,.action-card{border:1px solid var(--line);border-radius:8px;padding:16px;background:#fff}.summary-card h3,.action-card h3{font-size:18px;margin:0 0 10px}.summary-card dl{display:grid;grid-template-columns:112px 1fr;gap:8px 12px;margin:10px 0 0}.summary-card dt{font-weight:700;color:#384652}.summary-card dd{margin:0;color:#2f3d46}.action-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:14px}.action-card.blocked{border-color:#f0b5ae}.action-card.partial{border-color:#ead49f}"
        ".takeaway{font-weight:600}.fact-list,.action-block ul{padding-left:18px;margin:10px 0;color:#2f3d46}.fact-list li,.action-block li{margin:4px 0}.business-meaning{margin-top:10px!important;color:#40505b}.boundary{margin-top:8px!important;color:#6a5860;font-size:13px;border-left:3px solid #ead49f;padding-left:8px}"
        ".action-block{margin-top:12px;border-top:1px solid #edf1f4;padding-top:10px}.action-block b{display:block;font-size:13px;margin-bottom:4px;color:#22313a}.blocked-list{border-top-color:#f0b5ae}.reasoning-path li{list-style-type:decimal}"
        ".empty{color:var(--muted)}details.secondary-actions{margin-top:22px;border:1px dashed var(--line);border-radius:8px;padding:12px;background:#fbfcfd}details.secondary-actions summary{cursor:pointer;color:var(--muted)}.secondary-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-top:12px}.secondary-action{border:1px solid var(--line);border-radius:8px;padding:12px;background:#fff}.secondary-action h3{font-size:15px;margin:0 0 6px}pre{white-space:pre-wrap;overflow:auto;font-size:12px}"
        "@media(max-width:860px){main{padding:18px 12px}.opportunity-chain{padding:16px}.three-cols{grid-template-columns:1fr}.top h1{font-size:25px}.chain-header h1{font-size:22px}}\n"
        "</style>\n</head>\n<body><main>\n"
        f"<header class=\"top\"><h1>机会洞察报告</h1></header>\n"
        f"{''.join(chain_parts)}\n"
        "</main></body></html>\n"
    )


def layer_label(layer: Any) -> str:
    return {"fact": "事实层", "reasoning": "推理层", "expression": "表达层"}.get(str(layer), str(layer or ""))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build opportunity reasoning card report")
    parser.add_argument("--artifact-root", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        report = build_report(args.artifact_root)
    except FileNotFoundError as exc:
        print(f"ERROR: missing required input: {exc}", file=sys.stderr)
        sys.exit(1)
    out_dir = args.artifact_root / "opportunity"
    write_json(out_dir / "reasoning_card_report.json", report)
    write_text(out_dir / "reasoning_card_report.md", render_markdown(report))
    write_text(out_dir / "reasoning_card_report.html", render_html(report))
    print(f"OK  wrote {out_dir / 'reasoning_card_report.json'}")
    print(f"OK  wrote {out_dir / 'reasoning_card_report.md'}")
    print(f"OK  wrote {out_dir / 'reasoning_card_report.html'}")


if __name__ == "__main__":
    main()
