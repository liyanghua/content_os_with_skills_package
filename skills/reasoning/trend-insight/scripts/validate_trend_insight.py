#!/usr/bin/env python3
"""Validate trend-insight artifacts against EvidencePack and strategy inputs."""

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

SPEED_SUBTYPES = {"monthly_speed_goods", "weekly_speed_goods"}
VELOCITY_FACTS = {"salesRevenueMoM", "salesRevenueYoY", "salesVolumeMoM", "salesVolumeYoY"}

IDENTITY_SEGMENTS = ("theme_key", "priceBandKey", "styleAttrKey", "lifecycle")
VOCAB_SEGMENTS = {
    "theme_key": "themes",
    "priceBandKey": "priceBands",
    "styleAttrKey": "styleAttrs",
    "lifecycle": "lifecycleEnum",
}
ALLOWED_STRENGTH = {"low", "medium", "high", "unknown"}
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


def _check_identity(signal: dict[str, Any], vocab: dict[str, Any], signal_id: str) -> list[str]:
    issues: list[str] = []
    identity = signal.get("identity")
    if not isinstance(identity, dict):
        issues.append(f"{signal_id}: missing identity tuple (P0)")
        return issues
    for seg in IDENTITY_SEGMENTS:
        value = identity.get(seg)
        if not isinstance(value, str) or not value.strip():
            issues.append(f"{signal_id}: identity.{seg} must be non-empty (P0)")
            continue
        if seg == "lifecycle" and value == "unknown":
            continue
        if value.lower() in {"null", "none"}:
            issues.append(f"{signal_id}: identity.{seg} cannot be null/none (P0)")
            continue
        allowed = list(vocab.get(VOCAB_SEGMENTS[seg]) or [])
        if value != "_other" and value not in allowed:
            issues.append(
                f"{signal_id}: identity.{seg}={value!r} not in trendVocab.{VOCAB_SEGMENTS[seg]} and not _other (P0)"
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
    if not isinstance(metrics.get("durabilityFlag"), bool):
        issues.append(f"{signal_id}: metrics.durabilityFlag must be bool (P0)")
    for key in ("MoMRange", "YoYRange"):
        value = metrics.get(key)
        if value is not None and not isinstance(value, dict):
            issues.append(f"{signal_id}: metrics.{key} must be dict|null (P0)")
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


def is_latent_trend(block: dict[str, Any]) -> bool:
    subtype = str(block.get("subType") or "")
    facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
    return (
        subtype in SPEED_SUBTYPES
        or "speed" in subtype
        or subtype == "keyword_price_demand_proxy"
        or any(key in facts for key in VELOCITY_FACTS)
    )


def is_trend_evidence(block: dict[str, Any]) -> bool:
    return "trendStrength" in block.get("usableFor", []) or is_latent_trend(block)


def is_comment_or_demand_only(block: dict[str, Any]) -> bool:
    usable_for = block.get("usableFor", [])
    return block.get("type") == "commentEvidence" or (
        "demandStrength" in usable_for and "trendStrength" not in usable_for
    )


def all_signal_refs(signal: dict[str, Any]) -> list[str]:
    refs: list[str] = []
    for key in ("supportingEvidenceIds", "counterEvidenceIds", "lifecycleEvidenceIds", "saturationEvidenceIds"):
        value = signal.get(key)
        if isinstance(value, list):
            refs.extend(str(item) for item in value if str(item).strip())
    seen: set[str] = set()
    result: list[str] = []
    for ref in refs:
        if ref in seen:
            continue
        seen.add(ref)
        result.append(ref)
    return result


def preflight(
    artifact_root: Path,
    evidence_path: Path,
    resolved_path: Path,
    trend_path: Path,
    lifecycle_path: Path,
) -> list[str]:
    issues: list[str] = []
    if not artifact_root.exists():
        issues.append(f"missing artifactRoot: {artifact_root}")
    if not evidence_path.exists():
        issues.append(f"missing EvidencePack: {evidence_path}; run evidence-pack")
    if not resolved_path.exists():
        issues.append(f"missing ResolvedParameterPack: {resolved_path}; run parameter-pack-management")
    if not trend_path.exists():
        issues.append(f"missing trend output: {trend_path}")
    if not lifecycle_path.exists():
        issues.append(f"missing trend lifecycle output: {lifecycle_path}")
    return issues


def validate(artifact_root: Path) -> tuple[bool, list[str], dict[str, Any]]:
    evidence_path = artifact_root / "evidence/evidence_pack.json"
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    trend_path = artifact_root / "reasoning/trend_signals.json"
    lifecycle_path = artifact_root / "reasoning/trend_lifecycle_report.json"

    issues = preflight(artifact_root, evidence_path, resolved_path, trend_path, lifecycle_path)
    if issues:
        return False, issues, {}

    evidence_pack = load_json(evidence_path)
    resolved_pack = load_json(resolved_path)
    trend_output = load_json(trend_path)
    load_json(lifecycle_path)

    category_profile = _resolve_full_category_profile(evidence_pack)
    trend_vocab = category_profile.get("trendVocab") or {}
    if not trend_vocab:
        issues.append("category_profile.trendVocab is missing — identity contract requires controlled vocab (P0)")

    index = evidence_index(evidence_pack)
    if not index:
        issues.append("EvidencePack has no indexable evidenceBlocks")

    if not resolved_pack.get("resolvedDimensionWeights") and not resolved_pack.get("resolvedFactWeights"):
        issues.append("ResolvedParameterPack strategy weights are empty")

    if not trend_output.get("appliedDimensionWeights") and not trend_output.get("appliedFactWeights"):
        issues.append("trend output missing appliedDimensionWeights/appliedFactWeights")

    signals = trend_output.get("trendSignals")
    if not isinstance(signals, list) or not signals:
        issues.append("trendSignals must be a non-empty list")
        signals = []

    for signal in signals:
        if not isinstance(signal, dict):
            issues.append("trendSignals contains non-object item")
            continue
        signal_id = signal.get("signalId") or "<missing-signal-id>"
        supporting_refs = signal.get("supportingEvidenceIds")
        if not isinstance(supporting_refs, list) or not supporting_refs:
            issues.append(f"{signal_id}: supportingEvidenceIds must be non-empty")
            supporting_refs = []

        for field in ("trendName", "businessMeaning", "trendDirection", "whyThisIsTrend", "whyThisIsNotDemand"):
            if not str(signal.get(field) or "").strip():
                issues.append(f"{signal_id}: missing trend field {field}")
        if str(signal.get("lifecycle") or "unknown") == "unknown":
            issues.append(f"{signal_id}: lifecycle must be explicit")

        supporting_blocks: list[dict[str, Any]] = []
        for ref in all_signal_refs(signal):
            block = index.get(str(ref))
            if not block:
                issues.append(f"{signal_id}: evidenceId {ref} not found")
                continue
            if str(ref) in [str(item) for item in supporting_refs]:
                supporting_blocks.append(block)

        if supporting_blocks and not any(is_trend_evidence(block) for block in supporting_blocks):
            types = sorted({str(block.get("type") or "") for block in supporting_blocks})
            issues.append(f"{signal_id}: supporting evidence is not trend evidence; types={types}")

        for block in supporting_blocks:
            if is_comment_or_demand_only(block):
                issues.append(f"{signal_id}: commentEvidence/demandStrength cannot be trend main evidence")
            if block.get("subType") == "keyword_price_demand_proxy":
                rules = " ".join(str(item) for item in signal.get("appliedRules", []) if item)
                if "proxy" not in rules.lower():
                    issues.append(f"{signal_id}: keyword_price_demand_proxy must be marked as proxy")

        if signal.get("strength") == "high":
            durable = any(is_latent_trend(block) and block.get("type") != "engagementEvidence" for block in supporting_blocks)
            if not durable:
                issues.append(f"{signal_id}: high trend requires speed/lifecycle evidence, not content heat only")

        issues.extend(_check_identity(signal, trend_vocab, signal_id))
        issues.extend(_check_metrics(signal, signal_id))

    forbidden = collect_keys(trend_output) & FORBIDDEN_SCORE_KEYS
    if forbidden:
        issues.append(f"trend output contains scoring/ranking keys: {sorted(forbidden)}")

    quality_eval = trend_output.get("qualityEval")
    if not isinstance(quality_eval, dict):
        issues.append("qualityEval must be an object")
    else:
        if quality_eval.get("overallPass") is not True:
            issues.append("qualityEval.overallPass is not true")
        score = quality_eval.get("score")
        if not isinstance(score, (int, float)) or score < 80:
            issues.append("qualityEval.score must be >= 80")

    trend_blocks = [block for block in index.values() if "trendStrength" in block.get("usableFor", [])]
    latent_blocks = [block for block in index.values() if is_latent_trend(block)]
    summary = {
        "evidenceBlockCount": len(index),
        "trendStrengthCount": len(trend_blocks),
        "latentTrendEvidenceCount": len(latent_blocks),
        "signalCount": len(signals),
        "overallPass": not issues,
    }
    return not issues, issues, summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate trend-insight outputs.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()

    ok, issues, summary = validate(args.artifact_root)
    for issue in issues:
        print(f"ISSUE: {issue}")
    if summary:
        print(
            "summary "
            f"evidenceBlockCount={summary['evidenceBlockCount']} "
            f"trendStrengthCount={summary['trendStrengthCount']} "
            f"latentTrendEvidenceCount={summary['latentTrendEvidenceCount']} "
            f"signalCount={summary['signalCount']} "
            f"overallPass={summary['overallPass']}"
        )
    else:
        print("summary overallPass=False")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
