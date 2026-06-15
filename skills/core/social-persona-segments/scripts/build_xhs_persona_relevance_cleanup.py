#!/usr/bin/env python3
"""Clean XHS persona segments before emergent lane discovery."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONTENT_OS_ROOT = Path(__file__).resolve().parents[4]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage


SCHEMA_VERSION = "0.1.0"
CONTEXT_ROLES = ["audienceLaneSupport", "scenarioPreference", "contentExpressionPreference"]
DEFAULT_OLD_CATEGORY_TERMS = [
    "刘海",
    "假发",
    "高颅顶",
    "遮白发",
    "发量",
    "发量焦虑",
    "发缝",
    "发际线",
    "头顶",
    "试戴",
    "网底",
]


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    buffer = ""
    decoder = json.JSONDecoder()
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        if not raw_line.strip():
            continue
        buffer = f"{buffer}\n{raw_line}" if buffer else raw_line
        try:
            value, end = decoder.raw_decode(buffer)
        except json.JSONDecodeError:
            continue
        if buffer[end:].strip():
            continue
        if isinstance(value, dict):
            rows.append(value)
        buffer = ""
    return rows


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def ordered_unique(values: list[Any]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        text = clean_text(value)
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
    return out


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def category_block(category_profile: dict[str, Any]) -> dict[str, Any]:
    return as_dict(category_profile.get("category")) or category_profile


def category_name(category_profile: dict[str, Any]) -> str:
    return clean_text(category_block(category_profile).get("categoryName") or category_profile.get("categoryName"))


def category_id(category_profile: dict[str, Any]) -> str:
    return clean_text(category_block(category_profile).get("categoryId") or category_profile.get("categoryId"))


def collect_terms_from_lane_doc(lane_doc: dict[str, Any]) -> list[str]:
    values: list[Any] = []
    for group in ("audienceLanes", "scenarioLanes", "hairTypeLanes", "craftLanes", "styleLanes"):
        for lane in as_list(lane_doc.get(group)):
            if isinstance(lane, dict):
                values.append(lane.get("label"))
                values.extend(as_list(lane.get("terms")))
    return ordered_unique(values)


def collect_trigger_terms(trigger_plan: dict[str, Any]) -> list[str]:
    values: list[Any] = []
    for item in as_list(trigger_plan.get("mustCollectKeywords")):
        if isinstance(item, dict):
            values.append(item.get("keyword"))
        else:
            values.append(item)
    for item in as_list(trigger_plan.get("configuredKeywords")):
        if isinstance(item, dict):
            values.append(item.get("keyword"))
        else:
            values.append(item)
    for item in as_list(trigger_plan.get("rankedKeywords")):
        if isinstance(item, dict):
            values.append(item.get("keyword"))
        else:
            values.append(item)
    return ordered_unique(values)


def collect_category_terms(
    category_profile: dict[str, Any],
    trigger_plan: dict[str, Any],
    lane_doc: dict[str, Any],
) -> list[str]:
    values: list[Any] = []
    category = category_block(category_profile)
    values.append(category.get("categoryName"))
    values.extend(as_list(category_profile.get("keywordSeeds")))
    values.extend(as_list(category_profile.get("coreTerms")))
    for proof in as_list(category_profile.get("proofStandards")):
        if isinstance(proof, dict):
            values.append(proof.get("label"))
            values.extend(as_list(proof.get("requiredEvidence")))
    values.extend(collect_trigger_terms(trigger_plan))
    values.extend(collect_terms_from_lane_doc(lane_doc))
    return ordered_unique(values)


def collect_old_category_terms(category_profile: dict[str, Any], trigger_plan: dict[str, Any]) -> list[str]:
    boundaries = as_dict(category_profile.get("riskBoundaries"))
    values = list(DEFAULT_OLD_CATEGORY_TERMS)
    values.extend(as_list(boundaries.get("oldCategoryForbiddenTerms")))
    for item in as_list(trigger_plan.get("excludedKeywords")):
        if isinstance(item, dict):
            values.append(item.get("keyword"))
        else:
            values.append(item)
    return ordered_unique(values)


def text_matches_any(text: str, terms: list[str]) -> list[str]:
    return [term for term in terms if term and term in text]


def number_value(value: Any) -> int:
    try:
        return int(float(value or 0))
    except (TypeError, ValueError):
        return 0


def item_text(item: dict[str, Any]) -> str:
    values: list[Any] = [
        item.get("label"),
        item.get("term"),
        item.get("name"),
    ]
    values.extend(as_list(item.get("terms")))
    values.extend(as_list(item.get("sampleNoteIds")))
    return clean_text(" ".join(str(value) for value in values if value is not None))


def simple_text(value: Any) -> str:
    if isinstance(value, dict):
        return item_text(value)
    return clean_text(value)


def has_category_relevance(text: str, category_terms: list[str]) -> bool:
    return bool(text_matches_any(text, category_terms))


def has_old_category_leakage(text: str, old_terms: list[str]) -> bool:
    return bool(text_matches_any(text, old_terms))


def filter_string_list(
    values: list[Any],
    *,
    category_terms: list[str],
    old_terms: list[str],
    section: str,
    filtered_items: list[dict[str, Any]],
) -> list[str]:
    kept: list[str] = []
    for value in values:
        text = simple_text(value)
        if not text:
            continue
        old_hits = text_matches_any(text, old_terms)
        if old_hits:
            filtered_items.append({
                "section": section,
                "label": text,
                "reason": "old_category_leakage",
                "matchedTerms": old_hits,
            })
            continue
        category_hits = text_matches_any(text, category_terms)
        if not category_hits:
            filtered_items.append({
                "section": section,
                "label": text,
                "reason": "low_category_relevance",
                "matchedTerms": [],
            })
            continue
        kept.append(text)
    return ordered_unique(kept)


def filter_distribution_list(
    values: list[Any],
    *,
    category_terms: list[str],
    old_terms: list[str],
    section: str,
    filtered_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    for value in values:
        if not isinstance(value, dict):
            continue
        text = item_text(value)
        old_hits = text_matches_any(text, old_terms)
        if old_hits:
            filtered_items.append({
                "section": section,
                "label": clean_text(value.get("label")),
                "reason": "old_category_leakage",
                "matchedTerms": old_hits,
            })
            continue
        category_hits = text_matches_any(text, category_terms)
        if not category_hits:
            filtered_items.append({
                "section": section,
                "label": clean_text(value.get("label")),
                "reason": "low_category_relevance",
                "matchedTerms": [],
            })
            continue
        item = dict(value)
        item["categoryRelevanceTerms"] = category_hits[:12]
        kept.append(item)
    return kept


def manifest_persona_raw_available(manifest: dict[str, Any]) -> bool:
    for source in as_list(manifest.get("sources")):
        if not isinstance(source, dict) or source.get("platform") != "xhs":
            continue
        if any(isinstance(item, dict) and item.get("status") == "available" for item in as_list(source.get("userProfileFiles"))) and any(
            isinstance(item, dict) and item.get("status") == "available" for item in as_list(source.get("userPostedNoteFiles"))
        ):
            return True
    return False


def manifest_summary_counts(manifest: dict[str, Any]) -> dict[str, int]:
    counts = {
        "selectedAuthorCount": 0,
        "userInfoSuccessCount": 0,
        "postedNotesSuccessCount": 0,
        "merchantFilteredCount": 0,
    }
    for source in as_list(manifest.get("sources")):
        if not isinstance(source, dict) or source.get("platform") != "xhs":
            continue
        summary = as_dict(source.get("userProfileExecutionSummary"))
        counts["selectedAuthorCount"] += int(summary.get("selectedAuthorCount") or 0)
        counts["userInfoSuccessCount"] += int(summary.get("userInfoSuccessCount") or 0)
        counts["postedNotesSuccessCount"] += int(summary.get("postedNotesSuccessCount") or 0)
        counts["merchantFilteredCount"] += int(summary.get("filteredAccountCount") or 0)
    return counts


def resolve_file_path(artifact_root: Path, source: dict[str, Any], item: dict[str, Any]) -> Path:
    raw_path = clean_text(item.get("path"))
    if raw_path:
        return Path(raw_path)
    output_root = clean_text(source.get("outputRoot")) or str(artifact_root / "collection")
    return Path(output_root) / clean_text(item.get("fileName"))


def user_id_of(row: dict[str, Any]) -> str:
    user = as_dict(row.get("user"))
    return clean_text(row.get("userid") or row.get("user_id") or row.get("userId") or user.get("userid") or user.get("user_id"))


def note_items(row: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(row.get("notes"), list):
        return [item for item in row["notes"] if isinstance(item, dict)]
    if isinstance(row.get("items"), list):
        return [item for item in row["items"] if isinstance(item, dict)]
    data = as_dict(row.get("data"))
    if isinstance(data.get("notes"), list):
        return [item for item in data["notes"] if isinstance(item, dict)]
    if isinstance(data.get("items"), list):
        return [item for item in data["items"] if isinstance(item, dict)]
    return [row]


def note_id(note: dict[str, Any]) -> str:
    return clean_text(note.get("note_id") or note.get("noteId") or note.get("id"))


def note_text(note: dict[str, Any]) -> str:
    tags = " ".join(str(item) for item in as_list(note.get("tags")))
    return clean_text(
        " ".join([
            clean_text(note.get("title") or note.get("display_title")),
            clean_text(note.get("desc") or note.get("description") or note.get("content")),
            tags,
        ])
    )


def note_interaction(note: dict[str, Any]) -> int:
    return sum(
        number_value(note.get(key))
        for key in (
            "likes",
            "liked_count",
            "likedCount",
            "likeCount",
            "collected_count",
            "collectedCount",
            "comments_count",
            "comment_count",
            "commentCount",
            "share_count",
            "shareCount",
        )
    )


def load_posted_note_records(artifact_root: Path, manifest: dict[str, Any]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for source in as_list(manifest.get("sources")):
        if not isinstance(source, dict) or source.get("platform") != "xhs":
            continue
        for item in as_list(source.get("userPostedNoteFiles")):
            if not isinstance(item, dict) or item.get("status") != "available":
                continue
            path = resolve_file_path(artifact_root, source, item)
            for row in load_jsonl(path):
                row_user_id = user_id_of(row)
                for note in note_items(row):
                    text = note_text(note)
                    if not text:
                        continue
                    user_id = user_id_of(note) or row_user_id
                    records.append({
                        "userId": user_id,
                        "noteId": note_id(note),
                        "text": text,
                        "interaction": note_interaction(note),
                    })
    return records


def proof_standard_mappings(category_profile: dict[str, Any]) -> dict[str, list[str]]:
    mappings: dict[str, list[str]] = {}
    for proof in as_list(category_profile.get("proofStandards")):
        if not isinstance(proof, dict):
            continue
        label = clean_text(proof.get("label"))
        terms = ordered_unique([label, *as_list(proof.get("requiredEvidence"))])
        if not label or not terms:
            continue
        if "防滑" in label:
            mappings["防滑安全问题"] = ordered_unique([*terms, "滑倒", "不移位", "抓地"])
        elif "吸水" in label:
            mappings["吸水防湿问题"] = ordered_unique([*terms, "湿鞋", "雨天", "雪天", "水渍"])
        elif "刮泥" in label or "除尘" in label:
            mappings["刮泥除尘问题"] = ordered_unique([*terms, "泥沙", "耐脏", "脚底"])
        elif "门缝" in label or "不卡门" in label or "厚度" in label:
            mappings["门缝高度/不卡门问题"] = ordered_unique([*terms, "不卡门", "卡门", "开门"])
        elif "清洁" in label:
            mappings["易清洁问题"] = ordered_unique([*terms, "好清洗", "易清洗", "可擦", "免洗"])
        else:
            mappings[f"{label}问题"] = terms
    return mappings


def lane_label_mappings(lane_doc: dict[str, Any], category_profile: dict[str, Any]) -> dict[str, dict[str, list[str]]]:
    mappings = {"coreNeeds": {}, "scenes": {}, "purchaseBarriers": {}}
    for lane in as_list(lane_doc.get("hairTypeLanes")):
        if isinstance(lane, dict):
            label = clean_text(lane.get("label"))
            terms = ordered_unique([lane.get("label"), *as_list(lane.get("terms"))])
            if label and terms:
                mappings["coreNeeds"][label] = terms
    for label, terms in proof_standard_mappings(category_profile).items():
        mappings["coreNeeds"].setdefault(label, terms)
    for lane in as_list(lane_doc.get("scenarioLanes")):
        if isinstance(lane, dict):
            label = clean_text(lane.get("label"))
            terms = ordered_unique([lane.get("label"), *as_list(lane.get("terms"))])
            if label and terms:
                mappings["scenes"][label] = terms
    for proof in (
        ("门缝高度/不卡门问题", ["门缝", "厚度", "薄", "不卡门", "卡门", "开门"]),
        ("担心滑倒/移位", ["滑倒", "摔", "不移位", "移位", "防滑", "抓地"]),
        ("担心发霉藏污/难清洗", ["发霉", "发黑", "藏污", "细菌", "难清洗", "不好洗", "好清洗", "易清洗"]),
        ("担心吸水不够/湿鞋进门", ["湿鞋", "雨天", "雪天", "吸水", "水渍", "潮湿"]),
    ):
        mappings["purchaseBarriers"][proof[0]] = proof[1]
    return mappings


def build_raw_distribution(
    records: list[dict[str, Any]],
    mapping: dict[str, list[str]],
    *,
    old_terms: list[str],
    category_terms: list[str],
) -> list[dict[str, Any]]:
    relevant_records = [
        record for record in records
        if text_matches_any(record["text"], category_terms)
        and not text_matches_any(record["text"], old_terms)
    ]
    total_notes = len(relevant_records)
    total_users = len({record["userId"] for record in relevant_records if record.get("userId")})
    out: list[dict[str, Any]] = []
    for label, terms in mapping.items():
        matched = [
            record for record in relevant_records
            if text_matches_any(record["text"], terms)
        ]
        if not matched:
            continue
        note_ids = ordered_unique([record.get("noteId") for record in matched if record.get("noteId")])
        user_count = len({record["userId"] for record in matched if record.get("userId")})
        tf = sum(sum(record["text"].count(term) for term in terms if term) for record in matched)
        out.append({
            "label": label,
            "terms": terms,
            "sourceType": "raw_posted_note_category_rebuild",
            "proofPower": "context",
            "userCount": user_count,
            "userShare": safe_ratio(user_count, total_users),
            "noteCount": len(note_ids) or len(matched),
            "noteShare": safe_ratio(len(note_ids) or len(matched), total_notes),
            "tf": tf,
            "tfIdfScore": float(tf),
            "interactionTotal": sum(int(record["interaction"]) for record in matched),
            "sampleNoteIds": note_ids[:12],
            "categoryRelevanceTerms": text_matches_any(" ".join(record["text"] for record in matched), category_terms)[:12],
        })
    out.sort(key=lambda item: (-item["noteCount"], -item["interactionTotal"], item["label"]))
    return out


def rebuild_category_aware_labels(
    *,
    records: list[dict[str, Any]],
    lane_doc: dict[str, Any],
    category_profile: dict[str, Any],
    old_terms: list[str],
    category_terms: list[str],
) -> dict[str, Any]:
    mappings = lane_label_mappings(lane_doc, category_profile)
    distributions = {
        key: build_raw_distribution(records, mapping, old_terms=old_terms, category_terms=category_terms)
        for key, mapping in mappings.items()
    }
    relevant_records = [
        record for record in records
        if text_matches_any(record["text"], category_terms)
        and not text_matches_any(record["text"], old_terms)
    ]
    note_ids = ordered_unique([record.get("noteId") for record in relevant_records if record.get("noteId")])
    label_count = sum(len(items) for items in distributions.values())
    return {
        "enabled": True,
        "sourceType": "raw_posted_note_category_rebuild",
        "rawPostedNoteCount": len(records),
        "categoryRelevantRawPostedNoteCount": len(note_ids) or len(relevant_records),
        "categoryAwareRebuiltLabelCount": label_count,
        "dimensionDistributions": distributions,
        "supportingNoteRefs": note_ids[:80],
    }


def count_sampled_user_join_keys(segments: list[dict[str, Any]]) -> tuple[int, int]:
    total = 0
    with_key = 0
    for segment in segments:
        for user in as_list(segment.get("sampledUsers")):
            if not isinstance(user, dict):
                continue
            total += 1
            if clean_text(user.get("userId")):
                with_key += 1
    return total, with_key


def safe_ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 4) if denominator else 0.0


def section_note_count(items: list[Any]) -> int:
    total = 0
    for item in items:
        if isinstance(item, dict):
            try:
                total += int(item.get("noteCount") or 0)
            except (TypeError, ValueError):
                continue
    return total


def collect_support_note_ids(items: list[Any]) -> set[str]:
    note_ids: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        for note_id in as_list(item.get("sampleNoteIds")):
            text = clean_text(note_id)
            if text:
                note_ids.add(text)
    return note_ids


def clean_segment(
    segment: dict[str, Any],
    *,
    category_terms: list[str],
    old_terms: list[str],
    filtered_items: list[dict[str, Any]],
    category_rebuild: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    original_distribution = as_dict(segment.get("dimensionDistributions"))
    clean_distribution = {
        "coreNeeds": filter_distribution_list(
            as_list(original_distribution.get("coreNeeds")),
            category_terms=category_terms,
            old_terms=old_terms,
            section="dimensionDistributions.coreNeeds",
            filtered_items=filtered_items,
        ),
        "scenes": filter_distribution_list(
            as_list(original_distribution.get("scenes")),
            category_terms=category_terms,
            old_terms=old_terms,
            section="dimensionDistributions.scenes",
            filtered_items=filtered_items,
        ),
        "purchaseBarriers": filter_distribution_list(
            as_list(original_distribution.get("purchaseBarriers")),
            category_terms=category_terms,
            old_terms=old_terms,
            section="dimensionDistributions.purchaseBarriers",
            filtered_items=filtered_items,
        ),
    }
    clean_core_needs = [item.get("label") for item in clean_distribution["coreNeeds"] if clean_text(item.get("label"))]
    clean_scenes = [item.get("label") for item in clean_distribution["scenes"] if clean_text(item.get("label"))]
    clean_barriers = [item.get("label") for item in clean_distribution["purchaseBarriers"] if clean_text(item.get("label"))]
    if not clean_core_needs:
        clean_core_needs = filter_string_list(
            as_list(segment.get("coreNeeds")),
            category_terms=category_terms,
            old_terms=old_terms,
            section="coreNeeds",
            filtered_items=filtered_items,
        )
    if not clean_scenes:
        clean_scenes = filter_string_list(
            as_list(segment.get("scenes")),
            category_terms=category_terms,
            old_terms=old_terms,
            section="scenes",
            filtered_items=filtered_items,
        )
    if not clean_barriers:
        clean_barriers = filter_string_list(
            as_list(segment.get("purchaseBarriers")),
            category_terms=category_terms,
            old_terms=old_terms,
            section="purchaseBarriers",
            filtered_items=filtered_items,
        )
    clean_keywords = filter_string_list(
        as_list(segment.get("keywords")),
        category_terms=category_terms,
        old_terms=old_terms,
        section="keywords",
        filtered_items=filtered_items,
    )
    clean_keyword_stats = filter_distribution_list(
        as_list(segment.get("keywordStats")),
        category_terms=category_terms,
        old_terms=old_terms,
        section="keywordStats",
        filtered_items=filtered_items,
    )
    negative_expression_stats = filter_distribution_list(
        as_list(segment.get("negativeExpressionStats")),
        category_terms=category_terms,
        old_terms=old_terms,
        section="negativeExpressionStats",
        filtered_items=filtered_items,
    )
    rebuild = category_rebuild or {"enabled": False}
    rebuild_distributions = as_dict(rebuild.get("dimensionDistributions"))
    for key in ("coreNeeds", "scenes", "purchaseBarriers"):
        rebuilt_items = [
            item for item in as_list(rebuild_distributions.get(key))
            if isinstance(item, dict) and clean_text(item.get("label"))
        ]
        if rebuilt_items:
            existing_labels = {clean_text(item.get("label")) for item in clean_distribution[key]}
            clean_distribution[key].extend(
                item for item in rebuilt_items
                if clean_text(item.get("label")) not in existing_labels
            )
    clean_core_needs = [item.get("label") for item in clean_distribution["coreNeeds"] if clean_text(item.get("label"))]
    clean_scenes = [item.get("label") for item in clean_distribution["scenes"] if clean_text(item.get("label"))]
    clean_barriers = [item.get("label") for item in clean_distribution["purchaseBarriers"] if clean_text(item.get("label"))]
    evidence_roles = [role for role in as_list(segment.get("evidenceRoles")) if role in CONTEXT_ROLES]
    evidence_roles = evidence_roles or list(CONTEXT_ROLES)
    support_note_ids: set[str] = set()
    for items in clean_distribution.values():
        support_note_ids.update(collect_support_note_ids(items))
    support_note_ids.update(collect_support_note_ids(clean_keyword_stats))
    support_note_ids.update(collect_support_note_ids(negative_expression_stats))
    support_note_ids.update(set(as_list(rebuild.get("supportingNoteRefs"))))
    support_note_count = len(support_note_ids) or (
        sum(section_note_count(clean_distribution[key]) for key in clean_distribution)
        + section_note_count(clean_keyword_stats)
        + section_note_count(negative_expression_stats)
    )
    relevance_status = "accepted" if (clean_core_needs or clean_scenes or clean_barriers or clean_keywords) else "rejected"
    if relevance_status == "rejected":
        filtered_items.append({
            "section": "segment",
            "label": clean_text(segment.get("personaId")),
            "reason": "low_category_relevance",
            "matchedTerms": [],
        })
        return None
    cleaned = {
        "segmentId": clean_text(segment.get("segmentId") or segment.get("personaId")),
        "personaId": clean_text(segment.get("personaId")),
        "name": clean_text(segment.get("name")),
        "sourcePlatform": "xhs",
        "relevanceStatus": relevance_status,
        "coreNeeds": ordered_unique(clean_core_needs),
        "scenes": ordered_unique(clean_scenes),
        "purchaseBarriers": ordered_unique(clean_barriers),
        "keywords": clean_keywords,
        "dimensionDistributions": clean_distribution,
        "attributeDistributions": segment.get("attributeDistributions") or {},
        "engagementSummary": segment.get("engagementSummary") or {},
        "keywordStats": clean_keyword_stats,
        "negativeExpressionStats": negative_expression_stats,
        "categoryAwareRebuild": {
            "enabled": bool(rebuild.get("enabled")),
            "sourceType": clean_text(rebuild.get("sourceType")),
            "rawPostedNoteCount": int(rebuild.get("rawPostedNoteCount") or 0),
            "categoryRelevantRawPostedNoteCount": int(rebuild.get("categoryRelevantRawPostedNoteCount") or 0),
            "categoryAwareRebuiltLabelCount": int(rebuild.get("categoryAwareRebuiltLabelCount") or 0),
        },
        "historyNoteSelection": segment.get("historyNoteSelection") or {},
        "quality": {
            **as_dict(segment.get("quality")),
            "categoryRelevantSignalCount": len(clean_core_needs) + len(clean_scenes) + len(clean_barriers) + len(clean_keywords),
            "categoryRelevantDistributionNoteCount": support_note_count,
            "categoryAwareRebuiltLabelCount": int(rebuild.get("categoryAwareRebuiltLabelCount") or 0),
            "rawPostedNoteCount": int(rebuild.get("rawPostedNoteCount") or 0),
        },
        "evidenceRoles": evidence_roles,
        "sampledUsers": as_list(segment.get("sampledUsers")),
        "supportingUserRefs": [
            {"userId": clean_text(user.get("userId"))}
            for user in as_list(segment.get("sampledUsers"))
            if isinstance(user, dict) and clean_text(user.get("userId"))
        ],
        "supportingNoteRefs": ordered_unique([
            *support_note_ids,
        ]),
        "sourceRefs": as_list(segment.get("sourceRefs")),
        "confidence": clean_text(segment.get("confidence")),
    }
    return cleaned


def build_markdown(report: dict[str, Any]) -> str:
    metrics = as_dict(report.get("metrics"))
    lines = [
        "# XHS Persona Relevance Report",
        "",
        f"Task: `{report.get('taskId')}`",
        f"Status: `{report.get('status')}`",
        "",
        "## Metrics",
        "",
    ]
    for key in sorted(metrics):
        lines.append(f"- `{key}`: `{metrics[key]}`")
    lines.extend(["", "## Filtered Items", ""])
    filtered = as_list(report.get("filteredItems"))
    if not filtered:
        lines.append("- None")
    else:
        for item in filtered[:80]:
            lines.append(
                f"- `{item.get('reason')}` / `{item.get('section')}` / {item.get('label')} / terms={item.get('matchedTerms')}"
            )
    lines.extend(["", "## Data Gaps", ""])
    gaps = as_list(report.get("dataGaps"))
    if not gaps:
        lines.append("- None")
    else:
        lines.extend(f"- {gap}" for gap in gaps)
    return "\n".join(lines)


def build_cleanup(artifact_root: Path, *, rebuild_category_labels: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    manifest_path = artifact_root / "collection/raw_data_manifest.json"
    persona_path = artifact_root / "insight/social_persona_segments.json"
    category_profile_path = artifact_root / "strategy/category_profile.json"
    trigger_plan_path = artifact_root / "strategy/trigger_keyword_plan.json"
    lane_doc_path = artifact_root / "strategy/lane_taxonomy_resolved.json"
    evidence_pack_path = artifact_root / "evidence/evidence_pack.json"

    manifest = load_json(manifest_path)
    persona_doc = load_json(persona_path)
    category_profile = load_json(category_profile_path)
    trigger_plan = load_json(trigger_plan_path)
    lane_doc = load_json(lane_doc_path)

    category_terms = collect_category_terms(category_profile, trigger_plan, lane_doc)
    old_terms = collect_old_category_terms(category_profile, trigger_plan)
    filtered_items: list[dict[str, Any]] = []
    raw_posted_note_records = load_posted_note_records(artifact_root, manifest) if rebuild_category_labels else []
    category_rebuild = rebuild_category_aware_labels(
        records=raw_posted_note_records,
        lane_doc=lane_doc,
        category_profile=category_profile,
        old_terms=old_terms,
        category_terms=category_terms,
    ) if rebuild_category_labels else {"enabled": False}
    raw_segments = [segment for segment in as_list(persona_doc.get("segments")) if isinstance(segment, dict)]
    clean_segments = [
        cleaned for segment in raw_segments
        if (cleaned := clean_segment(
            segment,
            category_terms=category_terms,
            old_terms=old_terms,
            filtered_items=filtered_items,
            category_rebuild=category_rebuild,
        ))
    ]
    segment_payload = json.dumps(clean_segments, ensure_ascii=False)
    old_leakage_after = sum(segment_payload.count(term) for term in old_terms if term)
    demand_strength_leakage = segment_payload.count("demandStrength")
    total_users, users_with_key = count_sampled_user_join_keys(raw_segments)
    manifest_counts = manifest_summary_counts(manifest)
    raw_note_count = int(as_dict(persona_doc.get("quality")).get("sampledHistoryNoteCount") or 0)
    clean_note_count = sum(
        int(as_dict(segment.get("quality")).get("categoryRelevantDistributionNoteCount") or 0)
        for segment in clean_segments
    )
    raw_user_count = int(as_dict(persona_doc.get("quality")).get("sampleUserCount") or total_users)
    clean_user_count = max(
        [
            int(as_dict(segment.get("quality")).get("sampleUserCount") or 0)
            for segment in clean_segments
        ] or [0]
    )
    data_gaps: list[str] = []
    if not manifest_persona_raw_available(manifest):
        data_gaps.append("xhs_persona_raw_not_available")
    if not raw_segments:
        data_gaps.append("social_persona_segments_empty")
    if not clean_segments:
        data_gaps.append("clean_persona_segments_empty_after_relevance_filter")

    metrics = {
        "personaRawAvailable": manifest_persona_raw_available(manifest),
        "personaJoinKeyCoverageRate": safe_ratio(users_with_key, total_users),
        "oldCategoryPersonaLeakageCount": old_leakage_after,
        "personaDemandStrengthLeakageCount": demand_strength_leakage,
        "categoryRelevantUserRate": safe_ratio(clean_user_count, raw_user_count),
        "categoryRelevantHistoryNoteRate": safe_ratio(min(clean_note_count, raw_note_count), raw_note_count),
        "cleanPersonaSegmentCount": len(clean_segments),
        "merchantFilteredCount": int(as_dict(persona_doc.get("quality")).get("filteredMerchantCount") or manifest_counts["merchantFilteredCount"]),
        "rawPersonaSegmentCount": len(raw_segments),
        "filteredItemCount": len(filtered_items),
        "categoryAwareRebuildEnabled": bool(category_rebuild.get("enabled")),
        "rawPostedNoteCount": int(category_rebuild.get("rawPostedNoteCount") or 0),
        "categoryRelevantRawPostedNoteCount": int(category_rebuild.get("categoryRelevantRawPostedNoteCount") or 0),
        "categoryAwareRebuiltLabelCount": int(category_rebuild.get("categoryAwareRebuiltLabelCount") or 0),
    }
    hard_metrics_pass = (
        metrics["personaRawAvailable"]
        and metrics["personaJoinKeyCoverageRate"] >= 0.9
        and metrics["oldCategoryPersonaLeakageCount"] == 0
        and metrics["personaDemandStrengthLeakageCount"] == 0
        and clean_segments
    )
    has_clean_context_signal = any(
        segment.get("coreNeeds") or segment.get("scenes") or segment.get("purchaseBarriers")
        for segment in clean_segments
    )
    status = "passed" if hard_metrics_pass and has_clean_context_signal else "partial_pass" if clean_segments else "blocked"
    quality = {
        **metrics,
        "dataGaps": data_gaps,
        "categoryTerms": category_terms[:80],
    }
    clean_doc = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": clean_text(persona_doc.get("taskId") or manifest.get("taskId") or artifact_root.name),
        "skillName": "social-persona-segments",
        "artifactType": "social_persona_segments_clean",
        "createdAt": now_iso(),
        "sourcePlatform": "xhs",
        "inputRefs": {
            "rawDataManifestRef": "collection/raw_data_manifest.json",
            "socialPersonaSegmentsRef": "insight/social_persona_segments.json",
            "categoryProfileRef": "strategy/category_profile.json",
            "triggerKeywordPlanRef": "strategy/trigger_keyword_plan.json",
            "laneTaxonomyRef": "strategy/lane_taxonomy_resolved.json",
        },
        "category": {
            "categoryId": category_id(category_profile),
            "categoryName": category_name(category_profile),
        },
        "segments": clean_segments,
        "quality": quality,
    }
    report = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": clean_doc["taskId"],
        "artifactType": "social_persona_relevance_report",
        "createdAt": clean_doc["createdAt"],
        "status": status,
        "category": clean_doc["category"],
        "inputRefs": clean_doc["inputRefs"],
        "metrics": metrics,
        "filteredItems": filtered_items,
        "dataGaps": data_gaps,
        "rules": {
            "categoryTermsUsed": category_terms[:80],
            "oldCategoryTermsUsed": old_terms,
            "personaEvidenceBoundary": CONTEXT_ROLES,
            "categoryAwareRebuild": {
                "enabled": bool(category_rebuild.get("enabled")),
                "sourceType": clean_text(category_rebuild.get("sourceType")),
            },
        },
    }
    upstreams = [manifest_path, persona_path, category_profile_path, trigger_plan_path, lane_doc_path, evidence_pack_path]
    with_lineage(clean_doc, upstreams, artifact_root=artifact_root)
    with_lineage(report, upstreams, artifact_root=artifact_root)
    return clean_doc, report


def build(artifact_root: Path, *, rebuild_category_labels: bool = False) -> tuple[Path, Path, Path]:
    clean_doc, report = build_cleanup(artifact_root, rebuild_category_labels=rebuild_category_labels)
    clean_path = artifact_root / "insight/social_persona_segments_clean.json"
    report_path = artifact_root / "insight/social_persona_relevance_report.json"
    markdown_path = artifact_root / "insight/social_persona_relevance_report.md"
    write_json(clean_path, clean_doc)
    write_json(report_path, report)
    write_text(markdown_path, build_markdown(report))
    return clean_path, report_path, markdown_path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--rebuild-category-labels", action="store_true")
    args = parser.parse_args()
    clean_path, report_path, markdown_path = build(args.artifact_root, rebuild_category_labels=args.rebuild_category_labels)
    print(f"xhs persona cleanup: {clean_path}")
    print(f"xhs persona relevance report: {report_path}")
    print(f"xhs persona relevance report md: {markdown_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
