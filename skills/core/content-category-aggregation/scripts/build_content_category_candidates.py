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
    parser.add_argument("--category-id", required=True)
    parser.add_argument("--category-name", required=True)
    parser.add_argument("--content-query", required=True)
    parser.add_argument("--collection-plan", type=Path, required=True)
    parser.add_argument("--raw-manifest", type=Path, required=True)
    parser.add_argument("--visual-cards", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--task-id", default="")
    parser.add_argument("--workspace-root", type=Path, default=Path.cwd())
    args = parser.parse_args()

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