#!/usr/bin/env python3
"""Validate XHS persona relevance cleanup artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def validate(artifact_root: Path) -> list[str]:
    errors: list[str] = []
    clean_path = artifact_root / "insight/social_persona_segments_clean.json"
    report_path = artifact_root / "insight/social_persona_relevance_report.json"
    if not clean_path.exists():
        return [f"missing {clean_path}"]
    if not report_path.exists():
        return [f"missing {report_path}"]
    clean = load_json(clean_path)
    report = load_json(report_path)
    if clean.get("schemaVersion") != "0.1.0":
        errors.append("clean.schemaVersion must be 0.1.0")
    if clean.get("sourcePlatform") != "xhs":
        errors.append("clean.sourcePlatform must be xhs")
    if report.get("schemaVersion") != "0.1.0":
        errors.append("report.schemaVersion must be 0.1.0")
    if report.get("status") not in {"passed", "partial_pass", "blocked"}:
        errors.append("report.status must be passed, partial_pass, or blocked")
    metrics = as_dict(report.get("metrics"))
    required_metrics = [
        "personaRawAvailable",
        "personaJoinKeyCoverageRate",
        "oldCategoryPersonaLeakageCount",
        "personaDemandStrengthLeakageCount",
        "categoryRelevantUserRate",
        "categoryRelevantHistoryNoteRate",
        "cleanPersonaSegmentCount",
        "merchantFilteredCount",
    ]
    for key in required_metrics:
        if key not in metrics:
            errors.append(f"report.metrics.{key} required")
    if metrics.get("oldCategoryPersonaLeakageCount") != 0:
        errors.append("oldCategoryPersonaLeakageCount must be 0")
    if metrics.get("personaDemandStrengthLeakageCount") != 0:
        errors.append("personaDemandStrengthLeakageCount must be 0")
    try:
        if float(metrics.get("personaJoinKeyCoverageRate") or 0) < 0.9:
            errors.append("personaJoinKeyCoverageRate must be >= 0.90")
    except (TypeError, ValueError):
        errors.append("personaJoinKeyCoverageRate must be numeric")
    segment_payload = json.dumps(as_list(clean.get("segments")), ensure_ascii=False)
    if "demandStrength" in segment_payload:
        errors.append("clean segments must not contain demandStrength")
    old_terms = as_list(as_dict(report.get("rules")).get("oldCategoryTermsUsed"))
    leaked = [term for term in old_terms if term and str(term) in segment_payload]
    if leaked:
        errors.append(f"clean segments contain old category terms: {', '.join(leaked[:8])}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    errors = validate(args.artifact_root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"OK {args.artifact_root / 'insight/social_persona_segments_clean.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
