#!/usr/bin/env python3
"""Build business-readable XHS audience persona groups from clean persona signals."""

from __future__ import annotations

import argparse
import json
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

GROUP_RULES = [
    {
        "groupId": "audience_persona_entryway_home_renovation",
        "label": "新家装修/玄关软装用户",
        "terms": ["新家", "装修", "自装", "玄关", "入户", "门口", "软装", "氛围感", "严丝合缝", "新中式"],
    },
    {
        "groupId": "audience_persona_entryway_pet_family",
        "label": "宠物家庭入户清洁用户",
        "terms": ["宠物", "小狗", "狗", "猫", "脚底", "泥", "宠物家庭", "毛孩子", "刮泥"],
    },
    {
        "groupId": "audience_persona_entryway_wet_area",
        "label": "浴室/湿区防滑吸水用户",
        "terms": ["浴室", "卫生间", "湿区", "吸水", "防滑", "滑倒", "雨天", "湿鞋", "水渍", "防水"],
    },
    {
        "groupId": "audience_persona_entryway_mud_cleaning",
        "label": "雨雪泥沙清洁用户",
        "terms": ["雨天", "雪天", "湿鞋", "泥沙", "刮泥", "除尘", "耐脏", "好清洁", "易清洁", "免洗", "可擦"],
    },
    {
        "groupId": "audience_persona_entryway_visual_home",
        "label": "颜值氛围型家居用户",
        "terms": ["颜值", "氛围感", "高级感", "可爱", "卡通", "图案", "软装", "奶油风", "原木风", "新中式"],
    },
]

REGION_DISPLAY_NAMES = {
    "Anhui": "安徽",
    "Beijing": "北京",
    "Chongqing": "重庆",
    "Fujian": "福建",
    "Gansu": "甘肃",
    "Guangdong": "广东",
    "Guangxi": "广西",
    "Guizhou": "贵州",
    "Hainan": "海南",
    "Hebei": "河北",
    "Heilongjiang": "黑龙江",
    "Henan": "河南",
    "Hubei": "湖北",
    "Hunan": "湖南",
    "Jiangsu": "江苏",
    "Jiangxi": "江西",
    "Jilin": "吉林",
    "Liaoning": "辽宁",
    "Neimenggu": "内蒙古",
    "Ningxia": "宁夏",
    "Qinghai": "青海",
    "Shaanxi": "陕西",
    "Shandong": "山东",
    "Shanghai": "上海",
    "Shanxi": "山西",
    "Sichuan": "四川",
    "Tianjin": "天津",
    "Xinjiang": "新疆",
    "Xizang": "西藏",
    "Yunnan": "云南",
    "Zhejiang": "浙江",
}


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


def first_text(*values: Any, default: str = "") -> str:
    for value in values:
        text = clean_text(value)
        if text:
            return text
    return default


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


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


def number_value(value: Any) -> int:
    try:
        return int(float(value or 0))
    except (TypeError, ValueError):
        return 0


def safe_ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 4) if denominator else 0.0


def text_matches(text: str, terms: list[str]) -> list[str]:
    return [term for term in terms if term and term in text]


def resolve_file_path(artifact_root: Path, source: dict[str, Any], item: dict[str, Any]) -> Path:
    raw_path = clean_text(item.get("path"))
    if raw_path:
        return Path(raw_path)
    output_root = clean_text(source.get("outputRoot"))
    base = Path(output_root) if output_root else artifact_root / "collection"
    return base / clean_text(item.get("fileName"))


def user_id_of(row: dict[str, Any]) -> str:
    user = as_dict(row.get("user"))
    return first_text(
        row.get("userid"),
        row.get("user_id"),
        row.get("userId"),
        row.get("id"),
        user.get("userid"),
        user.get("user_id"),
        user.get("userId"),
    )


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


def profile_region(profile: dict[str, Any]) -> str:
    return first_text(profile.get("ip_location"), profile.get("ipLocation"), profile.get("location"), profile.get("region"))


def profile_ref(profile: dict[str, Any], user_id: str) -> dict[str, str]:
    ref = {"userId": user_id}
    nickname = first_text(profile.get("nickname"), profile.get("name"), as_dict(profile.get("share_info")).get("title"))
    if nickname:
        ref["nickname"] = nickname
    return ref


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
    return first_text(note.get("note_id"), note.get("noteId"), note.get("id"))


def note_user_id(row: dict[str, Any], note: dict[str, Any]) -> str:
    note_user = as_dict(note.get("user"))
    row_user = as_dict(row.get("user"))
    return first_text(
        note.get("userid"),
        note.get("user_id"),
        note.get("userId"),
        note_user.get("userid"),
        note_user.get("user_id"),
        note_user.get("userId"),
        row.get("userid"),
        row.get("user_id"),
        row.get("userId"),
        row_user.get("userid"),
        row_user.get("user_id"),
        row_user.get("userId"),
    )


def note_text(note: dict[str, Any]) -> str:
    tags = " ".join(str(item) for item in as_list(note.get("tags")))
    return clean_text(
        " ".join([
            first_text(note.get("title"), note.get("display_title")),
            first_text(note.get("desc"), note.get("description"), note.get("content")),
            tags,
        ])
    )


def note_title(note: dict[str, Any]) -> str:
    return first_text(note.get("title"), note.get("display_title"), note.get("desc"), default="未命名笔记")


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


def category_block(category_profile: dict[str, Any]) -> dict[str, Any]:
    return as_dict(category_profile.get("category")) or category_profile


def category_name(category_profile: dict[str, Any]) -> str:
    return first_text(category_block(category_profile).get("categoryName"), category_profile.get("categoryName"))


def category_id(category_profile: dict[str, Any]) -> str:
    return first_text(category_block(category_profile).get("categoryId"), category_profile.get("categoryId"))


def collect_old_terms(category_profile: dict[str, Any], relevance_report: dict[str, Any]) -> list[str]:
    values: list[Any] = list(DEFAULT_OLD_CATEGORY_TERMS)
    values.extend(as_list(as_dict(category_profile.get("riskBoundaries")).get("oldCategoryForbiddenTerms")))
    values.extend(as_list(as_dict(relevance_report.get("rules")).get("oldCategoryTermsUsed")))
    return ordered_unique(values)


def collect_category_terms(clean_persona: dict[str, Any], category_profile: dict[str, Any], lane_doc: dict[str, Any]) -> list[str]:
    values: list[Any] = []
    category = category_block(category_profile)
    values.append(category.get("categoryName"))
    values.extend(as_list(category_profile.get("keywordSeeds")))
    values.extend(as_list(category_profile.get("coreTerms")))
    for group_name in ("audienceLanes", "scenarioLanes", "hairTypeLanes", "craftLanes", "styleLanes"):
        for lane in as_list(lane_doc.get(group_name)):
            if isinstance(lane, dict):
                values.append(lane.get("label"))
                values.extend(as_list(lane.get("terms")))
    for segment in as_list(clean_persona.get("segments")):
        if not isinstance(segment, dict):
            continue
        values.extend(as_list(segment.get("coreNeeds")))
        values.extend(as_list(segment.get("scenes")))
        values.extend(as_list(segment.get("purchaseBarriers")))
        distributions = as_dict(segment.get("dimensionDistributions"))
        for section in ("coreNeeds", "scenes", "purchaseBarriers"):
            for item in as_list(distributions.get(section)):
                if isinstance(item, dict):
                    values.append(item.get("label"))
                    values.extend(as_list(item.get("terms")))
    return ordered_unique(values)


def load_profiles(artifact_root: Path, manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
    profiles: dict[str, dict[str, Any]] = {}
    for source in as_list(manifest.get("sources")):
        if not isinstance(source, dict) or source.get("platform") != "xhs":
            continue
        for item in as_list(source.get("userProfileFiles")):
            if not isinstance(item, dict) or item.get("status") != "available":
                continue
            for row in load_jsonl(resolve_file_path(artifact_root, source, item)):
                uid = user_id_of(row)
                if uid:
                    profiles.setdefault(uid, row)
    return profiles


def load_note_records(
    artifact_root: Path,
    manifest: dict[str, Any],
    *,
    profiles: dict[str, dict[str, Any]],
    category_terms: list[str],
    old_terms: list[str],
    clean_supporting_note_ids: set[str],
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    seen_note_ids: set[str] = set()
    for source in as_list(manifest.get("sources")):
        if not isinstance(source, dict) or source.get("platform") != "xhs":
            continue
        for item in as_list(source.get("userPostedNoteFiles")):
            if not isinstance(item, dict) or item.get("status") != "available":
                continue
            for row in load_jsonl(resolve_file_path(artifact_root, source, item)):
                for note in note_items(row):
                    text = note_text(note)
                    if not text:
                        continue
                    old_hits = text_matches(text, old_terms)
                    if old_hits:
                        continue
                    nid = note_id(note)
                    if nid and nid in seen_note_ids:
                        continue
                    if not text_matches(text, category_terms) and nid not in clean_supporting_note_ids:
                        continue
                    uid = note_user_id(row, note)
                    if not uid:
                        continue
                    profile = profiles.get(uid, {})
                    records.append({
                        "userId": uid,
                        "noteId": nid,
                        "title": note_title(note),
                        "text": text,
                        "interaction": note_interaction(note),
                        "gender": profile_gender(profile),
                        "ageTag": profile_age(profile),
                        "region": profile_region(profile),
                    })
                    if nid:
                        seen_note_ids.add(nid)
    return records


def clean_supporting_note_ids(clean_persona: dict[str, Any]) -> set[str]:
    note_ids: set[str] = set()
    for segment in as_list(clean_persona.get("segments")):
        if not isinstance(segment, dict):
            continue
        for note_ref in as_list(segment.get("supportingNoteRefs")):
            text = clean_text(note_ref)
            if text:
                note_ids.add(text)
        distributions = as_dict(segment.get("dimensionDistributions"))
        for section in ("coreNeeds", "scenes", "purchaseBarriers"):
            for item in as_list(distributions.get(section)):
                if isinstance(item, dict):
                    note_ids.update(clean_text(note_id) for note_id in as_list(item.get("sampleNoteIds")) if clean_text(note_id))
    return note_ids


def distribution_items(clean_persona: dict[str, Any], section: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for segment in as_list(clean_persona.get("segments")):
        if not isinstance(segment, dict):
            continue
        distributions = as_dict(segment.get("dimensionDistributions"))
        for item in as_list(distributions.get(section)):
            if isinstance(item, dict) and clean_text(item.get("label")):
                items.append(item)
        if not items:
            for label in as_list(segment.get(section)):
                text = clean_text(label)
                if text:
                    items.append({"label": text, "terms": [text]})
    return items


def match_dimension_labels(records: list[dict[str, Any]], items: list[dict[str, Any]]) -> list[str]:
    text = " ".join(record["text"] for record in records)
    labels: list[str] = []
    for item in items:
        label = clean_text(item.get("label"))
        terms = ordered_unique([label, *as_list(item.get("terms"))])
        note_refs = {clean_text(note_id) for note_id in as_list(item.get("sampleNoteIds")) if clean_text(note_id)}
        record_note_ids = {record.get("noteId") for record in records}
        if text_matches(text, terms) or note_refs.intersection(record_note_ids):
            labels.append(label)
    return ordered_unique(labels, limit=6)


def attribute_distribution(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    users: dict[str, dict[str, Any]] = {}
    for record in records:
        uid = clean_text(record.get("userId"))
        if uid and uid not in users:
            users[uid] = record
    total = len(users)
    out: dict[str, list[dict[str, Any]]] = {}
    for key, field in (("gender", "gender"), ("ageTags", "ageTag"), ("regions", "region")):
        counts = Counter(clean_text(record.get(field)) for record in users.values() if clean_text(record.get(field)))
        out[key] = [
            {"label": label, "userCount": count, "userShare": safe_ratio(count, total)}
            for label, count in counts.most_common(12)
        ]
    return out


def display_attribute(label: str, kind: str) -> str:
    text = clean_text(label)
    if not text:
        return ""
    if kind == "region":
        return REGION_DISPLAY_NAMES.get(text, text)
    return text


def format_distribution(items: list[dict[str, Any]], *, kind: str = "", limit: int = 3) -> str:
    parts: list[str] = []
    for item in items[:limit]:
        label = display_attribute(clean_text(item.get("label")), kind)
        if not label:
            continue
        share = item.get("userShare")
        try:
            percent = round(float(share) * 100)
            parts.append(f"{label}{percent}%")
        except (TypeError, ValueError):
            parts.append(label)
    return "、".join(parts) if parts else "待补"


def audience_attribute_summary(distribution: dict[str, list[dict[str, Any]]]) -> dict[str, str]:
    gender = format_distribution(as_list(distribution.get("gender")), kind="gender")
    age_tags = format_distribution(as_list(distribution.get("ageTags")), kind="age")
    regions = format_distribution(as_list(distribution.get("regions")), kind="region")
    return {
        "gender": gender,
        "ageTags": age_tags,
        "regions": regions,
        "summaryText": f"性别：{gender}；年龄：{age_tags}；地域：{regions}",
    }


def display_combo_value(value: str, kind: str) -> str:
    text = display_attribute(value, kind)
    if text:
        return text
    if kind == "gender":
        return "性别待补"
    if kind == "age":
        return "年龄待补"
    if kind == "region":
        return "地域待补"
    return "待补"


def attribute_combination_distribution(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    users: dict[str, dict[str, Any]] = {}
    notes_by_user: dict[str, set[str]] = defaultdict(set)
    interactions_by_user: Counter[str] = Counter()
    for record in records:
        uid = clean_text(record.get("userId"))
        if not uid:
            continue
        users.setdefault(uid, record)
        note_id_value = clean_text(record.get("noteId"))
        if note_id_value:
            notes_by_user[uid].add(note_id_value)
        interactions_by_user[uid] += int(record.get("interaction") or 0)
    total_users = len(users)
    combo_users: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    for uid, record in users.items():
        combo = (
            clean_text(record.get("gender")),
            clean_text(record.get("ageTag")),
            clean_text(record.get("region")),
        )
        combo_users[combo].add(uid)
    items: list[dict[str, Any]] = []
    for combo, user_ids in combo_users.items():
        gender, age_tag, region = combo
        note_ids = set().union(*(notes_by_user[uid] for uid in user_ids)) if user_ids else set()
        complete_count = sum(1 for value in combo if value)
        items.append({
            "label": " · ".join([
                display_combo_value(gender, "gender"),
                display_combo_value(age_tag, "age"),
                display_combo_value(region, "region"),
            ]),
            "attributeCombo": {
                "gender": display_combo_value(gender, "gender"),
                "ageTag": display_combo_value(age_tag, "age"),
                "region": display_combo_value(region, "region"),
            },
            "attributeComboRaw": {
                "gender": gender,
                "ageTag": age_tag,
                "region": region,
            },
            "isComplete": complete_count == 3,
            "attributeCompleteness": round(complete_count / 3, 4),
            "userCount": len(user_ids),
            "userShare": safe_ratio(len(user_ids), total_users),
            "historyNoteCount": len(note_ids),
            "interactionTotal": sum(interactions_by_user[uid] for uid in user_ids),
            "supportingUserRefs": [{"userId": uid} for uid in sorted(user_ids)[:12]],
        })
    items.sort(
        key=lambda item: (
            -int(item.get("userCount") or 0),
            -float(item.get("attributeCompleteness") or 0),
            -int(item.get("historyNoteCount") or 0),
            clean_text(item.get("label")),
        )
    )
    return items


def top_distribution_item(distribution: dict[str, list[dict[str, Any]]], key: str, kind: str) -> tuple[str, int, float]:
    items = as_list(distribution.get(key))
    if not items:
        return display_combo_value("", kind), 0, 0
    item = items[0]
    label = display_combo_value(clean_text(item.get("label")), kind)
    return label, number_value(item.get("userCount")), float(item.get("userShare") or 0)


def dominant_persona_group(
    group_label: str,
    distribution: dict[str, list[dict[str, Any]]],
    combos: list[dict[str, Any]],
    total_users: int,
) -> dict[str, Any]:
    if not combos and total_users <= 0:
        return {
            "label": f"属性待补 · {group_label}",
            "attributeCombo": {"gender": "性别待补", "ageTag": "年龄待补", "region": "地域待补"},
            "userCount": 0,
            "userShare": 0,
            "selectionRule": "top_marginal_gender_age_region",
            "proofPower": "context",
        }
    gender, gender_count, gender_share = top_distribution_item(distribution, "gender", "gender")
    age_tag, age_count, age_share = top_distribution_item(distribution, "ageTags", "age")
    region, region_count, region_share = top_distribution_item(distribution, "regions", "region")
    dominant_exact_combo = combos[0] if combos else {}
    return {
        "label": f"{gender} · {age_tag} · {region} · {group_label}",
        "attributeCombo": {
            "gender": gender,
            "ageTag": age_tag,
            "region": region,
        },
        "attributeSupport": {
            "gender": {"userCount": gender_count, "userShare": round(gender_share, 4)},
            "ageTag": {"userCount": age_count, "userShare": round(age_share, 4)},
            "region": {"userCount": region_count, "userShare": round(region_share, 4)},
        },
        "userCount": total_users,
        "userShare": 1.0 if total_users else 0,
        "selectionRule": "top_marginal_gender_age_region",
        "dominantExactCombination": {
            "label": dominant_exact_combo.get("label"),
            "attributeCombo": dominant_exact_combo.get("attributeCombo"),
            "userCount": dominant_exact_combo.get("userCount"),
            "userShare": dominant_exact_combo.get("userShare"),
        },
        "proofPower": "context",
    }


def expression_style(records: list[dict[str, Any]]) -> list[str]:
    text = " ".join(record["text"] for record in records)
    styles: list[str] = []
    if text_matches(text, ["氛围感", "软装", "高级感", "可爱", "图案", "新中式", "原木风", "奶油风"]):
        styles.append("颜值/软装表达")
    if text_matches(text, ["不卡门", "防滑", "吸水", "耐脏", "好清洁", "刮泥", "滑倒"]):
        styles.append("问题解决/避坑表达")
    if text_matches(text, ["新家", "装修", "宠物", "雨天", "浴室", "玄关"]):
        styles.append("生活场景记录")
    return styles or ["待补表达风格样本"]


def build_group(
    rule: dict[str, Any],
    records: list[dict[str, Any]],
    profiles: dict[str, dict[str, Any]],
    clean_persona: dict[str, Any],
) -> dict[str, Any] | None:
    matched = [record for record in records if text_matches(record["text"], as_list(rule.get("terms")))]
    if not matched:
        return None
    user_ids = ordered_unique([record.get("userId") for record in matched if record.get("userId")])
    note_ids = ordered_unique([record.get("noteId") for record in matched if record.get("noteId")])
    core_needs = match_dimension_labels(matched, distribution_items(clean_persona, "coreNeeds"))
    scenes = match_dimension_labels(matched, distribution_items(clean_persona, "scenes"))
    barriers = match_dimension_labels(matched, distribution_items(clean_persona, "purchaseBarriers"))
    if not (core_needs or scenes):
        return None
    attr_distribution = attribute_distribution(matched)
    combo_distribution = attribute_combination_distribution(matched)
    sample_notes = [
        {
            "noteId": record["noteId"],
            "title": record["title"],
            "matchedTerms": text_matches(record["text"], as_list(rule.get("terms")))[:8],
            "interaction": int(record.get("interaction") or 0),
        }
        for record in matched[:8]
        if record.get("noteId")
    ]
    return {
        "groupId": clean_text(rule.get("groupId")),
        "label": clean_text(rule.get("label")),
        "sourcePlatform": "xhs",
        "proofPower": "context",
        "userCount": len(user_ids),
        "historyNoteCount": len(note_ids) or len(matched),
        "interactionTotal": sum(int(record.get("interaction") or 0) for record in matched),
        "attributeDistribution": attr_distribution,
        "audienceAttributeSummary": audience_attribute_summary(attr_distribution),
        "attributeCombinationDistribution": combo_distribution[:12],
        "dominantPersonaGroup": dominant_persona_group(
            clean_text(rule.get("label")),
            attr_distribution,
            combo_distribution,
            len(user_ids),
        ),
        "coreNeeds": core_needs,
        "scenes": scenes,
        "purchaseBarriers": barriers,
        "expressionStyle": expression_style(matched),
        "supportingUserRefs": [
            profile_ref(profiles.get(user_id, {}), user_id)
            for user_id in user_ids[:20]
        ],
        "supportingNoteRefs": note_ids[:30],
        "sampleNotes": sample_notes,
        "dataGaps": [],
    }


def count_text_occurrences(payload: Any, terms: list[str]) -> int:
    text = json.dumps(payload, ensure_ascii=False)
    return sum(text.count(term) for term in terms if term)


def attribute_coverage(groups: list[dict[str, Any]], field: str) -> float:
    total = sum(int(group.get("userCount") or 0) for group in groups)
    covered = 0
    for group in groups:
        dist = as_list(as_dict(group.get("attributeDistribution")).get(field))
        if dist:
            covered += int(group.get("userCount") or 0)
    return safe_ratio(covered, total)


def dominant_persona_group_coverage(groups: list[dict[str, Any]]) -> float:
    if not groups:
        return 0
    covered = [
        group for group in groups
        if as_dict(group.get("dominantPersonaGroup")).get("label")
        and as_dict(group.get("dominantPersonaGroup")).get("proofPower") == "context"
    ]
    return safe_ratio(len(covered), len(groups))


def build_markdown(doc: dict[str, Any]) -> str:
    quality = as_dict(doc.get("quality"))
    lines = [
        "# Audience Persona Groups Report",
        "",
        f"Task: `{doc.get('taskId')}`",
        f"Category: `{as_dict(doc.get('category')).get('categoryName')}` / `{as_dict(doc.get('category')).get('categoryId')}`",
        "",
        "## Metrics",
        "",
    ]
    for key in sorted(quality):
        lines.append(f"- `{key}`: `{quality[key]}`")
    lines.extend(["", "## Groups", ""])
    groups = as_list(doc.get("groups"))
    if not groups:
        lines.append("- None")
    for group in groups:
        attr_summary = as_dict(group.get("audienceAttributeSummary"))
        dominant_group = as_dict(group.get("dominantPersonaGroup"))
        lines.append(
            f"- **{group.get('label')}**: users={group.get('userCount')}, notes={group.get('historyNoteCount')}, "
            f"主画像：{dominant_group.get('label', '待补')}；"
            f"属性：{attr_summary.get('summaryText', '待补')}；"
            f"needs={','.join(as_list(group.get('coreNeeds'))[:3])}, scenes={','.join(as_list(group.get('scenes'))[:3])}"
        )
    gaps = as_list(quality.get("dataGaps"))
    lines.extend(["", "## Data Gaps", ""])
    lines.extend([f"- {gap}" for gap in gaps] or ["- None"])
    return "\n".join(lines)


def build_doc(artifact_root: Path) -> dict[str, Any]:
    manifest_path = artifact_root / "collection/raw_data_manifest.json"
    clean_persona_path = artifact_root / "insight/social_persona_segments_clean.json"
    relevance_report_path = artifact_root / "insight/social_persona_relevance_report.json"
    category_profile_path = artifact_root / "strategy/category_profile.json"
    lane_doc_path = artifact_root / "strategy/lane_taxonomy_resolved.json"

    manifest = load_json(manifest_path)
    clean_persona = load_json(clean_persona_path)
    relevance_report = load_json(relevance_report_path)
    category_profile = load_json(category_profile_path)
    lane_doc = load_json(lane_doc_path)
    old_terms = collect_old_terms(category_profile, relevance_report)
    category_terms = collect_category_terms(clean_persona, category_profile, lane_doc)
    support_note_ids = clean_supporting_note_ids(clean_persona)
    profiles = load_profiles(artifact_root, manifest)
    records = load_note_records(
        artifact_root,
        manifest,
        profiles=profiles,
        category_terms=category_terms,
        old_terms=old_terms,
        clean_supporting_note_ids=support_note_ids,
    )
    groups = [
        group for rule in GROUP_RULES
        if (group := build_group(rule, records, profiles, clean_persona))
    ]
    groups.sort(key=lambda group: (-int(group.get("userCount") or 0), -int(group.get("historyNoteCount") or 0), group.get("label")))
    evidence_ready = [
        group for group in groups
        if group.get("supportingUserRefs") and group.get("supportingNoteRefs") and (group.get("coreNeeds") or group.get("scenes"))
    ]
    data_gaps: list[str] = []
    if not profiles:
        data_gaps.append("xhs_user_profiles_missing")
    if not records:
        data_gaps.append("xhs_category_relevant_history_notes_missing")
    if not groups and records:
        data_gaps.append("audience_persona_group_rules_no_match")
    quality = {
        "audiencePersonaGroupCount": len(groups),
        "personaGroupEvidenceCoverageRate": safe_ratio(len(evidence_ready), len(groups)),
        "personaGroupAttributeCoverage": {
            "gender": attribute_coverage(groups, "gender"),
            "ageTags": attribute_coverage(groups, "ageTags"),
            "regions": attribute_coverage(groups, "regions"),
        },
        "dominantPersonaGroupCoverageRate": dominant_persona_group_coverage(groups),
        "oldCategoryPersonaLeakageCount": count_text_occurrences(groups, old_terms),
        "personaGroupDemandStrengthLeakageCount": count_text_occurrences(groups, ["demandStrength"]),
        "rawProfileCount": len(profiles),
        "categoryRelevantHistoryNoteCount": len(records),
        "dataGaps": data_gaps,
    }
    doc = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": first_text(clean_persona.get("taskId"), manifest.get("taskId"), default=artifact_root.name),
        "skillName": "social-persona-segments",
        "artifactType": "audience_persona_groups",
        "createdAt": now_iso(),
        "sourcePlatform": "xhs",
        "inputRefs": {
            "rawDataManifestRef": "collection/raw_data_manifest.json",
            "socialPersonaSegmentsCleanRef": "insight/social_persona_segments_clean.json",
            "socialPersonaRelevanceReportRef": "insight/social_persona_relevance_report.json",
            "categoryProfileRef": "strategy/category_profile.json",
            "laneTaxonomyRef": "strategy/lane_taxonomy_resolved.json",
        },
        "category": {
            "categoryName": category_name(category_profile) or as_dict(clean_persona.get("category")).get("categoryName"),
            "categoryId": category_id(category_profile) or as_dict(clean_persona.get("category")).get("categoryId"),
        },
        "groupingPolicy": {
            "method": "deterministic_term_rules",
            "evidenceBoundary": "audience/context only; not direct demand proof",
            "ruleCount": len(GROUP_RULES),
        },
        "groups": groups,
        "quality": quality,
    }
    with_lineage(
        doc,
        [manifest_path, clean_persona_path, relevance_report_path, category_profile_path, lane_doc_path],
        artifact_root=artifact_root,
    )
    return doc


def build(artifact_root: Path) -> tuple[Path, Path]:
    doc = build_doc(artifact_root)
    output_path = artifact_root / "insight/audience_persona_groups.json"
    report_path = artifact_root / "insight/audience_persona_groups_report.md"
    write_json(output_path, doc)
    write_text(report_path, build_markdown(doc))
    return output_path, report_path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    output_path, report_path = build(args.artifact_root)
    print(f"audience persona groups: {output_path}")
    print(f"audience persona groups report: {report_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
