#!/usr/bin/env python3
"""Validate opportunity-vector-optimizer outputs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


REQUIRED_FILES = (
    "strategy/lane_taxonomy_resolved.json",
    "insight/insight_findings.json",
    "insight/lane_evidence_matrix.json",
    "insight/lane_opportunity_candidates.json",
    "insight/opportunity_vector_matrix.json",
    "insight/opportunity_optimization_result.json",
    "evaluation/opportunity_quality_report.json",
    "evaluation/opportunity_quality_report.html",
)
REQUIRED_DIMENSIONS = {
    "demandCluster",
    "scenarioPersona",
    "painJob",
    "trendSignal",
    "keywordDemand",
    "visualPromise",
    "shelfCoverage",
    "competitionGap",
    "ownCoverage",
    "verifiableAction",
    "reverseEvidence",
}
REQUIRED_DIMENSION_FIELDS = {
    "value",
    "score",
    "confidence",
    "supportingEvidenceRefs",
    "counterEvidenceRefs",
    "missingProof",
    "businessReason",
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def issue(condition: bool, issues: list[str], message: str) -> None:
    if not condition:
        issues.append(message)


def validate(artifact_root: Path) -> list[str]:
    issues: list[str] = []
    for rel in REQUIRED_FILES:
        issue((artifact_root / rel).exists(), issues, f"missing output: {rel}")
    if issues:
        return issues

    taxonomy = load_json(artifact_root / "strategy/lane_taxonomy_resolved.json")
    lane_matrix = load_json(artifact_root / "insight/lane_evidence_matrix.json")
    insight_findings = load_json(artifact_root / "insight/insight_findings.json")
    lane_candidates = load_json(artifact_root / "insight/lane_opportunity_candidates.json")
    vector_matrix = load_json(artifact_root / "insight/opportunity_vector_matrix.json")
    optimization = load_json(artifact_root / "insight/opportunity_optimization_result.json")
    quality = load_json(artifact_root / "evaluation/opportunity_quality_report.json")

    for group in ("audienceLanes", "craftLanes", "styleLanes", "scenarioLanes", "hairTypeLanes"):
        issue(bool(as_list(taxonomy.get(group))), issues, f"{group} empty")
    for key in (
        "demandConcentrations",
        "scenarioPreferences",
        "audienceProfileSignals",
        "purchaseBarriers",
        "negativeExpressionFindings",
        "keywordDemandSignals",
        "shelfGapFindings",
        "competitiveReferenceFindings",
        "ownCoverageFindings",
        "reverseEvidenceFindings",
        "dataGaps",
    ):
        issue(isinstance(insight_findings.get(key), list), issues, f"insightFindings.{key} missing")
    finding_quality = insight_findings.get("quality") if isinstance(insight_findings.get("quality"), dict) else {}
    issue("findingCount" in finding_quality, issues, "insightFindings.quality.findingCount missing")
    issue("keywordDemandSignalCount" in finding_quality, issues, "insightFindings.quality.keywordDemandSignalCount missing")
    issue(bool(as_list(lane_matrix.get("taggedEvidence"))), issues, "taggedEvidence empty")
    issue(float((lane_matrix.get("quality") or {}).get("laneCoverageRate") or 0) > 0, issues, "laneCoverageRate must be > 0")
    for row in as_list(lane_matrix.get("laneStats")):
        if not isinstance(row, dict):
            continue
        for field in ("userEvidenceCount", "shelfEvidenceCount", "ownEvidenceCount", "proxyEvidenceCount", "proxyOnly"):
            issue(field in row, issues, f"laneStats.{row.get('laneKey')}.{field} missing")

    lane_candidate_items = as_list(lane_candidates.get("laneOpportunityCandidates"))
    issue(bool(lane_candidate_items), issues, "laneOpportunityCandidates empty")
    for candidate in lane_candidate_items:
        if not isinstance(candidate, dict):
            issues.append("laneOpportunityCandidates item is not object")
            continue
        issue(bool(candidate.get("laneCandidateId")), issues, "lane candidate id missing")
        issue(isinstance(candidate.get("matchedLanes"), dict), issues, f"{candidate.get('laneCandidateId')} matchedLanes missing")
        issue(isinstance(candidate.get("evidenceRoles"), dict), issues, f"{candidate.get('laneCandidateId')} evidenceRoles missing")
        issue(candidate.get("businessReadinessSeed") in {"validated", "candidate_needs_proof"}, issues, f"{candidate.get('laneCandidateId')} invalid readiness")

    vectors = as_list(vector_matrix.get("opportunityVectors"))
    issue(bool(vectors), issues, "opportunityVectors empty")
    for vector in vectors:
        if not isinstance(vector, dict):
            issues.append("opportunityVectors item is not object")
            continue
        dims = vector.get("dimensions") if isinstance(vector.get("dimensions"), dict) else {}
        issue(set(dims) >= REQUIRED_DIMENSIONS, issues, f"{vector.get('opportunityId')} missing dimensions")
        issue(isinstance(vector.get("laneSummary"), dict), issues, f"{vector.get('opportunityId')} laneSummary missing")
        for key, payload in dims.items():
            if not isinstance(payload, dict):
                issues.append(f"{vector.get('opportunityId')}.{key} dimension is not object")
                continue
            issue(set(payload) >= REQUIRED_DIMENSION_FIELDS, issues, f"{vector.get('opportunityId')}.{key} missing fields")
        if vector.get("businessReadinessSeed") == "validated":
            intents = as_list(vector.get("verifiableActionCandidates"))
            issue(bool(intents), issues, f"{vector.get('opportunityId')} verifiableActionCandidates empty")
            for intent in intents:
                if not isinstance(intent, dict):
                    issues.append(f"{vector.get('opportunityId')} action intent is not object")
                    continue
                for field in (
                    "actionType",
                    "reasonFromOpportunity",
                    "targetObjectHint",
                    "requiredEvidenceRoles",
                    "expectedBusinessEffect",
                    "validationMetricIntent",
                    "exitCriteriaIntent",
                    "readinessSeed",
                ):
                    issue(bool(intent.get(field)), issues, f"{vector.get('opportunityId')} action intent {field} missing")
                issue(
                    not any(field in intent for field in ("actionEvidenceBundle", "targetObjects", "readiness")),
                    issues,
                    f"{vector.get('opportunityId')} action intent contains P2-only fields",
                )

    issue(bool(as_list(optimization.get("validatedOpportunities"))), issues, "validatedOpportunities empty")
    for item in as_list(optimization.get("validatedOpportunities")):
        if isinstance(item, dict):
            issue(bool(as_list(item.get("verifiableActionCandidates"))), issues, f"{item.get('opportunityId')} validated item action intents empty")
    metrics = optimization.get("metrics") if isinstance(optimization.get("metrics"), dict) else {}
    issue("duplicateOpportunityRate" in metrics, issues, "metrics.duplicateOpportunityRate missing")
    issue("validatedOpportunityWithCandidateRate" in metrics, issues, "metrics.validatedOpportunityWithCandidateRate missing")
    issue(isinstance(quality.get("baseline"), dict), issues, "quality baseline missing")
    issue(isinstance(quality.get("current"), dict), issues, "quality current missing")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", required=True, type=Path)
    args = parser.parse_args(argv)
    issues = validate(args.artifact_root.resolve())
    if issues:
        print(f"FAIL  opportunity vector optimizer contract violated ({len(issues)} issue(s)):")
        for item in issues:
            print(f"  - {item}")
        return 1
    print(f"OK  opportunity vector optimizer outputs valid: {args.artifact_root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
