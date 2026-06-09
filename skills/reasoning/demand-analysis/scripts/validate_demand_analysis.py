#!/usr/bin/env python3
"""Validate demand-analysis artifacts against EvidencePack and strategy inputs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

FORBIDDEN_SCORE_KEYS = {
    "opportunityScore",
    "weightedScore",
    "ranking",
    "rankedOpportunityCards",
    "priority",
}

NON_DEMAND_TYPES = {
    "contentEvidence",
    "engagementEvidence",
    "shelfEvidence",
    "productEvidence",
}

IDENTITY_SEGMENTS = ("customer_key", "scenario_key", "painOrJob_key")
VOCAB_SEGMENTS = {
    "customer_key": "customers",
    "scenario_key": "scenarios",
    "painOrJob_key": "painOrJobs",
}
ALLOWED_STRENGTH = {"low", "medium", "high", "strong", "unknown"}
ALLOWED_CONFIDENCE = {"low", "medium", "high"}


def _repo_categories_dir() -> Path | None:
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "categories"
        if candidate.is_dir() and (parent / "skills").is_dir():
            return candidate
    return None


def _resolve_full_category_profile(evidence_pack: dict[str, Any]) -> dict[str, Any]:
    lean = evidence_pack.get("categoryProfile") or {}
    target_id = str(lean.get("categoryId") or "").strip()
    target_name = str(lean.get("categoryName") or "").strip()
    cats_dir = _repo_categories_dir()
    if not cats_dir:
        return lean
    for entry in sorted(cats_dir.iterdir()):
        if not entry.is_dir():
            continue
        path = entry / "category_profile.json"
        if not path.exists():
            continue
        try:
            profile = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(profile, dict):
            continue
        ids = {str(profile.get("categoryId") or "").strip()}
        names = {str(profile.get("categoryName") or "").strip()}
        aliases = profile.get("aliases") or {}
        ids.update(str(x).strip() for x in (aliases.get("categoryIds") or []))
        names.update(str(x).strip() for x in (aliases.get("categoryNames") or []))
        if (target_id and target_id in ids) or (target_name and target_name in names):
            return profile
    return lean


def _check_identity(
    signal: dict[str, Any],
    vocab: dict[str, Any],
    signal_id: str,
) -> list[str]:
    issues: list[str] = []
    identity = signal.get("identity")
    if not isinstance(identity, dict):
        issues.append(f"{signal_id}: missing identity tuple (P0)")
        return issues
    for seg in IDENTITY_SEGMENTS:
        value = identity.get(seg)
        if not isinstance(value, str) or not value.strip() or value.strip().lower() in {"unknown", "null", "none"}:
            issues.append(f"{signal_id}: identity.{seg} must be non-empty controlled-vocab value (P0)")
            continue
        allowed = list(vocab.get(VOCAB_SEGMENTS[seg]) or [])
        if value != "_other" and value not in allowed:
            issues.append(
                f"{signal_id}: identity.{seg}={value!r} not in demandVocab.{VOCAB_SEGMENTS[seg]} and not _other (P0)"
            )
    return issues


def _check_metrics(signal: dict[str, Any], signal_id: str) -> list[str]:
    issues: list[str] = []
    metrics = signal.get("metrics")
    if not isinstance(metrics, dict):
        issues.append(f"{signal_id}: missing metrics object (P0)")
        return issues
    strength = str(metrics.get("strength") or "").lower()
    if strength not in ALLOWED_STRENGTH:
        issues.append(f"{signal_id}: metrics.strength={strength!r} not in {sorted(ALLOWED_STRENGTH)} (P0)")
    confidence = str(metrics.get("confidence") or "").lower()
    if confidence not in ALLOWED_CONFIDENCE:
        issues.append(f"{signal_id}: metrics.confidence={confidence!r} not in {sorted(ALLOWED_CONFIDENCE)} (P0)")
    for key in ("supportingEvidenceCount", "counterEvidenceCount"):
        value = metrics.get(key)
        if not isinstance(value, int) or value < 0:
            issues.append(f"{signal_id}: metrics.{key} must be a non-negative int (P0)")
    return issues


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def collect_keys(value: Any) -> set[str]:
    keys: set[str] = set()
    if isinstance(value, dict):
        for key, child in value.items():
            keys.add(str(key))
            keys.update(collect_keys(child))
    elif isinstance(value, list):
        for child in value:
            keys.update(collect_keys(child))
    return keys


def evidence_index(evidence_pack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    blocks = evidence_pack.get("evidenceBlocks")
    if not isinstance(blocks, list):
        return {}
    return {
        str(block.get("evidenceId")): block
        for block in blocks
        if isinstance(block, dict) and block.get("evidenceId")
    }


def is_demand_evidence(block: dict[str, Any]) -> bool:
    return block.get("type") == "commentEvidence" or "demandStrength" in block.get("usableFor", [])


def preflight(
    artifact_root: Path,
    evidence_path: Path,
    resolved_path: Path,
    demand_path: Path,
    gap_path: Path,
) -> list[str]:
    issues: list[str] = []
    if not evidence_path.exists():
        issues.append(f"missing EvidencePack: {evidence_path}; run evidence-pack")
    if not resolved_path.exists():
        issues.append(f"missing ResolvedParameterPack: {resolved_path}; run parameter-pack-management")
    if not demand_path.exists():
        issues.append(f"missing demand output: {demand_path}")
    if not gap_path.exists():
        issues.append(f"missing demand gap output: {gap_path}")
    if not artifact_root.exists():
        issues.append(f"missing artifactRoot: {artifact_root}")
    return issues


def validate(artifact_root: Path) -> tuple[bool, list[str], dict[str, Any]]:
    evidence_path = artifact_root / "evidence/evidence_pack.json"
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    demand_path = artifact_root / "reasoning/demand_signals.json"
    gap_path = artifact_root / "reasoning/demand_gap_report.json"

    issues = preflight(artifact_root, evidence_path, resolved_path, demand_path, gap_path)
    if issues:
        return False, issues, {}

    evidence_pack = load_json(evidence_path)
    resolved_pack = load_json(resolved_path)
    demand_output = load_json(demand_path)
    load_json(gap_path)

    category_profile = _resolve_full_category_profile(evidence_pack)
    demand_vocab = category_profile.get("demandVocab") or {}
    if not demand_vocab:
        issues.append("category_profile.demandVocab is missing — identity contract requires controlled vocab (P0)")

    index = evidence_index(evidence_pack)
    if not index:
        issues.append("EvidencePack has no indexable evidenceBlocks")

    demand_blocks = [block for block in index.values() if "demandStrength" in block.get("usableFor", [])]
    classification_risks = [
        block.get("evidenceId")
        for block in demand_blocks
        if block.get("type") in NON_DEMAND_TYPES
    ]
    if classification_risks:
        issues.append(f"classification risk: non-demand evidence tagged demandStrength {classification_risks}")

    if not resolved_pack.get("resolvedFactWeights"):
        issues.append("ResolvedParameterPack.resolvedFactWeights is empty")

    if not resolved_pack.get("activeGates"):
        issues.append("ResolvedParameterPack.activeGates is empty")

    if not demand_output.get("appliedFactWeights"):
        issues.append("demand output missing appliedFactWeights")

    if "activeGates" not in demand_output:
        issues.append("demand output missing activeGates")

    signals = demand_output.get("demandSignals")
    if not isinstance(signals, list) or not signals:
        issues.append("demandSignals must be a non-empty list")
        signals = []

    for signal in signals:
        if not isinstance(signal, dict):
            issues.append("demandSignals contains non-object item")
            continue
        signal_id = signal.get("signalId") or "<missing-signal-id>"
        refs = signal.get("supportingEvidenceIds")
        if not isinstance(refs, list) or not refs:
            issues.append(f"{signal_id}: supportingEvidenceIds must be non-empty")
            continue
        for ref in refs:
            block = index.get(str(ref))
            if not block:
                issues.append(f"{signal_id}: evidenceId {ref} not found")
                continue
            if not is_demand_evidence(block):
                issues.append(f"{signal_id}: evidenceId {ref} is not demandStrength/commentEvidence")
        for field in ("customer", "scenario", "painOrJob", "desiredOutcome"):
            if not str(signal.get(field) or "").strip():
                issues.append(f"{signal_id}: missing business field {field}")
        if signal.get("strength") == "strong" and "noDemandEvidence" in demand_output.get("activeGates", []):
            issues.append(f"{signal_id}: strong demand is not allowed while noDemandEvidence is active")
        if not str(signal.get("whyThisIsDemand") or "").strip():
            issues.append(f"{signal_id}: missing whyThisIsDemand")
        issues.extend(_check_identity(signal, demand_vocab, signal_id))
        issues.extend(_check_metrics(signal, signal_id))

    forbidden = collect_keys(demand_output) & FORBIDDEN_SCORE_KEYS
    if forbidden:
        issues.append(f"demand output contains scoring/ranking keys: {sorted(forbidden)}")

    quality_eval = demand_output.get("qualityEval")
    if not isinstance(quality_eval, dict):
        issues.append("qualityEval must be an object")
    else:
        if quality_eval.get("overallPass") is not True:
            issues.append("qualityEval.overallPass is not true")
        score = quality_eval.get("score")
        if not isinstance(score, (int, float)) or score < 80:
            issues.append("qualityEval.score must be >= 80")

    summary = {
        "evidenceBlockCount": len(index),
        "demandStrengthCount": len(demand_blocks),
        "signalCount": len(signals),
        "overallPass": not issues,
    }
    return not issues, issues, summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate demand-analysis outputs.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()

    ok, issues, summary = validate(args.artifact_root)
    for issue in issues:
        print(f"ISSUE: {issue}")
    if summary:
        print(
            "summary "
            f"evidenceBlockCount={summary['evidenceBlockCount']} "
            f"demandStrengthCount={summary['demandStrengthCount']} "
            f"signalCount={summary['signalCount']} "
            f"overallPass={summary['overallPass']}"
        )
    else:
        print("summary overallPass=False")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
