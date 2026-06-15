#!/usr/bin/env python3
"""Validate Content OS open_llm_wiki export."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED = [
    "purpose.md",
    "schema.md",
    "SchemaProfile.yaml",
    "ExpertGuidanceProfile.yaml",
    "EvaluationProfile.yaml",
    "StrategyProfile.yaml",
    "raw/content_os_artifacts/content_os_export_manifest.json",
    "raw/content_os_artifacts/artifact_index.md",
    "wiki/index.md",
    "wiki/overview.md",
]


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def validate(artifact_root: Path) -> list[str]:
    issues: list[str] = []
    project = artifact_root / "open_llm_wiki_project"
    for rel in REQUIRED:
        if not (project / rel).exists():
            issues.append(f"missing export file: {rel}")
    manifest_path = project / "raw/content_os_artifacts/content_os_export_manifest.json"
    if not manifest_path.exists():
        return issues
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"invalid manifest json: {exc}"]
    if manifest.get("schemaVersion") != "0.1.0":
        issues.append("manifest schemaVersion must be 0.1.0")
    if float(manifest.get("artifactExportCoverageRate") or 0) < 0.95:
        issues.append("artifactExportCoverageRate below 0.95")
    if float(manifest.get("sourceRefCoverageRate") or 0) < 0.95:
        issues.append("sourceRefCoverageRate below 0.95")
    for key in ("profileGenerationPass", "privacyRedactionPass", "contentOsSourceRefUriPass"):
        if manifest.get(key) is not True:
            issues.append(f"{key} must be true")
    for item in as_list(manifest.get("artifacts")):
        if not str(item.get("sourceRef", "")).startswith("content_os://"):
            issues.append(f"invalid sourceRef for {item.get('artifactId')}")
        export_path = item.get("exportPath")
        if not isinstance(export_path, str) or not (project / export_path).exists():
            issues.append(f"missing exported artifact: {export_path}")
    visible = "\n".join((project / rel).read_text(encoding="utf-8") for rel in REQUIRED if (project / rel).suffix in {".md", ".yaml"})
    for forbidden in ("tenantId=", "userId=", "authorUserId", "authorRedId", "Authorization", "Bearer "):
        if forbidden in visible:
            issues.append(f"privacy leakage in wiki visible files: {forbidden}")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate open_llm_wiki export.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    issues = validate(Path(args.artifact_root))
    if issues:
        for issue in issues:
            print(f"[error] {issue}")
        return 2
    print("ok: open_llm_wiki export valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
