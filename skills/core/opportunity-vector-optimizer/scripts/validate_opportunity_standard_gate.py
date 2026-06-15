#!/usr/bin/env python3
"""Validate opportunity standard gate artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


GATE_REL = "opportunity/opportunity_standard_gate.json"
REPORT_REL = "opportunity/opportunity_standard_gate_report.md"
FACTOR_KEYS = {
    "verifiedDemand",
    "trendGrowthSignal",
    "supplyCarryGap",
    "ownFeasibility",
    "verifiableAction",
}
OLD_CATEGORY_TERMS = ["发量", "发缝", "网底", "试戴", "假发", "高颅顶", "遮白发"]


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def validate(artifact_root: Path) -> list[str]:
    issues: list[str] = []
    gate_path = artifact_root / GATE_REL
    report_path = artifact_root / REPORT_REL
    if not gate_path.exists():
        issues.append(f"missing output: {GATE_REL}")
    if not report_path.exists():
        issues.append(f"missing output: {REPORT_REL}")
    if issues:
        return issues
    try:
        doc = load_json(gate_path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return [f"invalid json: {exc}"]

    payload = json.dumps(doc, ensure_ascii=False)
    if "demandStrength" in payload:
        issues.append("demandStrength must not appear in opportunity standard gate")
    for term in OLD_CATEGORY_TERMS:
        if term in payload:
            issues.append(f"old category term leaked: {term}")
    if doc.get("schemaVersion") != "0.1.0":
        issues.append("schemaVersion must be 0.1.0")
    if doc.get("artifactType") != "opportunity_standard_gate":
        issues.append("artifactType must be opportunity_standard_gate")
    entries = as_list(doc.get("opportunityGateEntries"))
    quality = as_dict(doc.get("quality"))
    if quality.get("sceneGateCount") != len(entries):
        issues.append("quality.sceneGateCount must match opportunityGateEntries length")
    if int(quality.get("proxyOnlyOpportunityViolationCount") or 0) != 0:
        issues.append("proxyOnlyOpportunityViolationCount must be 0")
    if int(quality.get("oldCategoryOpportunityLeakageCount") or 0) != 0:
        issues.append("oldCategoryOpportunityLeakageCount must be 0")

    seen_ids: set[str] = set()
    for idx, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            issues.append(f"opportunityGateEntries[{idx}] must be object")
            continue
        gate_id = str(entry.get("gateEntryId") or "")
        if not gate_id:
            issues.append(f"opportunityGateEntries[{idx}] gateEntryId missing")
        if gate_id in seen_ids:
            issues.append(f"duplicate gateEntryId: {gate_id}")
        seen_ids.add(gate_id)
        if entry.get("gateStatus") not in {"opportunity_candidate", "scene_hypothesis", "data_needed", "blocked"}:
            issues.append(f"{gate_id} invalid gateStatus")
        factors = as_dict(entry.get("gateFactors"))
        if set(factors) != FACTOR_KEYS:
            issues.append(f"{gate_id} must contain five opportunity factors")
        demand = as_dict(factors.get("verifiedDemand"))
        if entry.get("gateStatus") == "opportunity_candidate" and demand.get("status") != "pass":
            issues.append(f"{gate_id} opportunity_candidate must pass verifiedDemand")
        for factor_name in FACTOR_KEYS:
            factor = as_dict(factors.get(factor_name))
            if factor.get("status") not in {"pass", "partial", "missing", "blocked"}:
                issues.append(f"{gate_id}.{factor_name} invalid status")
            if factor.get("status") in {"pass", "partial"}:
                if not (as_list(factor.get("traceRefs")) or as_list(factor.get("evidenceRefs")) or as_list(factor.get("factRefs"))):
                    issues.append(f"{gate_id}.{factor_name} pass/partial without trace/evidence/fact refs")
        guardrails = as_dict(entry.get("guardrails"))
        if guardrails.get("keywordIsProxyOnly") is not True:
            issues.append(f"{gate_id} must state keyword proxy-only boundary")
        if guardrails.get("sceneIsNotOpportunity") is not True:
            issues.append(f"{gate_id} must state scene is not opportunity boundary")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate opportunity standard gate artifacts.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    issues = validate(Path(args.artifact_root))
    if issues:
        for issue in issues:
            print(f"[error] {issue}")
        return 2
    print("ok: opportunity standard gate valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
