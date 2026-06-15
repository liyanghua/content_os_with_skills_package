#!/usr/bin/env python3
"""Collect L0+L2 eval metrics from a finished artifactRoot.

Writes <artifactRoot>/eval/run_eval_report.json. Tolerates missing artifacts:
fields that depend on unfinished optimizations (hypothesisCoverage, identity)
are reported as available=false rather than zero.

L1 here is partial: refResolveRate + neutralityBlacklistHits + fallback flags.
schemaConformanceRate becomes meaningful only after contracts/ is wired.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_SCRIPT = Path(__file__).resolve()
SHARED_EVAL_DIR = REPO_SCRIPT.parent.parent
SHARED_DIR = SHARED_EVAL_DIR.parent
if str(SHARED_EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(SHARED_EVAL_DIR))
if str(SHARED_DIR) not in sys.path:
    sys.path.insert(0, str(SHARED_DIR))

from metrics_schema import (  # noqa: E402  (path adjusted above)
    ActionExecutabilityMetrics,
    BriefQualityMetrics,
    GateRationalityMetrics,
    HypothesisCoverageMetrics,
    L0_THRESHOLDS,
    L0ProcessMetrics,
    L1_THRESHOLDS,
    L1ContractMetrics,
    L2_THRESHOLDS,
    L2BusinessQualityMetrics,
    LaneGranularityMetrics,
    LayerVerdict,
    OpportunityQualityMetrics,
    RunEvalReport,
    ThemeProvenanceMetrics,
    to_dict,
)
from contracts.lineage import file_sha256  # noqa: E402
from reverse_coverage import compute_reverse_coverage  # noqa: E402


# ---------------------------------------------------------------------------
# Class-A artifacts. Logical key → ordered candidate relative paths.
# We accept multiple layouts because real fixtures (wig vs kids vs sky_tree)
# place the same artifact in different subdirs.
# ---------------------------------------------------------------------------

ARTIFACT_PATHS: dict[str, list[str]] = {
    "task_brief": ["task_brief.json", "task_brief/task_brief.json"],
    "evidence_pack": ["evidence/evidence_pack.json", "collection/evidence_pack.json"],
    "lane_evidence_matrix": [
        "insight/lane_evidence_matrix.json",
        "reasoning/lane_evidence_matrix.json",
    ],
    "opportunity_evaluation_matrix": [
        "insight/opportunity_evaluation_matrix.json",
        "reasoning/opportunity_evaluation_matrix.json",
    ],
    "score_gate_result": [
        "opportunity/score_gate_result.json",
        "reasoning/score_gate_result.json",
    ],
    "candidate_opportunity_cards": [
        "insight/candidate_opportunity_cards.json",
        "opportunity/candidate_opportunity_cards.json",
    ],
    "opportunity_optimization_result": [
        "insight/opportunity_optimization_result.json",
        "opportunity/opportunity_optimization_result.json",
    ],
    "opportunity_vector_matrix": [
        "insight/opportunity_vector_matrix.json",
        "opportunity/opportunity_vector_matrix.json",
    ],
    "opportunity_cards": [
        "opportunity/opportunity_cards.json",
        "insight/opportunity_cards.json",
    ],
    "execution_blueprint": [
        "blueprints/execution_blueprint.json",
        "blueprints/opportunity_execution_blueprint.json",
        "blueprint/opportunity_execution_blueprint.json",
    ],
    "opportunity_action_plan": [
        "opportunity/opportunity_action_plan.json",
        "action/opportunity_action_plan.json",
    ],
}

CLASS_A_KEYS: list[str] = list(ARTIFACT_PATHS.keys())

E2E_ARTIFACT_PATHS: dict[str, list[str]] = {
    "evidence_pack": ["evidence/evidence_pack.json"],
    "normalized_fact_matrix": ["insight/normalized_fact_matrix.json"],
    "insight_findings": ["insight/insight_findings.json"],
    "emergent_lane_candidates": ["strategy/emergent_lane_candidates.json"],
    "scene_candidate_matrix": ["strategy/scene_candidate_matrix.json"],
    "opportunity_optimization_result": ["insight/opportunity_optimization_result.json"],
    "opportunity_standard_gate": ["opportunity/opportunity_standard_gate.json"],
    "action_candidate_matrix": ["opportunity/action_candidate_matrix.json"],
    "action_quality_report": ["opportunity/action_quality_report.json"],
    "business_brief": ["opportunity/business_brief.json"],
}

FRESHNESS_ARTIFACT_PATHS: dict[str, list[str]] = {
    "evidence_pack": ["evidence/evidence_pack.json", "collection/evidence_pack.json"],
    "social_persona_segments": ["insight/social_persona_segments.json"],
    "score_gate_result": [
        "opportunity/score_gate_result.json",
        "reasoning/score_gate_result.json",
    ],
    "execution_blueprint": [
        "blueprints/execution_blueprint.json",
        "blueprints/opportunity_execution_blueprint.json",
        "blueprint/opportunity_execution_blueprint.json",
    ],
    "opportunity_action_plan": [
        "opportunity/opportunity_action_plan.json",
        "action/opportunity_action_plan.json",
    ],
    "opportunity_optimization_result": [
        "insight/opportunity_optimization_result.json",
        "opportunity/opportunity_optimization_result.json",
    ],
    "opportunity_vector_matrix": [
        "insight/opportunity_vector_matrix.json",
        "opportunity/opportunity_vector_matrix.json",
    ],
    "business_brief": ["opportunity/business_brief.json"],
    "normalized_fact_matrix": ["insight/normalized_fact_matrix.json"],
    "insight_findings": ["insight/insight_findings.json"],
    "action_candidate_matrix": ["opportunity/action_candidate_matrix.json"],
    "action_quality_report": ["opportunity/action_quality_report.json"],
}

QUALITY_EVAL_GLOBS: list[str] = [
    "**/qualityEval.json",
    "**/quality_eval.json",
    "**/*.qualityEval.json",
]

NEUTRALITY_BLACKLIST: list[str] = []  # default empty; supply via --neutrality-terms-file


def _read_json(path: Path) -> Any | None:
    if not path.exists() or not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _safe_get(obj: Any, *keys: str, default: Any = None) -> Any:
    cur = obj
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def _ratio(num: int, denom: int) -> float:
    if denom <= 0:
        return 0.0
    return round(num / denom, 4)


def _exists_artifact(root: Path, rel: str) -> bool:
    p = root / rel
    if rel.endswith("/"):
        return p.is_dir() and any(p.iterdir())
    return p.exists()


def _resolve_artifact(root: Path, key: str) -> Path | None:
    for rel in ARTIFACT_PATHS.get(key, []):
        p = root / rel
        if p.exists() and p.is_file():
            return p
    return None


def _read_artifact(root: Path, key: str) -> tuple[Path | None, Any]:
    p = _resolve_artifact(root, key)
    if p is None:
        return None, None
    return p, _read_json(p)


def _resolve_from_candidates(root: Path, rels: list[str]) -> Path | None:
    for rel in rels:
        path = root / rel
        if path.exists() and path.is_file():
            return path
    return None


def _uses_e2e_pipeline(root: Path) -> bool:
    brief = _read_json(root / "opportunity/business_brief.json")
    if isinstance(brief, dict) and brief.get("briefMode") == "e2e_direct_p1_p2":
        return True
    return (root / "opportunity/opportunity_standard_gate.json").exists() and (
        root / "opportunity/action_quality_report.json"
    ).exists()


def _static_config_missing_lineage_is_nonblocking(root: Path, artifact_path: Path) -> bool:
    try:
        rel = artifact_path.relative_to(root).as_posix()
    except ValueError:
        rel = artifact_path.as_posix()
    return rel in {
        "strategy/category_profile.json",
        "strategy/lane_taxonomy_resolved.json",
        "strategy/trigger_keyword_plan.json",
        "shelf/shelf_collection_plan.json",
    }


def _freshness_issue_is_nonblocking(root: Path, issue: str) -> bool:
    if (
        issue.startswith("evidence/evidence_pack.json:")
        and ":insight/social_persona_segments_clean.json" in issue
    ):
        return True
    if (
        issue.startswith("insight/social_persona_segments_clean.json:")
        and ":evidence/evidence_pack.json" in issue
    ):
        return True
    if _uses_e2e_pipeline(root) and issue.startswith("opportunity/score_gate_result.json:"):
        return True
    return False


def _resolve_lineage_path(root: Path, raw_path: str) -> Path:
    path = Path(raw_path)
    return path if path.is_absolute() else root / path


def _lineage_artifact_is_fresh(
    root: Path,
    artifact_path: Path,
    *,
    seen: set[Path],
) -> list[str]:
    resolved_artifact = artifact_path.resolve()
    if resolved_artifact in seen:
        return []
    seen.add(resolved_artifact)
    doc = _read_json(artifact_path)
    if not isinstance(doc, dict):
        return [f"{artifact_path.relative_to(root)}:json_unreadable"]
    lineage = doc.get("lineage")
    upstream = lineage.get("upstream") if isinstance(lineage, dict) else None
    if not isinstance(upstream, list) or not upstream:
        if _static_config_missing_lineage_is_nonblocking(root, artifact_path):
            return []
        return [f"{artifact_path.relative_to(root)}:missing_lineage"]

    stale: list[str] = []
    downstream_mtime = artifact_path.stat().st_mtime
    for item in upstream:
        if not isinstance(item, dict):
            stale.append(f"{artifact_path.relative_to(root)}:invalid_upstream_ref")
            continue
        ref_path = str(item.get("path") or "")
        if not ref_path:
            stale.append(f"{artifact_path.relative_to(root)}:empty_upstream_path")
            continue
        upstream_path = _resolve_lineage_path(root, ref_path)
        if not upstream_path.exists() or not upstream_path.is_file():
            stale.append(f"{artifact_path.relative_to(root)}:missing_upstream:{ref_path}")
            continue
        expected_sha = str(item.get("sha256") or "")
        actual_sha = file_sha256(upstream_path)
        if expected_sha and expected_sha != actual_sha:
            stale.append(f"{artifact_path.relative_to(root)}:sha_mismatch:{ref_path}")
        if downstream_mtime + 1e-6 < upstream_path.stat().st_mtime:
            stale.append(f"{artifact_path.relative_to(root)}:older_than_upstream:{ref_path}")
        upstream_doc = _read_json(upstream_path)
        if isinstance(upstream_doc, dict) and isinstance(upstream_doc.get("lineage"), dict):
            stale.extend(_lineage_artifact_is_fresh(root, upstream_path, seen=seen))
    return stale


def _compute_input_freshness(root: Path) -> tuple[bool, list[str]]:
    stale: list[str] = []
    checked = 0
    seen: set[Path] = set()
    for rels in FRESHNESS_ARTIFACT_PATHS.values():
        path = _resolve_from_candidates(root, rels)
        if path is None:
            continue
        checked += 1
        stale.extend(_lineage_artifact_is_fresh(root, path, seen=seen))
    if checked == 0:
        return True, []
    stale = sorted(dict.fromkeys(stale))
    stale = [issue for issue in stale if not _freshness_issue_is_nonblocking(root, issue)]
    return not stale, stale


def _iter_quality_evals(root: Path) -> list[tuple[str, dict]]:
    """Collect qualityEval blocks from artifacts.

    Two sources, in priority order:
    1. Embedded `qualityEval` field on each registered artifact JSON.
    2. Standalone files matching `*qualityEval.json` glob (fallback).

    Returns list of (label, qualityEvalDict). label is artifact key for
    embedded blocks, or relative path for standalone files.
    """
    found: list[tuple[str, dict]] = []
    seen_paths: set[Path] = set()

    for key in CLASS_A_KEYS:
        path, data = _read_artifact(root, key)
        if path is None or not isinstance(data, dict):
            continue
        seen_paths.add(path)
        qe = data.get("qualityEval")
        if isinstance(qe, dict) and "overallPass" in qe:
            found.append((key, qe))

    for pattern in QUALITY_EVAL_GLOBS:
        for path in root.rglob(pattern.replace("**/", "")):
            if path in seen_paths:
                continue
            data = _read_json(path)
            if isinstance(data, dict) and "overallPass" in data:
                seen_paths.add(path)
                found.append((str(path.relative_to(root)), data))
    return found


# ---------------------------------------------------------------------------
# L0 process collector
# ---------------------------------------------------------------------------


def collect_l0(root: Path) -> L0ProcessMetrics:
    if _uses_e2e_pipeline(root):
        return collect_l0_e2e(root)

    presence: dict[str, bool] = {}
    for key in CLASS_A_KEYS:
        resolved = _resolve_artifact(root, key)
        presence[key] = resolved is not None
    coverage = _ratio(sum(1 for v in presence.values() if v), len(presence))

    qe_results = _iter_quality_evals(root)
    qe_pass = 0
    qe_detail: dict[str, Any] = {}
    for label, data in qe_results:
        passed = bool(data.get("overallPass"))
        if passed:
            qe_pass += 1
        qe_detail[label] = {
            "overallPass": passed,
            "score": data.get("score"),
            "issueCount": len(data.get("issues") or []),
        }
    qe_rate = _ratio(qe_pass, len(qe_results)) if qe_results else 0.0

    chain_log = _read_json(root / "chain_run.json")
    chain_ok = True
    if isinstance(chain_log, dict) and "exitCodes" in chain_log:
        codes = chain_log.get("exitCodes") or []
        chain_ok = all(int(c) == 0 for c in codes if isinstance(c, (int, str)))

    return L0ProcessMetrics(
        chainExitCodeAllZero=chain_ok,
        artifactCoverageRate=coverage,
        artifactPresence=presence,
        qualityEvalOverallPassRate=qe_rate,
        qualityEvalDetail=qe_detail,
        crossTenantInvariantsPass=None,
    )


def _e2e_quality_pass(root: Path, key: str, path: Path) -> bool | None:
    data = _read_json(path)
    if not isinstance(data, dict):
        return False
    if key == "opportunity_standard_gate":
        quality = data.get("quality") if isinstance(data.get("quality"), dict) else {}
        return (
            int(quality.get("oldCategoryOpportunityLeakageCount") or 0) == 0
            and int(quality.get("proxyOnlyOpportunityViolationCount") or 0) == 0
            and not quality.get("dataGaps")
        )
    if key == "action_quality_report":
        quality = data.get("quality") if isinstance(data.get("quality"), dict) else {}
        if "overallPass" in quality:
            return bool(quality.get("overallPass"))
        metrics = data.get("metrics") if isinstance(data.get("metrics"), dict) else {}
        return (
            float(metrics.get("actionSpecificityRate") or 0) >= 0.85
            and float(metrics.get("actionEvidenceOverlapRate") or 1) <= 0.10
        )
    if key == "business_brief":
        return bool(data.get("briefMode") == "e2e_direct_p1_p2" and isinstance(data.get("actionCards"), list))
    return None


def collect_l0_e2e(root: Path) -> L0ProcessMetrics:
    presence: dict[str, bool] = {}
    resolved_paths: dict[str, Path] = {}
    for key, rels in E2E_ARTIFACT_PATHS.items():
        resolved = _resolve_from_candidates(root, rels)
        presence[key] = resolved is not None
        if resolved is not None:
            resolved_paths[key] = resolved
    coverage = _ratio(sum(1 for v in presence.values() if v), len(presence))

    qe_detail: dict[str, Any] = {}
    qe_pass = 0
    qe_count = 0
    for key, path in resolved_paths.items():
        passed = _e2e_quality_pass(root, key, path)
        if passed is None:
            continue
        qe_count += 1
        if passed:
            qe_pass += 1
        qe_detail[key] = {"overallPass": passed, "score": None, "issueCount": 0 if passed else 1}
    qe_rate = _ratio(qe_pass, qe_count) if qe_count else 1.0

    return L0ProcessMetrics(
        chainExitCodeAllZero=True,
        artifactCoverageRate=coverage,
        artifactPresence=presence,
        qualityEvalOverallPassRate=qe_rate,
        qualityEvalDetail=qe_detail,
        crossTenantInvariantsPass=None,
    )


# ---------------------------------------------------------------------------
# L1 contract collector (partial; full schema round-trip waits for 优化 3)
# ---------------------------------------------------------------------------


def _collect_evidence_universe(root: Path) -> set[str]:
    """Universe of legitimate cross-artifact ids: evidenceBlocks[].evidenceId."""
    universe: set[str] = set()
    _, pack = _read_artifact(root, "evidence_pack")
    if isinstance(pack, dict):
        for blk in pack.get("evidenceBlocks") or []:
            eid = blk.get("evidenceId") if isinstance(blk, dict) else None
            if isinstance(eid, str):
                universe.add(eid)
    _, matrix = _read_artifact(root, "lane_evidence_matrix")
    if isinstance(matrix, dict):
        for tagged in matrix.get("taggedEvidence") or []:
            eid = tagged.get("evidenceId") if isinstance(tagged, dict) else None
            if isinstance(eid, str):
                universe.add(eid)
    return universe


def _candidate_evidence_refs(card: dict) -> list[str]:
    refs: list[str] = []
    for r in card.get("sourceEvidenceRefs") or []:
        if isinstance(r, str):
            refs.append(r)
    chain = card.get("evidenceChain")
    if isinstance(chain, list):
        for step in chain:
            if isinstance(step, dict):
                for r in step.get("evidenceIds") or step.get("sourceEvidenceRefs") or []:
                    if isinstance(r, str):
                        refs.append(r)
    return refs


def _get_contract_registry() -> dict:
    try:
        from contracts import get_registry
        return get_registry()
    except Exception:
        return {}


def collect_l1(root: Path, neutrality_terms: list[str] | None = None) -> L1ContractMetrics:
    registry = _get_contract_registry()
    schema_total = 0
    schema_ok = 0
    schema_detail: dict[str, Any] = {}
    for key in CLASS_A_KEYS:
        path = _resolve_artifact(root, key)
        if path is None:
            continue
        data = _read_json(path)
        json_ok = isinstance(data, (dict, list))
        detail: dict[str, Any] = {"path": str(path.relative_to(root)), "jsonParseable": json_ok}
        schema_cls = registry.get(key)
        if schema_cls is not None and json_ok and isinstance(data, dict):
            schema_total += 1
            issues = schema_cls.from_dict(data).validate()
            detail["contractIssues"] = issues
            if not issues:
                schema_ok += 1
        schema_detail[key] = detail

    universe = _collect_evidence_universe(root)
    _, cards = _read_artifact(root, "candidate_opportunity_cards")
    card_list: list[dict] = []
    if isinstance(cards, dict):
        card_list = cards.get("candidateOpportunityCards") or cards.get("cards") or []
    elif isinstance(cards, list):
        card_list = cards
    ref_total = 0
    ref_ok = 0
    ref_misses: list[dict[str, Any]] = []
    for c in card_list:
        if not isinstance(c, dict):
            continue
        for ref in _candidate_evidence_refs(c):
            ref_total += 1
            if ref in universe:
                ref_ok += 1
            else:
                ref_misses.append({
                    "opportunityId": c.get("opportunityId") or c.get("cardId"),
                    "evidenceRef": ref,
                })

    hits: list[dict[str, Any]] = []
    terms = neutrality_terms or []
    if terms:
        for key in CLASS_A_KEYS:
            path = _resolve_artifact(root, key)
            if path is None:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except OSError:
                continue
            for term in terms:
                if term and term in text:
                    hits.append({"artifact": key, "path": str(path.relative_to(root)), "term": term})

    return L1ContractMetrics(
        schemaConformanceRate=_ratio(schema_ok, schema_total) if schema_total else 0.0,
        schemaConformanceDetail=schema_detail,
        crossArtifactRefResolveRate=_ratio(ref_ok, ref_total) if ref_total else 1.0,
        refResolveDetail={"total": ref_total, "resolved": ref_ok, "misses": ref_misses[:50]},
        neutralityBlacklistHits=len(hits),
        neutralityHitsDetail=hits[:50],
        fallbackFlagsConsistency=None,
    )


# ---------------------------------------------------------------------------
# L2 business quality collector
# ---------------------------------------------------------------------------


def _collect_opportunity_quality(root: Path) -> OpportunityQualityMetrics:
    _, opt = _read_artifact(root, "opportunity_optimization_result")
    metrics = opt.get("metrics") if isinstance(opt, dict) else None
    metrics = metrics if isinstance(metrics, dict) else {}
    _, vector_matrix = _read_artifact(root, "opportunity_vector_matrix")
    vector_quality = vector_matrix.get("quality") if isinstance(vector_matrix, dict) else {}
    vector_quality = vector_quality if isinstance(vector_quality, dict) else {}
    vectors = vector_matrix.get("opportunityVectors") if isinstance(vector_matrix, dict) else []
    reverse_coverage = compute_reverse_coverage(vectors if isinstance(vectors, list) else [])

    _, cards = _read_artifact(root, "candidate_opportunity_cards")
    card_list = []
    if isinstance(cards, dict):
        card_list = cards.get("candidateOpportunityCards") or cards.get("cards") or []
    candidate_count = len(card_list) if isinstance(card_list, list) else 0

    visible = metrics.get("visibleOpportunityCount", candidate_count)
    validated = metrics.get("validatedOpportunityCount", 0)
    duplicate_rate = metrics.get("duplicateOpportunityRate", 0.0)
    duplicate_lane_rate = metrics.get("duplicateByLaneOverlapRate", 0.0)
    optimizer_reverse_rate = metrics.get("reverseEvidenceCoverageRate")
    if optimizer_reverse_rate is None:
        optimizer_reverse_rate = metrics.get("reverseEvidenceAttachedRate")
    vector_reverse_rate = vector_quality.get("reverseEvidenceCoverageRate")
    if vector_reverse_rate is None:
        vector_reverse_rate = vector_quality.get("reverseEvidenceAttachedRate")
    reverse_rate = reverse_coverage.rate
    reverse_consistency = True
    if isinstance(optimizer_reverse_rate, (int, float)):
        reverse_consistency = reverse_consistency and abs(float(optimizer_reverse_rate) - reverse_rate) < 0.0001
    if isinstance(vector_reverse_rate, (int, float)):
        reverse_consistency = reverse_consistency and abs(float(vector_reverse_rate) - reverse_rate) < 0.0001
    own_false = metrics.get("ownCoverageFalseOpportunityCount", 0)
    proxy_only = metrics.get("proxyOnlyCandidateCount", 0)
    rejected = metrics.get("rejectedOpportunityCount", 0)
    duplicate_count = metrics.get("duplicateVariantCount", 0)

    dup_variants = opt.get("duplicateVariants") if isinstance(opt, dict) else None
    true_dup = 0
    undiff = 0
    if isinstance(dup_variants, list):
        for d in dup_variants:
            if isinstance(d, dict) and d.get("missingIndependentLanes"):
                undiff += 1
            else:
                true_dup += 1

    return OpportunityQualityMetrics(
        visibleOpportunityCount=int(visible or 0),
        validatedOpportunityCount=int(validated or 0),
        candidateOpportunityCount=int(metrics.get("candidateOpportunityCount") if metrics.get("candidateOpportunityCount") is not None else candidate_count),
        duplicateVariantCount=int(duplicate_count or 0),
        trueDeduplicateCount=true_dup,
        undifferentiatedVariantCount=undiff,
        rejectedOpportunityCount=int(rejected or 0),
        duplicateOpportunityRate=float(duplicate_rate or 0.0),
        duplicateByLaneOverlapRate=float(duplicate_lane_rate or 0.0),
        validDistinctOpportunityCount=int(metrics.get("validDistinctOpportunityCount") or 0),
        distinctOpportunityRate=float(metrics.get("distinctOpportunityRate") or 0.0),
        qualifiedOpportunityRate=float(metrics.get("qualifiedOpportunityRate") or 0.0),
        validatedOpportunityWithCandidateRate=float(metrics.get("validatedOpportunityWithCandidateRate") or 0.0),
        legacyCardDerivedCandidateRate=float(
            metrics.get("legacyCardDerivedCandidateRate")
            if metrics.get("legacyCardDerivedCandidateRate") is not None
            else vector_quality.get("legacyCardDerivedCandidateRate") or 0.0
        ),
        laneSpaceDiscoveryCandidateCount=int(
            metrics.get("laneSpaceDiscoveryCandidateCount")
            if metrics.get("laneSpaceDiscoveryCandidateCount") is not None
            else vector_quality.get("laneSpaceDiscoveryCandidateCount") or 0
        ),
        distinctOpportunityIdentityCount=int(metrics.get("distinctOpportunityIdentityCount") or 0),
        reverseEvidenceCoverageRate=float(reverse_rate or 0.0),
        reverseEvidenceAttachedRate=float(reverse_rate or 0.0),
        reverseEvidenceShouldHaveCount=reverse_coverage.should_have_count,
        reverseEvidenceAttachedCount=reverse_coverage.attached_count,
        reverseEvidenceMissingCount=len(reverse_coverage.missing_ids),
        reverseCoverageConsistencyPass=reverse_consistency,
        ownCoverageFalseOpportunityCount=int(own_false or 0),
        proxyOnlyCandidateCount=int(proxy_only or 0),
    )


def _collect_gate_rationality(root: Path) -> GateRationalityMetrics:
    _, gate = _read_artifact(root, "score_gate_result")
    if not isinstance(gate, dict):
        return GateRationalityMetrics()

    base = gate.get("baseGateDecision") or {}
    client = gate.get("clientAdjustedGateDecision") or {}
    decisions: list[dict] = []
    for d in (base, client):
        if isinstance(d, dict):
            decisions.append(d)
        elif isinstance(d, list):
            decisions.extend(x for x in d if isinstance(x, dict))

    triggered_ids: set[str] = set()
    for d in decisions:
        for g in d.get("triggeredGates") or []:
            if isinstance(g, str):
                triggered_ids.add(g)
            elif isinstance(g, dict) and isinstance(g.get("gateId"), str):
                triggered_ids.add(g["gateId"])

    explainability = gate.get("scoreExplainability")
    explain_present = bool(explainability) if isinstance(explainability, dict) else False

    ranked = gate.get("rankedOpportunityCards") or gate.get("rankedCards") or []
    explain_total = len(ranked) if isinstance(ranked, list) else 0
    explain_ok = 0
    if isinstance(ranked, list):
        for r in ranked:
            if not isinstance(r, dict):
                continue
            if r.get("baseScoreTrace") or r.get("clientAdjustedScoreTrace") or r.get("scoreBreakdown"):
                explain_ok += 1
    blocked = [d for d in decisions if d.get("decision") in {"blocked", "rejected"}]
    total_eval = explain_total + len(blocked)

    return GateRationalityMetrics(
        activeGateAlignment=None if explain_present else None,
        blockedRate=_ratio(len(blocked), total_eval or 1) if total_eval else 0.0,
        scoreExplainabilityRate=_ratio(explain_ok, explain_total) if explain_total else 0.0,
        triggeredGateOutsideActive=sorted(triggered_ids),
    )


def _collect_lane_granularity(root: Path) -> LaneGranularityMetrics:
    _, opt = _read_artifact(root, "opportunity_optimization_result")
    metrics = opt.get("metrics") if isinstance(opt, dict) else {}
    if not isinstance(metrics, dict):
        metrics = {}

    _, matrix = _read_artifact(root, "lane_evidence_matrix")
    lane_total = 0
    if isinstance(matrix, dict):
        stats = matrix.get("laneStats")
        if isinstance(stats, list):
            lane_total = len(stats)

    validated_lane_rate = metrics.get("validatedLaneCoverageRate")
    lane_candidate_count = metrics.get("laneCandidateCount", 0)
    coverage_rate = None
    if lane_total and isinstance(lane_candidate_count, (int, float)):
        coverage_rate = _ratio(int(lane_candidate_count), lane_total)
    return LaneGranularityMetrics(
        laneCoverageRate=coverage_rate,
        validatedLaneCoverageRate=float(validated_lane_rate) if isinstance(validated_lane_rate, (int, float)) else None,
        laneCandidateCount=int(lane_candidate_count or 0),
    )


def _collect_theme_provenance(root: Path) -> ThemeProvenanceMetrics:
    _, cards = _read_artifact(root, "candidate_opportunity_cards")
    card_list = []
    if isinstance(cards, dict):
        card_list = cards.get("candidateOpportunityCards") or cards.get("cards") or []
    if not isinstance(card_list, list) or not card_list:
        return ThemeProvenanceMetrics()
    seed = emergent = mixed = with_prov = 0
    for c in card_list:
        if not isinstance(c, dict):
            continue
        prov = c.get("themeProvenance") or {}
        origin = prov.get("origin") if isinstance(prov, dict) else None
        if not origin:
            continue
        with_prov += 1
        if origin == "seed":
            seed += 1
        elif origin == "emergent":
            emergent += 1
        elif origin == "mixed":
            mixed += 1
    return ThemeProvenanceMetrics(
        seedHitRate=_ratio(seed, with_prov) if with_prov else 0.0,
        emergentRate=_ratio(emergent, with_prov) if with_prov else 0.0,
        mixedRate=_ratio(mixed, with_prov) if with_prov else 0.0,
        candidatesWithProvenance=with_prov,
    )


def _collect_brief_quality(root: Path) -> BriefQualityMetrics:
    import re as _re
    brief_json_path = root / "opportunity/business_brief.json"
    brief_doc = _read_json(brief_json_path)
    if isinstance(brief_doc, dict) and brief_doc.get("briefMode") == "e2e_direct_p1_p2":
        actions = brief_doc.get("actionCards") if isinstance(brief_doc.get("actionCards"), list) else []
        conclusions = brief_doc.get("oneLineConclusions") if isinstance(brief_doc.get("oneLineConclusions"), list) else []
        material = brief_doc.get("materialTodos") if isinstance(brief_doc.get("materialTodos"), list) else []

        def _has_status(action: dict[str, Any]) -> bool:
            return bool(
                action.get("actionReadiness")
                or action.get("readinessLabel")
                or action.get("actionSpecificityStatus")
            )

        def _has_exec_boundary(action: dict[str, Any]) -> bool:
            return bool(action.get("executionBoundary"))

        def _has_data_requirements(action: dict[str, Any]) -> bool:
            return bool(action.get("dataRequirements"))

        def _product_count(action: dict[str, Any]) -> int:
            total = 0
            for key in ("targetProducts", "benchmarkProducts", "contentAssetTargets"):
                value = action.get(key)
                if isinstance(value, list):
                    total += len([item for item in value if isinstance(item, dict)])
            return total

        def _rate_from_actions(predicate) -> float:
            if not actions:
                return 0.0
            return _ratio(sum(1 for item in actions if isinstance(item, dict) and predicate(item)), len(actions))

        serialized = json.dumps(brief_doc, ensure_ascii=False)
        return BriefQualityMetrics(
            available=True,
            hasConclusionCard=bool(conclusions),
            hasPainStatement=any(
                isinstance(item, dict) and bool(item.get("painStatement"))
                for item in conclusions
            ) or "痛点" in serialized,
            hasOpportunityFramework=any(
                isinstance(item, dict) and bool(item.get("opportunityFramework"))
                for item in conclusions
            ) or "机会框架" in serialized,
            actionCardCount=len([item for item in actions if isinstance(item, dict)]),
            allActionsHaveStatus=_rate_from_actions(_has_status),
            allActionsHaveExecBoundary=_rate_from_actions(_has_exec_boundary),
            allActionsHaveDataRequirements=_rate_from_actions(_has_data_requirements),
            materialCardCount=len([item for item in material if isinstance(item, dict)]),
            productCardCount=sum(_product_count(item) for item in actions if isinstance(item, dict)),
        )

    for candidate in ["opportunity/business_brief.html", "business_brief.html"]:
        p = root / candidate
        if p.exists():
            break
    else:
        return BriefQualityMetrics(available=False)
    try:
        html = p.read_text(encoding="utf-8")
    except OSError:
        return BriefQualityMetrics(available=False)

    action_count = len(_re.findall(r'class="[^"]*action-card', html))
    # status-pill count inside action sections: approximate by total pills vs action cards
    pill_count = len(_re.findall(r'class="status-pill"', html))
    exec_boundary_count = len(_re.findall(r'执行边界', html))
    data_req_count = len(_re.findall(r'需补数据', html))

    def _rate(numerator: int, denominator: int) -> float:
        return round(min(numerator, denominator) / denominator, 4) if denominator else 0.0

    return BriefQualityMetrics(
        available=True,
        hasConclusionCard="conclusion-card" in html,
        hasPainStatement="痛点" in html,
        hasOpportunityFramework="机会框架" in html,
        actionCardCount=action_count,
        allActionsHaveStatus=_rate(pill_count, action_count) if action_count else 0.0,
        allActionsHaveExecBoundary=_rate(exec_boundary_count, action_count) if action_count else 0.0,
        allActionsHaveDataRequirements=_rate(data_req_count, action_count) if action_count else 0.0,
        materialCardCount=len(_re.findall(r'class="[^"]*material-card', html)),
        productCardCount=len(_re.findall(r'class="product-card"', html)),
    )


def _collect_action_executability(root: Path) -> ActionExecutabilityMetrics:
    path = _resolve_from_candidates(root, FRESHNESS_ARTIFACT_PATHS["action_quality_report"])
    report = _read_json(path) if path is not None else None
    if not isinstance(report, dict):
        return ActionExecutabilityMetrics(available=False)

    metrics = report.get("metrics") if isinstance(report.get("metrics"), dict) else {}
    summary = report.get("summary") if isinstance(report.get("summary"), dict) else {}
    distribution = report.get("readinessDistribution") if isinstance(report.get("readinessDistribution"), dict) else {}

    def optional_float(key: str) -> float | None:
        value = metrics.get(key)
        return float(value) if isinstance(value, (int, float)) else None

    leakage = metrics.get("standaloneActionLeakageCount")
    return ActionExecutabilityMetrics(
        available=True,
        actionReadyOpportunityRate=optional_float("actionReadyOpportunityRate"),
        actionSpecificityRate=optional_float("actionSpecificityRate"),
        targetObjectSpecificityRate=optional_float("targetObjectSpecificityRate"),
        validationMetricCoverageRate=optional_float("validationMetricCoverageRate"),
        missingDataExplicitRate=optional_float("missingDataExplicitRate"),
        reusedRationaleRate=optional_float("reusedRationaleRate"),
        standaloneActionLeakageCount=int(leakage) if isinstance(leakage, (int, float)) else None,
        actionEvidenceOverlapRate=optional_float("actionEvidenceOverlapRate"),
        actionCandidateCount=(
            int(summary.get("actionCandidateCount"))
            if isinstance(summary.get("actionCandidateCount"), (int, float))
            else None
        ),
        visibleActionCardCount=(
            int(summary.get("visibleActionCardCount"))
            if isinstance(summary.get("visibleActionCardCount"), (int, float))
            else None
        ),
        readinessDistribution={
            str(key): int(value)
            for key, value in distribution.items()
            if isinstance(value, (int, float))
        },
    )


def collect_l2(root: Path) -> L2BusinessQualityMetrics:
    return L2BusinessQualityMetrics(
        opportunityQuality=_collect_opportunity_quality(root),
        hypothesisCoverage=HypothesisCoverageMetrics(available=False),
        gateRationality=_collect_gate_rationality(root),
        laneGranularity=_collect_lane_granularity(root),
        themeProvenance=_collect_theme_provenance(root),
        briefQuality=_collect_brief_quality(root),
        actionExecutability=_collect_action_executability(root),
    )


# ---------------------------------------------------------------------------
# Verdicts
# ---------------------------------------------------------------------------


def evaluate_l0(m: L0ProcessMetrics) -> LayerVerdict:
    red: list[str] = []
    warn: list[str] = []
    if not m.chainExitCodeAllZero:
        red.append("chainExitCodeAllZero=false")
    if m.artifactCoverageRate < L0_THRESHOLDS["artifactCoverageRate_min"]:
        red.append(f"artifactCoverageRate={m.artifactCoverageRate}<1.0")
    if m.qualityEvalOverallPassRate < L0_THRESHOLDS["qualityEvalOverallPassRate_min"]:
        red.append(f"qualityEvalOverallPassRate={m.qualityEvalOverallPassRate}<1.0")
    return LayerVerdict(layer="L0", passed=not red, redFlags=red, warnings=warn)


def evaluate_l1(m: L1ContractMetrics) -> LayerVerdict:
    red: list[str] = []
    warn: list[str] = []
    if m.schemaConformanceRate < L1_THRESHOLDS["schemaConformanceRate_min"]:
        red.append(f"schemaConformanceRate={m.schemaConformanceRate}<1.0")
    if m.neutralityBlacklistHits > L1_THRESHOLDS["neutralityBlacklistHits_max"]:
        red.append(f"neutralityBlacklistHits={m.neutralityBlacklistHits}")
    if m.crossArtifactRefResolveRate < L1_THRESHOLDS["crossArtifactRefResolveRate_min"]:
        warn.append(f"crossArtifactRefResolveRate={m.crossArtifactRefResolveRate}<0.95")
    return LayerVerdict(layer="L1", passed=not red, redFlags=red, warnings=warn)


def evaluate_l2(m: L2BusinessQualityMetrics) -> LayerVerdict:
    red: list[str] = []
    warn: list[str] = []
    oq = m.opportunityQuality
    if oq.duplicateOpportunityRate > L2_THRESHOLDS["duplicateOpportunityRate_max"]:
        red.append(f"duplicateOpportunityRate={oq.duplicateOpportunityRate}>0.30")
    if oq.validatedOpportunityCount < L2_THRESHOLDS["validatedOpportunityCount_min"]:
        red.append(f"validatedOpportunityCount={oq.validatedOpportunityCount}<1")
    if oq.ownCoverageFalseOpportunityCount > L2_THRESHOLDS["ownCoverageFalseOpportunityCount_max"]:
        red.append(f"ownCoverageFalseOpportunityCount={oq.ownCoverageFalseOpportunityCount}>0")
    if oq.reverseEvidenceCoverageRate < L2_THRESHOLDS["reverseEvidenceCoverageRate_min"]:
        warn.append(f"reverseEvidenceCoverageRate={oq.reverseEvidenceCoverageRate}<0.50")
    if oq.undifferentiatedVariantCount >= L2_THRESHOLDS["undifferentiatedVariantCount_warn"]:
        warn.append(
            f"undifferentiatedVariantCount={oq.undifferentiatedVariantCount}"
            " — lacks distinguishing evidence; migrate to hypothesisSpace when O2 lands"
        )
    if m.gateRationality.activeGateAlignment is False:
        red.append(f"triggered gates outside active: {m.gateRationality.triggeredGateOutsideActive}")

    bq = m.briefQuality
    if bq.available:
        if bq.actionCardCount < L2_THRESHOLDS["briefActionCardCount_min"]:
            red.append(f"briefQuality.actionCardCount={bq.actionCardCount}<{L2_THRESHOLDS['briefActionCardCount_min']}")
        if bq.productCardCount < L2_THRESHOLDS["briefProductCardCount_min"]:
            warn.append(f"briefQuality.productCardCount={bq.productCardCount}<{L2_THRESHOLDS['briefProductCardCount_min']}")
        if bq.allActionsHaveStatus < L2_THRESHOLDS["briefAllActionsHaveStatus_min"]:
            warn.append(f"briefQuality.allActionsHaveStatus={bq.allActionsHaveStatus}<{L2_THRESHOLDS['briefAllActionsHaveStatus_min']}")

    ae = m.actionExecutability
    if not ae.available:
        warn.append("actionExecutability unavailable; opportunity/action_quality_report.json missing")
    else:
        if ae.standaloneActionLeakageCount and ae.standaloneActionLeakageCount > 0:
            red.append(f"actionExecutability.standaloneActionLeakageCount={ae.standaloneActionLeakageCount}>0")
        if ae.actionReadyOpportunityRate is not None and ae.actionReadyOpportunityRate < 0.70:
            warn.append(f"actionExecutability.actionReadyOpportunityRate={ae.actionReadyOpportunityRate}<0.70")
        if ae.actionSpecificityRate is not None and ae.actionSpecificityRate < 0.70:
            warn.append(f"actionExecutability.actionSpecificityRate={ae.actionSpecificityRate}<0.70")
    return LayerVerdict(layer="L2", passed=not red, redFlags=red, warnings=warn)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def build_report(
    artifact_root: Path,
    fixture_id: str,
    neutrality_terms: list[str] | None = None,
) -> RunEvalReport:
    freshness_pass, stale_artifacts = _compute_input_freshness(artifact_root)
    l0 = collect_l0(artifact_root)
    l1 = collect_l1(artifact_root, neutrality_terms=neutrality_terms)
    l2 = collect_l2(artifact_root)
    freshness_verdict = LayerVerdict(
        layer="Freshness",
        passed=freshness_pass,
        redFlags=[] if freshness_pass else [f"inputFreshnessPass=false staleArtifactCount={len(stale_artifacts)}"],
        warnings=[] if freshness_pass else stale_artifacts[:20],
    )
    verdicts = [freshness_verdict, evaluate_l0(l0), evaluate_l1(l1), evaluate_l2(l2)]
    overall = all(v.passed for v in verdicts)
    return RunEvalReport(
        fixtureId=fixture_id,
        artifactRoot=str(artifact_root),
        createdAt=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        inputFreshnessPass=freshness_pass,
        staleArtifactCount=len(stale_artifacts),
        staleArtifacts=stale_artifacts,
        L0=l0,
        L1=l1,
        L2=l2,
        verdicts=verdicts,
        overallPass=overall,
    )


def _load_neutrality_terms(path_str: str | None) -> list[str]:
    if not path_str:
        return []
    p = Path(path_str)
    if not p.exists():
        print(f"[run_eval_report] neutrality terms file missing: {p}", file=sys.stderr)
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[run_eval_report] failed to parse {p}: {exc}", file=sys.stderr)
        return []
    if isinstance(data, list):
        return [t for t in data if isinstance(t, str)]
    if isinstance(data, dict):
        terms = data.get("terms")
        if isinstance(terms, list):
            return [t for t in terms if isinstance(t, str)]
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collect L0+L1(partial)+L2 eval metrics.")
    parser.add_argument("--artifact-root", required=True, help="absolute path to opportunity_tasks/<task_id>/")
    parser.add_argument("--fixture-id", required=True, help="logical fixture id, e.g. sky_tree / wig / children_desk_mat")
    parser.add_argument("--out", default=None, help="output path; defaults to <artifactRoot>/eval/run_eval_report.json")
    parser.add_argument("--strict", action="store_true", help="exit non-zero if overallPass=False")
    parser.add_argument(
        "--neutrality-terms-file",
        default=None,
        help="optional JSON file (list[str] or {terms: list[str]}) of forbidden terms; default off",
    )
    args = parser.parse_args(argv)

    root = Path(args.artifact_root).resolve()
    if not root.is_dir():
        print(f"[run_eval_report] artifactRoot not found: {root}", file=sys.stderr)
        return 2

    terms = _load_neutrality_terms(args.neutrality_terms_file)
    report = build_report(root, args.fixture_id, neutrality_terms=terms)
    out_path = Path(args.out) if args.out else (root / "eval" / "run_eval_report.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(to_dict(report), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[run_eval_report] wrote {out_path}  overallPass={report.overallPass}")
    if args.strict and not report.overallPass:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
