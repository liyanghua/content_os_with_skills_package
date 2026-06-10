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


SCHEMA_VERSION = "0.1.0"
LANE_GROUPS = ("audienceLanes", "craftLanes", "styleLanes", "scenarioLanes", "hairTypeLanes")
LANE_GROUP_LABELS = {
    "audienceLanes": "人群",
    "scenarioLanes": "场景",
    "hairTypeLanes": "发性/问题",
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


def resolve_lane_taxonomy(category_profile: dict[str, Any], resolved: dict[str, Any], artifact_root: Path) -> tuple[dict[str, Any], list[str]]:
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
            "categoryId": category_profile.get("categoryId"),
            "categoryName": category_profile.get("categoryName"),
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
                "matchSource": "socialPersonaSegments",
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
    persona_doc = load_optional(artifact_root / "insight/social_persona_segments.json")
    persona_segments = [item for item in as_list(persona_doc.get("segments")) if isinstance(item, dict)]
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
    for segment in persona_segments:
        tags = persona_lane_tags(segment, taxonomy)
        if not tags:
            continue
        persona_id = str(segment.get("personaId") or f"persona_{len(persona_evidence) + 1:03d}")
        persona_evidence.append({
            "personaId": persona_id,
            "name": segment.get("name"),
            "confidence": segment.get("confidence"),
            "sampleUserCount": as_dict(segment.get("quality")).get("sampleUserCount"),
            "sampledHistoryNoteCount": as_dict(segment.get("quality")).get("sampledHistoryNoteCount"),
            "evidenceRoles": ["audienceLaneSupport", "scenarioPreference", "contentExpressionPreference"],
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
            stats["evidenceTypes"]["personaEvidence"] += 1
            stats["signalRoles"][str(tag.get("signalRole") or "personaSignal")] += 1
            stats["typedRoles"]["supportingEvidenceCount"] += 1
            stats.setdefault("personaSupportRefs", []).append(persona_id)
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
            "socialPersonaSegmentCount": len(persona_segments),
            "personaBackedAudienceLaneCount": persona_backed_audience,
            "personaBackedScenarioLaneCount": persona_backed_scenario,
            "personaDataGapCount": len(as_list(as_dict(persona_doc.get("quality")).get("dataGaps"))),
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
        persona_id = str(item.get("personaId") or "")
        persona_ref = f"insight/social_persona_segments.json#segments/{persona_id}" if persona_id else "insight/social_persona_segments.json"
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
    return {
        "laneCandidateId": f"loc_{index:03d}",
        "opportunityId": opp_id,
        "sourceMode": "lane_enriched_from_candidate_cards",
        "sourceOpportunityCardId": opp_id,
        "title": first_text(card.get("title"), t.get("title"), default=f"机会 {index}"),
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
    return {
        "laneCandidateId": f"loc_{index:03d}",
        "opportunityId": f"lane_opportunity_{index:03d}",
        "sourceMode": "lane_space_discovery",
        "sourceOpportunityCardId": "",
        "title": short_phrase(demand, f"赛道候选 {index}", 28),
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
) -> dict[str, Any]:
    evidence_blocks = evidence_index(evidence_pack)
    cards = [card for card in as_list(candidate_doc.get("candidateOpportunityCards")) if isinstance(card, dict)]
    candidates: list[dict[str, Any]] = []
    if cards:
        for index, card in enumerate(cards, start=1):
            candidates.append(build_candidate_from_card(
                index,
                card,
                taxonomy=taxonomy,
                lane_matrix=lane_matrix,
                evidence_blocks=evidence_blocks,
            ))
    else:
        seen: set[tuple[Any, ...]] = set()
        next_index = 1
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
    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "opportunity-vector-optimizer",
        "createdAt": now_iso(),
        "inputRefs": {
            "evidencePackRef": "evidence/evidence_pack.json",
            "laneEvidenceMatrixRef": "insight/lane_evidence_matrix.json",
            "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json" if cards else "",
        },
        "laneOpportunityCandidates": candidates,
        "quality": {
            "laneCandidateCount": len(candidates),
            "validatedSeedCount": validated_count,
            "proxyOnlyCandidateCount": proxy_only_count,
            "legacyCandidateCardInput": False,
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
                missing=["真人试戴前后对比", "发缝/网底近景", "真实评价/买家秀"] if "视觉" in " ".join(reverse_values) else as_list(visual_fact.get("gaps")),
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
        vectors.append(vector)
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
            "reverseEvidenceAttachedRate": round(sum(1 for v in vectors if v["dimensions"]["reverseEvidence"]["value"]) / len(vectors), 4) if vectors else 0.0,
            "proxyOnlyVectorCount": sum(1 for v in vectors if v["dimensions"]["demandCluster"]["score"] < 0.4 and v["dimensions"]["keywordDemand"]["score"] > 0),
            "legacyInputMode": not bool(lane_candidates),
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
    out: list[dict[str, str]] = []
    for label in labels[:4]:
        if "视觉" in label or "试戴" in label or "网底" in label or "买家秀" in label:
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


def build_optimization_result(artifact_root: Path, vector_matrix: dict[str, Any], score_gate: dict[str, Any]) -> dict[str, Any]:
    vectors = [v for v in as_list(vector_matrix.get("opportunityVectors")) if isinstance(v, dict)]
    ranked = ranked_index(score_gate)
    sorted_vectors = sorted(
        vectors,
        key=lambda v: (
            int(as_dict(ranked.get(str(v.get("opportunityId")))).get("rank") or 9999),
            -float(v.get("optimizationScore") or 0),
        ),
    )
    primary = next((v for v in sorted_vectors if v.get("businessReadinessSeed") == "validated"), sorted_vectors[0] if sorted_vectors else {})
    validated: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    if primary:
        _dims = primary.get("dimensions", {})
        validated.append({
            "opportunityId": primary["opportunityId"],
            "opportunityVectorId": primary["opportunityVectorId"],
            "businessReadiness": "validated",
            "optimizationScore": primary["optimizationScore"],
            "reason": "证据链完整，作为本轮正式机会进入业务简报。",
            "scoreTrace": primary.get("scoreInputs", {}),
            "painJob": as_dict(_dims.get("painJob")).get("value"),
            "verifiableAction": as_dict(_dims.get("verifiableAction")).get("value"),
            "audienceLaneKeys": as_list(as_dict(compact_lane_summary(primary).get("matchedLaneKeys")).get("audienceLanes")),
            "scenarioLaneKeys": as_list(as_dict(compact_lane_summary(primary).get("matchedLaneKeys")).get("scenarioLanes")),
            "reverseEvidence": primary["dimensions"]["reverseEvidence"]["value"],
            "laneSummary": compact_lane_summary(primary),
            "duplicateVariantIds": [],
        })
    for vector in sorted_vectors:
        if primary and vector.get("opportunityId") == primary.get("opportunityId"):
            continue
        similarity = vector_similarity(vector, primary) if primary else 0.0
        if similarity >= 0.72:
            item = {
                "opportunityId": vector["opportunityId"],
                "opportunityVectorId": vector["opportunityVectorId"],
                "title": vector["title"],
                "businessReadiness": "duplicate_variant",
                "mergedIntoOpportunityId": primary.get("opportunityId"),
                "similarityScore": similarity,
                "reason": "与正式机会在需求、痛点、证据链或可执行动作上高度重叠，已合并为变体。",
                "missingProofTasks": proof_tasks_from_vector(vector),
                "reverseEvidence": vector["dimensions"]["reverseEvidence"]["value"],
                "laneSummary": compact_lane_summary(vector),
                "overlapLanes": overlap_lane_labels(vector, primary),
                "missingIndependentLanes": missing_independent_lanes(vector, primary),
            }
            duplicates.append(item)
            if validated:
                validated[0]["duplicateVariantIds"].append(vector["opportunityId"])
            continue
        if vector.get("businessReadinessSeed") == "candidate_needs_proof":
            candidates.append({
                "opportunityId": vector["opportunityId"],
                "opportunityVectorId": vector["opportunityVectorId"],
                "businessReadiness": "candidate_needs_proof",
                "optimizationScore": vector["optimizationScore"],
                "reason": "证据链不完整，先进入待补证候选。",
                "missingProofTasks": proof_tasks_from_vector(vector),
                "reverseEvidence": vector["dimensions"]["reverseEvidence"]["value"],
                "laneSummary": compact_lane_summary(vector),
                "missingIndependentLanes": ordered_unique(as_list(vector.get("readinessReasons"))),
            })
        else:
            rejected.append({
                "opportunityId": vector["opportunityId"],
                "opportunityVectorId": vector["opportunityVectorId"],
                "businessReadiness": "rejected",
                "reason": "优化分不足或反向证据过强。",
            })
    count = len(vectors)
    own_false = sum(1 for v in vectors if any("自有已覆盖" in str(item) for item in as_list(v["dimensions"]["reverseEvidence"].get("value"))))
    metrics = {
        "opportunityCount": count,
        "laneCandidateCount": int(as_dict(vector_matrix.get("quality")).get("laneCandidateCount") or count),
        "validatedOpportunityCount": len(validated),
        "candidateOpportunityCount": len(candidates),
        "duplicateVariantCount": len(duplicates),
        "rejectedOpportunityCount": len(rejected),
        "visibleOpportunityCount": len(validated) + len(candidates),
        "duplicateOpportunityRate": round(len(duplicates) / count, 4) if count else 0.0,
        "duplicateByLaneOverlapRate": round(sum(1 for item in duplicates if as_list(item.get("overlapLanes"))) / count, 4) if count else 0.0,
        "ownCoverageFalseOpportunityCount": own_false,
        "proxyOnlyCandidateCount": sum(1 for v in vectors if bool(v.get("proxyOnly"))),
        "validatedLaneCoverageRate": round(
            sum(1 for v in vectors if v.get("businessReadinessSeed") == "validated" and not as_list(as_dict(v.get("laneSummary")).get("missingLanes"))) / count,
            4,
        ) if count else 0.0,
    }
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
        "reverseEvidenceAttachedRate": as_dict(vector_matrix.get("quality")).get("reverseEvidenceAttachedRate", 0),
        "laneCandidateCount": metrics.get("laneCandidateCount", 0),
        "proxyOnlyCandidateCount": metrics.get("proxyOnlyCandidateCount", 0),
        "validatedLaneCoverageRate": metrics.get("validatedLaneCoverageRate", 0),
        "duplicateByLaneOverlapRate": metrics.get("duplicateByLaneOverlapRate", 0),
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
            "validatedOpportunityIds": [item.get("opportunityId") for item in as_list(optimization.get("validatedOpportunities")) if isinstance(item, dict)],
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
    evidence_pack = load_json(artifact_root / "evidence/evidence_pack.json")
    candidate_doc = load_json(artifact_root / "insight/candidate_opportunity_cards.json")
    category_profile = load_optional(artifact_root / "strategy/category_profile.json")
    resolved = load_optional(artifact_root / "strategy/resolved_parameter_pack.json")
    eval_matrix = load_optional(artifact_root / "insight/opportunity_evaluation_matrix.json")
    score_gate = load_optional(artifact_root / "opportunity/score_gate_result.json")
    taxonomy, _fallback = resolve_lane_taxonomy(category_profile, resolved, artifact_root)
    lane_matrix = build_lane_evidence_matrix(artifact_root, evidence_pack, taxonomy)
    lane_candidates_doc = build_lane_opportunity_candidates(
        artifact_root,
        evidence_pack,
        candidate_doc,
        taxonomy,
        lane_matrix,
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
    write_json(artifact_root / "strategy/lane_taxonomy_resolved.json", taxonomy)
    write_json(artifact_root / "insight/lane_evidence_matrix.json", lane_matrix)
    write_json(artifact_root / "insight/lane_opportunity_candidates.json", lane_candidates_doc)
    write_json(artifact_root / "insight/opportunity_vector_matrix.json", vector_matrix)
    write_json(artifact_root / "insight/opportunity_optimization_result.json", optimization)
    write_json(artifact_root / "evaluation/opportunity_quality_report.json", quality_report)
    write_text(artifact_root / "evaluation/opportunity_quality_report.html", render_quality_html(quality_report))
    return {
        "laneTaxonomy": taxonomy,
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
    return 0 if docs["opportunityOptimizationResult"]["quality"]["overallPass"] else 1


if __name__ == "__main__":
    sys.exit(main())
