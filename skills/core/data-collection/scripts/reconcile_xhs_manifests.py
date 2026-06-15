#!/usr/bin/env python3
"""Merge XHS content/comment and persona raw manifests into one manifest."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "2.0"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} root must be an object")
    return data


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def source_key(source: dict[str, Any]) -> str:
    return str(source.get("datasetId") or source.get("loader") or source.get("platform") or "")


def merge_sources(*manifests: dict[str, Any]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    for manifest in manifests:
        for item in as_list(manifest.get("sources")):
            if not isinstance(item, dict):
                continue
            key = source_key(item)
            if not key:
                key = f"source_{len(order) + 1}"
            if key not in merged:
                merged[key] = dict(item)
                order.append(key)
            else:
                merged[key] = {**merged[key], **item}
    return [merged[key] for key in order]


def combined_status(sources: list[dict[str, Any]]) -> str:
    statuses = {str(source.get("status") or "") for source in sources}
    if sources and statuses <= {"completed", "available"}:
        return "completed"
    if any(status in {"completed", "available"} for status in statuses):
        return "partial"
    if "partial" in statuses:
        return "partial"
    if "failed" in statuses:
        return "failed"
    return "partial"


def merge_data_gaps(*manifests: dict[str, Any]) -> list[Any]:
    gaps: list[Any] = []
    seen: set[str] = set()
    for manifest in manifests:
        for gap in as_list(manifest.get("dataGaps")):
            key = json.dumps(gap, ensure_ascii=False, sort_keys=True)
            if key in seen:
                continue
            seen.add(key)
            gaps.append(gap)
    return gaps


def _record_count_for_jsonl(path: Path) -> int:
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def _resolve_file_path(source: dict[str, Any], file_item: dict[str, Any]) -> Path | None:
    raw_path = str(file_item.get("path") or "").strip()
    if raw_path:
        return Path(raw_path)
    file_name = str(file_item.get("fileName") or "").strip()
    output_root = str(source.get("outputRoot") or "").strip()
    if file_name and output_root:
        return Path(output_root) / file_name
    return None


def calibrate_record_counts(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    corrections: list[dict[str, Any]] = []
    file_fields = [
        "contentFiles",
        "commentFiles",
        "userProfileFiles",
        "userPostedNoteFiles",
    ]
    for source in sources:
        dataset_id = str(source.get("datasetId") or "")
        for field in file_fields:
            for file_item in as_list(source.get(field)):
                if not isinstance(file_item, dict) or file_item.get("status") != "available":
                    continue
                path = _resolve_file_path(source, file_item)
                if path is None or path.suffix != ".jsonl" or not path.exists():
                    continue
                actual = _record_count_for_jsonl(path)
                before = file_item.get("recordCount")
                if before == actual:
                    continue
                file_item["recordCount"] = actual
                corrections.append(
                    {
                        "sourceDatasetId": dataset_id,
                        "field": field,
                        "fileName": file_item.get("fileName") or file_item.get("path") or path.name,
                        "before": before,
                        "after": actual,
                    }
                )
    return corrections


def source_has_available(source: dict[str, Any], field: str) -> bool:
    return any(isinstance(item, dict) and item.get("status") == "available" for item in as_list(source.get(field)))


def build_quality(sources: list[dict[str, Any]]) -> dict[str, Any]:
    content_source_present = any(
        source.get("loader") == "tikhub_xhs_content_loader"
        and source_has_available(source, "contentFiles")
        and source_has_available(source, "commentFiles")
        for source in sources
    )
    persona_source_present = any(
        source.get("loader") == "tikhub_xhs_persona_loader"
        and source_has_available(source, "userProfileFiles")
        and source_has_available(source, "userPostedNoteFiles")
        for source in sources
    )
    return {
        "sourceCount": len(sources),
        "contentCommentSourcePresent": content_source_present,
        "personaSourcePresent": persona_source_present,
        "contentCommentPersonaUnified": content_source_present and persona_source_present,
    }


def reconcile_xhs_manifests(
    *,
    artifact_root: Path,
    content_manifest_path: Path | None = None,
    persona_manifest_path: Path | None = None,
    output_path: Path | None = None,
) -> dict[str, Any]:
    collection_dir = artifact_root / "collection"
    content_manifest_path = content_manifest_path or collection_dir / "xhs_content_raw_manifest.json"
    persona_manifest_path = persona_manifest_path or collection_dir / "raw_data_manifest.json"
    output_path = output_path or collection_dir / "raw_data_manifest.json"

    if not content_manifest_path.exists():
        raise FileNotFoundError(f"content manifest missing: {content_manifest_path}")
    if not persona_manifest_path.exists():
        raise FileNotFoundError(f"persona manifest missing: {persona_manifest_path}")

    content_manifest = load_json(content_manifest_path)
    persona_manifest = load_json(persona_manifest_path)
    sources = merge_sources(content_manifest, persona_manifest)
    record_count_corrections = calibrate_record_counts(sources)
    result = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": content_manifest.get("taskId") or persona_manifest.get("taskId") or artifact_root.name,
        "collector": "tikhub",
        "collectorVersion": "app_v2",
        "collectedAt": now_iso(),
        "sources": sources,
        "overallStatus": combined_status(sources),
        "dataGaps": merge_data_gaps(content_manifest, persona_manifest),
        "quality": build_quality(sources),
        "reconciliation": {
            "contentManifestRef": str(content_manifest_path),
            "personaManifestRef": str(persona_manifest_path),
            "outputRef": str(output_path),
            "recordCountCorrections": record_count_corrections,
        },
    }
    write_json(output_path, result)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Merge XHS content/comment and persona raw manifests.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--content-manifest", type=Path, default=None)
    parser.add_argument("--persona-manifest", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)

    result = reconcile_xhs_manifests(
        artifact_root=args.artifact_root,
        content_manifest_path=args.content_manifest,
        persona_manifest_path=args.persona_manifest,
        output_path=args.output,
    )
    print(json.dumps({"overallStatus": result["overallStatus"], "quality": result["quality"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
