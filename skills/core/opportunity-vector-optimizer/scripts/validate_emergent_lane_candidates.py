#!/usr/bin/env python3
"""Validate review-only emergent lane candidate artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


CANDIDATES_REL = "strategy/emergent_lane_candidates.json"
REVIEW_REL = "strategy/emergent_lane_review_report.md"
MERGE_REL = "strategy/lane_taxonomy_merge_suggestions.json"
GAP_REL = "strategy/lane_taxonomy_gap_report.md"
SOURCE_MODE = "data_driven_emergent_lane"
REVIEW_STATUS = "needs_human_review"
PROOF_KEYS = {"direct", "proxy", "context", "reverse"}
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


def has_trace(candidate: dict[str, Any]) -> bool:
    return bool(
        candidate.get("supportingEvidenceRefs")
        or candidate.get("supportingFactRefs")
        or candidate.get("supportingFindingRefs")
        or candidate.get("supportingPersonaRefs")
    )


def validate(artifact_root: Path) -> list[str]:
    issues: list[str] = []
    required = [CANDIDATES_REL, REVIEW_REL, MERGE_REL, GAP_REL]
    for rel in required:
        if not (artifact_root / rel).exists():
            issues.append(f"missing output: {rel}")
    if issues:
        return issues

    try:
        doc = load_json(artifact_root / CANDIDATES_REL)
        merge_doc = load_json(artifact_root / MERGE_REL)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return [f"invalid json: {exc}"]

    text_payload = json.dumps(doc, ensure_ascii=False)
    if "demandStrength" in text_payload:
        issues.append("demandStrength must not appear in emergent lane candidates")
    for term in OLD_CATEGORY_TERMS:
        if term in text_payload:
            issues.append(f"old category term leaked: {term}")

    if doc.get("schemaVersion") != "0.1.0":
        issues.append("schemaVersion must be 0.1.0")
    if doc.get("sourceMode") != SOURCE_MODE:
        issues.append(f"sourceMode must be {SOURCE_MODE}")

    candidates = as_list(doc.get("emergentLaneCandidates"))
    quality = as_dict(doc.get("quality"))
    if quality.get("emergentLaneCandidateCount") != len(candidates):
        issues.append("quality.emergentLaneCandidateCount must match candidates length")
    if candidates and float(quality.get("emergentLaneHumanReviewRequiredRate") or 0) != 1.0:
        issues.append("all emergent lane candidates must require human review")
    if int(quality.get("candidateWithoutEvidenceCount") or 0) != 0:
        issues.append("candidateWithoutEvidenceCount must be 0")
    if int(quality.get("oldCategoryLaneLeakageCount") or 0) != 0:
        issues.append("oldCategoryLaneLeakageCount must be 0")

    seen_ids: set[str] = set()
    for idx, candidate in enumerate(candidates, start=1):
        if not isinstance(candidate, dict):
            issues.append(f"candidate[{idx}] must be object")
            continue
        lane_id = str(candidate.get("laneCandidateId") or "")
        if not lane_id:
            issues.append(f"candidate[{idx}] laneCandidateId missing")
        if lane_id in seen_ids:
            issues.append(f"duplicate laneCandidateId: {lane_id}")
        seen_ids.add(lane_id)
        if candidate.get("sourceMode") != SOURCE_MODE:
            issues.append(f"{lane_id} invalid sourceMode")
        if candidate.get("needsHumanReview") is not True:
            issues.append(f"{lane_id} needsHumanReview must be true")
        if candidate.get("reviewStatus") != REVIEW_STATUS:
            issues.append(f"{lane_id} reviewStatus must be {REVIEW_STATUS}")
        if candidate.get("relationToExistingLane") not in {"new", "merge", "rename", "reject"}:
            issues.append(f"{lane_id} invalid relationToExistingLane")
        if not has_trace(candidate):
            issues.append(f"{lane_id} missing evidence/fact/finding/persona trace")
        mix = as_dict(candidate.get("proofPowerMix"))
        if set(mix) != PROOF_KEYS:
            issues.append(f"{lane_id} proofPowerMix keys must be direct/proxy/context/reverse")
        if int(float(mix.get("direct") or 0)) == 0 and candidate.get("dataBoundary") == "direct_supported":
            issues.append(f"{lane_id} direct_supported without direct evidence")

    if not isinstance(merge_doc.get("mergeSuggestions"), list):
        issues.append("lane_taxonomy_merge_suggestions.mergeSuggestions must be list")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate emergent lane candidate artifacts.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    issues = validate(Path(args.artifact_root))
    if issues:
        for issue in issues:
            print(f"[error] {issue}")
        return 2
    print("ok: emergent lane candidates valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
