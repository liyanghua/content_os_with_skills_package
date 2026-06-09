#!/usr/bin/env python3
"""Validate visual-demand-probe artifacts against EvidencePack and strategy inputs."""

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

VISUAL_FACT_KEYS = {
    "coverUrl",
    "imageUrl",
    "mainImageUrl",
    "videoFirstFrameUrl",
    "firstFrameUrl",
    "thumbnailUrl",
    "posterUrl",
    "title",
    "desc",
    "goodsName",
    "sellingPoint",
}

VISUAL_MEDIA_FACT_KEYS = {
    "coverUrl",
    "imageUrl",
    "mainImageUrl",
    "videoFirstFrameUrl",
    "firstFrameUrl",
    "thumbnailUrl",
    "posterUrl",
}

ALLOWED_HYPOTHESIS_STATUSES = {"unverified", "partially_supported", "validated_by_demand_evidence"}

IDENTITY_SEGMENTS = ("visualScene_key", "audience_key", "promiseType", "materialType")
VOCAB_SEGMENTS = {
    "visualScene_key": "scenes",
    "audience_key": "audiences",
    "promiseType": "promiseTypes",
    "materialType": "materialTypes",
}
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


def _check_identity(promise: dict[str, Any], vocab: dict[str, Any], promise_id: str) -> list[str]:
    issues: list[str] = []
    identity = promise.get("identity")
    if not isinstance(identity, dict):
        issues.append(f"{promise_id}: missing identity tuple (P0)")
        return issues
    for seg in IDENTITY_SEGMENTS:
        value = identity.get(seg)
        if not isinstance(value, str) or not value.strip() or value.strip().lower() in {"unknown", "null", "none"}:
            issues.append(f"{promise_id}: identity.{seg} must be non-empty controlled-vocab value (P0)")
            continue
        allowed = list(vocab.get(VOCAB_SEGMENTS[seg]) or [])
        if value != "_other" and value not in allowed:
            issues.append(
                f"{promise_id}: identity.{seg}={value!r} not in visualVocab.{VOCAB_SEGMENTS[seg]} and not _other (P0)"
            )
    return issues


def _check_metrics(promise: dict[str, Any], promise_id: str) -> list[str]:
    issues: list[str] = []
    metrics = promise.get("metrics")
    if not isinstance(metrics, dict):
        issues.append(f"{promise_id}: missing metrics object (P0)")
        return issues
    confidence = str(metrics.get("confidence") or "").lower()
    if confidence not in ALLOWED_CONFIDENCE:
        issues.append(f"{promise_id}: metrics.confidence={confidence!r} not in {sorted(ALLOWED_CONFIDENCE)} (P0)")
    for key in ("mediaAssetCount", "supportingEvidenceCount", "counterEvidenceCount"):
        value = metrics.get(key)
        if not isinstance(value, int) or value < 0:
            issues.append(f"{promise_id}: metrics.{key} must be a non-negative int (P0)")
    if not isinstance(metrics.get("promiseProofGapFlag"), bool):
        issues.append(f"{promise_id}: metrics.promiseProofGapFlag must be bool (P0)")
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


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def is_visual_evidence(block: dict[str, Any]) -> bool:
    facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
    return (
        "visualConsistency" in as_list(block.get("usableFor"))
        or block.get("type") in {"contentEvidence", "productEvidence", "shelfEvidence"}
        and (bool(block.get("rawExcerpt")) or any(facts.get(key) for key in VISUAL_FACT_KEYS))
    )


def media_urls_for_block(block: dict[str, Any]) -> set[str]:
    facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
    urls: set[str] = set()
    for key in VISUAL_MEDIA_FACT_KEYS:
        value = facts.get(key)
        if isinstance(value, str) and value.strip():
            urls.add(value.strip())
        elif isinstance(value, list):
            urls.update(str(item).strip() for item in value if str(item).strip())
    return urls


def all_promise_refs(promise: dict[str, Any]) -> list[str]:
    refs: list[str] = []
    for key in ("supportingEvidenceIds", "counterEvidenceIds"):
        refs.extend(str(item) for item in as_list(promise.get(key)) if str(item).strip())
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
    visual_path: Path,
    consistency_path: Path,
) -> list[str]:
    issues: list[str] = []
    if not artifact_root.exists():
        issues.append(f"missing artifactRoot: {artifact_root}")
    if not evidence_path.exists():
        issues.append(f"missing EvidencePack: {evidence_path}; run evidence-pack")
    if not resolved_path.exists():
        issues.append(f"missing ResolvedParameterPack: {resolved_path}; run parameter-pack-management")
    if not visual_path.exists():
        issues.append(f"missing visual output: {visual_path}")
    if not consistency_path.exists():
        issues.append(f"missing visual consistency output: {consistency_path}")
    return issues


def validate(artifact_root: Path) -> tuple[bool, list[str], dict[str, Any]]:
    evidence_path = artifact_root / "evidence/evidence_pack.json"
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    visual_path = artifact_root / "reasoning/visual_hypotheses.json"
    consistency_path = artifact_root / "reasoning/visual_consistency_report.json"

    issues = preflight(artifact_root, evidence_path, resolved_path, visual_path, consistency_path)
    warnings: list[str] = []
    if issues:
        return False, issues, {}

    evidence_pack = load_json(evidence_path)
    resolved_pack = load_json(resolved_path)
    visual_output = load_json(visual_path)
    load_json(consistency_path)

    category_profile = _resolve_full_category_profile(evidence_pack)
    visual_vocab = category_profile.get("visualVocab") or {}
    if not visual_vocab:
        issues.append("category_profile.visualVocab is missing — identity contract requires controlled vocab (P0)")

    index = evidence_index(evidence_pack)
    if not index:
        issues.append("EvidencePack has no indexable evidenceBlocks")

    if not resolved_pack.get("resolvedDimensionWeights") and not resolved_pack.get("resolvedFactWeights"):
        issues.append("ResolvedParameterPack strategy weights are empty")

    if not visual_output.get("appliedDimensionWeights") and not visual_output.get("appliedFactWeights"):
        issues.append("visual output missing appliedDimensionWeights/appliedFactWeights")

    promises = visual_output.get("visualPromises")
    if not isinstance(promises, list) or not promises:
        issues.append("visualPromises must be a non-empty list")
        promises = []

    promise_ids = {
        str(promise.get("promiseId"))
        for promise in promises
        if isinstance(promise, dict) and promise.get("promiseId")
    }

    visual_media_asset_count = 0
    referenced_media_by_evidence: dict[str, set[str]] = {}

    for promise in promises:
        if not isinstance(promise, dict):
            issues.append("visualPromises contains non-object item")
            continue
        promise_id = promise.get("promiseId") or "<missing-promise-id>"
        refs = as_list(promise.get("supportingEvidenceIds"))
        if not refs:
            issues.append(f"{promise_id}: supportingEvidenceIds must be non-empty")
        for field in ("promise", "businessMeaning", "proofPattern", "whyThisIsVisualPromise", "whyThisIsNotDemand"):
            if not str(promise.get(field) or "").strip():
                issues.append(f"{promise_id}: missing visual field {field}")
        if not as_list(promise.get("visualElements")):
            issues.append(f"{promise_id}: visualElements must be non-empty")
        if not as_list(promise.get("proofGapIds")) and not as_list(promise.get("missingEvidence")):
            issues.append(f"{promise_id}: proof gaps or missing evidence must be explicit")

        for ref in all_promise_refs(promise):
            block = index.get(str(ref))
            if not block:
                issues.append(f"{promise_id}: evidenceId {ref} not found")
                continue
            if str(ref) in [str(item) for item in refs] and not is_visual_evidence(block):
                issues.append(f"{promise_id}: evidenceId {ref} is not visual evidence")

        media_assets = promise.get("visualEvidenceAssets")
        if media_assets is None:
            media_assets = []
        if not isinstance(media_assets, list):
            issues.append(f"{promise_id}: visualEvidenceAssets must be a list")
            media_assets = []
        for asset in media_assets:
            if not isinstance(asset, dict):
                issues.append(f"{promise_id}: visualEvidenceAssets contains non-object item")
                continue
            visual_media_asset_count += 1
            source_id = str(asset.get("sourceEvidenceId") or "").strip()
            url = str(asset.get("url") or "").strip()
            asset_type = str(asset.get("assetType") or "").strip()
            if not source_id:
                issues.append(f"{promise_id}: visualEvidenceAsset missing sourceEvidenceId")
                continue
            if not url:
                issues.append(f"{promise_id}: visualEvidenceAsset missing url")
                continue
            if not asset_type:
                issues.append(f"{promise_id}: visualEvidenceAsset missing assetType")
            block = index.get(source_id)
            if not block:
                issues.append(f"{promise_id}: visualEvidenceAsset sourceEvidenceId {source_id} not found")
                continue
            media_urls = media_urls_for_block(block)
            if url not in media_urls:
                issues.append(f"{promise_id}: visualEvidenceAsset url not found in EvidenceBlock media fields for {source_id}")
                continue
            referenced_media_by_evidence.setdefault(source_id, set()).add(url)

        for ref in refs:
            block = index.get(str(ref))
            if not block:
                continue
            media_urls = media_urls_for_block(block)
            if media_urls and not media_urls.intersection(referenced_media_by_evidence.get(str(ref), set())):
                warnings.append(f"{promise_id}: evidenceId {ref} has visual media fields but visualEvidenceAssets does not reference them")

        issues.extend(_check_identity(promise, visual_vocab, promise_id))
        issues.extend(_check_metrics(promise, promise_id))

    hypotheses = visual_output.get("visualDemandHypotheses")
    if not isinstance(hypotheses, list):
        issues.append("visualDemandHypotheses must be a list")
        hypotheses = []
    for hypothesis in hypotheses:
        if not isinstance(hypothesis, dict):
            issues.append("visualDemandHypotheses contains non-object item")
            continue
        hypothesis_id = hypothesis.get("hypothesisId") or "<missing-hypothesis-id>"
        status = str(hypothesis.get("status") or "")
        if status not in ALLOWED_HYPOTHESIS_STATUSES:
            issues.append(f"{hypothesis_id}: status must not be verified demand")
        for ref in as_list(hypothesis.get("relatedPromiseIds")):
            if str(ref) not in promise_ids:
                issues.append(f"{hypothesis_id}: relatedPromiseId {ref} not found")
        if status in {"unverified", "partially_supported"} and not as_list(hypothesis.get("requiredDemandEvidence")):
            issues.append(f"{hypothesis_id}: requiredDemandEvidence must be explicit")

    forbidden = collect_keys(visual_output) & FORBIDDEN_SCORE_KEYS
    if forbidden:
        issues.append(f"visual output contains scoring/ranking keys: {sorted(forbidden)}")

    quality_eval = visual_output.get("qualityEval")
    if not isinstance(quality_eval, dict):
        issues.append("qualityEval must be an object")
    else:
        if quality_eval.get("overallPass") is not True:
            issues.append("qualityEval.overallPass is not true")
        score = quality_eval.get("score")
        if not isinstance(score, (int, float)) or score < 80:
            issues.append("qualityEval.score must be >= 80")

    visual_blocks = [block for block in index.values() if "visualConsistency" in as_list(block.get("usableFor"))]
    latent_visual_blocks = [block for block in index.values() if is_visual_evidence(block)]
    summary = {
        "evidenceBlockCount": len(index),
        "visualConsistencyCount": len(visual_blocks),
        "visualEvidenceCount": len(latent_visual_blocks),
        "visualMediaAssetCount": visual_media_asset_count,
        "promiseCount": len(promises),
        "hypothesisCount": len(hypotheses),
        "overallPass": not issues,
        "warnings": warnings,
    }
    return not issues, issues, summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate visual-demand-probe outputs.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()

    ok, issues, summary = validate(args.artifact_root)
    for issue in issues:
        print(f"ISSUE: {issue}")
    for warning in summary.get("warnings", []) if summary else []:
        print(f"WARNING: {warning}")
    if summary:
        print(
            "summary "
            f"evidenceBlockCount={summary['evidenceBlockCount']} "
            f"visualConsistencyCount={summary['visualConsistencyCount']} "
            f"visualEvidenceCount={summary['visualEvidenceCount']} "
            f"visualMediaAssetCount={summary['visualMediaAssetCount']} "
            f"promiseCount={summary['promiseCount']} "
            f"hypothesisCount={summary['hypothesisCount']} "
            f"overallPass={summary['overallPass']}"
        )
    else:
        print("summary overallPass=False")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
