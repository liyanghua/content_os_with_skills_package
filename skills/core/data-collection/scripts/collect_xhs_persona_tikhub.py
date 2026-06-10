#!/usr/bin/env python3
"""Collect XHS persona raw data from TikHub app_v2 endpoints.

This collector writes raw JSONL files and a RawDataManifest that can be consumed
by social-persona-segments. It does not infer personas or demand.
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
DEFAULT_SELECTION_POLICY = {
    "mode": "hybrid",
    "topN": 20,
    "timeWindowDays": 180,
    "sortBy": "relevance_then_engagement",
    "fallback": "if_not_enough_notes_use_recent_topN",
    "minNotesForPersona": 8,
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def date_label_today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def iso_from_timestamp(value: Any) -> str:
    if value in (None, ""):
        return ""
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return ""
        try:
            numeric = float(text)
        except ValueError:
            return text
    else:
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            return ""
    if numeric > 10_000_000_000:
        numeric = numeric / 1000
    try:
        return datetime.fromtimestamp(numeric, tz=timezone.utc).isoformat()
    except (OSError, ValueError):
        return ""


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


def user_id_from_note(note: dict[str, Any]) -> str:
    user = as_dict(note.get("user"))
    return first_text(user.get("userid"), user.get("user_id"), note.get("userid"), note.get("user_id"))


def note_id(note: dict[str, Any]) -> str:
    return first_text(note.get("note_id"), note.get("noteId"), note.get("id"))


def is_truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value in (None, "", 0, "0", "false", "False"):
        return False
    if isinstance(value, (dict, list)):
        return bool(value)
    return bool(str(value).strip())


def is_filtered_account(profile: dict[str, Any]) -> bool:
    return any(
        is_truthy(profile.get(key))
        for key in (
            "brand_account_info",
            "brandAccountInfo",
            "buyer_info",
            "buyerInfo",
            "red_official_verified",
            "redOfficialVerified",
            "official_seller",
            "officialSeller",
        )
    )


def profile_user_id(profile: dict[str, Any]) -> str:
    return first_text(profile.get("userid"), profile.get("user_id"), profile.get("userId"), profile.get("id"))


def note_items_from_posted_response(payload: dict[str, Any]) -> list[dict[str, Any]]:
    notes = payload.get("notes")
    if isinstance(notes, list):
        return [item for item in notes if isinstance(item, dict)]
    items = payload.get("items")
    if isinstance(items, list):
        return [item for item in items if isinstance(item, dict)]
    return []


class TikHubXHSPersonaClient:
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
        url = self._build_url(endpoint, params)
        return urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "*/*",
                "User-Agent": "curl/8.7.1",
            },
            method="GET",
        )

    def _get(self, endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
        request = self._build_request(endpoint, params)
        with urllib.request.urlopen(request, timeout=self.timeout) as response:  # noqa: S310 - explicit user-requested API call.
            data = json.loads(response.read().decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"TikHub response root must be object: {endpoint}")
        return data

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

    def _get_user_scoped_endpoint(self, endpoint: str, user_id: str, extra_params: dict[str, Any] | None = None) -> dict[str, Any]:
        base_params = extra_params or {}
        raw = self._get(endpoint, {"user_id": user_id, **base_params})
        payload = unwrap_tikhub_payload(raw)
        if payload:
            return payload
        return unwrap_tikhub_payload(self._get(endpoint, {"userid": user_id, **base_params}))

    def get_user_info(self, user_id: str) -> dict[str, Any]:
        return self._get_user_scoped_endpoint("/api/v1/xiaohongshu/app_v2/get_user_info", user_id)

    def get_user_posted_notes(self, user_id: str, *, cursor: str = "") -> dict[str, Any]:
        return self._get_user_scoped_endpoint(
            "/api/v1/xiaohongshu/app_v2/get_user_posted_notes",
            user_id,
            {"cursor": cursor},
        )


def collect_search_notes(
    *,
    client: Any,
    keywords: list[str],
    max_persona_users: int,
    search_pages: int,
    search_page_size: int,
    sort_type: str,
    time_filter: str,
) -> tuple[list[dict[str, Any]], list[str], list[dict[str, Any]]]:
    notes: list[dict[str, Any]] = []
    author_ids: list[str] = []
    failures: list[dict[str, Any]] = []
    seen_authors: set[str] = set()
    for keyword in keywords:
        page = 1
        while page <= search_pages and len(author_ids) < max_persona_users:
            try:
                response = client.search_notes(
                    keyword=keyword,
                    page=page,
                    page_size=search_page_size,
                    sort_type=sort_type,
                    time_filter=time_filter,
                )
            except Exception as exc:  # pragma: no cover - network/runtime failure path.
                failures.append({"keyword": keyword, "page": page, "error": str(exc)})
                break
            items = as_list(response.get("items"))
            for item in items:
                note = note_from_search_item(item)
                if not note:
                    continue
                row = dict(note)
                row["sourceKeyword"] = keyword
                row["searchPage"] = page
                row.setdefault("note_id", note_id(note))
                notes.append(row)
                uid = user_id_from_note(note)
                if uid and uid not in seen_authors:
                    seen_authors.add(uid)
                    author_ids.append(uid)
                    if len(author_ids) >= max_persona_users:
                        break
            next_page = response.get("next_page")
            if not next_page or not items:
                break
            try:
                page = int(next_page)
            except (TypeError, ValueError):
                page += 1
    return notes, author_ids, failures


def collect_profiles(client: Any, author_ids: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    profiles: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for user_id in author_ids:
        try:
            profile = client.get_user_info(user_id)
        except Exception as exc:  # pragma: no cover - network/runtime failure path.
            failures.append({"userId": user_id, "error": str(exc)})
            continue
        if not profile_user_id(profile):
            profile["userid"] = user_id
        profiles.append(profile)
    return profiles, failures


def collect_posted_notes(
    *,
    client: Any,
    profiles: list[dict[str, Any]],
    posted_notes_max_pages: int,
    max_posted_notes_per_user: int,
) -> tuple[list[dict[str, Any]], int, int, list[dict[str, Any]], list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    success_users = 0
    filtered_accounts = 0
    stop_reasons: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for profile in profiles:
        user_id = profile_user_id(profile)
        if not user_id:
            continue
        if is_filtered_account(profile):
            filtered_accounts += 1
            continue
        cursor = ""
        user_note_count = 0
        user_success = False
        for page in range(1, posted_notes_max_pages + 1):
            try:
                response = client.get_user_posted_notes(user_id, cursor=cursor)
            except Exception as exc:  # pragma: no cover - network/runtime failure path.
                failures.append({"userId": user_id, "page": page, "error": str(exc)})
                stop_reasons.append({"userId": user_id, "reason": "request_failed", "page": page})
                break
            notes = note_items_from_posted_response(response)
            if not notes:
                stop_reasons.append({"userId": user_id, "reason": "empty_page", "page": page})
                break
            for note in notes:
                if user_note_count >= max_posted_notes_per_user:
                    break
                row = dict(note)
                row["userid"] = user_id
                row["profileRedId"] = profile.get("red_id")
                row["page"] = page
                row.setdefault(
                    "createdAt",
                    iso_from_timestamp(note.get("createdAt") or note.get("create_time") or note.get("time") or note.get("timestamp")),
                )
                row.setdefault("liked_count", note.get("liked_count") or note.get("likes") or note.get("likedCount") or note.get("likeCount") or 0)
                rows.append(row)
                user_note_count += 1
                user_success = True
            if user_note_count >= max_posted_notes_per_user:
                stop_reasons.append({"userId": user_id, "reason": "max_posted_notes_per_user", "page": page})
                break
            if not response.get("has_more"):
                stop_reasons.append({"userId": user_id, "reason": "no_more", "page": page})
                break
            cursor = first_text(as_dict(notes[-1]).get("cursor"))
            if not cursor:
                stop_reasons.append({"userId": user_id, "reason": "missing_cursor", "page": page})
                break
        else:
            stop_reasons.append({"userId": user_id, "reason": "max_pages", "page": posted_notes_max_pages})
        if user_success:
            success_users += 1
    return rows, success_users, filtered_accounts, stop_reasons, failures


def build_raw_manifest(
    *,
    task_id: str,
    keywords: list[str],
    collection_dir: Path,
    date_label: str,
    search_count: int,
    user_count: int,
    posted_count: int,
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
                "datasetId": "xhs_persona_tikhub",
                "platform": "xhs",
                "toolAdapter": "tikhub",
                "jobType": "keyword_search",
                "keywords": keywords,
                "outputRoot": str(collection_dir),
                "contentFiles": [
                    {
                        "fileName": f"xhs_search_notes_{date_label}.jsonl",
                        "format": "jsonl",
                        "recordCount": search_count,
                        "status": "available",
                        "idKey": "note_id",
                        "capturedAt": now_iso(),
                    }
                ],
                "commentFiles": [],
                "loader": "tikhub_xhs_persona_loader",
                "contentIdKey": "note_id",
                "commentJoinKey": "note_id",
                "userProfileFiles": [
                    {
                        "fileName": f"xhs_user_info_{date_label}.jsonl",
                        "format": "jsonl",
                        "recordCount": user_count,
                        "status": "available" if user_count else "missing",
                        "idKey": "userid",
                        "capturedAt": now_iso(),
                    }
                ],
                "userPostedNoteFiles": [
                    {
                        "fileName": f"xhs_user_posted_notes_{date_label}.jsonl",
                        "format": "jsonl",
                        "recordCount": posted_count,
                        "status": "available" if posted_count else "missing",
                        "joinKey": "userid",
                        "capturedAt": now_iso(),
                        "selectionPolicy": DEFAULT_SELECTION_POLICY,
                    }
                ],
                "userProfileExecutionSummary": summary,
                "status": "completed" if search_count and user_count and posted_count else "partial",
            }
        ],
        "overallStatus": "completed" if search_count and user_count and posted_count else "partial",
        "dataGaps": [],
    }


def build_data_gap_report(task_id: str, summary: dict[str, Any]) -> dict[str, Any]:
    gaps: list[dict[str, Any]] = []
    if summary.get("searchFailureCount", 0) > 0:
        gaps.append({
            "gapType": "xhs_persona_search_failed",
            "severity": "blocking",
            "platform": "xhs",
            "detail": "search_notes failed before category-relevant authors could be selected.",
            "impact": "Cannot build XHS social persona segments without search author seeds.",
            "affectedOutputs": ["xhs_search_notes_*.jsonl", "xhs_user_info_*.jsonl", "xhs_user_posted_notes_*.jsonl"],
            "recommendation": "检查 TikHub API 网络连通性、TLS/代理、TIKHUB_API_KEY 和 base URL 后重试。",
            "humanReviewRequired": False,
        })
    if summary.get("selectedAuthorCount", 0) <= 0:
        gaps.append({
            "gapType": "xhs_persona_no_authors",
            "severity": "blocking",
            "platform": "xhs",
            "detail": "search_notes did not return category-relevant authors.",
            "impact": "Cannot build social persona segments without candidate authors.",
            "affectedOutputs": ["xhs_user_info_*.jsonl", "xhs_user_posted_notes_*.jsonl"],
            "recommendation": "调整关键词、时间窗口或 search pages 后重试。",
            "humanReviewRequired": False,
        })
    if summary.get("postedNotesSuccessCount", 0) <= 0:
        gaps.append({
            "gapType": "xhs_persona_posted_notes_missing",
            "severity": "warning",
            "platform": "xhs",
            "detail": "No ordinary consumer user posted notes were collected.",
            "impact": "Social persona segments may be empty or low confidence.",
            "affectedOutputs": ["insight/social_persona_segments.json"],
            "recommendation": "检查商家过滤、历史笔记接口响应和作者样本。",
            "humanReviewRequired": False,
        })
    return {
        "taskId": task_id,
        "toolAdapter": "tikhub",
        "gaps": gaps,
        "resolvedGaps": [],
        "noGaps": [] if gaps else ["xhs_persona_tikhub_collection_available"],
        "canAdvanceToEvidencePack": not any(gap.get("severity") == "blocking" for gap in gaps),
    }


def collect_xhs_persona(
    *,
    artifact_root: Path,
    keywords: list[str],
    client: Any,
    max_persona_users: int = 100,
    search_pages: int = 3,
    search_page_size: int = 20,
    posted_notes_max_pages: int = 3,
    max_posted_notes_per_user: int = 60,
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

    search_notes, author_ids, search_failures = collect_search_notes(
        client=client,
        keywords=keywords,
        max_persona_users=max_persona_users,
        search_pages=search_pages,
        search_page_size=search_page_size,
        sort_type=sort_type,
        time_filter=time_filter,
    )
    profiles, profile_failures = collect_profiles(client, author_ids)
    posted_notes, posted_success_count, filtered_account_count, page_stop_reasons, posted_failures = collect_posted_notes(
        client=client,
        profiles=profiles,
        posted_notes_max_pages=posted_notes_max_pages,
        max_posted_notes_per_user=max_posted_notes_per_user,
    )

    search_count = write_jsonl(collection_dir / f"xhs_search_notes_{date_label}.jsonl", search_notes)
    user_count = write_jsonl(collection_dir / f"xhs_user_info_{date_label}.jsonl", profiles)
    posted_count = write_jsonl(collection_dir / f"xhs_user_posted_notes_{date_label}.jsonl", posted_notes)

    summary = {
        "status": "available" if user_count and posted_count else "partial",
        "maxPersonaUsers": max_persona_users,
        "postedNotesMaxPages": posted_notes_max_pages,
        "maxPostedNotesPerUser": max_posted_notes_per_user,
        "selectedAuthorCount": len(author_ids),
        "userInfoSuccessCount": user_count,
        "postedNotesSuccessCount": posted_success_count,
        "searchFailureCount": len(search_failures),
        "failedUserCount": len(profile_failures) + len(posted_failures),
        "filteredAccountCount": filtered_account_count,
        "pageStopReasons": page_stop_reasons,
        "warnings": [],
        "searchFailures": search_failures,
        "profileFailures": profile_failures,
        "postedNoteFailures": posted_failures,
    }
    manifest = build_raw_manifest(
        task_id=task_id,
        keywords=keywords,
        collection_dir=collection_dir,
        date_label=date_label,
        search_count=search_count,
        user_count=user_count,
        posted_count=posted_count,
        summary=summary,
    )
    write_json(collection_dir / "raw_data_manifest.json", manifest)
    write_json(collection_dir / "data_gap_report.json", build_data_gap_report(task_id, summary))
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
    parser = argparse.ArgumentParser(description="Collect XHS persona raw data from TikHub app_v2 endpoints.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--keywords", nargs="+", required=True)
    parser.add_argument("--max-users", type=int, default=100)
    parser.add_argument("--search-pages", type=int, default=3)
    parser.add_argument("--search-page-size", type=int, default=20)
    parser.add_argument("--posted-notes-max-pages", type=int, default=3)
    parser.add_argument("--max-posted-notes-per-user", type=int, default=60)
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
    keywords = parse_keywords(args.keywords)
    client = TikHubXHSPersonaClient(api_key=api_key, base_url=args.base_url)
    if args.sleep_seconds > 0:
        original_get = client._get

        def throttled_get(endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
            result = original_get(endpoint, params)
            time.sleep(args.sleep_seconds)
            return result

        client._get = throttled_get  # type: ignore[method-assign]
    summary = collect_xhs_persona(
        artifact_root=args.artifact_root,
        keywords=keywords,
        client=client,
        max_persona_users=args.max_users,
        search_pages=args.search_pages,
        search_page_size=args.search_page_size,
        posted_notes_max_pages=args.posted_notes_max_pages,
        max_posted_notes_per_user=args.max_posted_notes_per_user,
        sort_type=args.sort_type,
        time_filter=args.time_filter,
        date_label=args.date_label or None,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
