#!/usr/bin/env python3
"""Evaluate scene candidates against the Content OS opportunity standard.

This builder is deliberately conservative. It checks whether a six-dimensional
scene has the five factors required by `docs/opportunity-reasoning-machine-v2.md`
before it can be treated as an opportunity candidate.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


CONTENT_OS_ROOT = Path(__file__).resolve().parents[4]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage


SCHEMA_VERSION = "0.1.0"
SOURCE_MODE = "opportunity_standard_gate"
FACTOR_KEYS = (
    "verifiedDemand",
    "trendGrowthSignal",
    "supplyCarryGap",
    "ownFeasibility",
    "verifiableAction",
)
DEFAULT_OLD_CATEGORY_TERMS = ["刘海", "假发", "高颅顶", "遮白发", "发量", "发缝", "发际线", "头顶", "试戴", "网底"]
GENERIC_MATCH_TERMS = {
    "用户",
    "场景",
    "地垫",
    "入户",
    "门口",
    "需要",
    "证明",
    "家居",
    "内容",
    "原话",
    "集中",
}
INPUT_REFS = {
    "sceneCandidateMatrixRef": "strategy/scene_candidate_matrix.json",
    "emergentLaneCandidatesRef": "strategy/emergent_lane_candidates.json",
    "insightFindingsRef": "insight/insight_findings.json",
    "normalizedFactMatrixRef": "insight/normalized_fact_matrix.json",
    "opportunityOptimizationResultRef": "insight/opportunity_optimization_result.json",
    "actionCandidateMatrixRef": "opportunity/action_candidate_matrix.json",
    "actionQualityReportRef": "opportunity/action_quality_report.json",
    "categoryProfileRef": "strategy/category_profile.json",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float, bool)):
        return str(value)
    return ""


def old_terms_from_profile(category_profile: dict[str, Any]) -> list[str]:
    terms = list(DEFAULT_OLD_CATEGORY_TERMS)
    risk = as_dict(category_profile.get("riskBoundaries"))
    for value in as_list(risk.get("oldCategoryForbiddenTerms")):
        text = as_text(value)
        if text and text not in terms:
            terms.append(text)
    return terms


def contains_any(text: str, terms: list[str]) -> bool:
    return any(term and term in text for term in terms)


def count_occurrences(payload: Any, terms: list[str]) -> int:
    text = json.dumps(payload, ensure_ascii=False)
    return sum(text.count(term) for term in terms if term)


def clean_term(value: Any, old_terms: list[str]) -> str:
    text = as_text(value)
    if not text or text == "demandStrength" or contains_any(text, old_terms):
        return ""
    return text


def unique_texts(values: list[Any], old_terms: list[str] | None = None, *, limit: int | None = None) -> list[str]:
    old_terms = old_terms or []
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = clean_term(value, old_terms)
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if limit is not None and len(out) >= limit:
            break
    return out


def tokenize(text: str, old_terms: list[str]) -> set[str]:
    tokens: set[str] = set()
    for item in re.split(r"[\s,，、/|:：;；()（）\[\]【】.!?！？\"'《》<>]+", text):
        item = clean_term(item, old_terms)
        if item and len(item) >= 2 and item not in GENERIC_MATCH_TERMS:
            tokens.add(item)
    for i in range(max(0, len(text) - 1)):
        gram = clean_term(text[i : i + 2], old_terms)
        if gram and re.search(r"[\u4e00-\u9fff]", gram) and gram not in GENERIC_MATCH_TERMS:
            tokens.add(gram)
    return tokens


def proof_mix(raw: Any) -> dict[str, int]:
    source = as_dict(raw)
    out: dict[str, int] = {}
    for key in ("direct", "proxy", "context", "reverse", "gap"):
        try:
            out[key] = int(float(source.get(key) or 0))
        except (TypeError, ValueError):
            out[key] = 0
    return out


def metric_sum(metric_stats: dict[str, Any], metric_name: str) -> float:
    row = as_dict(metric_stats.get(metric_name))
    try:
        return float(row.get("sum") or row.get("max") or 0)
    except (TypeError, ValueError):
        return 0.0


def refs_from(finding: dict[str, Any], key: str) -> list[str]:
    return unique_texts(as_list(finding.get(key)), [])


def trace_ref(ref_type: str, ref: str, source: str) -> dict[str, str]:
    return {"type": ref_type, "ref": ref, "source": source}


def evidence_trace(evidence_refs: list[str], source: str = "insight/insight_findings.json") -> list[dict[str, str]]:
    return [trace_ref("evidence", ref, source) for ref in evidence_refs if ref]


def finding_trace(finding_refs: list[str], source: str = "insight/insight_findings.json") -> list[dict[str, str]]:
    return [trace_ref("finding", ref, source) for ref in finding_refs if ref]


def combine_trace(*groups: list[dict[str, str]], limit: int = 40) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for group in groups:
        for item in group:
            key = (item.get("type", ""), item.get("ref", ""), item.get("source", ""))
            if not key[1] or key in seen:
                continue
            seen.add(key)
            out.append(item)
            if len(out) >= limit:
                return out
    return out


def scene_text(scene: dict[str, Any]) -> str:
    parts = [as_text(scene.get("title"))]
    for dim in as_dict(scene.get("sceneDimensions")).values():
        parts.append(as_text(as_dict(dim).get("value")))
    return " ".join(part for part in parts if part)


def finding_text(finding: dict[str, Any]) -> str:
    parts: list[str] = [as_text(finding.get("summary")), as_text(finding.get("keyword")), as_text(finding.get("barrierTerm"))]
    parts.extend(as_list(finding.get("topTerms")))
    parts.extend(as_list(finding.get("businessDemandTerms")))
    return " ".join(as_text(part) for part in parts if as_text(part))


def overlap_score(scene: dict[str, Any], finding: dict[str, Any], old_terms: list[str]) -> int:
    scene_tokens = tokenize(scene_text(scene), old_terms)
    finding_tokens = tokenize(finding_text(finding), old_terms)
    if not scene_tokens or not finding_tokens:
        return 0
    return len(scene_tokens & finding_tokens)


def direct_findings_for_scene(scene: dict[str, Any], findings: dict[str, Any], old_terms: list[str]) -> tuple[list[dict[str, Any]], bool]:
    direct: list[dict[str, Any]] = []
    all_demandish = [
        *[as_dict(item) for item in as_list(findings.get("demandConcentrations"))],
        *[as_dict(item) for item in as_list(findings.get("purchaseBarriers"))],
        *[as_dict(item) for item in as_list(findings.get("negativeExpressionFindings"))],
    ]
    has_scene_specific = False
    for finding in all_demandish:
        mix = proof_mix(finding.get("proofPowerMix"))
        if mix.get("direct", 0) <= 0:
            continue
        direct.append(finding)
        if overlap_score(scene, finding, old_terms) >= 2:
            has_scene_specific = True
    return direct, has_scene_specific


def keyword_findings(findings: dict[str, Any]) -> list[dict[str, Any]]:
    return [as_dict(item) for item in as_list(findings.get("keywordDemandSignals"))]


def supply_gap_findings(findings: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        *[as_dict(item) for item in as_list(findings.get("shelfGapFindings"))],
        *[as_dict(item) for item in as_list(findings.get("competitiveReferenceFindings"))],
        *[as_dict(item) for item in as_list(findings.get("reverseEvidenceFindings"))],
    ]


def own_findings(findings: dict[str, Any]) -> list[dict[str, Any]]:
    return [as_dict(item) for item in as_list(findings.get("ownCoverageFindings"))]


def action_ready_items(action_quality: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        as_dict(item)
        for item in as_list(action_quality.get("actions"))
        if as_text(as_dict(item).get("readiness")) in {"action_ready", "proof_ready"}
    ]


def action_candidates_by_id(action_matrix: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for action in as_list(action_matrix.get("actions")):
        item = as_dict(action)
        action_id = as_text(item.get("actionId"))
        if action_id:
            out[action_id] = item
    return out


def factor(
    *,
    status: str,
    summary: str,
    proof_power: str,
    specificity: str,
    finding_refs: list[str] | None = None,
    evidence_refs: list[str] | None = None,
    fact_refs: list[str] | None = None,
    trace_refs: list[dict[str, str]] | None = None,
    missing: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "summary": summary,
        "proofPower": proof_power,
        "specificity": specificity,
        "findingRefs": finding_refs or [],
        "evidenceRefs": evidence_refs or [],
        "factRefs": fact_refs or [],
        "traceRefs": trace_refs or [],
        "missing": missing or [],
    }


def verified_demand_factor(scene: dict[str, Any], findings: dict[str, Any], old_terms: list[str]) -> dict[str, Any]:
    direct, scene_specific = direct_findings_for_scene(scene, findings, old_terms)
    finding_refs = unique_texts([item.get("findingId") for item in direct], old_terms, limit=20)
    evidence_refs = unique_texts([ref for item in direct for ref in refs_from(item, "supportingEvidenceRefs")], old_terms, limit=30)
    fact_refs = unique_texts([ref for item in direct for ref in refs_from(item, "supportingFactRefs")], old_terms, limit=30)
    if direct and scene_specific:
        return factor(
            status="pass",
            summary="有场景相关用户原话或负向表达支撑，需求可进入机会门。",
            proof_power="direct",
            specificity="scene_specific",
            finding_refs=finding_refs,
            evidence_refs=evidence_refs,
            fact_refs=fact_refs,
            trace_refs=combine_trace(finding_trace(finding_refs), evidence_trace(evidence_refs)),
        )
    if direct:
        return factor(
            status="partial",
            summary="有用户原话需求，但与该场景的关联仍偏类目级，需要补场景专属表达。",
            proof_power="direct",
            specificity="category_level",
            finding_refs=finding_refs,
            evidence_refs=evidence_refs,
            fact_refs=fact_refs,
            trace_refs=combine_trace(finding_trace(finding_refs), evidence_trace(evidence_refs)),
            missing=["补场景相关用户原话需求证据"],
        )
    return factor(
        status="missing",
        summary="未找到能支撑该场景的直接需求证据。",
        proof_power="none",
        specificity="missing",
        missing=["补场景相关用户原话需求证据"],
    )


def trend_factor(findings: dict[str, Any], old_terms: list[str]) -> dict[str, Any]:
    items = keyword_findings(findings)
    usable = [
        item
        for item in items
        if metric_sum(as_dict(item.get("metricStats")), "aggregateRevenue") > 0
        or metric_sum(as_dict(item.get("metricStats")), "goodsCount") > 0
        or refs_from(item, "supportingEvidenceRefs")
    ]
    finding_refs = unique_texts([item.get("findingId") for item in usable], old_terms, limit=20)
    evidence_refs = unique_texts([ref for item in usable for ref in refs_from(item, "supportingEvidenceRefs")], old_terms, limit=30)
    fact_refs = unique_texts([ref for item in usable for ref in refs_from(item, "supportingFactRefs")], old_terms, limit=30)
    if usable:
        return factor(
            status="pass",
            summary="有关键词/货架代理趋势信号，用于说明为什么现在值得看。",
            proof_power="proxy",
            specificity="category_or_keyword_level",
            finding_refs=finding_refs,
            evidence_refs=evidence_refs,
            fact_refs=fact_refs,
            trace_refs=combine_trace(finding_trace(finding_refs), evidence_trace(evidence_refs)),
        )
    return factor(
        status="missing",
        summary="缺少趋势、增长或关键词代理信号。",
        proof_power="none",
        specificity="missing",
        missing=["补趋势/增长或关键词代理数据"],
    )


def supply_gap_factor(findings: dict[str, Any], old_terms: list[str]) -> dict[str, Any]:
    items = supply_gap_findings(findings)
    finding_refs = unique_texts([item.get("findingId") for item in items], old_terms, limit=20)
    evidence_refs = unique_texts([ref for item in items for ref in refs_from(item, "supportingEvidenceRefs")], old_terms, limit=30)
    fact_refs = unique_texts([ref for item in items for ref in refs_from(item, "supportingFactRefs")], old_terms, limit=30)
    if items:
        reverse_count = sum(proof_mix(item.get("proofPowerMix")).get("reverse", 0) for item in items)
        status = "pass" if reverse_count > 0 else "partial"
        return factor(
            status=status,
            summary="有货架、竞品或反向证据指向当前承接缺口。",
            proof_power="diagnostic" if status == "pass" else "proxy",
            specificity="category_or_supply_level",
            finding_refs=finding_refs,
            evidence_refs=evidence_refs,
            fact_refs=fact_refs,
            trace_refs=combine_trace(finding_trace(finding_refs), evidence_trace(evidence_refs)),
            missing=[] if status == "pass" else ["补我方与竞品的证明/表达差异拆解"],
        )
    return factor(
        status="missing",
        summary="缺少供给承接缺口证据。",
        proof_power="none",
        specificity="missing",
        missing=["补货架、竞品或我方承接缺口证据"],
    )


def own_feasibility_factor(findings: dict[str, Any], action_matrix: dict[str, Any], old_terms: list[str]) -> dict[str, Any]:
    own_items = own_findings(findings)
    actions = [as_dict(item) for item in as_list(action_matrix.get("actions"))]
    target_count = sum(len(as_list(action.get("targetObjects"))) for action in actions)
    action_ids = unique_texts([action.get("actionId") for action in actions], old_terms, limit=20)
    target_refs = unique_texts(
        [
            as_dict(target).get("objectRef") or as_dict(target).get("label")
            for action in actions
            for target in as_list(action.get("targetObjects"))
        ],
        old_terms,
        limit=40,
    )
    finding_refs = unique_texts([item.get("findingId") for item in own_items], old_terms, limit=20)
    evidence_refs = unique_texts([ref for item in own_items for ref in refs_from(item, "supportingEvidenceRefs")], old_terms, limit=30)
    fact_refs = unique_texts([ref for item in own_items for ref in refs_from(item, "supportingFactRefs")], old_terms, limit=30)
    if own_items and target_count:
        status = "pass"
        summary = "自有覆盖和动作目标对象均可追踪，具备承接可行性。"
        missing: list[str] = []
    elif target_count:
        status = "partial"
        summary = "动作卡已有目标对象，但自有商品覆盖证据仍需补强。"
        missing = ["补自有商品池/店铺/货号边界证据"]
    elif own_items:
        status = "partial"
        summary = "有自有覆盖线索，但动作目标对象尚未绑定。"
        missing = ["补动作目标 SKU/链接/素材对象"]
    else:
        status = "missing"
        summary = "缺少我方可执行性证据。"
        missing = ["补自有商品池、店铺、素材或链接对象"]
    return factor(
        status=status,
        summary=summary,
        proof_power="diagnostic" if status in {"pass", "partial"} else "none",
        specificity="own_object_level" if target_count else "missing",
        finding_refs=finding_refs,
        evidence_refs=evidence_refs,
        fact_refs=unique_texts([*fact_refs, *target_refs], old_terms, limit=60),
        trace_refs=combine_trace(
            finding_trace(finding_refs),
            evidence_trace(evidence_refs),
            [trace_ref("action", action_id, "opportunity/action_candidate_matrix.json") for action_id in action_ids],
            [trace_ref("targetObject", target_ref, "opportunity/action_candidate_matrix.json") for target_ref in target_refs],
        ),
        missing=missing,
    )


def verifiable_action_factor(action_matrix: dict[str, Any], action_quality: dict[str, Any], old_terms: list[str]) -> dict[str, Any]:
    ready = action_ready_items(action_quality)
    candidates = action_candidates_by_id(action_matrix)
    action_ids = unique_texts([item.get("actionId") for item in ready], old_terms, limit=20)
    evidence_refs: list[str] = []
    object_refs: list[str] = []
    for action_id in action_ids:
        bundle = as_dict(candidates.get(action_id, {}).get("actionEvidenceBundle"))
        evidence_refs.extend(as_list(bundle.get("actionSpecificEvidenceRefs")))
        evidence_refs.extend(as_list(bundle.get("opportunityEvidenceRefs")))
        object_refs.extend(as_list(bundle.get("targetObjectRefs")))
    evidence_refs = unique_texts(evidence_refs, old_terms, limit=40)
    object_refs = unique_texts(object_refs, old_terms, limit=40)
    if ready:
        action_specific = [
            item
            for item in ready
            if as_text(item.get("actionSpecificityStatus")) == "action_specific"
            or int(float(item.get("actionSpecificEvidenceCount") or 0)) > 0
        ]
        status = "pass" if action_specific else "partial"
        return factor(
            status=status,
            summary="已有 ready/proof-ready 动作，并包含验证指标和退出条件。",
            proof_power="diagnostic",
            specificity="action_specific" if action_specific else "opportunity_reused",
            evidence_refs=evidence_refs,
            fact_refs=object_refs,
            trace_refs=[trace_ref("action", action_id, "opportunity/action_quality_report.json") for action_id in action_ids],
            missing=[] if status == "pass" else ["补动作专属证据，避免复制机会依据"],
        )
    return factor(
        status="missing",
        summary="缺少 ready/proof-ready 可验证动作。",
        proof_power="none",
        specificity="missing",
        missing=["补动作候选、验证指标和退出条件"],
    )


def status_for(factors: dict[str, dict[str, Any]]) -> tuple[str, list[str]]:
    missing: list[str] = []
    for key, factor_obj in factors.items():
        if key == "verifiedDemand":
            continue
        missing.extend(as_list(factor_obj.get("missing")))
    demand = factors["verifiedDemand"]
    if demand.get("status") == "missing":
        return "scene_hypothesis", ["补场景相关用户原话需求证据", *missing]
    missing.extend(as_list(demand.get("missing")))
    if demand.get("status") == "partial":
        return "data_needed", unique_texts(missing, [], limit=20)
    if all(factors[key].get("status") in {"pass", "partial"} for key in FACTOR_KEYS):
        if any(factors[key].get("status") == "partial" for key in FACTOR_KEYS):
            return "data_needed", unique_texts(missing, [], limit=20)
        return "opportunity_candidate", []
    return "data_needed", unique_texts(missing, [], limit=20)


def score_contributors_for(factors: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    contributors: dict[str, dict[str, Any]] = {}
    for key in FACTOR_KEYS:
        factor_obj = as_dict(factors.get(key))
        status = as_text(factor_obj.get("status"))
        if status == "pass":
            points = 1.0
        elif status == "partial":
            points = 0.5
        else:
            points = 0.0
        contributors[key] = {
            "status": status,
            "points": points,
            "proofPower": as_text(factor_obj.get("proofPower")),
            "specificity": as_text(factor_obj.get("specificity")),
        }
    return contributors


def blocking_factors_for(factors: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    blockers: list[dict[str, Any]] = []
    for key in FACTOR_KEYS:
        factor_obj = as_dict(factors.get(key))
        status = as_text(factor_obj.get("status"))
        if status == "pass":
            continue
        blockers.append(
            {
                "factor": key,
                "status": status or "missing",
                "summary": as_text(factor_obj.get("summary")),
                "missing": unique_texts(as_list(factor_obj.get("missing")), [], limit=8),
            }
        )
    return blockers


def canonical_score_for(gate_status: str, diagnostic_score: int) -> int:
    if gate_status == "opportunity_candidate":
        return diagnostic_score
    if gate_status == "scene_hypothesis":
        return min(diagnostic_score, 39)
    if gate_status == "blocked":
        return min(diagnostic_score, 49)
    return min(diagnostic_score, 69)


def canonical_band_for(gate_status: str, canonical_score: int, formal_eligible: bool) -> str:
    if formal_eligible and canonical_score >= 85:
        return "formal_high"
    if formal_eligible and canonical_score > 70:
        return "formal_visible"
    if gate_status == "scene_hypothesis":
        return "scene_hypothesis"
    if gate_status == "blocked":
        return "blocked"
    return "data_needed"


def build_entry(
    idx: int,
    scene: dict[str, Any],
    findings: dict[str, Any],
    action_matrix: dict[str, Any],
    action_quality: dict[str, Any],
    old_terms: list[str],
) -> dict[str, Any]:
    factors = {
        "verifiedDemand": verified_demand_factor(scene, findings, old_terms),
        "trendGrowthSignal": trend_factor(findings, old_terms),
        "supplyCarryGap": supply_gap_factor(findings, old_terms),
        "ownFeasibility": own_feasibility_factor(findings, action_matrix, old_terms),
        "verifiableAction": verifiable_action_factor(action_matrix, action_quality, old_terms),
    }
    gate_status, missing = status_for(factors)
    score = sum(1 for value in factors.values() if value.get("status") == "pass") + 0.5 * sum(
        1 for value in factors.values() if value.get("status") == "partial"
    )
    five_factor_score = round(score / len(FACTOR_KEYS), 4)
    diagnostic_score = int(round(five_factor_score * 100))
    blocking_factors = blocking_factors_for(factors)
    formal_eligible = gate_status == "opportunity_candidate" and not blocking_factors
    canonical_score = canonical_score_for(gate_status, diagnostic_score)
    entry_id = f"opportunity_gate_{idx:03d}"
    return {
        "gateEntryId": entry_id,
        "sceneCandidateId": as_text(scene.get("sceneCandidateId")) or f"scene_{idx:03d}",
        "sceneTitle": as_text(scene.get("title")),
        "sourceSceneRef": f"strategy/scene_candidate_matrix.json#{as_text(scene.get('sceneCandidateId'))}",
        "gateStatus": gate_status,
        "opportunityDefinition": "已验证需求 × 趋势/增长信号 × 当前供给承接缺口 × 我方可执行性 × 可验证动作",
        "gateFactors": factors,
        "fiveFactorPassScore": five_factor_score,
        "diagnosticFiveFactorScore": diagnostic_score,
        "canonicalScore": canonical_score,
        "canonicalScoreBand": canonical_band_for(gate_status, canonical_score, formal_eligible),
        "formalOpportunityEligible": formal_eligible,
        "blockingFactors": blocking_factors,
        "scoreContributors": score_contributors_for(factors),
        "missingForOpportunity": missing,
        "guardrails": {
            "personaIsContextOnly": True,
            "keywordIsProxyOnly": True,
            "trendCannotVerifyDemand": True,
            "sceneIsNotOpportunity": True,
        },
    }


def quality_for(entries: list[dict[str, Any]], old_terms: list[str]) -> dict[str, Any]:
    count = len(entries)
    factors_with_trace = 0
    factors_requiring_trace = 0
    scene_specific_count = 0
    proxy_violations = 0
    full_coverage_count = 0
    for entry in entries:
        factors = as_dict(entry.get("gateFactors"))
        if set(factors) == set(FACTOR_KEYS):
            full_coverage_count += 1
        demand = as_dict(factors.get("verifiedDemand"))
        if demand.get("specificity") == "scene_specific":
            scene_specific_count += 1
        if entry.get("gateStatus") == "opportunity_candidate" and demand.get("status") != "pass":
            proxy_violations += 1
        for factor_obj in factors.values():
            factor_dict = as_dict(factor_obj)
            if factor_dict.get("status") in {"pass", "partial"}:
                factors_requiring_trace += 1
                if as_list(factor_dict.get("traceRefs")) or as_list(factor_dict.get("evidenceRefs")) or as_list(factor_dict.get("factRefs")):
                    factors_with_trace += 1
    return {
        "sceneGateCount": count,
        "opportunityCandidateCount": sum(1 for entry in entries if entry.get("gateStatus") == "opportunity_candidate"),
        "sceneHypothesisCount": sum(1 for entry in entries if entry.get("gateStatus") == "scene_hypothesis"),
        "dataNeededCount": sum(1 for entry in entries if entry.get("gateStatus") == "data_needed"),
        "blockedCount": sum(1 for entry in entries if entry.get("gateStatus") == "blocked"),
        "allFiveFactorCoverageRate": round(full_coverage_count / count, 4) if count else 0.0,
        "verifiedDemandSpecificityRate": round(scene_specific_count / count, 4) if count else 0.0,
        "proxyOnlyOpportunityViolationCount": proxy_violations,
        "opportunityGateTraceCoverageRate": round(factors_with_trace / factors_requiring_trace, 4) if factors_requiring_trace else 0.0,
        "oldCategoryOpportunityLeakageCount": count_occurrences(entries, old_terms),
        "dataGaps": [] if count else ["no_scene_candidates_for_opportunity_gate"],
    }


def render_report(doc: dict[str, Any]) -> str:
    quality = as_dict(doc.get("quality"))
    lines = [
        "# Opportunity Standard Gate Report",
        "",
        "本报告按机会五要素评估场景候选：已验证需求 × 趋势/增长信号 × 当前供给承接缺口 × 我方可执行性 × 可验证动作。",
        "",
        "## Quality",
        "",
        f"- 场景门数量：{quality.get('sceneGateCount', 0)}",
        f"- 机会候选数：{quality.get('opportunityCandidateCount', 0)}",
        f"- 待补数：{quality.get('dataNeededCount', 0)}",
        f"- 场景假设：{quality.get('sceneHypothesisCount', 0)}",
        f"- 五要素覆盖率：{quality.get('allFiveFactorCoverageRate', 0)}",
        f"- 场景专属需求率：{quality.get('verifiedDemandSpecificityRate', 0)}",
        f"- proxy-only 违规：{quality.get('proxyOnlyOpportunityViolationCount', 0)}",
        "",
        "## Entries",
        "",
        "| ID | 场景 | 状态 | 五要素分 | 缺口 |",
        "|---|---|---|---:|---|",
    ]
    for entry in as_list(doc.get("opportunityGateEntries")):
        missing = "；".join(as_list(entry.get("missingForOpportunity"))) or "无"
        lines.append(
            f"| {entry.get('gateEntryId')} | {entry.get('sceneTitle')} | {entry.get('gateStatus')} | {entry.get('fiveFactorPassScore')} | {missing} |"
        )
    return "\n".join(lines) + "\n"


def build_doc(artifact_root: Path) -> dict[str, Any]:
    category_profile = load_json(artifact_root / INPUT_REFS["categoryProfileRef"])
    category = as_dict(category_profile.get("category"))
    old_terms = old_terms_from_profile(category_profile)
    scene_matrix = load_json(artifact_root / INPUT_REFS["sceneCandidateMatrixRef"])
    findings = load_json(artifact_root / INPUT_REFS["insightFindingsRef"])
    action_matrix = load_json(artifact_root / INPUT_REFS["actionCandidateMatrixRef"])
    action_quality = load_json(artifact_root / INPUT_REFS["actionQualityReportRef"])
    scenes = [as_dict(item) for item in as_list(scene_matrix.get("sceneCandidates"))]
    entries = [
        build_entry(idx + 1, scene, findings, action_matrix, action_quality, old_terms)
        for idx, scene in enumerate(scenes)
    ]
    doc = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "opportunity-vector-optimizer",
        "artifactType": "opportunity_standard_gate",
        "createdAt": now_iso(),
        "sourceMode": SOURCE_MODE,
        "category": {
            "categoryName": category.get("categoryName", ""),
            "categoryId": category.get("categoryId", ""),
            "industryName": category.get("industryName", ""),
            "industryId": category.get("industryId", ""),
        },
        "inputRefs": dict(INPUT_REFS),
        "opportunityDefinition": {
            "source": "docs/opportunity-reasoning-machine-v2.md",
            "formula": "已验证需求 × 趋势/增长信号 × 当前供给承接缺口 × 我方可执行性 × 可验证动作",
            "factors": list(FACTOR_KEYS),
            "guardrail": "persona/keyword/trend/proxy cannot verify demand alone",
        },
        "opportunityGateEntries": entries,
        "quality": quality_for(entries, old_terms),
    }
    upstreams = [artifact_root / rel for rel in INPUT_REFS.values()]
    with_lineage(doc, upstreams, artifact_root=artifact_root)
    return doc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build opportunity standard gate artifacts.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    artifact_root = Path(args.artifact_root)
    doc = build_doc(artifact_root)
    write_json(artifact_root / "opportunity/opportunity_standard_gate.json", doc)
    write_text(artifact_root / "opportunity/opportunity_standard_gate_report.md", render_report(doc))
    print(f"wrote {artifact_root / 'opportunity/opportunity_standard_gate.json'}")
    print(f"wrote {artifact_root / 'opportunity/opportunity_standard_gate_report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
