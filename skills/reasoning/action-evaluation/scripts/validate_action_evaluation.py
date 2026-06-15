#!/usr/bin/env python3
"""Validate TP-P2-1 action-evaluation skeleton status."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


STATUS_REL = "opportunity/action_evaluation_status.json"
MATRIX_REL = "opportunity/action_candidate_matrix.json"
QUALITY_JSON_REL = "opportunity/action_quality_report.json"
QUALITY_MD_REL = "opportunity/action_quality_report.md"
READINESS_VALUES = {"action_ready", "proof_ready", "data_needed", "blocked"}
REQUIRED_TOP_LEVEL = {
    "schemaVersion",
    "taskId",
    "skillName",
    "createdAt",
    "phase",
    "skeletonReady",
    "inputRefs",
    "expectedInputsForNextPhase",
    "nextExpectedOutputs",
    "outputsAvailable",
    "qualityEval",
}
REQUIRED_ACTION_FIELDS = {
    "actionId",
    "opportunityId",
    "actionType",
    "sourceActionIntentRef",
    "targetObjects",
    "benchmarkObjects",
    "actionEvidenceBundle",
    "dataRequirements",
    "analysisNeeded",
    "executionBoundary",
    "validationMetric",
    "exitCriteria",
    "readinessSeed",
}
REQUIRED_BUNDLE_FIELDS = {
    "opportunityEvidenceRefs",
    "actionSpecificEvidenceRefs",
    "targetObjectRefs",
    "benchmarkObjectRefs",
    "reverseEvidenceRefs",
    "missingProofTasks",
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def validate(artifact_root: Path) -> list[str]:
    issues: list[str] = []
    path = artifact_root / STATUS_REL
    if not path.exists():
        return [f"missing output: {STATUS_REL}"]
    try:
        status = load_json(path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return [f"invalid json: {exc}"]

    missing = sorted(REQUIRED_TOP_LEVEL - set(status))
    for field in missing:
        issues.append(f"missing field: {field}")
    if status.get("skillName") != "action-evaluation":
        issues.append("skillName must be action-evaluation")
    matrix_path = artifact_root / MATRIX_REL
    matrix_exists = matrix_path.exists()
    quality_path = artifact_root / QUALITY_JSON_REL
    quality_md_path = artifact_root / QUALITY_MD_REL
    quality_exists = quality_path.exists()
    if quality_exists:
        expected_phase = "TP-P2-3-action-quality-report"
    elif matrix_exists:
        expected_phase = "TP-P2-2-action-candidate-matrix"
    else:
        expected_phase = "TP-P2-1-skeleton"
    if status.get("phase") != expected_phase:
        issues.append(f"phase must be {expected_phase}")
    if status.get("skeletonReady") is not True:
        issues.append("skeletonReady must be true")

    outputs = as_dict(status.get("outputsAvailable"))
    if outputs.get("actionCandidateMatrix") is not matrix_exists:
        issues.append(f"outputsAvailable.actionCandidateMatrix must be {matrix_exists}")
    if outputs.get("actionQualityReport") is not quality_exists:
        issues.append(f"outputsAvailable.actionQualityReport must be {quality_exists}")

    quality = as_dict(status.get("qualityEval"))
    if quality.get("overallPass") is not True:
        issues.append("qualityEval.overallPass must be true for skeleton status")
    if quality.get("issues") not in ([], None):
        issues.append("qualityEval.issues must be empty")

    expected_outputs = status.get("nextExpectedOutputs")
    if not isinstance(expected_outputs, list) or "opportunity/action_candidate_matrix.json" not in expected_outputs:
        issues.append("nextExpectedOutputs must include opportunity/action_candidate_matrix.json")
    if matrix_exists:
        issues.extend(validate_matrix(matrix_path))
    if quality_exists:
        issues.extend(validate_quality_report(quality_path, quality_md_path))
    return issues


def ratio(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return round(numerator / denominator, 4)


def validate_matrix(path: Path) -> list[str]:
    issues: list[str] = []
    try:
        matrix = load_json(path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return [f"invalid action candidate matrix json: {exc}"]
    if matrix.get("skillName") != "action-evaluation":
        issues.append("matrix.skillName must be action-evaluation")
    actions = matrix.get("actions")
    if not isinstance(actions, list):
        return ["matrix.actions must be list"]
    if not actions:
        issues.append("matrix.actions empty")
    complete = 0
    for index, action in enumerate(actions, start=1):
        if not isinstance(action, dict):
            issues.append(f"actions[{index}] must be object")
            continue
        missing = sorted(REQUIRED_ACTION_FIELDS - set(action))
        for field in missing:
            issues.append(f"actions[{index}] missing {field}")
        if "readiness" in action:
            issues.append(f"actions[{index}] must not contain final readiness in TP-P2-2")
        bundle = as_dict(action.get("actionEvidenceBundle"))
        bundle_missing = sorted(REQUIRED_BUNDLE_FIELDS - set(bundle))
        for field in bundle_missing:
            issues.append(f"actions[{index}].actionEvidenceBundle missing {field}")
        if bundle.get("opportunityEvidenceRefs") and bundle.get("actionSpecificEvidenceRefs"):
            complete += 1
        if not isinstance(action.get("targetObjects"), list):
            issues.append(f"actions[{index}].targetObjects must be list")
        if not isinstance(action.get("benchmarkObjects"), list):
            issues.append(f"actions[{index}].benchmarkObjects must be list")
        if not as_dict(action.get("validationMetric")).get("intent"):
            issues.append(f"actions[{index}].validationMetric.intent missing")
        if not as_dict(action.get("exitCriteria")).get("intent"):
            issues.append(f"actions[{index}].exitCriteria.intent missing")
    actual_rate = ratio(complete, len(actions))
    quality = as_dict(matrix.get("quality"))
    declared_rate = quality.get("actionEvidenceBundleCompleteRate")
    if declared_rate is None:
        issues.append("quality.actionEvidenceBundleCompleteRate missing")
    elif abs(float(declared_rate) - actual_rate) > 0.0001:
        issues.append(f"quality.actionEvidenceBundleCompleteRate mismatch: {declared_rate}!={actual_rate}")
    if actual_rate < 0.9:
        issues.append(f"actionEvidenceBundleCompleteRate={actual_rate}<0.90")
    if quality.get("readinessFinalized") is not False:
        issues.append("quality.readinessFinalized must be false in TP-P2-2")
    return issues


def validate_quality_report(path: Path, md_path: Path) -> list[str]:
    issues: list[str] = []
    try:
        report = load_json(path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return [f"invalid action quality report json: {exc}"]
    if report.get("skillName") != "action-evaluation":
        issues.append("quality.skillName must be action-evaluation")
    if report.get("phase") != "TP-P2-3-action-quality-report":
        issues.append("quality.phase must be TP-P2-3-action-quality-report")
    actions = report.get("actions")
    if not isinstance(actions, list):
        return ["quality.actions must be list"]
    metrics = as_dict(report.get("metrics"))
    required_metrics = {
        "actionReadyOpportunityRate",
        "actionSpecificityRate",
        "targetObjectSpecificityRate",
        "validationMetricCoverageRate",
        "missingDataExplicitRate",
        "reusedRationaleRate",
        "standaloneActionLeakageCount",
        "actionEvidenceOverlapRate",
    }
    for metric in sorted(required_metrics - set(metrics)):
        issues.append(f"quality.metrics missing {metric}")
    distribution = as_dict(report.get("readinessDistribution"))
    for value in READINESS_VALUES:
        if value not in distribution:
            issues.append(f"readinessDistribution missing {value}")
    for index, action in enumerate(actions, start=1):
        if not isinstance(action, dict):
            issues.append(f"quality.actions[{index}] must be object")
            continue
        readiness = action.get("readiness")
        if readiness not in READINESS_VALUES:
            issues.append(f"quality.actions[{index}].readiness invalid: {readiness}")
        if readiness == "action_ready":
            if not action.get("actionSpecificEvidenceCount"):
                issues.append(f"quality.actions[{index}] action_ready without action evidence")
            if not action.get("targetObjectCount"):
                issues.append(f"quality.actions[{index}] action_ready without target object")
            if not as_dict(action.get("validationMetric")).get("intent"):
                issues.append(f"quality.actions[{index}] action_ready without validation metric")
            if not as_dict(action.get("exitCriteria")).get("intent"):
                issues.append(f"quality.actions[{index}] action_ready without exit criteria")
        if readiness in {"proof_ready", "data_needed", "blocked"}:
            if not action.get("dataRequirements") and not action.get("missingProofTasks"):
                issues.append(f"quality.actions[{index}] {readiness} missing data requirements or proof tasks")
    summary = as_dict(report.get("summary"))
    if summary.get("readinessFinalized") is not True:
        issues.append("quality.summary.readinessFinalized must be true")
    if not md_path.exists():
        issues.append(f"missing output: {QUALITY_MD_REL}")
    else:
        text = md_path.read_text(encoding="utf-8")
        if "Action Quality Report" not in text:
            issues.append("quality markdown missing title")
        if "actionReadyOpportunityRate" not in text:
            issues.append("quality markdown missing actionReadyOpportunityRate")
    return issues


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", required=True, type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    artifact_root = args.artifact_root.resolve()
    issues = validate(artifact_root)
    if issues:
        print(f"FAIL  action evaluation skeleton invalid ({len(issues)} issue(s)):")
        for issue in issues:
            print(f"  - {issue}")
        return 1
    print(f"OK  action evaluation skeleton valid: {artifact_root}")
    matrix_path = artifact_root / MATRIX_REL
    if matrix_path.exists():
        matrix = load_json(matrix_path)
        rate = as_dict(matrix.get("quality")).get("actionEvidenceBundleCompleteRate", 0)
        print(f"overallPass=True phase={matrix.get('phase')} actionEvidenceBundleCompleteRate={rate}")
    quality_path = artifact_root / QUALITY_JSON_REL
    if quality_path.exists():
        report = load_json(quality_path)
        rate = as_dict(report.get("metrics")).get("actionReadyOpportunityRate", 0)
        print(f"overallPass=True phase={report.get('phase')} actionReadyOpportunityRate={rate}")
    else:
        print("overallPass=True phase=TP-P2-1-skeleton")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
