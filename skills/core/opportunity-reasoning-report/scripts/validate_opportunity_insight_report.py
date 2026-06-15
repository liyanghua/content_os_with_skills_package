#!/usr/bin/env python3
"""Validate opportunity insight report artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


JSON_REL = "opportunity/opportunity_insight_report.json"
MD_REL = "opportunity/opportunity_insight_report.md"
HTML_REL = "opportunity/opportunity_insight_report.html"
OLD_CATEGORY_TERMS = ["发量", "发缝", "网底", "试戴", "假发", "高颅顶", "遮白发"]


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def validate(artifact_root: Path) -> list[str]:
    issues: list[str] = []
    paths = [artifact_root / JSON_REL, artifact_root / MD_REL, artifact_root / HTML_REL]
    for path in paths:
        if not path.exists():
            issues.append(f"missing output: {path.relative_to(artifact_root)}")
    if issues:
        return issues
    try:
        doc = json.loads((artifact_root / JSON_REL).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid json: {exc}"]
    payload = json.dumps(doc, ensure_ascii=False)
    md = (artifact_root / MD_REL).read_text(encoding="utf-8")
    html = (artifact_root / HTML_REL).read_text(encoding="utf-8")
    for term in OLD_CATEGORY_TERMS:
        if term in payload or term in md or term in html:
            issues.append(f"old category term leaked: {term}")
    if "变量值" in md or "变量值" in html:
        issues.append("business-facing report must not display 变量值")
    if "正式机会 1" in md or "正式机会 1" in html:
        issues.append("business-facing report must not display 正式机会 1")
    if doc.get("schemaVersion") != "0.1.0":
        issues.append("schemaVersion must be 0.1.0")
    if doc.get("artifactType") != "opportunity_insight_report":
        issues.append("artifactType must be opportunity_insight_report")
    summary = as_dict(doc.get("summary"))
    if "businessConclusion" not in summary:
        issues.append("summary.businessConclusion missing")
    if not as_list(doc.get("opportunityCandidates")):
        issues.append("opportunityCandidates missing")
    action_summary = as_dict(doc.get("actionReadinessSummary"))
    if "actions" not in action_summary:
        issues.append("actionReadinessSummary.actions missing")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate opportunity insight report.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    issues = validate(Path(args.artifact_root))
    if issues:
        for issue in issues:
            print(f"[error] {issue}")
        return 2
    print("ok: opportunity insight report valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
