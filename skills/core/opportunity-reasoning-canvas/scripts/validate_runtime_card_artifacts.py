#!/usr/bin/env python3
"""Validate runtime card artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED = [
    "reasoning/business_object_cards.json",
    "reasoning/reasoning_card_graph.json",
    "reasoning/card_source_mapping.json",
    "reasoning/card_reasoning_quality_report.json",
    "reasoning/card_reasoning_quality_report.md",
]


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def load(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def validate(artifact_root: Path) -> list[str]:
    issues: list[str] = []
    for rel in REQUIRED:
        if not (artifact_root / rel).exists():
            issues.append(f"missing output: {rel}")
    if issues:
        return issues
    cards = load(artifact_root / "reasoning/business_object_cards.json")
    graph = load(artifact_root / "reasoning/reasoning_card_graph.json")
    mapping = load(artifact_root / "reasoning/card_source_mapping.json")
    quality = load(artifact_root / "reasoning/card_reasoning_quality_report.json")
    if cards.get("artifactType") != "business_object_cards":
        issues.append("invalid business_object_cards artifactType")
    if graph.get("artifactType") != "reasoning_card_graph":
        issues.append("invalid reasoning_card_graph artifactType")
    if mapping.get("artifactType") != "card_source_mapping":
        issues.append("invalid card_source_mapping artifactType")
    card_items = as_list(cards.get("cards"))
    if not card_items:
        issues.append("cards missing")
    node_ids = {as_dict(node).get("id") for node in as_list(graph.get("nodes"))}
    for edge in as_list(graph.get("edges")):
        item = as_dict(edge)
        if item.get("from") not in node_ids or item.get("to") not in node_ids:
            issues.append(f"edge unresolved: {item.get('edgeId')}")
        if str(item.get("from", "")).startswith(("demand::", "trend::")) and str(item.get("to", "")).startswith("action::"):
            issues.append(f"forbidden direct edge to action: {item.get('edgeId')}")
    metrics = as_dict(quality.get("metrics"))
    if float(metrics.get("cardTraceCoverageRate") or 0) < 0.95:
        issues.append("cardTraceCoverageRate below 0.95")
    if int(metrics.get("proxyMisuseViolationCount") or 0) != 0:
        issues.append("proxyMisuseViolationCount must be 0")
    if int(metrics.get("forbiddenEdgeCount") or 0) != 0:
        issues.append("forbiddenEdgeCount must be 0")
    if int(metrics.get("knowhowAsEvidenceViolationCount") or 0) != 0:
        issues.append("knowhowAsEvidenceViolationCount must be 0")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate runtime card artifacts.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    issues = validate(Path(args.artifact_root))
    if issues:
        for issue in issues:
            print(f"[error] {issue}")
        return 2
    print("ok: runtime card artifacts valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
