#!/usr/bin/env python3
"""Validate insight-report artifacts and guardrails."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
import re

FORBIDDEN_SCORE_KEYS = {"opportunityScore", "weightedScore", "ranking", "rankedOpportunityCards", "priority"}
NEXT_STEPS = {"collect_more_evidence", "enter_opportunity_translation", "pause_or_observe"}
VISUAL_MEDIA_FIELDS = {
    "coverUrl",
    "mainImageUrl",
    "imageUrl",
    "videoFirstFrameUrl",
    "firstFrameUrl",
    "thumbnailUrl",
    "posterUrl",
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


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


def normalized_set(value: Any) -> set[str]:
    return {str(item).strip() for item in as_list(value) if str(item).strip()}


def own_brands_from_resolved(artifact_root: Path) -> set[str]:
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    if not resolved_path.exists():
        return set()
    resolved = load_json(resolved_path)
    identity = resolved.get("enterpriseIdentity") if isinstance(resolved.get("enterpriseIdentity"), dict) else {}
    return normalized_set(identity.get("ownBrandNames")) | normalized_set(identity.get("ownBrandAliases"))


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


def allowed_visual_asset_urls(evidence_pack: dict[str, Any], visual_output: dict[str, Any]) -> set[str]:
    urls: set[str] = set()
    for block in as_list(evidence_pack.get("evidenceBlocks")):
        if not isinstance(block, dict):
            continue
        facts = block.get("facts") if isinstance(block.get("facts"), dict) else {}
        for field in VISUAL_MEDIA_FIELDS:
            url = str(facts.get(field) or block.get(field) or "").strip()
            if url:
                urls.add(url)
    for promise in as_list(visual_output.get("visualPromises")):
        if not isinstance(promise, dict):
            continue
        for asset in as_list(promise.get("visualEvidenceAssets")):
            if isinstance(asset, dict) and str(asset.get("url") or "").strip():
                urls.add(str(asset.get("url")).strip())
    return urls


def own_brand_competitor_phrases(text: str, own_brands: set[str]) -> list[str]:
    hits: list[str] = []
    for brand in own_brands:
        if not brand:
            continue
        for phrase in (f"竞品{brand}", f"竞品 {brand}", f"避开{brand}正面竞争", f"避开 {brand} 正面竞争"):
            if phrase in text:
                hits.append(phrase)
        if re.search(rf"竞品[^，。；;]*{re.escape(brand)}", text):
            hits.append(f"竞品...{brand}")
    seen: set[str] = set()
    result: list[str] = []
    for hit in hits:
        if hit not in seen:
            seen.add(hit)
            result.append(hit)
    return result


def preflight(artifact_root: Path) -> list[str]:
    issues: list[str] = []
    for rel_path in (
        "evidence/evidence_pack.json",
        "strategy/resolved_parameter_pack.json",
        "reasoning/demand_signals.json",
        "reasoning/trend_signals.json",
        "reasoning/visual_hypotheses.json",
        "reasoning/shelf_fit_report.json",
        "metrics/metric_matrix.json",
        "insight/insight_report.json",
        "insight/insight_card_deck.json",
        "insight/insight_card_deck.html",
        "insight/insight_eval.json",
        "insight/candidate_opportunity_cards.json",
        "insight/candidate_opportunity_cards.html",
        "insight/opportunity_evaluation_matrix.json",
        "insight/opportunity_evaluation_eval.json",
    ):
        if not (artifact_root / rel_path).exists():
            issues.append(f"missing artifact: {rel_path}")
    return issues


def source_quality_ok(data: dict[str, Any]) -> bool:
    quality = data.get("qualityEval") if isinstance(data.get("qualityEval"), dict) else {}
    return quality.get("overallPass") is True


def validate(artifact_root: Path) -> tuple[bool, list[str], dict[str, Any]]:
    issues = preflight(artifact_root)
    if issues:
        return False, issues, {}

    sources = {
        "evidence": load_json(artifact_root / "evidence/evidence_pack.json"),
        "demand": load_json(artifact_root / "reasoning/demand_signals.json"),
        "trend": load_json(artifact_root / "reasoning/trend_signals.json"),
        "visual": load_json(artifact_root / "reasoning/visual_hypotheses.json"),
        "shelf": load_json(artifact_root / "reasoning/shelf_fit_report.json"),
    }
    for stage, output in sources.items():
        if stage == "evidence":
            continue
        if not source_quality_ok(output):
            issues.append(f"{stage} source qualityEval.overallPass is not true")

    report = load_json(artifact_root / "insight/insight_report.json")
    deck = load_json(artifact_root / "insight/insight_card_deck.json")
    metric_matrix = load_json(artifact_root / "metrics/metric_matrix.json")
    candidate_doc = load_json(artifact_root / "insight/candidate_opportunity_cards.json")
    evaluation_matrix = load_json(artifact_root / "insight/opportunity_evaluation_matrix.json")
    candidate_html = (artifact_root / "insight/candidate_opportunity_cards.html").read_text(encoding="utf-8")
    own_brand_hits = own_brand_competitor_phrases(all_text(report) + " " + all_text(deck), own_brands_from_resolved(artifact_root))
    if own_brand_hits:
        issues.append(f"own brand cannot be labeled as competitor: {own_brand_hits}")
    threads = as_list(report.get("insightThreads"))
    if not threads:
        issues.append("insightThreads must be non-empty")

    synthesis = report.get("coreSynthesis") if isinstance(report.get("coreSynthesis"), dict) else {}
    core_summary = synthesis.get("coreSummary") if isinstance(synthesis.get("coreSummary"), dict) else {}
    if not core_summary or not str(core_summary.get("oneLineInsight") or "").strip():
        issues.append("coreSynthesis.coreSummary must be present")
    viewpoints = as_list(synthesis.get("coreViewpoints"))
    if not viewpoints:
        issues.append("coreSynthesis.coreViewpoints must contain at least one item")
    for viewpoint in viewpoints:
        if not isinstance(viewpoint, dict):
            issues.append("core viewpoint must be an object")
            continue
        if not as_list(viewpoint.get("sourceThreadIds")) or not as_list(viewpoint.get("supportingEvidenceIds")):
            issues.append("core viewpoint must cite thread and evidence refs")
    logic = synthesis.get("supportingLogic") if isinstance(synthesis.get("supportingLogic"), dict) else {}
    coverage = as_list(logic.get("sourceCoverage"))
    risks = synthesis.get("riskAndGapSummary") if isinstance(synthesis.get("riskAndGapSummary"), dict) else {}
    if len(coverage) < 3 and not as_list(risks.get("gaps")):
        issues.append("supportingLogic.sourceFacts must cover at least three sources or record a gap")
    allowed_urls = allowed_visual_asset_urls(sources["evidence"], sources["visual"])
    for asset in as_list(synthesis.get("visualEvidenceAssets")):
        if not isinstance(asset, dict) or not str(asset.get("url") or "").strip():
            continue
        if str(asset.get("url")).strip() not in allowed_urls:
            issues.append("visual asset url must come from EvidencePack or visual reasoning")
    reference_groups = as_list(synthesis.get("referenceFactsByStageTop5"))
    expected_reference_stages = {"demand", "trend", "visual", "shelf"}
    if {str(group.get("sourceStage") or "") for group in reference_groups if isinstance(group, dict)} != expected_reference_stages:
        issues.append("coreSynthesis.referenceFactsByStageTop5 must contain demand, trend, visual, and shelf groups")
    for group in reference_groups:
        if not isinstance(group, dict):
            issues.append("reference fact group must be an object")
            continue
        references = as_list(group.get("facts"))
        if len(references) > 5:
            issues.append("each reference fact group must contain at most five facts")
        for ref in references:
            if not isinstance(ref, dict):
                issues.append("reference fact must be an object")
                continue
            if not str(ref.get("factText") or "").strip() or not str(ref.get("reasonUsed") or "").strip():
                issues.append("reference fact must include factText and reasonUsed")
            if not str(ref.get("traceEvidenceId") or "").strip():
                issues.append("reference fact must retain traceEvidenceId")

    for thread in threads:
        if not isinstance(thread, dict):
            issues.append("insightThreads contains non-object item")
            continue
        thread_id = thread.get("threadId") or "<missing-thread-id>"
        signal_refs = (
            as_list(thread.get("linkedDemandSignalIds"))
            + as_list(thread.get("linkedTrendSignalIds"))
            + as_list(thread.get("linkedVisualPromiseIds"))
            + as_list(thread.get("linkedShelfSignalIds"))
        )
        if not signal_refs:
            issues.append(f"{thread_id}: must reference at least one reasoning signal")
        if thread.get("crossStagePattern") != "gap_or_contradiction" and not as_list(thread.get("supportingEvidenceIds")):
            issues.append(f"{thread_id}: strong cross-stage thread must cite evidence ids")
        if str(thread.get("recommendedNextStep")) not in NEXT_STEPS:
            issues.append(f"{thread_id}: recommendedNextStep is invalid")
        if as_list(thread.get("linkedVisualPromiseIds")) and not as_list(thread.get("linkedDemandSignalIds")):
            text = " ".join(str(item) for item in as_list(thread.get("whatIsKnown")) + [thread.get("headline")])
            if "真实需求成立" in text or "verified demand" in text:
                issues.append(f"{thread_id}: visual-only thread cannot claim verified demand")
        if as_list(thread.get("linkedShelfSignalIds")):
            text = " ".join(str(item) for item in as_list(thread.get("whatIsKnown")) + as_list(thread.get("risksAndGuardrails")) + [thread.get("headline")])
            if "自有可承接" in text and "unknown" in text:
                issues.append(f"{thread_id}: shelf enterprise unknown cannot claim own shelf fit")

    forbidden = sorted((collect_keys(report) | collect_keys(deck) | collect_keys(metric_matrix)) & FORBIDDEN_SCORE_KEYS)
    if forbidden:
        issues.append(f"forbidden scoring keys present: {forbidden}")

    expected_card_types = ["key_insight_viewpoint", "metric_overview", "evidence_support", "key_fact_references", "risk_gap"]
    cards = [card for card in as_list(deck.get("cards")) if isinstance(card, dict)]
    card_types = [str(card.get("cardType") or "") for card in cards]
    section_ids = [str(section.get("sectionId") or "") for section in as_list(deck.get("deckSections")) if isinstance(section, dict)]
    if card_types != expected_card_types:
        issues.append(f"insight card deck must contain exactly five visible cards: {expected_card_types}")
    if section_ids != expected_card_types:
        issues.append(f"insight card deck sections must be fixed: {expected_card_types}")
    reference_card = next((card for card in cards if card.get("cardType") == "key_fact_references"), {})
    if isinstance(reference_card, dict):
        for group in as_list(reference_card.get("referenceFactGroups")):
            for ref in as_list(group.get("facts")) if isinstance(group, dict) else []:
                if not isinstance(ref, dict) or not str(ref.get("factText") or "").strip():
                    issues.append("key_fact_references card must display factText snippets")
    metric_card = next((card for card in cards if card.get("cardType") == "metric_overview"), {})
    metric_groups = metric_card.get("metricGroups") if isinstance(metric_card, dict) and isinstance(metric_card.get("metricGroups"), dict) else {}
    for group in ("contentEngagement", "marketCompetition", "ownProductPerformance"):
        if not isinstance(metric_groups.get(group), dict):
            issues.append(f"metric_overview card missing metric group: {group}")

    quality = report.get("qualityEval") if isinstance(report.get("qualityEval"), dict) else {}
    if quality.get("overallPass") is not True:
        issues.append("qualityEval.overallPass is not true")

    candidates = [card for card in as_list(candidate_doc.get("candidateOpportunityCards")) if isinstance(card, dict)]
    evaluations = [item for item in as_list(evaluation_matrix.get("opportunityEvaluations")) if isinstance(item, dict)]
    if not candidates:
        issues.append("candidateOpportunityCards must be non-empty")
    if len(evaluations) != len(candidates):
        issues.append("opportunityEvaluations count must match candidateOpportunityCards count")
    for card in candidates:
        if not as_list(card.get("linkedInsightThreadIds")):
            issues.append("candidate opportunity card must cite insight threads")
        if not as_list(card.get("sourceEvidenceRefs")):
            issues.append("candidate opportunity card must cite evidence refs")
        provenance = card.get("themeProvenance") if isinstance(card.get("themeProvenance"), dict) else {}
        thesis = card.get("businessOpportunityThesis") if isinstance(card.get("businessOpportunityThesis"), dict) else {}
        if not provenance:
            issues.append("candidate opportunity card must include themeProvenance")
        else:
            origin = str(provenance.get("origin") or "")
            if origin not in {"seed", "emergent", "mixed"}:
                issues.append("candidate themeProvenance.origin must be seed/emergent/mixed")
            if origin == "seed" and not as_list(provenance.get("sourceEvidenceRefs")):
                issues.append("seedTheme candidate must be backed by current evidence")
            if origin == "emergent" and (
                not as_list(provenance.get("sourceThreadIds"))
                or not as_list(provenance.get("sourceEvidenceRefs"))
            ):
                issues.append("emergentTheme candidate must cite source threads and evidence")
        required_thesis = (
            "title",
            "validatedDemand",
            "trendOrGrowthSignal",
            "supplyGap",
            "ownFeasibility",
            "verifiableAction",
            "proofGap",
        )
        if not thesis or any(not str(thesis.get(key) or "").strip() for key in required_thesis):
            issues.append("candidate opportunity card must include complete businessOpportunityThesis")
        else:
            title = str(thesis.get("title") or "")
            if "跨阶段共振" in title or title.endswith("方向"):
                issues.append("businessOpportunityThesis.title must be a concrete business thesis, not an abstract direction")
            if str(card.get("title") or "") != title or str(card.get("oneLineOpportunity") or "") != title:
                issues.append("candidate title and oneLineOpportunity must use businessOpportunityThesis.title")
        candidate_forbidden = collect_keys(card) & {"opportunityScore", "weightedScore", "ranking", "rankedOpportunityCards", "priority"}
        if candidate_forbidden:
            issues.append("candidate opportunity card must not contain scores")
    for item in evaluations:
        base = item.get("baseDimensionFacts") if isinstance(item.get("baseDimensionFacts"), dict) else {}
        for dimension in ("demandStrength", "trendStrength", "contentPotential", "visualConsistency", "shelfFit", "competitionGap", "dataQuality", "executionFeasibility"):
            fact = base.get(dimension) if isinstance(base.get(dimension), dict) else {}
            if not fact.get("businessReason"):
                issues.append(f"evaluation dimension missing businessReason: {dimension}")
            if fact.get("level") == "strong" and dimension != "dataQuality" and not as_list(fact.get("supportingEvidenceIds")):
                issues.append(f"strong evaluation dimension must cite evidence: {dimension}")
            if fact.get("level") == "weak" and not as_list(fact.get("gaps")):
                issues.append(f"weak evaluation dimension must record gaps: {dimension}")
        for gate_fact in as_list(item.get("candidateTriggeredGateFacts")):
            if isinstance(gate_fact, dict) and gate_fact.get("triggerCandidate") is True and not gate_fact.get("businessReason"):
                issues.append("candidate gate fact must include businessReason")
    for expected in ("候选机会总览", "关键指标支撑", "证据与事实链", "初步验证路径", "风险与缺口"):
        if expected not in candidate_html:
            issues.append(f"candidate opportunity HTML missing visible label: {expected}")
    for forbidden in ("supportingEvidenceIds", "sourceSignalId", "weightedScore", "ranking", "priority", "竞品天空树"):
        if forbidden in candidate_html:
            issues.append(f"candidate opportunity HTML must not expose forbidden text: {forbidden}")
    if "方向具备跨阶段共振" in candidate_html:
        issues.append("candidate opportunity HTML must not expose abstract cross-stage title")

    summary = {
        "threadCount": len(threads),
        "cardCount": len(as_list(deck.get("cards"))),
        "candidateCount": len(candidates),
        "overallPass": not issues,
    }
    return not issues, issues, summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate insight report outputs.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    ok, issues, summary = validate(args.artifact_root)
    for issue in issues:
        print(f"ISSUE: {issue}")
    if summary:
        print(f"summary threadCount={summary['threadCount']} cardCount={summary['cardCount']} overallPass={summary['overallPass']}")
    else:
        print("summary overallPass=False")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
