#!/usr/bin/env python3
"""Validate polished opportunity reasoning report outputs."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


FORBIDDEN_KEYS = {"actionId", "gapId", "score", "ranking", "rankedOpportunityCards"}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def digest_report(report: dict[str, Any]) -> str:
    payload = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def walk_keys(value: Any) -> list[str]:
    keys: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            keys.append(str(key))
            keys.extend(walk_keys(item))
    elif isinstance(value, list):
        for item in value:
            keys.extend(walk_keys(item))
    return keys


def validate(source: dict[str, Any], polished: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    if polished.get("skillName") != "opportunity-reasoning-report-polished":
        issues.append("skillName must be opportunity-reasoning-report-polished")
    if polished.get("sourceReportRef") != "opportunity/reasoning_card_report.json":
        issues.append("sourceReportRef must point to opportunity/reasoning_card_report.json")
    if polished.get("inputDigestHash") != digest_report(source):
        issues.append("inputDigestHash does not match source report")
    source_oids = {str(chain.get("opportunityId") or "") for chain in as_list(source.get("opportunityChains")) if isinstance(chain, dict)}
    polished_oids = {str(chain.get("opportunityId") or "") for chain in as_list(polished.get("opportunityChains")) if isinstance(chain, dict)}
    if source_oids != polished_oids:
        issues.append(f"opportunityId set drift: source={sorted(source_oids)} polished={sorted(polished_oids)}")
    if polished.get("opportunityCount") != len(polished_oids):
        issues.append("opportunityCount does not match polished opportunityChains")
    forbidden_found = sorted(FORBIDDEN_KEYS.intersection(walk_keys(polished)))
    if forbidden_found:
        issues.append(f"polished report contains forbidden keys: {forbidden_found}")
    for idx, chain in enumerate(as_list(polished.get("opportunityChains"))):
        if not isinstance(chain, dict):
            issues.append(f"opportunityChains[{idx}] must be object")
            continue
        pv = chain.get("presentationViewV2")
        if not isinstance(pv, dict):
            issues.append(f"{chain.get('opportunityId')}: missing presentationViewV2")
            continue
        if not isinstance(pv.get("scenarioCard"), dict):
            issues.append(f"{chain.get('opportunityId')}: missing scenarioCard")
        if not isinstance(pv.get("opportunityCard"), dict):
            issues.append(f"{chain.get('opportunityId')}: missing opportunityCard")
        if not as_list(pv.get("actionCards")):
            issues.append(f"{chain.get('opportunityId')}: actionCards must not be empty")
    return issues


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate polished opportunity reasoning report")
    parser.add_argument("--artifact-root", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source_path = args.artifact_root / "opportunity/reasoning_card_report.json"
    polished_path = args.artifact_root / "opportunity/reasoning_card_report_polished.json"
    if not source_path.exists():
        print("ERROR: missing opportunity/reasoning_card_report.json")
        sys.exit(1)
    if not polished_path.exists():
        print("ERROR: missing opportunity/reasoning_card_report_polished.json")
        sys.exit(1)
    try:
        source = load_json(source_path)
        polished = load_json(polished_path)
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)
    issues = validate(source, polished)
    if issues:
        print("FAIL polished opportunity-reasoning-report")
        for issue in issues:
            print(f"- {issue}")
        sys.exit(1)
    print(f"OK polished opportunity-reasoning-report chains={len(as_list(polished.get('opportunityChains')))}")


if __name__ == "__main__":
    main()
