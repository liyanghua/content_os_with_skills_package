#!/usr/bin/env python3
"""Collect XHS content notes and note comments from TikHub app_v2 endpoints.

This collector writes raw JSONL files and a source manifest. It does not infer
insights, opportunities, scores, or demand strength.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


BASE_URL = "https://api.tikhub.dev"
SCHEMA_VERSION = "2.0"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def date_label_today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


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


def iso_from_timestamp(value: Any) -> str:
    if value in (None, ""):
        return ""
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return clean_text(value)
    if numeric > 10_000_000_000:
        numeric = numeric / 1000
    try:
        return datetime.fromtimestamp(numeric, tz=timezone.utc).isoformat()
    except (OSError, ValueError):
        return ""


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            count += 1
    return count


def unwrap_tikhub_payload(payload: dict[str, Any]) -> dict[str, Any]:
    data = as_dict(payload.get("data"))
    if isinstance(data.get("data"), dict):
        return as_dict(data["data"])
    return data or payload


def normalize_search_response(payload: dict[str, Any]) -> dict[str, Any]:
    body = as_dict(payload.get("data")) or payload
    nested = as_dict(body.get("data"))
    if nested:
        merged = dict(nested)
        for key in ("search_id", "next_page", "page"):
            if key in body and key not in merged:
                merged[key] = body[key]
        return merged
    return body


def note_from_search_item(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        return {}
    note = item.get("note")
    return note if isinstance(note, dict) else item


def note_id(note: dict[str, Any]) -> str:
    return first_text(note.get("note_id"), note.get("noteId"), note.get("id"))


def note_comment_count(note: dict[str, Any]) -> int:
    return safe_int(note.get("comments_count") or note.get("comment_count") or note.get("commentCount"))


def normalize_comments_response(payload: dict[str, Any]) -> dict[str, Any]:
    return unwrap_tikhub_payload(payload)


def comment_items(response: dict[str, Any]) -> list[dict[str, Any]]:
    return [item for item in as_list(response.get("comments")) if isinstance(item, dict)]


class TikHubXHSContentClient:
    def __init__(self, *, api_key: str, base_url: str = BASE_URL, timeout: int = 60) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _build_url(self, endpoint: str, params: dict[str, Any]) -> str:
        path = endpoint if endpoint.startswith("/") else f"/{endpoint}"
        if self.base_url.endswith("/api") and path.startswith("/api/"):
            path = path[len("/api"):]
        query = urllib.parse.urlencode({key: value for key, value in params.items() if value is not None})
        url = f"{self.base_url}{path}"
        return f"{url}?{query}" if query else url

    def _build_request(self, endpoint: str, params: dict[str, Any]) -> urllib.request.Request:
        return urllib.request.Request(
            self._build_url(endpoint, params),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "*/*",
                "User-Agent": "curl/8.7.1",
            },
            method="GET",
        )

    def _get(self, endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
        request = self._build_request(endpoint, params)
        with urllib.request.urlopen(request, timeout=self.timeout) as response:  # noqa: S310 - explicit API collector.
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError(f"TikHub response root must be object: {endpoint}")
        return payload

    def search_notes(self, *, keyword: str, page: int, page_size: int, sort_type: str, time_filter: str) -> dict[str, Any]:
        raw = self._get(
            "/api/v1/xiaohongshu/app_v2/search_notes",
            {
                "keyword": keyword,
                "page": page,
                "sort_type": sort_type,
                "time_filter": time_filter,
                "source": "explore_feed",
                "ai_mode": 0,
            },
        )
        return normalize_search_response(raw)

    def get_note_comments(self, note_id: str, *, cursor: str = "") -> dict[str, Any]:
        raw = self._get(
            "/api/v1/xiaohongshu/app_v2/get_note_comments",
            {"note_id": note_id, "cursor": cursor},
        )
        return normalize_comments_response(raw)


def collect_search_notes(
    *,
    client: Any,
    keywords: list[str],
    search_pages: int,
    search_page_size: int,
    sort_type: str,
    time_filter: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    seen_note_ids: set[str] = set()
    for keyword in keywords:
        page = 1
        while page <= search_pages:
            try:
                response = client.search_notes(
                    keyword=keyword,
                    page=page,
                    page_size=search_page_size,
                    sort_type=sort_type,
                    time_filter=time_filter,
                )
            except Exception as exc:  # pragma: no cover - runtime failure path.
                failures.append({"keyword": keyword, "page": page, "error": str(exc)})
                break
            items = as_list(response.get("items"))
            for item in items:
                note = note_from_search_item(item)
                nid = note_id(note)
                if not note or not nid or nid in seen_note_ids:
                    continue
                seen_note_ids.add(nid)
                row = dict(note)
                row["note_id"] = nid
                row["sourceKeyword"] = keyword
                row["searchPage"] = page
                row.setdefault("createdAt", iso_from_timestamp(note.get("timestamp") or note.get("time") or note.get("create_time")))
                rows.append(row)
            next_page = response.get("next_page")
            if not next_page or not items:
                break
            try:
                page = int(next_page)
            except (TypeError, ValueError):
                page += 1
    return rows, failures


def collect_note_comments(
    *,
    client: Any,
    notes: list[dict[str, Any]],
    comments_max_pages: int,
    max_comment_notes: int,
) -> tuple[list[dict[str, Any]], int, list[dict[str, Any]], list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    stop_reasons: list[dict[str, Any]] = []
    success_notes = 0
    comment_note_count = 0
    for note in notes:
        nid = note_id(note)
        if not nid or note_comment_count(note) <= 0:
            continue
        if comment_note_count >= max_comment_notes:
            break
        comment_note_count += 1
        cursor = ""
        note_success = False
        for page in range(1, comments_max_pages + 1):
            try:
                response = client.get_note_comments(nid, cursor=cursor)
            except Exception as exc:  # pragma: no cover - runtime failure path.
                failures.append({"noteId": nid, "page": page, "error": str(exc)})
                stop_reasons.append({"noteId": nid, "reason": "request_failed", "page": page})
                break
            comments = comment_items(response)
            if not comments:
                stop_reasons.append({"noteId": nid, "reason": "empty_page", "page": page})
                break
            for comment in comments:
                row = dict(comment)
                row.setdefault("note_id", nid)
                row["sourceKeyword"] = note.get("sourceKeyword")
                row["sourceNoteTitle"] = first_text(note.get("display_title"), note.get("title"))
                row.setdefault("createdAt", iso_from_timestamp(comment.get("time") or comment.get("create_time")))
                rows.append(row)
                note_success = True
            if not response.get("has_more"):
                stop_reasons.append({"noteId": nid, "reason": "no_more", "page": page})
                break
            cursor = first_text(response.get("cursor"))
            if not cursor:
                stop_reasons.append({"noteId": nid, "reason": "missing_cursor", "page": page})
                break
        else:
            stop_reasons.append({"noteId": nid, "reason": "max_pages", "page": comments_max_pages})
        if note_success:
            success_notes += 1
    return rows, success_notes, stop_reasons, failures


def build_raw_manifest(
    *,
    task_id: str,
    keywords: list[str],
    collection_dir: Path,
    date_label: str,
    note_count: int,
    comment_count: int,
    summary: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": task_id,
        "collector": "tikhub",
        "collectorVersion": "app_v2",
        "collectedAt": now_iso(),
        "sources": [
            {
                "datasetId": "xhs_content_tikhub",
                "platform": "xhs",
                "toolAdapter": "tikhub",
                "jobType": "keyword_search",
                "keywords": keywords,
                "outputRoot": str(collection_dir),
                "contentFiles": [
                    {
                        "fileName": f"xhs_content_notes_{date_label}.jsonl",
                        "format": "jsonl",
                        "recordCount": note_count,
                        "status": "available" if note_count else "missing",
                        "idKey": "note_id",
                        "capturedAt": now_iso(),
                    }
                ],
                "commentFiles": [
                    {
                        "fileName": f"xhs_note_comments_{date_label}.jsonl",
                        "format": "jsonl",
                        "recordCount": comment_count,
                        "status": "available" if comment_count else "missing",
                        "joinKey": "note_id",
                        "capturedAt": now_iso(),
                    }
                ],
                "loader": "tikhub_xhs_content_loader",
                "contentIdKey": "note_id",
                "commentJoinKey": "note_id",
                "contentCommentExecutionSummary": summary,
                "status": "completed" if note_count and comment_count else "partial",
            }
        ],
        "overallStatus": "completed" if note_count and comment_count else "partial",
        "dataGaps": [],
    }


def build_data_gap_report(task_id: str, summary: dict[str, Any]) -> dict[str, Any]:
    gaps: list[dict[str, Any]] = []
    if summary.get("contentNoteCount", 0) <= 0:
        gaps.append({
            "gapType": "xhs_content_notes_missing",
            "severity": "blocking",
            "platform": "xhs",
            "detail": "search_notes did not return category content notes.",
            "impact": "Cannot build content/comment evidence candidates.",
            "affectedOutputs": ["xhs_content_notes_*.jsonl"],
            "recommendation": "调整关键词、时间窗口或 TikHub API 配置后重试。",
            "humanReviewRequired": False,
        })
    if summary.get("commentCount", 0) <= 0:
        gaps.append({
            "gapType": "xhs_note_comments_missing",
            "severity": "warning",
            "platform": "xhs",
            "detail": "No note comments were collected.",
            "impact": "direct demand evidence remains unavailable for content side.",
            "affectedOutputs": ["xhs_note_comments_*.jsonl", "category/content_evidence_candidates.json"],
            "recommendation": "增加 max comment notes/pages 或调整关键词后重试。",
            "humanReviewRequired": False,
        })
    return {
        "taskId": task_id,
        "toolAdapter": "tikhub",
        "gaps": gaps,
        "resolvedGaps": [],
        "noGaps": [] if gaps else ["xhs_content_comments_tikhub_collection_available"],
        "canAdvanceToEvidencePack": not any(gap.get("severity") == "blocking" for gap in gaps),
    }


def collect_xhs_content(
    *,
    artifact_root: Path,
    keywords: list[str],
    client: Any,
    search_pages: int = 1,
    search_page_size: int = 20,
    comments_max_pages: int = 1,
    max_comment_notes: int = 20,
    sort_type: str = "general",
    time_filter: str = "一周内",
    date_label: str | None = None,
    task_id: str | None = None,
) -> dict[str, Any]:
    if not keywords:
        raise ValueError("keywords must not be empty")
    date_label = date_label or date_label_today()
    task_id = task_id or artifact_root.name
    collection_dir = artifact_root / "collection"
    collection_dir.mkdir(parents=True, exist_ok=True)

    notes, search_failures = collect_search_notes(
        client=client,
        keywords=keywords,
        search_pages=search_pages,
        search_page_size=search_page_size,
        sort_type=sort_type,
        time_filter=time_filter,
    )
    comments, comment_success_notes, stop_reasons, comment_failures = collect_note_comments(
        client=client,
        notes=notes,
        comments_max_pages=comments_max_pages,
        max_comment_notes=max_comment_notes,
    )

    note_count = write_jsonl(collection_dir / f"xhs_content_notes_{date_label}.jsonl", notes)
    comment_count = write_jsonl(collection_dir / f"xhs_note_comments_{date_label}.jsonl", comments)
    summary = {
        "status": "available" if note_count and comment_count else "partial",
        "searchPages": search_pages,
        "searchPageSize": search_page_size,
        "commentsMaxPages": comments_max_pages,
        "maxCommentNotes": max_comment_notes,
        "contentNoteCount": note_count,
        "commentCount": comment_count,
        "commentSuccessNoteCount": comment_success_notes,
        "searchFailureCount": len(search_failures),
        "commentFailureCount": len(comment_failures),
        "pageStopReasons": stop_reasons,
        "warnings": [],
        "searchFailures": search_failures,
        "commentFailures": comment_failures,
    }
    write_json(
        collection_dir / "xhs_content_raw_manifest.json",
        build_raw_manifest(
            task_id=task_id,
            keywords=keywords,
            collection_dir=collection_dir,
            date_label=date_label,
            note_count=note_count,
            comment_count=comment_count,
            summary=summary,
        ),
    )
    write_json(collection_dir / "xhs_content_data_gap_report.json", build_data_gap_report(task_id, summary))
    return summary


def parse_keywords(values: list[str]) -> list[str]:
    out: list[str] = []
    for value in values:
        for item in str(value).replace(",", " ").split():
            text = item.strip()
            if text and text not in out:
                out.append(text)
    return out


def default_env_file() -> Path:
    return Path(__file__).resolve().parents[4] / "content-os/.env"


def parse_env_value(line: str, key: str) -> str:
    text = line.strip()
    if not text or text.startswith("#"):
        return ""
    if text.startswith("export "):
        text = text[len("export "):].strip()
    if "=" not in text:
        return ""
    name, value = text.split("=", 1)
    if name.strip() != key:
        return ""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        value = value[1:-1]
    return value.strip()


def load_tikhub_api_key(env_file: Path | None = None) -> str:
    env_value = os.environ.get("TIKHUB_API_KEY", "").strip()
    if env_value:
        return env_value
    path = env_file or default_env_file()
    if not path.exists():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        value = parse_env_value(line, "TIKHUB_API_KEY")
        if value:
            return value
    return ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect XHS content notes and note comments from TikHub app_v2 endpoints.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--keywords", nargs="+", required=True)
    parser.add_argument("--search-pages", type=int, default=1)
    parser.add_argument("--search-page-size", type=int, default=20)
    parser.add_argument("--comments-max-pages", type=int, default=1)
    parser.add_argument("--max-comment-notes", type=int, default=20)
    parser.add_argument("--sort-type", default="general")
    parser.add_argument("--time-filter", default="一周内")
    parser.add_argument("--date-label", default="")
    parser.add_argument("--base-url", default=BASE_URL)
    parser.add_argument("--env-file", type=Path, default=None)
    parser.add_argument("--sleep-seconds", type=float, default=0.0)
    args = parser.parse_args()

    api_key = load_tikhub_api_key(args.env_file)
    if not api_key:
        print("ERROR: TIKHUB_API_KEY is required in environment or content-os/.env", file=sys.stderr)
        return 2
    client = TikHubXHSContentClient(api_key=api_key, base_url=args.base_url)
    if args.sleep_seconds > 0:
        original_get = client._get

        def throttled_get(endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
            result = original_get(endpoint, params)
            time.sleep(args.sleep_seconds)
            return result

        client._get = throttled_get  # type: ignore[method-assign]
    summary = collect_xhs_content(
        artifact_root=args.artifact_root,
        keywords=parse_keywords(args.keywords),
        client=client,
        search_pages=args.search_pages,
        search_page_size=args.search_page_size,
        comments_max_pages=args.comments_max_pages,
        max_comment_notes=args.max_comment_notes,
        sort_type=args.sort_type,
        time_filter=args.time_filter,
        date_label=args.date_label or None,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
