#!/usr/bin/env python3
"""Validate six-dimensional scene candidate matrix artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


MATRIX_REL = "strategy/scene_candidate_matrix.json"
REPORT_REL = "strategy/scene_candidate_review_report.md"
SOURCE_MODE = "assembled_from_emergent_lanes"
REVIEW_STATUS = "needs_human_review"
SCENE_DIMENSIONS = {
    "audienceRole",
    "taskTrigger",
    "usageContext",
    "constraints",
    "desiredOutcome",
    "concernsProofStandard",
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
    matrix_path = artifact_root / MATRIX_REL
    report_path = artifact_root / REPORT_REL
    if not matrix_path.exists():
        issues.append(f"missing output: {MATRIX_REL}")
    if not report_path.exists():
        issues.append(f"missing output: {REPORT_REL}")
    if issues:
        return issues
    try:
        doc = load_json(matrix_path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return [f"invalid json: {exc}"]

    payload = json.dumps(doc, ensure_ascii=False)
    if "demandStrength" in payload:
        issues.append("demandStrength must not appear in scene candidate matrix")
    for term in OLD_CATEGORY_TERMS:
        if term in payload:
            issues.append(f"old category term leaked: {term}")

    if doc.get("schemaVersion") != "0.1.0":
        issues.append("schemaVersion must be 0.1.0")
    if doc.get("artifactType") != "scene_candidate_matrix":
        issues.append("artifactType must be scene_candidate_matrix")
    candidates = as_list(doc.get("sceneCandidates"))
    quality = as_dict(doc.get("quality"))
    if quality.get("sceneCandidateCount") != len(candidates):
        issues.append("quality.sceneCandidateCount must match sceneCandidates length")
    if int(quality.get("singleLaneAsCompleteSceneViolationCount") or 0) != 0:
        issues.append("singleLaneAsCompleteSceneViolationCount must be 0")
    if int(quality.get("opportunityGateLeakageCount") or 0) != 0:
        issues.append("opportunityGateLeakageCount must be 0")
    if int(quality.get("oldCategorySceneLeakageCount") or 0) != 0:
        issues.append("oldCategorySceneLeakageCount must be 0")

    seen_ids: set[str] = set()
    for idx, candidate in enumerate(candidates, start=1):
        if not isinstance(candidate, dict):
            issues.append(f"sceneCandidates[{idx}] must be object")
            continue
        scene_id = str(candidate.get("sceneCandidateId") or "")
        if not scene_id:
            issues.append(f"sceneCandidates[{idx}] sceneCandidateId missing")
        if scene_id in seen_ids:
            issues.append(f"duplicate sceneCandidateId: {scene_id}")
        seen_ids.add(scene_id)
        if candidate.get("sourceMode") != SOURCE_MODE:
            issues.append(f"{scene_id} invalid sourceMode")
        if candidate.get("reviewStatus") != REVIEW_STATUS:
            issues.append(f"{scene_id} reviewStatus must be {REVIEW_STATUS}")
        if candidate.get("opportunityGateStatus") != "not_evaluated_in_this_task":
            issues.append(f"{scene_id} opportunity gate must not be evaluated in this task")
        dims = as_dict(candidate.get("sceneDimensions"))
        if set(dims) != SCENE_DIMENSIONS:
            issues.append(f"{scene_id} sceneDimensions must contain the six required dimensions")
        supported = 0
        for dim_name in SCENE_DIMENSIONS:
            dim = as_dict(dims.get(dim_name))
            if "value" not in dim or "status" not in dim or "traceRefs" not in dim:
                issues.append(f"{scene_id}.{dim_name} missing value/status/traceRefs")
            if dim.get("status") == "supported":
                supported += 1
                if not as_list(dim.get("traceRefs")):
                    issues.append(f"{scene_id}.{dim_name} supported without traceRefs")
        completeness = as_dict(candidate.get("sceneCompleteness"))
        if completeness.get("dimensionCount") != 6:
            issues.append(f"{scene_id} dimensionCount must be 6")
        if int(completeness.get("completeDimensionCount") or 0) != supported:
            issues.append(f"{scene_id} completeDimensionCount mismatch")
        if len(as_list(candidate.get("sourceLaneCandidateRefs"))) < 2:
            issues.append(f"{scene_id} must combine at least two lane atoms")
        boundary = as_dict(candidate.get("evidenceBoundary"))
        if boundary.get("directDemandIsRequiredForOpportunity") is not True:
            issues.append(f"{scene_id} must state direct demand is required for opportunity")
        if boundary.get("personaContextOnly") is not True:
            issues.append(f"{scene_id} must state persona context-only boundary")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate scene candidate matrix artifacts.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    issues = validate(Path(args.artifact_root))
    if issues:
        for issue in issues:
            print(f"[error] {issue}")
        return 2
    print("ok: scene candidate matrix valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
