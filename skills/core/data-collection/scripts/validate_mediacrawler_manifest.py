#!/usr/bin/env python3
"""Validate MediaCrawler collection plan and raw manifest contracts.

This script is intentionally read-only. It does not run MediaCrawler.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SUPPORTED_PLATFORMS = {"xhs", "dy"}
SUPPORTED_JOB_TYPES = {"keyword_search"}
SUPPORTED_LOADERS = {"mediacrawler_loader", "tikhub_xhs_content_loader", "tikhub_xhs_persona_loader"}
SUPPORTED_FILE_STATUS = {"available", "missing", "pending_upload", "failed"}
SUPPORTED_SOURCE_STATUS = {"completed", "partial", "failed", "pending_upload", "available"}
SUPPORTED_OVERALL_STATUS = {"completed", "partial", "failed", "pending_upload"}
SUPPORTED_GAP_SEVERITY = {"blocking", "warning", "info"}
PLATFORM_ID_KEYS = {
    "xhs": "note_id",
    "dy": "aweme_id",
}
REALIZED_SOURCE_STATUS = {"completed", "available"}
PENDING_SOURCE_STATUS = {"pending_upload", "partial", "failed"}


def _load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"{path}: invalid json: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def _require(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def _non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_external_placeholder(value: Any) -> bool:
    text = str(value or "").strip()
    return "${" in text or text.startswith("$")


def _jsonl_record_count(path: Path) -> int:
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def _resolve_manifest_file(output_root: Any, file_item: dict[str, Any]) -> Path | None:
    raw_path = str(file_item.get("path") or "").strip()
    if raw_path:
        return Path(raw_path)
    file_name = str(file_item.get("fileName") or "").strip()
    root = str(output_root or "").strip()
    if file_name and root:
        return Path(root) / file_name
    return None


def validate_collection_plan(path: Path) -> list[str]:
    data = _load_json(path)
    errors: list[str] = []
    sources = data.get("sources")
    _require(isinstance(sources, list) and bool(sources), "collection_plan.sources must be a non-empty list", errors)
    if not isinstance(sources, list):
        return errors

    for idx, source in enumerate(sources):
        prefix = f"sources[{idx}]"
        if not isinstance(source, dict):
            errors.append(f"{prefix} must be an object")
            continue
        if source.get("toolAdapter") != "mediacrawler":
            continue
        platform = source.get("platform")
        job_type = source.get("jobType")
        expected = source.get("expectedOutput") or {}
        _require(platform in SUPPORTED_PLATFORMS, f"{prefix}.platform must be one of {sorted(SUPPORTED_PLATFORMS)}", errors)
        _require(job_type in SUPPORTED_JOB_TYPES, f"{prefix}.jobType must be keyword_search", errors)
        _require(isinstance(source.get("keywords"), list), f"{prefix}.keywords must be a list", errors)
        _require(isinstance(source.get("maxNotes"), int) and source.get("maxNotes") > 0, f"{prefix}.maxNotes must be a positive integer", errors)
        _require(isinstance(source.get("maxComments"), int) and source.get("maxComments") >= 0, f"{prefix}.maxComments must be a non-negative integer", errors)
        _require(source.get("loginType") in {"qrcode", "phone", "cookie"}, f"{prefix}.loginType must be qrcode, phone, or cookie", errors)
        _require(isinstance(source.get("headless"), bool), f"{prefix}.headless must be boolean", errors)
        _require(isinstance(source.get("requiresSession"), bool), f"{prefix}.requiresSession must be boolean", errors)
        _require(isinstance(expected, dict), f"{prefix}.expectedOutput must be object", errors)
        if isinstance(expected, dict):
            _require(expected.get("format") == "jsonl", f"{prefix}.expectedOutput.format must be jsonl", errors)
            _require(expected.get("contentPattern") == "search_contents_*.jsonl", f"{prefix}.expectedOutput.contentPattern must be search_contents_*.jsonl", errors)
            _require(expected.get("commentPattern") == "search_comments_*.jsonl", f"{prefix}.expectedOutput.commentPattern must be search_comments_*.jsonl", errors)
    return errors


def _validate_available_file(
    file_item: dict[str, Any],
    output_root: Any,
    prefix: str,
    errors: list[str],
) -> None:
    file_path = _resolve_manifest_file(output_root, file_item)
    _require(file_path is not None, f"{prefix}.path or {prefix}.fileName is required when status is available", errors)
    if file_path is None:
        return
    _require(file_path.exists(), f"{prefix}.path does not exist: {file_path}", errors)
    if not file_path.exists():
        return
    if file_item.get("format") is not None:
        _require(file_item.get("format") == "jsonl", f"{prefix}.format must be jsonl", errors)
    record_count = file_item.get("recordCount")
    if record_count is not None:
        _require(isinstance(record_count, int) and record_count >= 0, f"{prefix}.recordCount must be a non-negative integer", errors)
        if isinstance(record_count, int) and file_path.suffix == ".jsonl":
            actual = _jsonl_record_count(file_path)
            _require(actual == record_count, f"{prefix}.recordCount {record_count} does not match actual jsonl rows {actual}: {file_path}", errors)


def _validate_raw_manifest_v1_flat(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    _require(data.get("toolAdapter") == "mediacrawler", "raw_data_manifest.toolAdapter must be mediacrawler", errors)
    _require(data.get("platform") in SUPPORTED_PLATFORMS, "raw_data_manifest.platform must be xhs or dy", errors)
    files = data.get("files")
    _require(isinstance(files, list), "raw_data_manifest.files must be a list", errors)
    if isinstance(files, list):
        for idx, file_item in enumerate(files):
            prefix = f"files[{idx}]"
            if not isinstance(file_item, dict):
                errors.append(f"{prefix} must be an object")
                continue
            _require(file_item.get("fileType") in {"content", "comment", "sqlite", "json"}, f"{prefix}.fileType is unsupported", errors)
            _require(file_item.get("status") in SUPPORTED_FILE_STATUS, f"{prefix}.status is unsupported", errors)
            if file_item.get("status") == "available":
                _validate_available_file(file_item, data.get("outputRoot"), prefix, errors)
    loader = data.get("loader") or {}
    _require(isinstance(loader, dict), "raw_data_manifest.loader must be an object", errors)
    if isinstance(loader, dict):
        _require(loader.get("name") == "mediacrawler_loader", "loader.name must be mediacrawler_loader", errors)
        _require("note_id|aweme_id" == loader.get("commentJoinKey"), "loader.commentJoinKey must be note_id|aweme_id", errors)
    return errors


def _validate_source_files(
    source: dict[str, Any],
    field: str,
    source_prefix: str,
    errors: list[str],
    *,
    required: bool,
) -> bool:
    files = source.get(field)
    if files is None and not required:
        return False
    _require(isinstance(files, list) and (bool(files) or not required), f"{source_prefix}.{field} must be a {'non-empty ' if required else ''}list", errors)
    if not isinstance(files, list):
        return False

    has_available = False
    for idx, file_item in enumerate(files):
        prefix = f"{source_prefix}.{field}[{idx}]"
        if not isinstance(file_item, dict):
            errors.append(f"{prefix} must be an object")
            continue
        _require(file_item.get("status") in SUPPORTED_FILE_STATUS, f"{prefix}.status is unsupported", errors)
        if file_item.get("status") == "available":
            has_available = True
            _validate_available_file(file_item, source.get("outputRoot"), prefix, errors)
    return has_available


def _validate_raw_manifest_v2_sources(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    sources = data.get("sources")
    _require(isinstance(sources, list) and bool(sources), "raw_data_manifest.sources must be a non-empty list", errors)
    if not isinstance(sources, list):
        return errors

    source_statuses: list[str] = []
    completed_sources = 0
    failed_sources = 0
    available_sources = 0

    for idx, source in enumerate(sources):
        source_prefix = f"sources[{idx}]"
        if not isinstance(source, dict):
            errors.append(f"{source_prefix} must be an object")
            continue

        platform = source.get("platform")
        status = source.get("status")
        expected_key = PLATFORM_ID_KEYS.get(str(platform))
        source_statuses.append(str(status or ""))

        _require(_non_empty_str(source.get("datasetId")), f"{source_prefix}.datasetId is required", errors)
        _require(platform in SUPPORTED_PLATFORMS, f"{source_prefix}.platform must be one of {sorted(SUPPORTED_PLATFORMS)}", errors)
        _require(source.get("jobType") in SUPPORTED_JOB_TYPES, f"{source_prefix}.jobType must be keyword_search", errors)
        keywords = source.get("keywords")
        _require(isinstance(keywords, list), f"{source_prefix}.keywords must be a list", errors)
        if status in REALIZED_SOURCE_STATUS:
            _require(bool(keywords), f"{source_prefix}.keywords must be a non-empty list when status is {status}", errors)
        _require(_non_empty_str(source.get("outputRoot")), f"{source_prefix}.outputRoot is required", errors)
        if status in REALIZED_SOURCE_STATUS and _non_empty_str(source.get("outputRoot")) and not _is_external_placeholder(source.get("outputRoot")):
            _require(Path(str(source.get("outputRoot"))).exists(), f"{source_prefix}.outputRoot does not exist: {source.get('outputRoot')}", errors)
        _require(source.get("loader") in SUPPORTED_LOADERS, f"{source_prefix}.loader must be one of {sorted(SUPPORTED_LOADERS)}", errors)
        _require(status in SUPPORTED_SOURCE_STATUS, f"{source_prefix}.status is unsupported", errors)

        if expected_key:
            _require(source.get("contentIdKey") in {expected_key, "note_id|aweme_id"}, f"{source_prefix}.contentIdKey must be {expected_key}", errors)
            _require(source.get("commentJoinKey") in {expected_key, "note_id|aweme_id"}, f"{source_prefix}.commentJoinKey must be {expected_key}", errors)

        has_content = _validate_source_files(source, "contentFiles", source_prefix, errors, required=True)
        has_comments = _validate_source_files(source, "commentFiles", source_prefix, errors, required=False)
        has_user_profiles = _validate_source_files(source, "userProfileFiles", source_prefix, errors, required=False)
        has_user_posted_notes = _validate_source_files(source, "userPostedNoteFiles", source_prefix, errors, required=False)
        if status in {"completed", "available"}:
            _require(has_content, f"{source_prefix}.contentFiles must include an available file when status is {status}", errors)
        if source.get("loader") == "tikhub_xhs_persona_loader" and status in {"completed", "available"}:
            _require(has_user_profiles, f"{source_prefix}.userProfileFiles must include an available file when status is {status}", errors)
            _require(has_user_posted_notes, f"{source_prefix}.userPostedNoteFiles must include an available file when status is {status}", errors)
        if has_content or has_comments:
            available_sources += 1
        if status in {"completed", "available"}:
            completed_sources += 1
        if status == "failed":
            failed_sources += 1

    overall_status = data.get("overallStatus")
    if overall_status is not None:
        _require(overall_status in SUPPORTED_OVERALL_STATUS, "raw_data_manifest.overallStatus is unsupported", errors)
        if source_statuses and all(status in {"completed", "available"} for status in source_statuses):
            _require(overall_status == "completed", "raw_data_manifest.overallStatus must be completed when all sources completed", errors)
        if completed_sources and failed_sources:
            _require(overall_status == "partial", "raw_data_manifest.overallStatus must be partial when sources mix success and failure", errors)
        if not available_sources:
            _require(overall_status != "completed", "raw_data_manifest.overallStatus cannot be completed when no source has available files", errors)
    return errors


def validate_raw_manifest(path: Path) -> list[str]:
    data = _load_json(path)
    sources = data.get("sources")
    if isinstance(sources, list) and sources:
        return _validate_raw_manifest_v2_sources(data)
    return _validate_raw_manifest_v1_flat(data)


def validate_data_gap_report(path: Path) -> list[str]:
    data = _load_json(path)
    errors: list[str] = []
    gaps = data.get("gaps", [])
    resolved_gaps = data.get("resolvedGaps", [])
    no_gaps = data.get("noGaps", [])
    _require(isinstance(gaps, list), "data_gap_report.gaps must be a list", errors)
    _require(isinstance(resolved_gaps, list), "data_gap_report.resolvedGaps must be a list", errors)
    _require(isinstance(no_gaps, list), "data_gap_report.noGaps must be a list", errors)

    blocking_count = 0
    if isinstance(gaps, list):
        for idx, gap in enumerate(gaps):
            prefix = f"gaps[{idx}]"
            if not isinstance(gap, dict):
                errors.append(f"{prefix} must be an object")
                continue
            _require(_non_empty_str(gap.get("gapType")), f"{prefix}.gapType is required", errors)
            severity = gap.get("severity")
            _require(severity in SUPPORTED_GAP_SEVERITY, f"{prefix}.severity must be one of {sorted(SUPPORTED_GAP_SEVERITY)}", errors)
            if severity == "blocking":
                blocking_count += 1

    if isinstance(resolved_gaps, list):
        for idx, gap in enumerate(resolved_gaps):
            prefix = f"resolvedGaps[{idx}]"
            if not isinstance(gap, dict):
                errors.append(f"{prefix} must be an object")
                continue
            _require(_non_empty_str(gap.get("gapType")), f"{prefix}.gapType is required", errors)
            if gap.get("status") is not None:
                _require(gap.get("status") == "resolved", f"{prefix}.status must be resolved", errors)

    can_advance = data.get("canAdvanceToEvidencePack")
    if can_advance is not None:
        _require(isinstance(can_advance, bool), "data_gap_report.canAdvanceToEvidencePack must be boolean", errors)
        if isinstance(can_advance, bool):
            if blocking_count:
                _require(can_advance is False, "data_gap_report.canAdvanceToEvidencePack must be false when blocking gaps exist", errors)
            else:
                _require(can_advance is True, "data_gap_report.canAdvanceToEvidencePack must be true when no blocking gaps exist", errors)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate MediaCrawler collection plan/raw manifest")
    parser.add_argument("--collection-plan", type=Path)
    parser.add_argument("--raw-manifest", type=Path)
    parser.add_argument("--data-gap-report", type=Path)
    args = parser.parse_args(argv)

    errors: list[str] = []
    if args.collection_plan:
        errors.extend(validate_collection_plan(args.collection_plan))
    if args.raw_manifest:
        errors.extend(validate_raw_manifest(args.raw_manifest))
    if args.data_gap_report:
        errors.extend(validate_data_gap_report(args.data_gap_report))
    if not args.collection_plan and not args.raw_manifest and not args.data_gap_report:
        parser.error("provide --collection-plan, --raw-manifest, and/or --data-gap-report")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("MediaCrawler manifest validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
