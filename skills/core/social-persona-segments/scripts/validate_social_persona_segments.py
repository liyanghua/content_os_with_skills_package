#!/usr/bin/env python3
"""Validate SocialPersonaSegments contract."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.exists():
        return [f"missing {path}"]
    doc = load_json(path)
    if doc.get("schemaVersion") != "0.1.0":
        errors.append("schemaVersion must be 0.1.0")
    if doc.get("sourcePlatform") != "xhs":
        errors.append("sourcePlatform must be xhs")
    if not isinstance(doc.get("quality"), dict):
        errors.append("quality must be object")
    if not isinstance(doc.get("segments"), list):
        errors.append("segments must be list")
    payload = json.dumps(doc, ensure_ascii=False)
    if "demandStrength" in payload:
        errors.append("SocialPersonaSegments must not contain demandStrength")
    for idx, segment in enumerate(as_list(doc.get("segments"))):
        if not isinstance(segment, dict):
            errors.append(f"segments[{idx}] must be object")
            continue
        for field in ("personaId", "name", "coreNeeds", "scenes", "historyNoteSelection", "quality", "confidence"):
            if field not in segment:
                errors.append(f"segments[{idx}].{field} required")
        roles = as_list(segment.get("evidenceRoles"))
        if "audienceLaneSupport" not in roles:
            errors.append(f"segments[{idx}].evidenceRoles must include audienceLaneSupport")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    path = args.artifact_root / "insight/social_persona_segments.json"
    errors = validate(path)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"OK {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
