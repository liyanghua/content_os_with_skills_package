#!/usr/bin/env python3
"""Validate shelf-fit-analysis artifacts against EvidencePack and strategy inputs."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

FORBIDDEN_SCORE_KEYS = {
    "opportunityScore",
    "weightedScore",
    "ranking",
    "rankedOpportunityCards",
    "priority",
}

FIT_LEVELS = {"unknown", "weak", "medium", "strong"}
ALLOWED_OWN_RIVAL_FIT = {"weak", "medium", "strong", "unknown"}
IDENTITY_SEGMENTS = ("productScope_key", "gapType", "competitorCoverage", "ownCoverage", "priceBandKey")
VOCAB_SEGMENTS = {
    "productScope_key": "productScopes",
    "gapType": "gapTypes",
    "competitorCoverage": "coverageLevels",
    "ownCoverage": "coverageLevels",
    "priceBandKey": "priceBandKeys",
}
METRICS_INT_KEYS = (
    "skuCount",
    "ownSkuCount",
    "rivalSkuCount",
    "reviewCount",
    "supportingEvidenceCount",
    "counterEvidenceCount",
)
SHELF_FACT_KEYS = {
    "goodsName",
    "sellingPoint",
    "price",
    "priceBand",
    "sku",
    "review",
    "link",
    "mainImageUrl",
    "salesRevenueMoM",
    "salesRevenueYoY",
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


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
        if not isinstance(value, str) or not value.strip() or value.strip().lower() in {"unknown", "null", "none"}:
            issues.append(f"{signal_id}: identity.{seg} must be non-empty controlled-vocab value (P0)")
            continue
        allowed = list(vocab.get(VOCAB_SEGMENTS[seg]) or [])
        if value != "_other" and value not in allowed:
            issues.append(
                f"{signal_id}: identity.{seg}={value!r} not in shelfVocab.{VOCAB_SEGMENTS[seg]} and not _other (P0)"
            )
    return issues


def _check_metrics(signal: dict[str, Any], signal_id: str) -> list[str]:
    issues: list[str] = []
    metrics = signal.get("metrics")
    if not isinstance(metrics, dict):
        issues.append(f"{signal_id}: missing metrics object (P0)")
        return issues
    for key in ("competitorShelfFit", "ownShelfFit"):
        value = str(metrics.get(key) or "").lower()
        if value not in ALLOWED_OWN_RIVAL_FIT:
            issues.append(f"{signal_id}: metrics.{key}={value!r} not in {sorted(ALLOWED_OWN_RIVAL_FIT)} (P0)")
    for key in METRICS_INT_KEYS:
        value = metrics.get(key)
        if not isinstance(value, int) or value < 0:
            issues.append(f"{signal_id}: metrics.{key} must be a non-negative int (P0)")
    width = metrics.get("priceBandWidth")
    if not isinstance(width, (int, float)) or width < 0 or width != width:
        issues.append(f"{signal_id}: metrics.priceBandWidth must be a finite non-negative number (P0)")
    return issues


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


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def ordered_unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if not item or item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


def normalized_set(value: Any) -> set[str]:
    return {str(item).strip() for item in as_list(value) if str(item).strip()}


def evidence_index(evidence_pack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    blocks = evidence_pack.get("evidenceBlocks")
    if not isinstance(blocks, list):
        return {}
    return {
        str(block.get("evidenceId")): block
        for block in blocks
        if isinstance(block, dict) and block.get("evidenceId")
    }


def identity_from_resolved(resolved_pack: dict[str, Any]) -> dict[str, set[str]]:
    identity = resolved_pack.get("enterpriseIdentity") if isinstance(resolved_pack.get("enterpriseIdentity"), dict) else {}
    brands = normalized_set(identity.get("ownBrandNames")) | normalized_set(identity.get("ownBrandAliases"))
    return {
        "brands": brands,
        "shops": normalized_set(identity.get("ownShopNames")),
        "shop_ids": normalized_set(identity.get("ownShopIds")),
    }


def evidence_facts(block: dict[str, Any]) -> dict[str, Any]:
    return block.get("facts") if isinstance(block.get("facts"), dict) else {}


def tool_name(block: dict[str, Any]) -> str:
    facts = evidence_facts(block)
    return str(facts.get("toolName") or block.get("toolName") or "")


def is_own_evidence(block: dict[str, Any], identity: dict[str, set[str]]) -> bool:
    facts = evidence_facts(block)
    if block.get("type") == "enterpriseEvidence":
        return True
    if ".self." in tool_name(block):
        return True
    brand = str(facts.get("brandName") or "").strip()
    shop = str(facts.get("shopName") or "").strip()
    shop_id = str(facts.get("shopId") or facts.get("shop_id") or "").strip()
    return (
        bool(brand and brand in identity["brands"])
        or bool(shop and shop in identity["shops"])
        or bool(shop_id and shop_id in identity["shop_ids"])
    )


def is_market_evidence(block: dict[str, Any]) -> bool:
    return ".market." in tool_name(block) or str(block.get("subType") or "").startswith(("monthly_", "weekly_", "price_band"))


def block_brand(block: dict[str, Any]) -> str:
    return str(evidence_facts(block).get("brandName") or "").strip()

def all_text(value: Any) -> str:
    parts: list[str] = []
    if isinstance(value, dict):
        for child in value.values():
            parts.append(all_text(child))
    elif isinstance(value, list):
        for child in value:
            parts.append(all_text(child))
    elif isinstance(value, str):
        parts.append(value)
    return " ".join(parts)


def own_brand_competitor_phrases(text: str, identity: dict[str, set[str]]) -> list[str]:
    hits: list[str] = []
    for brand in identity["brands"]:
        if not brand:
            continue
        patterns = [
            f"竞品{brand}",
            f"竞品 {brand}",
            f"避开{brand}正面竞争",
            f"避开 {brand} 正面竞争",
        ]
        hits.extend(pattern for pattern in patterns if pattern in text)
        if re.search(rf"竞品[^，。；;]*{re.escape(brand)}", text):
            hits.append(f"竞品...{brand}")
    return ordered_unique(hits)


def is_shelf_evidence(block: dict[str, Any]) -> bool:
    facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
    return (
        "shelfFit" in as_list(block.get("usableFor"))
        or block.get("type") in {"shelfEvidence", "productEvidence"}
        or any(facts.get(key) for key in SHELF_FACT_KEYS)
    )


def all_signal_refs(signal: dict[str, Any]) -> list[str]:
    refs: list[str] = []
    for key in ("supportingEvidenceIds", "counterEvidenceIds"):
        refs.extend(str(item) for item in as_list(signal.get(key)) if str(item).strip())
    comp = signal.get("competitiveDifferentiation") if isinstance(signal.get("competitiveDifferentiation"), dict) else {}
    refs.extend(str(item) for item in as_list(comp.get("supportingCompetitorEvidenceIds")) if str(item).strip())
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
    shelf_path: Path,
) -> list[str]:
    issues: list[str] = []
    if not artifact_root.exists():
        issues.append(f"missing artifactRoot: {artifact_root}")
    if not evidence_path.exists():
        issues.append(f"missing EvidencePack: {evidence_path}; run evidence-pack")
    if not resolved_path.exists():
        issues.append(f"missing ResolvedParameterPack: {resolved_path}; run parameter-pack-management")
    if not shelf_path.exists():
        issues.append(f"missing shelf fit output: {shelf_path}")
    return issues


def validate(artifact_root: Path) -> tuple[bool, list[str], dict[str, Any]]:
    evidence_path = artifact_root / "evidence/evidence_pack.json"
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    shelf_path = artifact_root / "reasoning/shelf_fit_report.json"

    issues = preflight(artifact_root, evidence_path, resolved_path, shelf_path)
    if issues:
        return False, issues, {}

    evidence_pack = load_json(evidence_path)
    resolved_pack = load_json(resolved_path)
    shelf_output = load_json(shelf_path)
    identity = identity_from_resolved(resolved_pack)

    category_profile = _resolve_full_category_profile(evidence_pack)
    shelf_vocab = category_profile.get("shelfVocab") or {}
    if not shelf_vocab:
        issues.append("category_profile.shelfVocab is missing — identity contract requires controlled vocab (P0)")

    index = evidence_index(evidence_pack)
    if not index:
        issues.append("EvidencePack has no indexable evidenceBlocks")

    if not resolved_pack.get("resolvedDimensionWeights") and not resolved_pack.get("resolvedFactWeights"):
        issues.append("ResolvedParameterPack strategy weights are empty")

    if not shelf_output.get("appliedDimensionWeights") and not shelf_output.get("appliedFactWeights"):
        issues.append("shelf output missing appliedDimensionWeights/appliedFactWeights")

    ownership = shelf_output.get("ownershipResolution")
    if identity["brands"] or identity["shops"] or identity["shop_ids"]:
        if not isinstance(ownership, dict):
            issues.append("ownershipResolution required when resolved enterpriseIdentity is present")
            ownership = {}
        else:
            own_market_ids = set(str(item) for item in as_list(ownership.get("ownMarketEvidenceIds")))
            excluded_ids = set(str(item) for item in as_list(ownership.get("excludedOwnEvidenceIds")))
            competitor_ids = set(str(item) for item in as_list(ownership.get("competitorEvidenceIds")))
            for evidence_id, block in index.items():
                if is_own_evidence(block, identity):
                    if is_market_evidence(block) and evidence_id in competitor_ids:
                        issues.append(f"ownershipResolution: own market evidence {evidence_id} cannot be competitor evidence")
                    if is_market_evidence(block) and evidence_id in own_market_ids and evidence_id not in excluded_ids:
                        issues.append(f"ownershipResolution: own market evidence {evidence_id} must also be listed in excludedOwnEvidenceIds")

    copy_hits = own_brand_competitor_phrases(all_text(shelf_output), identity)
    if copy_hits:
        issues.append(f"own brand cannot be labeled as competitor: {copy_hits}")

    signals = shelf_output.get("shelfFitSignals")
    if not isinstance(signals, list) or not signals:
        issues.append("shelfFitSignals must be a non-empty list")
        signals = []

    for signal in signals:
        if not isinstance(signal, dict):
            issues.append("shelfFitSignals contains non-object item")
            continue
        signal_id = signal.get("signalId") or "<missing-signal-id>"
        supporting_refs = as_list(signal.get("supportingEvidenceIds"))
        if not supporting_refs:
            issues.append(f"{signal_id}: supportingEvidenceIds must be non-empty")
        for field in ("opportunityDirectionRef", "businessMeaning"):
            if not str(signal.get(field) or "").strip():
                issues.append(f"{signal_id}: missing shelf field {field}")
        for field in (
            "competitorShelfFit",
            "ownShelfFit",
            "priceBandFit",
            "skuFit",
            "mainImageProof",
            "reviewProof",
            "linkStructureFit",
        ):
            if str(signal.get(field) or "") not in FIT_LEVELS:
                issues.append(f"{signal_id}: {field} must be one of {sorted(FIT_LEVELS)}")

        for ref in all_signal_refs(signal):
            block = index.get(str(ref))
            if not block:
                issues.append(f"{signal_id}: evidenceId {ref} not found")
                continue
            if str(ref) in [str(item) for item in supporting_refs] and not is_shelf_evidence(block):
                issues.append(f"{signal_id}: evidenceId {ref} is not shelf/product evidence")

        competitor_fit = str(signal.get("competitorShelfFit") or "unknown")
        own_fit = str(signal.get("ownShelfFit") or "unknown")
        enterprise_gap = as_list(signal.get("enterpriseGap"))
        if own_fit in {"weak", "medium", "strong"} and not enterprise_gap:
            issues.append(f"{signal_id}: ownShelfFit cannot be assumed without enterpriseGap or own evidence")

        comp = signal.get("competitiveDifferentiation")
        if competitor_fit in {"medium", "strong"}:
            if not isinstance(comp, dict):
                issues.append(f"{signal_id}: competitiveDifferentiation required when competitorShelfFit is medium/strong")
                comp = {}
            for field in (
                "competitorAlreadyCovers",
                "competitorProofLevel",
                "parityRisk",
                "differentiationAngles",
                "ownDifferentiationReadiness",
                "requiredShelfChanges",
                "supportingCompetitorEvidenceIds",
            ):
                if field not in comp:
                    issues.append(f"{signal_id}: competitiveDifferentiation missing {field}")
            angles = as_list(comp.get("differentiationAngles"))
            readiness = str(comp.get("ownDifferentiationReadiness") or "")
            parity = str(comp.get("parityRisk") or "")
            required_changes = as_list(comp.get("requiredShelfChanges"))
            if not angles and parity != "high":
                issues.append(f"{signal_id}: missing differentiationAngles requires parityRisk=high")
            if not angles and readiness not in {"weak", "unknown"}:
                issues.append(f"{signal_id}: missing differentiationAngles requires weak ownDifferentiationReadiness")
            if not angles and not required_changes:
                issues.append(f"{signal_id}: requiredShelfChanges must be explicit when differentiation is weak")
            for ref in as_list(comp.get("supportingCompetitorEvidenceIds")):
                ref_id = str(ref)
                block = index.get(ref_id)
                if not block:
                    issues.append(f"{signal_id}: competitor evidenceId {ref_id} not found")
                    continue
                if is_own_evidence(block, identity):
                    issues.append(f"{signal_id}: own brand/shop evidence cannot be competitor evidence: {ref_id}")

        own_market = signal.get("ownMarketPerformance") if isinstance(signal.get("ownMarketPerformance"), dict) else {}
        for ref in as_list(own_market.get("supportingOwnMarketEvidenceIds")):
            ref_id = str(ref)
            block = index.get(ref_id)
            if not block:
                issues.append(f"{signal_id}: own market evidenceId {ref_id} not found")
                continue
            if not is_own_evidence(block, identity):
                issues.append(f"{signal_id}: ownMarketPerformance evidenceId {ref_id} is not own evidence")
            competitor_ref_ids_for_check = [
                str(item)
                for item in as_list(comp.get("supportingCompetitorEvidenceIds"))
            ] if isinstance(comp, dict) else []
            if ref_id in competitor_ref_ids_for_check:
                issues.append(f"{signal_id}: own market evidenceId {ref_id} cannot also be competitor evidence")

        comparison = signal.get("competitorComparison") if isinstance(signal.get("competitorComparison"), dict) else {}
        for ref in as_list(comparison.get("trueCompetitorEvidenceIds")):
            ref_id = str(ref)
            block = index.get(ref_id)
            if not block:
                issues.append(f"{signal_id}: true competitor evidenceId {ref_id} not found")
                continue
            if is_own_evidence(block, identity):
                issues.append(f"{signal_id}: own brand/shop evidence cannot be true competitor evidence: {ref_id}")

        if str(signal.get("competitorShelfFit") or "unknown") == "strong":
            true_competitor_ids = as_list(comparison.get("trueCompetitorEvidenceIds")) if isinstance(comparison, dict) else []
            competitor_ref_ids = as_list(comp.get("supportingCompetitorEvidenceIds")) if isinstance(comp, dict) else []
            valid_competitor_ids = [
                str(ref)
                for ref in true_competitor_ids + competitor_ref_ids
                if str(ref) in index and not is_own_evidence(index[str(ref)], identity)
            ]
            if not valid_competitor_ids and (identity["brands"] or identity["shops"] or identity["shop_ids"]):
                warnings = as_list((ownership or {}).get("ownershipWarnings")) if isinstance(ownership, dict) else []
                if not warnings and not as_list(signal.get("shelfGaps")):
                    issues.append(f"{signal_id}: strong competitorShelfFit requires true competitor evidence or ownership warning")

        if not as_list(signal.get("shelfGaps")) and not as_list(signal.get("recommendedFixes")):
            issues.append(f"{signal_id}: shelfGaps or recommendedFixes must be actionable")

        issues.extend(_check_identity(signal, shelf_vocab, str(signal_id)))
        issues.extend(_check_metrics(signal, str(signal_id)))

    forbidden = collect_keys(shelf_output) & FORBIDDEN_SCORE_KEYS
    if forbidden:
        issues.append(f"shelf output contains scoring/ranking keys: {sorted(forbidden)}")

    quality_eval = shelf_output.get("qualityEval")
    if not isinstance(quality_eval, dict):
        issues.append("qualityEval must be an object")
    else:
        if quality_eval.get("overallPass") is not True:
            issues.append("qualityEval.overallPass is not true")
        score = quality_eval.get("score")
        if not isinstance(score, (int, float)) or score < 80:
            issues.append("qualityEval.score must be >= 80")

    shelf_blocks = [block for block in index.values() if "shelfFit" in as_list(block.get("usableFor"))]
    product_blocks = [block for block in index.values() if block.get("type") == "productEvidence"]
    shelf_type_blocks = [block for block in index.values() if block.get("type") == "shelfEvidence"]
    summary = {
        "evidenceBlockCount": len(index),
        "shelfFitCount": len(shelf_blocks),
        "productEvidenceCount": len(product_blocks),
        "shelfEvidenceCount": len(shelf_type_blocks),
        "signalCount": len(signals),
        "overallPass": not issues,
    }
    return not issues, issues, summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate shelf-fit-analysis outputs.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()

    ok, issues, summary = validate(args.artifact_root)
    for issue in issues:
        print(f"ISSUE: {issue}")
    if summary:
        print(
            "summary "
            f"evidenceBlockCount={summary['evidenceBlockCount']} "
            f"shelfFitCount={summary['shelfFitCount']} "
            f"productEvidenceCount={summary['productEvidenceCount']} "
            f"shelfEvidenceCount={summary['shelfEvidenceCount']} "
            f"signalCount={summary['signalCount']} "
            f"overallPass={summary['overallPass']}"
        )
    else:
        print("summary overallPass=False")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
