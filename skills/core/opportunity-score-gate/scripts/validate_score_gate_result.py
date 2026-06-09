#!/usr/bin/env python3
"""Validate opportunity score-gate audit and display artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


FORBIDDEN_HTML_STRINGS = (
    "supportingEvidenceIds",
    "sourceSignalId",
    "weightedScore",
    "竞品天空树",
)


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def validate(artifact_root: Path) -> tuple[bool, list[str], dict[str, Any]]:
    result_path = artifact_root / "opportunity/score_gate_result.json"
    cards_path = artifact_root / "opportunity/opportunity_cards.json"
    candidate_path = artifact_root / "insight/candidate_opportunity_cards.json"
    matrix_path = artifact_root / "insight/opportunity_evaluation_matrix.json"
    list_json_path = artifact_root / "opportunity/opportunity_score_list.json"
    list_html_path = artifact_root / "opportunity/opportunity_score_list.html"
    issues: list[str] = []

    has_new_inputs = candidate_path.exists() and matrix_path.exists()
    required_paths = [result_path, list_json_path, list_html_path]
    if not has_new_inputs:
        required_paths.append(cards_path)
    for path in required_paths:
        if not path.exists():
            issues.append(f"missing artifact: {path.relative_to(artifact_root)}")
    if issues:
        return False, issues, {}

    data = load_json(result_path)
    cards_doc = load_json(candidate_path if has_new_inputs else cards_path)
    list_doc = load_json(list_json_path)
    html = list_html_path.read_text(encoding="utf-8")
    cards = [
        card
        for card in as_list(cards_doc.get("candidateOpportunityCards" if has_new_inputs else "opportunityCards"))
        if isinstance(card, dict)
    ]
    card_count = len(cards)

    for field in (
        "inputRefs",
        "overlayStatus",
        "scoreProfile",
        "baseScores",
        "baseGateDecision",
        "clientAdjustedScores",
        "clientAdjustedGateDecision",
        "rankedOpportunityCards",
        "displayListRef",
        "scoreExplainability",
        "qualityEval",
    ):
        if field not in data:
            issues.append(f"missing field: {field}")

    profile = as_dict(data.get("scoreProfile"))
    basis = str(profile.get("defaultRankingBasis") or "")
    if basis not in {"base", "client_adjusted"}:
        issues.append("scoreProfile.defaultRankingBasis must be base or client_adjusted")
    if data.get("displayListRef") != "opportunity/opportunity_score_list.html":
        issues.append("displayListRef must point to opportunity/opportunity_score_list.html")
    if has_new_inputs and profile.get("inputMode") != "evaluation_matrix":
        issues.append("scoreProfile.inputMode must be evaluation_matrix when candidate cards and matrix exist")
    if has_new_inputs and profile.get("legacyInputMode") is not False:
        issues.append("legacyInputMode must be false when using evaluation matrix")

    base_scores = as_list(data.get("baseScores"))
    client_scores = as_list(data.get("clientAdjustedScores"))
    ranked = as_list(data.get("rankedOpportunityCards"))
    if len(base_scores) != card_count:
        issues.append("baseScores count must match opportunityCards count")
    if len(ranked) != card_count:
        issues.append("rankedOpportunityCards count must match opportunityCards count")

    overlay = as_dict(data.get("overlayStatus"))
    if overlay.get("clientOverlayAvailable") and len(client_scores) != card_count:
        issues.append("clientAdjustedScores count must match opportunityCards count when client overlay is available")
    if not overlay.get("clientOverlayAvailable") and data.get("clientAdjustedGateDecision") is not None:
        issues.append("clientAdjustedGateDecision must be null when client overlay is unavailable")

    base_decision = as_dict(data.get("baseGateDecision"))
    if not base_decision:
        issues.append("baseGateDecision is required")
    if "noEnterpriseFit" in as_list(base_decision.get("triggeredGates")):
        issues.append("noEnterpriseFit must not affect baseGateDecision")

    for score in base_scores:
        if isinstance(score, dict) and float(score.get("weightedScore") or 0) <= 0:
            issues.append("base weightedScore must be positive")
    for item in ranked:
        if not isinstance(item, dict):
            continue
        for field in (
            "opportunityId",
            "rank",
            "title",
            "scoreBand",
            "recommendationLabel",
            "defaultRankingBasis",
            "baseScoreTrace",
            "dimensionHighlights",
            "triggeredGates",
            "requiredEvidence",
            "primaryActionPath",
            "clientPolicyHits",
            "traceRefs",
        ):
            if field not in item:
                issues.append(f"ranked item missing field: {field}")

    if ranked:
        ranks = [item.get("rank") for item in ranked if isinstance(item, dict)]
        if ranks != list(range(1, len(ranked) + 1)):
            issues.append("rankedOpportunityCards ranks must be continuous from 1")
        score_key = "clientAdjustedWeightedScore" if basis == "client_adjusted" else "baseWeightedScore"
        scores = [float(as_dict(item).get(score_key) or as_dict(item).get("baseWeightedScore") or 0) for item in ranked if isinstance(item, dict)]
        if scores != sorted(scores, reverse=True):
            issues.append("rankedOpportunityCards must be sorted by scoreProfile.defaultRankingBasis")
        opp_ids = [str(as_dict(item).get("opportunityId") or "") for item in ranked if isinstance(item, dict)]
        if len(opp_ids) != len(set(opp_ids)):
            issues.append("rankedOpportunityCards opportunityId must be unique across cards")

    if has_new_inputs and ranked:
        matrix_doc = load_json(matrix_path)
        evaluations_by_id: dict[str, dict[str, Any]] = {}
        for ev in as_list(matrix_doc.get("opportunityEvaluations")):
            if isinstance(ev, dict):
                evaluations_by_id[str(ev.get("opportunityId") or "")] = ev
        for item in ranked:
            if not isinstance(item, dict):
                continue
            oid = str(item.get("opportunityId") or "")
            ev = evaluations_by_id.get(oid)
            if ev is None:
                issues.append(f"ranked card {oid} has no matching evaluation in matrix")
                continue
            allowed_gates = {
                str(fact.get("gate") or "")
                for fact in as_list(ev.get("candidateTriggeredGateFacts"))
                if isinstance(fact, dict) and fact.get("triggerCandidate")
            }
            for gate in as_list(item.get("triggeredGates")):
                gate_str = str(gate or "")
                if gate_str and gate_str not in allowed_gates:
                    issues.append(
                        f"ranked card {oid} triggeredGates '{gate_str}' not present in matrix.candidateTriggeredGateFacts"
                    )
            allowed_dims = set(as_dict(ev.get("baseDimensionFacts")).keys())
            for dim in as_dict(as_dict(item.get("baseScoreTrace")).get("dimensionScores")).keys():
                if str(dim) not in allowed_dims:
                    issues.append(
                        f"ranked card {oid} baseScoreTrace dimension '{dim}' not in matrix.baseDimensionFacts"
                    )

    if as_dict(list_doc.get("scoreProfile")).get("defaultRankingBasis") != basis:
        issues.append("opportunity_score_list.json scoreProfile must match score_gate_result.json")
    if len(as_list(list_doc.get("items"))) != card_count:
        issues.append("opportunity_score_list.json items count must match opportunityCards count")

    for expected in ("机会评分列表", "为什么排在这里", "需要补什么证据", "推荐动作"):
        if expected not in html:
            issues.append(f"HTML missing visible label: {expected}")
    if basis == "client_adjusted" and "客户适配排序" not in html:
        issues.append("HTML must show 客户适配排序 when default ranking basis is client_adjusted")
    if basis == "base" and "通用品类排序" not in html:
        issues.append("HTML must show 通用品类排序 when default ranking basis is base")
    for forbidden in FORBIDDEN_HTML_STRINGS:
        if forbidden in html:
            issues.append(f"HTML must not expose engineering field or bad wording: {forbidden}")

    quality = as_dict(data.get("qualityEval"))
    if quality.get("overallPass") is not True:
        issues.append("score gate qualityEval.overallPass is not true")

    summary = {
        "overallPass": not issues,
        "opportunityCount": card_count,
        "rankingBasis": basis,
        "baseDecision": base_decision.get("decision"),
        "clientAdjusted": data.get("clientAdjustedGateDecision") is not None,
    }
    return not issues, issues, summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate opportunity score-gate result.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    ok, issues, summary = validate(args.artifact_root)
    for issue in issues:
        print(f"ISSUE: {issue}")
    print(f"overallPass={ok} summary={json.dumps(summary, ensure_ascii=False)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
