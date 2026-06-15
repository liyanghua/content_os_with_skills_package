#!/usr/bin/env python3
"""Build optional SocialPersonaSegments from XHS user profile/history raw data."""

from __future__ import annotations

import argparse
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


SCHEMA_VERSION = "0.1.0"
DEFAULT_SELECTION = {
    "mode": "hybrid",
    "topN": 20,
    "timeWindowDays": 180,
    "sortBy": "relevance_then_engagement",
    "fallback": "if_not_enough_notes_use_recent_topN",
    "minNotesForPersona": 8,
}

AUDIENCE_TERMS = {
    "发量焦虑": ["发量焦虑", "发量", "高颅顶", "发缝", "发际线", "头顶"],
    "遮白发": ["遮白发", "白发"],
    "年轻风格尝鲜": ["换造型", "空气刘海", "八字刘海", "旅行拍照", "上镜"],
}
SCENE_TERMS = {
    "通勤快速出门": ["通勤", "快速出门", "职场", "早八"],
    "旅行拍照": ["旅行", "拍照", "上镜"],
    "购买入口询问": ["链接", "哪里买", "购买入口", "价格", "色号"],
}
BARRIER_TERMS = {
    "怕假发感": ["假发感", "看得出", "不真实", "穿帮"],
    "怕厚重": ["厚重", "太厚", "闷", "不透气"],
    "担心不自然": ["不自然", "不服帖", "色差"],
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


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


def ordered_unique(values: list[Any], *, limit: int | None = None) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        text = clean_text(value)
        if text and text not in seen:
            seen.add(text)
            out.append(text)
        if limit is not None and len(out) >= limit:
            break
    return out


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_time(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        try:
            if value > 10_000_000_000:
                value = value / 1000
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        except (OSError, ValueError):
            return None
    text = str(value).strip()
    if not text:
        return None
    try:
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        dt = datetime.fromisoformat(text)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def resolve_file_path(output_root: Path, item: dict[str, Any]) -> Path:
    path = clean_text(item.get("path"))
    if path:
        return Path(path)
    return output_root / clean_text(item.get("fileName"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    buffer = ""
    decoder = json.JSONDecoder()
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        if not raw_line.strip():
            continue
        buffer = f"{buffer}\\n{raw_line}" if buffer else raw_line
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


def xhs_sources(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        source for source in as_list(manifest.get("sources"))
        if isinstance(source, dict) and source.get("platform") == "xhs"
    ]


def manifest_selection_policy(source: dict[str, Any]) -> dict[str, Any]:
    for item in as_list(source.get("userPostedNoteFiles")):
        if isinstance(item, dict) and isinstance(item.get("selectionPolicy"), dict):
            return {**DEFAULT_SELECTION, **item["selectionPolicy"]}
    return dict(DEFAULT_SELECTION)


def user_id_of(row: dict[str, Any]) -> str:
    return first_text(
        row.get("userid"),
        row.get("user_id"),
        row.get("userId"),
        row.get("id"),
        as_dict(row.get("user")).get("userid"),
        as_dict(row.get("user")).get("user_id"),
    )


def is_truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value in (None, "", 0, "0", "false", "False"):
        return False
    if isinstance(value, (dict, list)):
        return bool(value)
    return bool(str(value).strip())


def is_merchant_profile(profile: dict[str, Any]) -> bool:
    return any(
        is_truthy(profile.get(key))
        for key in (
            "brand_account_info",
            "brandAccountInfo",
            "buyer_info",
            "buyerInfo",
            "red_official_verified",
            "officialVerified",
            "official_seller",
            "officialSeller",
        )
    )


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


def note_user_id(row: dict[str, Any], note: dict[str, Any]) -> str:
    return first_text(
        note.get("userid"),
        note.get("user_id"),
        note.get("userId"),
        row.get("userid"),
        row.get("user_id"),
        row.get("userId"),
    )


def note_text(note: dict[str, Any]) -> str:
    tags = note.get("tags")
    return clean_text(" ".join([
        first_text(note.get("title"), note.get("display_title")),
        first_text(note.get("desc"), note.get("description"), note.get("content")),
        " ".join(str(item) for item in as_list(tags)),
    ]))


def engagement_score(note: dict[str, Any]) -> int:
    total = 0
    for key in (
        "liked_count",
        "likedCount",
        "likeCount",
        "likes",
        "collected_count",
        "collectedCount",
        "comments_count",
        "comment_count",
        "commentCount",
        "share_count",
        "shared_count",
        "shareCount",
    ):
        try:
            total += int(float(note.get(key) or 0))
        except (TypeError, ValueError):
            continue
    return total


def category_terms(manifest: dict[str, Any], category_profile: dict[str, Any]) -> list[str]:
    values: list[Any] = []
    for source in xhs_sources(manifest):
        values.extend(as_list(source.get("keywords")))
    values.append(category_profile.get("categoryName"))
    taxonomy = as_dict(category_profile.get("opportunityLaneTaxonomy"))
    for group in ("audienceLanes", "scenarioLanes", "hairTypeLanes", "craftLanes", "styleLanes"):
        for lane in as_list(taxonomy.get(group)):
            if isinstance(lane, dict):
                values.append(lane.get("label"))
                values.extend(as_list(lane.get("terms")))
    return ordered_unique(values)


def relevance_score(text: str, terms: list[str]) -> int:
    return sum(1 for term in terms if term and term in text)


def select_notes(
    notes: list[dict[str, Any]],
    *,
    policy: dict[str, Any],
    terms: list[str],
    now: datetime,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    top_n = int(policy.get("topN") or DEFAULT_SELECTION["topN"])
    days = int(policy.get("timeWindowDays") or DEFAULT_SELECTION["timeWindowDays"])
    min_notes = int(policy.get("minNotesForPersona") or DEFAULT_SELECTION["minNotesForPersona"])
    in_window: list[tuple[int, int, datetime, dict[str, Any]]] = []
    out_window = 0
    low_relevance = 0
    for item in notes:
        text = note_text(item)
        rel = relevance_score(text, terms)
        created = parse_time(first_text(item.get("createdAt"), item.get("time"), item.get("timestamp"))) or datetime.fromtimestamp(0, tz=timezone.utc)
        if (now - created).days > days:
            out_window += 1
            continue
        if rel <= 0:
            low_relevance += 1
        in_window.append((rel, engagement_score(item), created, item))
    relevant = [row for row in in_window if row[0] > 0]
    relevant.sort(key=lambda row: (-row[0], -row[1], -row[2].timestamp()))
    selected = [row[3] for row in relevant[:top_n]]
    if len(selected) < min_notes:
        selected_ids = {id(item) for item in selected}
        backfill = sorted(in_window, key=lambda row: (-row[2].timestamp(), -row[1]))
        for _rel, _eng, _created, item in backfill:
            if id(item) in selected_ids:
                continue
            selected.append(item)
            selected_ids.add(id(item))
            if len(selected) >= min(top_n, min_notes):
                break
    return selected[:top_n], {
        "filteredOutOfWindowCount": out_window,
        "filteredLowRelevanceCount": low_relevance,
    }


def profile_region(profile: dict[str, Any]) -> str:
    return first_text(profile.get("ip_location"), profile.get("ipLocation"), profile.get("location"), profile.get("region"))


def profile_nickname(profile: dict[str, Any]) -> str:
    return first_text(profile.get("nickname"), profile.get("name"), profile.get("nick_name"), default="未知用户")


def profile_gender(profile: dict[str, Any]) -> str:
    value = profile.get("gender")
    if value in (1, 2, "1", "2", "female", "女"):
        return "女"
    if value in (0, "0", "male", "男"):
        return "男"
    return first_text(value)


def profile_age(profile: dict[str, Any]) -> str:
    direct = first_text(profile.get("age"), profile.get("ageRange"), profile.get("age_tag"))
    if direct:
        return direct
    for tag in as_list(profile.get("tags")):
        text = first_text(as_dict(tag).get("name"), tag)
        if re.search(r"(Age\s*\d+|\d+\s*岁|\d+后)", text):
            return text
    return ""


def match_labels(texts: list[str], mapping: dict[str, list[str]]) -> list[str]:
    joined = " ".join(texts)
    labels = []
    for label, terms in mapping.items():
        if any(term in joined for term in terms):
            labels.append(label)
    return labels


def top_keywords(texts: list[str], terms: list[str]) -> list[str]:
    counts = Counter()
    joined = " ".join(texts)
    for term in terms:
        if term and term in joined:
            counts[term] += joined.count(term)
    return [term for term, _count in counts.most_common(12)]


def note_id_value(note: dict[str, Any]) -> str:
    return first_text(note.get("note_id"), note.get("noteId"), note.get("id"))


def term_frequency(text: str, terms: list[str]) -> int:
    return sum(text.count(term) for term in terms if term)


def idf_value(total_docs: int, doc_frequency: int) -> float:
    if total_docs <= 0 or doc_frequency <= 0:
        return 0.0
    return round(math.log((total_docs + 1) / (doc_frequency + 1)) + 1, 4)


def share_value(count: int, total: int) -> float:
    return round(count / total, 4) if total else 0.0


def build_label_distribution(
    records: list[dict[str, Any]],
    mapping: dict[str, list[str]],
) -> list[dict[str, Any]]:
    total_notes = len(records)
    total_users = len({record["userId"] for record in records})
    out: list[dict[str, Any]] = []
    for label, terms in mapping.items():
        matched = [
            record for record in records
            if term_frequency(record["text"], terms) > 0
        ]
        if not matched:
            continue
        tf = sum(term_frequency(record["text"], terms) for record in matched)
        note_count = len(matched)
        user_count = len({record["userId"] for record in matched})
        interaction_total = sum(int(record["interaction"]) for record in matched)
        idf = idf_value(total_notes, note_count)
        out.append({
            "label": label,
            "terms": terms,
            "userCount": user_count,
            "userShare": share_value(user_count, total_users),
            "noteCount": note_count,
            "noteShare": share_value(note_count, total_notes),
            "tf": tf,
            "idf": idf,
            "tfIdfScore": round(tf * idf, 4),
            "interactionTotal": interaction_total,
            "averageInteractionPerNote": round(interaction_total / note_count, 2) if note_count else 0,
            "audienceProfileDistribution": build_profile_distribution_from_records(matched),
            "sampleNoteIds": [record["noteId"] for record in matched[:8] if record.get("noteId")],
        })
    out.sort(key=lambda item: (-item["tfIdfScore"], -item["tf"], item["label"]))
    return out


def build_attribute_distribution(counts: Counter, total: int) -> list[dict[str, Any]]:
    return [
        {
            "label": label,
            "userCount": count,
            "userShare": share_value(count, total),
        }
        for label, count in counts.most_common()
    ]


def build_profile_distribution_from_records(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    users: dict[str, dict[str, Any]] = {}
    for record in records:
        user_id = str(record.get("userId") or "")
        if user_id and user_id not in users:
            users[user_id] = record
    total = len(users)
    gender_counts = Counter(record.get("gender") for record in users.values() if record.get("gender"))
    age_counts = Counter(record.get("ageTag") for record in users.values() if record.get("ageTag"))
    region_counts = Counter(record.get("region") for record in users.values() if record.get("region"))
    return {
        "gender": build_attribute_distribution(gender_counts, total),
        "ageTags": build_attribute_distribution(age_counts, total),
        "regions": build_attribute_distribution(region_counts, total),
    }


def build_keyword_stats(records: list[dict[str, Any]], terms: list[str]) -> list[dict[str, Any]]:
    total_notes = len(records)
    stats: list[dict[str, Any]] = []
    for term in terms:
        if not term:
            continue
        matched = [record for record in records if term in record["text"]]
        tf = sum(record["text"].count(term) for record in matched)
        if tf <= 0:
            continue
        doc_frequency = len(matched)
        idf = idf_value(total_notes, doc_frequency)
        stats.append({
            "term": term,
            "tf": tf,
            "documentFrequency": doc_frequency,
            "noteShare": share_value(doc_frequency, total_notes),
            "idf": idf,
            "tfIdfScore": round(tf * idf, 4),
            "interactionTotal": sum(int(record["interaction"]) for record in matched),
            "sampleNoteIds": [record["noteId"] for record in matched[:8] if record.get("noteId")],
        })
    stats.sort(key=lambda item: (-item["tfIdfScore"], -item["tf"], item["term"]))
    return stats[:30]


def build_engagement_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    interactions = [int(record["interaction"]) for record in records]
    total = sum(interactions)
    note_count = len(records)
    return {
        "userCount": len({record["userId"] for record in records}),
        "noteCount": note_count,
        "totalInteraction": total,
        "averageInteractionPerNote": round(total / note_count, 2) if note_count else 0,
        "maxInteractionNote": max(interactions) if interactions else 0,
    }


def top_note_payload(note: dict[str, Any]) -> dict[str, Any]:
    return {
        "noteId": note_id_value(note),
        "title": first_text(note.get("title"), note.get("display_title"), note.get("desc"), default="未命名笔记"),
        "createdAt": first_text(note.get("createdAt"), note.get("time"), note.get("timestamp")),
        "likedCount": first_text(note.get("liked_count"), note.get("likedCount"), note.get("likeCount"), note.get("likes"), default="0"),
    }


def build_segments(artifact_root: Path) -> dict[str, Any]:
    manifest_path = artifact_root / "collection/raw_data_manifest.json"
    if not manifest_path.exists():
        manifest_path = artifact_root / "collection/raw_data_manifest.json"
    manifest = load_json(manifest_path) if manifest_path.exists() else {"sources": []}
    category_profile = load_json(artifact_root / "strategy/category_profile.json") if (artifact_root / "strategy/category_profile.json").exists() else {}
    sources = xhs_sources(manifest)
    data_gaps: list[str] = []
    profiles: dict[str, dict[str, Any]] = {}
    notes_by_user: dict[str, list[dict[str, Any]]] = defaultdict(list)
    policy = dict(DEFAULT_SELECTION)
    max_persona_users = 100
    posted_notes_max_pages = 3
    max_posted_notes_per_user = 60
    for source in sources:
        output_root = Path(first_text(source.get("outputRoot"), default=str(artifact_root / "collection")))
        summary = as_dict(source.get("userProfileExecutionSummary"))
        max_persona_users = int(summary.get("maxPersonaUsers") or max_persona_users)
        posted_notes_max_pages = int(summary.get("postedNotesMaxPages") or posted_notes_max_pages)
        max_posted_notes_per_user = int(summary.get("maxPostedNotesPerUser") or max_posted_notes_per_user)
        policy = manifest_selection_policy(source)
        for item in as_list(source.get("userProfileFiles")):
            if not isinstance(item, dict) or item.get("status") != "available":
                continue
            for profile in load_jsonl(resolve_file_path(output_root, item)):
                uid = user_id_of(profile)
                if uid and uid not in profiles and len(profiles) < max_persona_users:
                    profiles[uid] = profile
        for item in as_list(source.get("userPostedNoteFiles")):
            if not isinstance(item, dict) or item.get("status") != "available":
                continue
            for row in load_jsonl(resolve_file_path(output_root, item)):
                for note in note_items(row):
                    uid = note_user_id(row, note)
                    if uid:
                        notes_by_user[uid].append(note)
    if not sources:
        data_gaps.append("缺 XHS raw_data_manifest source")
    if not profiles:
        data_gaps.append("缺 XHS 用户信息 raw")
    if not notes_by_user:
        data_gaps.append("缺 XHS 用户历史笔记 raw")

    terms = category_terms(manifest, category_profile)
    now = datetime(2026, 6, 9, tzinfo=timezone.utc)
    filtered_merchant_count = 0
    filtered_out_window = 0
    filtered_low_relevance = 0
    sampled_users: list[dict[str, Any]] = []
    all_selected_notes: list[dict[str, Any]] = []
    selected_note_records: list[dict[str, Any]] = []
    texts: list[str] = []
    gender_counts = Counter()
    age_counts = Counter()
    region_counts = Counter()
    for uid, profile in profiles.items():
        if is_merchant_profile(profile):
            filtered_merchant_count += 1
            continue
        user_notes = notes_by_user.get(uid, [])[:max_posted_notes_per_user]
        selected, counters = select_notes(user_notes, policy=policy, terms=terms, now=now)
        filtered_out_window += counters["filteredOutOfWindowCount"]
        filtered_low_relevance += counters["filteredLowRelevanceCount"]
        if not selected:
            continue
        all_selected_notes.extend(selected)
        note_texts = [note_text(item) for item in selected]
        texts.extend(note_texts)
        gender = profile_gender(profile)
        age = profile_age(profile)
        region = profile_region(profile)
        for item, text in zip(selected, note_texts):
            selected_note_records.append({
                "userId": uid,
                "noteId": note_id_value(item),
                "text": text,
                "interaction": engagement_score(item),
                "gender": gender,
                "ageTag": age,
                "region": region,
            })
        if gender:
            gender_counts[gender] += 1
        if age:
            age_counts[age] += 1
        if region:
            region_counts[region] += 1
        sampled_users.append({
            "userId": uid,
            "nickname": profile_nickname(profile),
            "region": region,
            "historyNoteCount": len(selected),
            "topHistoryNotes": [top_note_payload(item) for item in selected[:5]],
        })

    core_needs = match_labels(texts, AUDIENCE_TERMS)
    scenes = match_labels(texts, SCENE_TERMS)
    barriers = match_labels(texts, BARRIER_TERMS)
    keywords = top_keywords(texts, terms)
    dimension_distributions = {
        "coreNeeds": build_label_distribution(selected_note_records, AUDIENCE_TERMS),
        "scenes": build_label_distribution(selected_note_records, SCENE_TERMS),
        "purchaseBarriers": build_label_distribution(selected_note_records, BARRIER_TERMS),
    }
    keyword_stats = build_keyword_stats(selected_note_records, terms)
    negative_expression_stats = [
        {**item, "sourceType": "history_note"}
        for item in dimension_distributions["purchaseBarriers"]
    ]
    sample_user_count = len(sampled_users)
    sampled_note_count = len(all_selected_notes)
    if not sampled_users and profiles:
        data_gaps.append("XHS 用户画像 raw 存在，但没有可用于消费者画像的普通用户历史笔记")
    confidence = "high" if sample_user_count >= 30 and sampled_note_count >= 300 else "medium" if sample_user_count >= 1 and sampled_note_count >= 8 else "low"
    gender_total = sum(gender_counts.values())
    gender_ratio = " / ".join(f"{gender}{round(count / gender_total * 100)}%" for gender, count in gender_counts.items()) if gender_total else ""
    region_total = sum(region_counts.values())
    regions = [f"{region}{round(count / region_total * 100)}%" for region, count in region_counts.most_common(8)] if region_total else []
    attribute_distributions = {
        "gender": build_attribute_distribution(gender_counts, sample_user_count),
        "ageTags": build_attribute_distribution(age_counts, sample_user_count),
        "regions": build_attribute_distribution(region_counts, sample_user_count),
    }
    engagement_summary = build_engagement_summary(selected_note_records)
    segment = {
        "personaId": "persona_xhs_category_relevant_users",
        "name": "XHS 品类相关用户画像",
        "grade": "A" if confidence in {"medium", "high"} else "B",
        "share": "",
        "genderRatio": gender_ratio,
        "ageRange": "、".join(ordered_unique(list(age_counts.keys()), limit=6)),
        "regions": regions,
        "coreNeeds": core_needs or ["待补人群需求画像"],
        "scenes": scenes or ["待补场景画像"],
        "purchaseBarriers": barriers or ["待补购买顾虑画像"],
        "keywords": keywords,
        "dimensionDistributions": dimension_distributions,
        "attributeDistributions": attribute_distributions,
        "engagementSummary": engagement_summary,
        "keywordStats": keyword_stats,
        "negativeExpressionStats": negative_expression_stats,
        "priceBands": [],
        "actionHints": ["作为 audience lane 和 scenario lane 支持信号，不作为需求强度证据。"],
        "historyNoteSelection": policy,
        "quality": {
            "sampleUserCount": sample_user_count,
            "sampledHistoryNoteCount": sampled_note_count,
            "filteredMerchantCount": filtered_merchant_count,
            "filteredOutOfWindowCount": filtered_out_window,
            "filteredLowRelevanceCount": filtered_low_relevance,
            "dataGaps": data_gaps,
        },
        "evidenceRoles": ["audienceLaneSupport", "scenarioPreference", "contentExpressionPreference"],
        "sampledUsers": sampled_users,
        "sourceRefs": ["collection/raw_data_manifest.json#xhs_user_profile"],
        "confidence": confidence,
    }
    segments = [segment] if sampled_users else []
    quality = {
        "sampleUserCount": sample_user_count,
        "sampledHistoryNoteCount": sampled_note_count,
        "filteredMerchantCount": filtered_merchant_count,
        "filteredOutOfWindowCount": filtered_out_window,
        "filteredLowRelevanceCount": filtered_low_relevance,
        "dataGaps": data_gaps,
        "maxPersonaUsers": max_persona_users,
        "postedNotesMaxPages": posted_notes_max_pages,
        "maxPostedNotesPerUser": max_posted_notes_per_user,
    }
    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": first_text(manifest.get("taskId"), default=artifact_root.name),
        "skillName": "social-persona-segments",
        "createdAt": now_iso(),
        "sourcePlatform": "xhs",
        "inputRefs": {
            "rawDataManifestRef": "collection/raw_data_manifest.json",
            "categoryProfileRef": "strategy/category_profile.json" if (artifact_root / "strategy/category_profile.json").exists() else "",
        },
        "historyNoteSelection": policy,
        "segments": segments,
        "quality": quality,
    }


def build(artifact_root: Path) -> Path:
    doc = build_segments(artifact_root)
    output = artifact_root / "insight/social_persona_segments.json"
    with_lineage(
        doc,
        [
            artifact_root / "collection/raw_data_manifest.json",
            artifact_root / "strategy/category_profile.json",
        ],
        artifact_root=artifact_root,
    )
    write_json(output, doc)
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    output = build(args.artifact_root)
    print(f"social persona segments: {output}")


if __name__ == "__main__":
    main()
