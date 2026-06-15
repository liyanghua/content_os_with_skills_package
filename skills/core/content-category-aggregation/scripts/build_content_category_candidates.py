#!/usr/bin/env python3
"""Build category-scoped content evidence candidates from visual collection cards.

This script is category-binding only. It does not infer demand, insights, opportunities, or scores.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FORBIDDEN_TERMS = ["机会", "洞察", "评分", "商业建议", "opportunity", "insight", "score"]


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        text = line.strip()
        if not text:
            continue
        item = json.loads(text)
        if not isinstance(item, dict):
            raise ValueError(f"{path}:{line_no}: line must be an object")
        item["_rawLine"] = line_no
        rows.append(item)
    return rows


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def clean_text(value: Any) -> str:
    return str(value or "").strip()


def first_text(*values: Any) -> str:
    for value in values:
        text = clean_text(value)
        if text:
            return text
    return ""


def safe_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def resolve_manifest_file(source: dict[str, Any], file_item: dict[str, Any]) -> Path:
    path_text = clean_text(file_item.get("path"))
    if path_text:
        return Path(path_text)
    output_root = Path(clean_text(source.get("outputRoot")))
    return output_root / clean_text(file_item.get("fileName"))


def category_from_profile_doc(doc: dict[str, Any]) -> dict[str, str]:
    category = doc.get("category") if isinstance(doc.get("category"), dict) else doc
    category_id = first_text(category.get("categoryId"), category.get("id"), doc.get("categoryId"))
    category_name = first_text(category.get("categoryName"), category.get("name"), doc.get("categoryName"))
    if not category_id or not category_name:
        raise ValueError("category profile must include categoryId and categoryName")
    return {"categoryId": category_id, "categoryName": category_name}


def note_id_from_row(row: dict[str, Any]) -> str:
    return first_text(row.get("note_id"), row.get("noteId"), row.get("id"))


def comment_id_from_row(row: dict[str, Any]) -> str:
    return first_text(row.get("comment_id"), row.get("commentId"), row.get("id"))


def first_image_url(row: dict[str, Any]) -> str:
    images = row.get("images_list")
    if isinstance(images, list):
        for image in images:
            if isinstance(image, dict):
                url = first_text(image.get("url"), image.get("imageUrl"))
                if url:
                    return url
    video = as_dict(row.get("video_info_v2"))
    thumbnail = as_dict(as_dict(video.get("image")).get("thumbnail"))
    return first_text(thumbnail.get("url"), as_dict(video.get("image")).get("thumbnail"), row.get("coverUrl"))


def rel_or_str(path: str, base: Path) -> str:
    if not path:
        return ""
    p = Path(path)
    try:
        return str(p.relative_to(base))
    except ValueError:
        return str(p)


def category_ref(category_id: str, category_name: str) -> dict[str, str]:
    return {"categoryId": category_id, "categoryName": category_name}


def tikhub_xhs_content_candidate(
    *,
    category_id: str,
    category_name: str,
    collection_task_id: str,
    source: dict[str, Any],
    note: dict[str, Any],
    note_index: int,
    raw_path: Path,
    workspace_root: Path,
) -> dict[str, Any]:
    user = as_dict(note.get("user"))
    content_id = note_id_from_row(note)
    keyword = first_text(note.get("sourceKeyword"), *(source.get("keywords") if isinstance(source.get("keywords"), list) else []))
    return {
        "candidateId": f"xhs_tikhub_content_{note_index + 1:04d}",
        "evidenceType": "contentEvidence",
        "subType": "platform_content",
        "claim": "内容平台笔记提供场景、表达和素材上下文。",
        "facts": {
            "contentId": content_id,
            "title": first_text(note.get("display_title"), note.get("title")),
            "desc": note.get("desc") or "",
            "createdAt": note.get("createdAt") or note.get("timestamp") or note.get("create_time"),
            "sourceKeyword": keyword,
            "authorUserId": first_text(user.get("userid"), user.get("user_id")),
            "authorRedId": user.get("red_id") or "",
            "authorNickname": user.get("nickname") or "",
            "coverUrl": first_image_url(note),
            "likedCount": safe_int(note.get("liked_count")),
            "collectedCount": safe_int(note.get("collected_count")),
            "commentCount": safe_int(note.get("comments_count")),
            "shareCount": safe_int(note.get("shared_count")),
            "contentType": note.get("type") or "",
        },
        "categoryRef": category_ref(category_id, category_name),
        "sourceRef": {
            "collectionTaskId": collection_task_id,
            "platform": "xhs",
            "channel": "xhs",
            "toolAdapter": source.get("toolAdapter") or "tikhub",
            "keyword": keyword,
            "contentId": content_id,
            "rawPath": rel_or_str(str(raw_path), workspace_root),
            "rawLine": note.get("_rawLine"),
        },
        "confidence": "high",
        "limitations": ["Content record shows platform expression and reach context, not verified user demand by itself."],
    }


def tikhub_xhs_engagement_candidate(
    *,
    category_id: str,
    category_name: str,
    collection_task_id: str,
    source: dict[str, Any],
    note: dict[str, Any],
    note_index: int,
    raw_path: Path,
    workspace_root: Path,
) -> dict[str, Any]:
    content_id = note_id_from_row(note)
    keyword = first_text(note.get("sourceKeyword"), *(source.get("keywords") if isinstance(source.get("keywords"), list) else []))
    return {
        "candidateId": f"xhs_tikhub_engagement_{note_index + 1:04d}",
        "evidenceType": "engagementEvidence",
        "subType": "platform_content_engagement",
        "claim": "内容互动指标提供热度代理。",
        "facts": {
            "contentId": content_id,
            "sourceKeyword": keyword,
            "likedCount": safe_int(note.get("liked_count")),
            "collectedCount": safe_int(note.get("collected_count")),
            "commentCount": safe_int(note.get("comments_count")),
            "shareCount": safe_int(note.get("shared_count")),
        },
        "categoryRef": category_ref(category_id, category_name),
        "sourceRef": {
            "collectionTaskId": collection_task_id,
            "platform": "xhs",
            "channel": "xhs",
            "toolAdapter": source.get("toolAdapter") or "tikhub",
            "keyword": keyword,
            "contentId": content_id,
            "rawPath": rel_or_str(str(raw_path), workspace_root),
            "rawLine": note.get("_rawLine"),
        },
        "confidence": "medium",
        "limitations": ["Engagement is a reach and interaction proxy, not purchase intent or demand strength."],
    }


def tikhub_xhs_comment_candidate(
    *,
    category_id: str,
    category_name: str,
    collection_task_id: str,
    source: dict[str, Any],
    comment: dict[str, Any],
    comment_index: int,
    raw_path: Path,
    workspace_root: Path,
) -> dict[str, Any]:
    user = as_dict(comment.get("user"))
    content_id = first_text(comment.get("note_id"), comment.get("contentId"))
    comment_id = comment_id_from_row(comment)
    keyword = first_text(comment.get("sourceKeyword"), *(source.get("keywords") if isinstance(source.get("keywords"), list) else []))
    return {
        "candidateId": f"xhs_tikhub_comment_{comment_index + 1:04d}",
        "evidenceType": "commentEvidence",
        "subType": "platform_comment",
        "claim": "评论原文提供可追溯用户表达。",
        "facts": {
            "contentId": content_id,
            "commentId": comment_id,
            "content": comment.get("content") or "",
            "createdAt": comment.get("createdAt") or comment.get("time"),
            "ipLocation": comment.get("ip_location") or comment.get("ipLocation") or "",
            "likeCount": safe_int(comment.get("like_count")),
            "subCommentCount": safe_int(comment.get("sub_comment_count")),
            "parentCommentId": comment.get("parent_comment_id") or "0",
            "authorUserId": first_text(user.get("userid"), user.get("user_id")),
            "authorRedId": user.get("red_id") or "",
            "authorNickname": user.get("nickname") or "",
            "sourceKeyword": keyword,
            "sourceNoteTitle": comment.get("sourceNoteTitle") or "",
        },
        "categoryRef": category_ref(category_id, category_name),
        "sourceRef": {
            "collectionTaskId": collection_task_id,
            "platform": "xhs",
            "channel": "xhs",
            "toolAdapter": source.get("toolAdapter") or "tikhub",
            "keyword": keyword,
            "contentId": content_id,
            "commentId": comment_id,
            "commentUserRedId": user.get("red_id") or "",
            "rawPath": rel_or_str(str(raw_path), workspace_root),
            "rawLine": comment.get("_rawLine"),
        },
        "confidence": "high",
        "limitations": ["Comment text is raw user expression; downstream logic decides demand strength and scenario role."],
    }


def content_candidate(
    *,
    task_id: str,
    category_id: str,
    category_name: str,
    collection_task_id: str,
    platform: str,
    query: str,
    visual_cards_path: str,
    card: dict[str, Any],
    card_index: int,
    workspace_root: Path,
) -> dict[str, Any]:
    raw_refs = card.get("rawRefs") if isinstance(card.get("rawRefs"), dict) else {}
    content_id = str(card.get("id") or "")
    return {
        "candidateId": f"content_platform_content_{card_index + 1:04d}",
        "evidenceType": "contentEvidence",
        "subType": "platform_content",
        "facts": {
            "contentId": content_id,
            "title": card.get("title") or "",
            "desc": card.get("desc") or "",
            "createdAt": card.get("createdAt"),
            "sourceKeyword": card.get("sourceKeyword") or query,
            "authorNickname": ((card.get("author") or {}).get("nickname") if isinstance(card.get("author"), dict) else ""),
            "awemeUrl": ((card.get("links") or {}).get("awemeUrl") if isinstance(card.get("links"), dict) else ""),
            "coverUrl": ((card.get("media") or {}).get("coverUrl") if isinstance(card.get("media"), dict) else ""),
        },
        "categoryRef": category_ref(category_id, category_name),
        "sourceRef": {
            "collectionTaskId": collection_task_id,
            "platform": platform,
            "query": query,
            "visualCardsPath": visual_cards_path,
            "cardIndex": card_index,
            "contentId": content_id,
            "rawPath": rel_or_str(str(raw_refs.get("contentFile") or ""), workspace_root),
            "rawLine": raw_refs.get("contentLine"),
        },
        "confidence": "high" if raw_refs.get("contentFile") and raw_refs.get("contentLine") else "medium",
        "limitations": ["Content record shows platform expression and reach context, not verified user demand by itself."],
    }


def engagement_candidate(
    *,
    category_id: str,
    category_name: str,
    collection_task_id: str,
    platform: str,
    query: str,
    visual_cards_path: str,
    card: dict[str, Any],
    card_index: int,
    workspace_root: Path,
) -> dict[str, Any]:
    raw_refs = card.get("rawRefs") if isinstance(card.get("rawRefs"), dict) else {}
    metrics = card.get("metrics") if isinstance(card.get("metrics"), dict) else {}
    content_id = str(card.get("id") or "")
    return {
        "candidateId": f"content_platform_engagement_{card_index + 1:04d}",
        "evidenceType": "engagementEvidence",
        "subType": "platform_content_engagement",
        "facts": {
            "contentId": content_id,
            "sourceKeyword": card.get("sourceKeyword") or query,
            "likedCount": metrics.get("likedCount", 0),
            "collectedCount": metrics.get("collectedCount", 0),
            "commentCount": metrics.get("commentCount", 0),
            "shareCount": metrics.get("shareCount", 0),
        },
        "categoryRef": category_ref(category_id, category_name),
        "sourceRef": {
            "collectionTaskId": collection_task_id,
            "platform": platform,
            "query": query,
            "visualCardsPath": visual_cards_path,
            "cardIndex": card_index,
            "contentId": content_id,
            "rawPath": rel_or_str(str(raw_refs.get("contentFile") or ""), workspace_root),
            "rawLine": raw_refs.get("contentLine"),
        },
        "confidence": "medium",
        "limitations": ["Engagement is a reach and interaction proxy, not purchase intent or demand strength."],
    }


def comment_candidate(
    *,
    category_id: str,
    category_name: str,
    collection_task_id: str,
    platform: str,
    query: str,
    visual_cards_path: str,
    card: dict[str, Any],
    card_index: int,
    comment: dict[str, Any],
    comment_index: int,
    workspace_root: Path,
) -> dict[str, Any]:
    raw_refs = card.get("rawRefs") if isinstance(card.get("rawRefs"), dict) else {}
    content_id = str(card.get("id") or "")
    return {
        "candidateId": f"content_platform_comment_{card_index + 1:04d}_{comment_index + 1:04d}",
        "evidenceType": "commentEvidence",
        "subType": "platform_comment",
        "facts": {
            "contentId": content_id,
            "commentId": comment.get("commentId") or "",
            "content": comment.get("content") or "",
            "createdAt": comment.get("createdAt"),
            "ipLocation": comment.get("ipLocation") or "",
            "likeCount": comment.get("likeCount", 0),
            "subCommentCount": comment.get("subCommentCount", 0),
            "parentCommentId": comment.get("parentCommentId") or "0",
            "authorNickname": ((comment.get("author") or {}).get("nickname") if isinstance(comment.get("author"), dict) else ""),
        },
        "categoryRef": category_ref(category_id, category_name),
        "sourceRef": {
            "collectionTaskId": collection_task_id,
            "platform": platform,
            "query": query,
            "visualCardsPath": visual_cards_path,
            "cardIndex": card_index,
            "contentId": content_id,
            "commentId": comment.get("commentId") or "",
            "rawPath": rel_or_str(str(raw_refs.get("commentFile") or ""), workspace_root),
            "rawLine": comment.get("rawLine"),
        },
        "confidence": "high" if raw_refs.get("commentFile") and comment.get("rawLine") else "medium",
        "limitations": ["Comment text is raw user expression; demand strength must be judged downstream."],
    }


def build_outputs(args: argparse.Namespace) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    collection_plan = load_json(args.collection_plan)
    raw_manifest = load_json(args.raw_manifest)
    visual_cards = load_json(args.visual_cards)

    source = visual_cards.get("source") if isinstance(visual_cards.get("source"), dict) else {}
    cards = visual_cards.get("cards") if isinstance(visual_cards.get("cards"), list) else []
    collection_task_id = str(visual_cards.get("taskId") or raw_manifest.get("taskId") or collection_plan.get("taskId") or "")
    task_id = args.task_id or f"category_{args.category_id}_{collection_task_id}"
    platform = str(source.get("platform") or "")
    query = args.content_query or str(source.get("query") or "")
    keywords = [query] if query else []
    output_root = str(source.get("outputRoot") or "")

    manifest = {
        "taskId": task_id,
        "skillName": "content-category-aggregation",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "categoryProfile": {
            "categoryId": args.category_id,
            "categoryName": args.category_name,
            "contentQuery": query,
            "contentKeywords": keywords,
            "shelfCategoryName": args.category_name,
        },
        "sourceCollections": [{
            "collectionTaskId": collection_task_id,
            "platform": platform,
            "query": query,
            "contentFile": rel_or_str(str(Path(output_root) / "search_contents_2026-05-30.jsonl") if output_root else "", args.workspace_root),
            "commentFile": rel_or_str(str(Path(output_root) / "search_comments_2026-05-30.jsonl") if output_root else "", args.workspace_root),
            "visualCardsPath": rel_or_str(str(args.visual_cards), args.workspace_root),
            "contentCount": len(cards),
            "commentCount": sum(len(card.get("comments", [])) for card in cards if isinstance(card, dict) and isinstance(card.get("comments"), list)),
        }],
        "aggregationRules": {
            "matchType": "explicit_category_profile",
            "doNotInferCategory": True,
        },
        "warnings": [],
    }

    visual_cards_path = rel_or_str(str(args.visual_cards), args.workspace_root)
    candidates: list[dict[str, Any]] = []
    for card_index, card in enumerate(cards):
        if not isinstance(card, dict):
            continue
        candidates.append(content_candidate(
            task_id=task_id,
            category_id=args.category_id,
            category_name=args.category_name,
            collection_task_id=collection_task_id,
            platform=platform,
            query=query,
            visual_cards_path=visual_cards_path,
            card=card,
            card_index=card_index,
            workspace_root=args.workspace_root,
        ))
        candidates.append(engagement_candidate(
            category_id=args.category_id,
            category_name=args.category_name,
            collection_task_id=collection_task_id,
            platform=platform,
            query=query,
            visual_cards_path=visual_cards_path,
            card=card,
            card_index=card_index,
            workspace_root=args.workspace_root,
        ))
        comments = card.get("comments") if isinstance(card.get("comments"), list) else []
        for comment_index, comment in enumerate(comments):
            if isinstance(comment, dict):
                candidates.append(comment_candidate(
                    category_id=args.category_id,
                    category_name=args.category_name,
                    collection_task_id=collection_task_id,
                    platform=platform,
                    query=query,
                    visual_cards_path=visual_cards_path,
                    card=card,
                    card_index=card_index,
                    comment=comment,
                    comment_index=comment_index,
                    workspace_root=args.workspace_root,
                ))

    by_type = Counter(str(item.get("evidenceType")) for item in candidates)
    candidate_doc = {
        "taskId": task_id,
        "skillName": "content-category-aggregation",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "categoryProfile": manifest["categoryProfile"],
        "source": {
            "provider": "mediacrawler",
            "platform": platform,
            "visualCardsPath": visual_cards_path,
        },
        "evidenceCandidates": candidates,
        "quality": {
            "candidateCount": len(candidates),
            "byEvidenceType": dict(sorted(by_type.items())),
            "warnings": [],
        },
    }

    quality = {
        "taskId": task_id,
        "skillName": "content-category-aggregation",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "categoryProfile": category_ref(args.category_id, args.category_name),
        "sourceSummary": {
            "contentCount": len(cards),
            "commentCount": by_type.get("commentEvidence", 0),
            "candidateCount": len(candidates),
        },
        "coverage": "medium" if cards else "low",
        "traceability": "high" if candidates and all(item.get("sourceRef") for item in candidates) else "low",
        "knownGaps": raw_manifest.get("dataGaps", []) if isinstance(raw_manifest.get("dataGaps"), list) else [],
        "warnings": [],
    }

    validate_candidates(candidate_doc)
    return manifest, candidate_doc, quality


def build_from_tikhub_xhs_manifest(
    *,
    artifact_root: Path,
    raw_manifest_path: Path,
    category_profile_path: Path,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    raw_manifest = load_json(raw_manifest_path)
    category = category_from_profile_doc(load_json(category_profile_path))
    sources = raw_manifest.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("raw manifest sources must be non-empty")
    source = next(
        (
            item for item in sources
            if isinstance(item, dict)
            and item.get("platform") == "xhs"
            and item.get("loader") == "tikhub_xhs_content_loader"
        ),
        None,
    )
    if not isinstance(source, dict):
        raise ValueError("raw manifest must include an xhs tikhub_xhs_content_loader source")

    content_files = [item for item in as_list(source.get("contentFiles")) if isinstance(item, dict) and item.get("status") == "available"]
    comment_files = [item for item in as_list(source.get("commentFiles")) if isinstance(item, dict) and item.get("status") == "available"]
    notes: list[tuple[dict[str, Any], Path]] = []
    comments: list[tuple[dict[str, Any], Path]] = []
    for file_item in content_files:
        raw_path = resolve_manifest_file(source, file_item)
        if raw_path.exists():
            notes.extend((row, raw_path) for row in read_jsonl(raw_path))
    for file_item in comment_files:
        raw_path = resolve_manifest_file(source, file_item)
        if raw_path.exists():
            comments.extend((row, raw_path) for row in read_jsonl(raw_path))

    collection_task_id = str(raw_manifest.get("taskId") or "")
    category_id = category["categoryId"]
    category_name = category["categoryName"]
    keywords = [str(item) for item in as_list(source.get("keywords")) if str(item).strip()]

    candidates: list[dict[str, Any]] = []
    for note_index, (note, raw_path) in enumerate(notes):
        candidates.append(tikhub_xhs_content_candidate(
            category_id=category_id,
            category_name=category_name,
            collection_task_id=collection_task_id,
            source=source,
            note=note,
            note_index=note_index,
            raw_path=raw_path,
            workspace_root=artifact_root,
        ))
        candidates.append(tikhub_xhs_engagement_candidate(
            category_id=category_id,
            category_name=category_name,
            collection_task_id=collection_task_id,
            source=source,
            note=note,
            note_index=note_index,
            raw_path=raw_path,
            workspace_root=artifact_root,
        ))
    for comment_index, (comment, raw_path) in enumerate(comments):
        candidates.append(tikhub_xhs_comment_candidate(
            category_id=category_id,
            category_name=category_name,
            collection_task_id=collection_task_id,
            source=source,
            comment=comment,
            comment_index=comment_index,
            raw_path=raw_path,
            workspace_root=artifact_root,
        ))

    by_type = Counter(str(item.get("evidenceType")) for item in candidates)
    manifest = {
        "taskId": collection_task_id,
        "skillName": "content-category-aggregation",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "categoryProfile": {
            "categoryId": category_id,
            "categoryName": category_name,
            "contentQuery": " / ".join(keywords),
            "contentKeywords": keywords,
            "shelfCategoryName": category_name,
        },
        "sourceCollections": [{
            "collectionTaskId": collection_task_id,
            "platform": "xhs",
            "toolAdapter": source.get("toolAdapter") or "tikhub",
            "query": " / ".join(keywords),
            "keywords": keywords,
            "rawManifestPath": rel_or_str(str(raw_manifest_path), artifact_root),
            "contentCount": len(notes),
            "commentCount": len(comments),
        }],
        "aggregationRules": {
            "matchType": "explicit_category_profile",
            "doNotInferCategory": True,
            "rawLoader": "tikhub_xhs_content_loader",
        },
        "warnings": [],
    }
    candidate_doc = {
        "taskId": collection_task_id,
        "skillName": "content-category-aggregation",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "categoryProfile": manifest["categoryProfile"],
        "source": {
            "provider": "tikhub",
            "platform": "xhs",
            "rawManifestPath": rel_or_str(str(raw_manifest_path), artifact_root),
        },
        "evidenceCandidates": candidates,
        "quality": {
            "candidateCount": len(candidates),
            "byEvidenceType": dict(sorted(by_type.items())),
            "warnings": [],
        },
    }
    quality = {
        "taskId": collection_task_id,
        "skillName": "content-category-aggregation",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "categoryProfile": category_ref(category_id, category_name),
        "sourceSummary": {
            "contentCount": len(notes),
            "commentCount": len(comments),
            "candidateCount": len(candidates),
        },
        "coverage": "medium" if notes else "low",
        "traceability": "high" if candidates and all(item.get("sourceRef") for item in candidates) else "low",
        "knownGaps": raw_manifest.get("dataGaps", []) if isinstance(raw_manifest.get("dataGaps"), list) else [],
        "warnings": [],
    }
    validate_candidates(candidate_doc)
    return manifest, candidate_doc, quality


def validate_candidates(candidate_doc: dict[str, Any]) -> None:
    for item in candidate_doc.get("evidenceCandidates", []):
        if not item.get("categoryRef") or not item.get("sourceRef"):
            raise ValueError("all candidates must include categoryRef and sourceRef")
    text = json.dumps(candidate_doc, ensure_ascii=False)
    hits = [term for term in FORBIDDEN_TERMS if term.lower() in text.lower()]
    if hits:
        raise ValueError(f"forbidden terms found in content candidates: {hits}")


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build category-scoped content evidence candidates.")
    parser.add_argument("--artifact-root", type=Path)
    parser.add_argument("--category-id")
    parser.add_argument("--category-name")
    parser.add_argument("--content-query", default="")
    parser.add_argument("--collection-plan", type=Path)
    parser.add_argument("--raw-manifest", type=Path)
    parser.add_argument("--visual-cards", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--category-profile", type=Path)
    parser.add_argument("--task-id", default="")
    parser.add_argument("--workspace-root", type=Path, default=Path.cwd())
    args = parser.parse_args()

    if args.artifact_root and not args.visual_cards:
        artifact_root = args.artifact_root
        raw_manifest = args.raw_manifest or artifact_root / "collection/xhs_content_raw_manifest.json"
        category_profile = args.category_profile or artifact_root / "strategy/category_profile.json"
        output_dir = args.output_dir or artifact_root / "category"
        manifest, candidates, quality = build_from_tikhub_xhs_manifest(
            artifact_root=artifact_root,
            raw_manifest_path=raw_manifest,
            category_profile_path=category_profile,
        )
        output_dir.mkdir(parents=True, exist_ok=True)
        write_json(output_dir / "category_content_manifest.json", manifest)
        write_json(output_dir / "content_evidence_candidates.json", candidates)
        write_json(output_dir / "category_content_quality_report.json", quality)
        print(f"category content manifest: {output_dir / 'category_content_manifest.json'}")
        print(f"content evidence candidates: {output_dir / 'content_evidence_candidates.json'}")
        print(f"category content quality report: {output_dir / 'category_content_quality_report.json'}")
        print(f"candidateCount={candidates['quality']['candidateCount']} byType={candidates['quality']['byEvidenceType']}")
        return

    for arg_name in ("category_id", "category_name", "content_query", "collection_plan", "raw_manifest", "visual_cards", "output_dir"):
        if not getattr(args, arg_name):
            parser.error(f"--{arg_name.replace('_', '-')} is required unless --artifact-root is provided")

    manifest, candidates, quality = build_outputs(args)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_json(args.output_dir / "category_content_manifest.json", manifest)
    write_json(args.output_dir / "content_evidence_candidates.json", candidates)
    write_json(args.output_dir / "category_content_quality_report.json", quality)

    print(f"category content manifest: {args.output_dir / 'category_content_manifest.json'}")
    print(f"content evidence candidates: {args.output_dir / 'content_evidence_candidates.json'}")
    print(f"category content quality report: {args.output_dir / 'category_content_quality_report.json'}")
    print(f"candidateCount={candidates['quality']['candidateCount']} byType={candidates['quality']['byEvidenceType']}")


if __name__ == "__main__":
    main()
