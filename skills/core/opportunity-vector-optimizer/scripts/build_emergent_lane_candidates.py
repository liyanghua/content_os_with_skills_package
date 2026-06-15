#!/usr/bin/env python3
"""Build review-only data-driven emergent lane candidates.

This builder is deliberately conservative: it reads already-normalized Content OS
artifacts, creates traceable lane suggestions, and never promotes them into the
stable lane taxonomy. Human review is required for every candidate.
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
SOURCE_MODE = "data_driven_emergent_lane"
REVIEW_STATUS = "needs_human_review"
PROOF_KEYS = ("direct", "proxy", "context", "reverse")
DEFAULT_OLD_CATEGORY_TERMS = [
    "刘海",
    "假发",
    "高颅顶",
    "遮白发",
    "发量",
    "发缝",
    "发际线",
    "头顶",
    "试戴",
    "网底",
]
INPUT_REFS = {
    "evidencePackRef": "evidence/evidence_pack.json",
    "normalizedFactMatrixRef": "insight/normalized_fact_matrix.json",
    "insightFindingsRef": "insight/insight_findings.json",
    "socialPersonaSegmentsCleanRef": "insight/social_persona_segments_clean.json",
    "socialPersonaRelevanceReportRef": "insight/social_persona_relevance_report.json",
    "audiencePersonaGroupsRef": "insight/audience_persona_groups.json",
    "categoryProfileRef": "strategy/category_profile.json",
    "triggerKeywordPlanRef": "strategy/trigger_keyword_plan.json",
    "laneTaxonomyRef": "strategy/lane_taxonomy_resolved.json",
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


def slugify(value: str) -> str:
    text = re.sub(r"\s+", "_", value.strip().lower())
    text = re.sub(r"[^\w\u4e00-\u9fff]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text[:48] or "lane"


def unique_texts(values: list[Any], *, limit: int | None = None) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        text = as_text(value)
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if limit is not None and len(out) >= limit:
            break
    return out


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


def clean_terms(values: list[Any], old_terms: list[str], *, limit: int = 8) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = as_text(value)
        if not text or contains_any(text, old_terms) or text == "demandStrength":
            continue
        if text in seen:
            continue
        seen.add(text)
        out.append(text)
        if len(out) >= limit:
            break
    return out


def proof_mix(raw: Any) -> dict[str, int]:
    source = as_dict(raw)
    mix: dict[str, int] = {}
    for key in PROOF_KEYS:
        try:
            mix[key] = int(float(source.get(key) or 0))
        except (TypeError, ValueError):
            mix[key] = 0
    return mix


def add_mix(left: dict[str, int], right: dict[str, int]) -> dict[str, int]:
    return {key: int(left.get(key, 0)) + int(right.get(key, 0)) for key in PROOF_KEYS}


def data_boundary(mix: dict[str, int]) -> str:
    if mix.get("direct", 0) > 0:
        return "direct_supported"
    if mix.get("proxy", 0) > 0 and mix.get("context", 0) == 0 and mix.get("reverse", 0) == 0:
        return "proxy_only"
    if mix.get("context", 0) > 0 and mix.get("proxy", 0) == 0 and mix.get("reverse", 0) == 0:
        return "context_only"
    if mix.get("reverse", 0) > 0 and mix.get("direct", 0) == 0:
        return "reverse_supported"
    return "mixed_context_proxy"


def metric_sum(metric_stats: dict[str, Any], metric_name: str) -> float:
    row = as_dict(metric_stats.get(metric_name))
    try:
        return float(row.get("sum") or row.get("max") or 0)
    except (TypeError, ValueError):
        return 0.0


def stats_from_finding(finding: dict[str, Any], lane_type: str) -> dict[str, int]:
    sample = as_dict(finding.get("sampleStats"))
    metric_stats = as_dict(finding.get("metricStats"))
    fact_count = int(float(sample.get("factCount") or 0))
    evidence_count = int(float(sample.get("evidenceCount") or 0))
    mix = proof_mix(finding.get("proofPowerMix"))
    keyword_count = 1 if finding.get("keyword") else 0
    product_count = int(metric_sum(metric_stats, "goodsCount"))
    user_count = int(float(sample.get("sampleUserCount") or 0))
    history_count = int(float(sample.get("sampledHistoryNoteCount") or 0))
    interaction = int(
        metric_sum(metric_stats, "likeCount")
        + metric_sum(metric_stats, "commentCount")
        + metric_sum(metric_stats, "subCommentCount")
    )
    comment_count = min(fact_count, mix.get("direct", 0)) if lane_type in {"problemLane", "scenarioLane"} else 0
    return {
        "userCount": user_count,
        "historyNoteCount": history_count,
        "commentCount": comment_count,
        "contentCount": evidence_count if comment_count == 0 else 0,
        "keywordCount": keyword_count,
        "productCount": product_count,
        "interactionTotal": interaction,
    }


def stats_from_persona_group(group: dict[str, Any]) -> dict[str, int]:
    return {
        "userCount": int(float(group.get("userCount") or 0)),
        "historyNoteCount": int(float(group.get("historyNoteCount") or 0)),
        "commentCount": 0,
        "contentCount": len(as_list(group.get("sampleNotes"))),
        "keywordCount": 0,
        "productCount": 0,
        "interactionTotal": int(float(group.get("interactionTotal") or 0)),
    }


def add_stats(left: dict[str, int], right: dict[str, int]) -> dict[str, int]:
    keys = ("userCount", "historyNoteCount", "commentCount", "contentCount", "keywordCount", "productCount", "interactionTotal")
    return {key: int(left.get(key, 0)) + int(right.get(key, 0)) for key in keys}


def confidence_for(mix: dict[str, int], stats: dict[str, int]) -> float:
    base = 0.3
    if mix.get("direct", 0) > 0:
        base = 0.72
    elif mix.get("context", 0) > 0 and mix.get("proxy", 0) > 0:
        base = 0.58
    elif mix.get("context", 0) > 0:
        base = 0.52
    elif mix.get("proxy", 0) > 0:
        base = 0.43
    trace_bonus = min(
        0.18,
        0.02 * (
            int(stats.get("userCount", 0) > 0)
            + int(stats.get("commentCount", 0) > 0)
            + int(stats.get("keywordCount", 0) > 0)
            + int(stats.get("historyNoteCount", 0) > 0)
        ),
    )
    return round(min(0.9, base + trace_bonus), 4)


def text_terms_from_finding(finding: dict[str, Any], old_terms: list[str]) -> list[str]:
    terms: list[Any] = []
    terms.extend(as_list(finding.get("topTerms")))
    terms.extend(as_list(finding.get("businessDemandTerms")))
    for row in as_list(finding.get("termEvidenceStats")):
        term = as_dict(row).get("term")
        if term:
            terms.append(term)
    for field in ("barrierTerm", "negativeTerm", "keyword"):
        if finding.get(field):
            terms.append(finding[field])
    return clean_terms(terms, old_terms)


def direct_demand_lane_type(terms: list[str]) -> str:
    joined = "".join(terms)
    scenario_markers = ["雨", "湿鞋", "进门", "门口", "玄关", "浴室", "厨房", "卫生间", "新家", "装修", "泥沙"]
    if any(marker in joined for marker in scenario_markers):
        return "scenarioLane"
    return "problemLane"


def keyword_lane_type(keyword: str) -> str:
    if any(marker in keyword for marker in ("入户", "门口", "玄关", "浴室", "厨房", "雨", "湿鞋")):
        return "scenarioLane"
    return "problemLane"


def demand_label(terms: list[str]) -> str:
    joined = "".join(terms)
    if any(term in joined for term in ("雨", "湿鞋")) and any(term in joined for term in ("进门", "门口", "入户")):
        return "雨天湿鞋进门防滑吸水场景"
    if "链接" in joined:
        return "购买入口/链接询问需求"
    if "色差" in joined:
        return "色差感知与实物一致性顾虑"
    if terms:
        return f"{' / '.join(terms[:3])}需求表达"
    return "用户原话需求聚集"


def scenario_label(scene: str) -> str:
    if scene.endswith("场景"):
        return scene
    return f"{scene}场景"


def problem_label(term: str) -> str:
    if term.endswith(("问题", "顾虑", "需求")):
        return term
    if term.startswith("担心"):
        return term
    return f"{term}问题/顾虑"


def candidate_base(
    *,
    lane_type: str,
    label: str,
    terms: list[str],
    mix: dict[str, int],
    stats: dict[str, int],
    supporting_evidence: list[str] | None = None,
    supporting_facts: list[str] | None = None,
    supporting_findings: list[str] | None = None,
    supporting_persona: list[str] | None = None,
    source_artifacts: list[str] | None = None,
) -> dict[str, Any]:
    supporting_evidence = unique_texts(supporting_evidence or [], limit=30)
    supporting_facts = unique_texts(supporting_facts or [], limit=30)
    supporting_findings = unique_texts(supporting_findings or [], limit=20)
    supporting_persona = unique_texts(supporting_persona or [], limit=20)
    source_artifacts = unique_texts(source_artifacts or [], limit=10)
    return {
        "laneCandidateId": "",
        "laneType": lane_type,
        "label": label,
        "sourceMode": SOURCE_MODE,
        "needsHumanReview": True,
        "supportingEvidenceRefs": supporting_evidence,
        "supportingFactRefs": supporting_facts,
        "supportingFindingRefs": supporting_findings,
        "supportingPersonaRefs": supporting_persona,
        "sourceArtifacts": source_artifacts,
        "proofPowerMix": mix,
        "tfIdfTerms": terms,
        "sampleStats": stats,
        "relationToExistingLane": "new",
        "nearestExistingLane": None,
        "dataBoundary": data_boundary(mix),
        "contaminationFlags": [],
        "confidence": confidence_for(mix, stats),
        "reviewStatus": REVIEW_STATUS,
    }


def candidate_from_finding(
    finding: dict[str, Any],
    *,
    lane_type: str,
    label: str,
    terms: list[str],
    source_artifact: str,
) -> dict[str, Any]:
    mix = proof_mix(finding.get("proofPowerMix"))
    stats = stats_from_finding(finding, lane_type)
    return candidate_base(
        lane_type=lane_type,
        label=label,
        terms=terms,
        mix=mix,
        stats=stats,
        supporting_evidence=[as_text(v) for v in as_list(finding.get("supportingEvidenceRefs"))],
        supporting_facts=[as_text(v) for v in as_list(finding.get("supportingFactRefs"))],
        supporting_findings=[as_text(finding.get("findingId"))],
        source_artifacts=[source_artifact],
    )


def build_finding_candidates(insight_findings: dict[str, Any], old_terms: list[str]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for finding in as_list(insight_findings.get("demandConcentrations")):
        row = as_dict(finding)
        terms = text_terms_from_finding(row, old_terms)
        if not terms:
            continue
        lane_type = direct_demand_lane_type(terms)
        candidates.append(
            candidate_from_finding(
                row,
                lane_type=lane_type,
                label=demand_label(terms),
                terms=terms,
                source_artifact="insight/insight_findings.json#demandConcentrations",
            )
        )
    barrier_rows = as_list(insight_findings.get("purchaseBarriers")) + as_list(insight_findings.get("negativeExpressionFindings"))
    for finding in barrier_rows:
        row = as_dict(finding)
        terms = text_terms_from_finding(row, old_terms)
        if not terms:
            continue
        term = as_text(row.get("barrierTerm")) or as_text(row.get("negativeTerm")) or terms[0]
        if contains_any(term, old_terms):
            continue
        candidates.append(
            candidate_from_finding(
                row,
                lane_type="problemLane",
                label=problem_label(term),
                terms=terms,
                source_artifact="insight/insight_findings.json#purchaseBarriers",
            )
        )
    for finding in as_list(insight_findings.get("keywordDemandSignals")):
        row = as_dict(finding)
        keyword = as_text(row.get("keyword"))
        if not keyword or contains_any(keyword, old_terms):
            continue
        terms = clean_terms([keyword, *as_list(row.get("topTerms"))], old_terms)
        lane_type = keyword_lane_type(keyword)
        candidates.append(
            candidate_from_finding(
                row,
                lane_type=lane_type,
                label=f"关键词代理：{keyword}",
                terms=terms,
                source_artifact="insight/insight_findings.json#keywordDemandSignals",
            )
        )
    return candidates


def build_audience_candidates(audience_groups: dict[str, Any], clean_persona: dict[str, Any], old_terms: list[str]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    groups = [as_dict(group) for group in as_list(audience_groups.get("groups"))]
    if groups:
        for group in groups:
            group_id = as_text(group.get("groupId"))
            label = as_text(group.get("label"))
            if not group_id or not label or contains_any(label, old_terms):
                continue
            terms = clean_terms(
                [
                    label,
                    *as_list(group.get("coreNeeds")),
                    *as_list(group.get("scenes")),
                    *as_list(group.get("purchaseBarriers")),
                    *as_list(group.get("expressionStyle")),
                ],
                old_terms,
            )
            candidates.append(
                candidate_base(
                    lane_type="audienceLane",
                    label=label,
                    terms=terms,
                    mix={"direct": 0, "proxy": 0, "context": 1, "reverse": 0},
                    stats=stats_from_persona_group(group),
                    supporting_persona=[group_id],
                    source_artifacts=["insight/audience_persona_groups.json#groups"],
                )
            )
        scene_seen: set[str] = set()
        for group in groups:
            group_id = as_text(group.get("groupId"))
            for scene in clean_terms(as_list(group.get("scenes")), old_terms, limit=8):
                if scene in scene_seen:
                    continue
                scene_seen.add(scene)
                candidates.append(
                    candidate_base(
                        lane_type="scenarioLane",
                        label=scenario_label(scene),
                        terms=clean_terms([scene, *as_list(group.get("coreNeeds"))], old_terms),
                        mix={"direct": 0, "proxy": 0, "context": 1, "reverse": 0},
                        stats=stats_from_persona_group(group),
                        supporting_persona=[group_id],
                        source_artifacts=["insight/audience_persona_groups.json#groups.scenes"],
                    )
                )
        return candidates

    for segment in as_list(clean_persona.get("segments")):
        row = as_dict(segment)
        segment_id = as_text(row.get("segmentId"))
        terms = clean_terms([*as_list(row.get("coreNeeds")), *as_list(row.get("scenes"))], old_terms)
        if not segment_id or not terms:
            continue
        candidates.append(
            candidate_base(
                lane_type="audienceLane",
                label=f"{terms[0]}相关人群",
                terms=terms,
                mix={"direct": 0, "proxy": 0, "context": 1, "reverse": 0},
                stats={
                    "userCount": int(float(row.get("sampleUserCount") or 0)),
                    "historyNoteCount": len(as_list(row.get("supportingNoteRefs"))),
                    "commentCount": 0,
                    "contentCount": 0,
                    "keywordCount": 0,
                    "productCount": 0,
                    "interactionTotal": 0,
                },
                supporting_persona=[segment_id],
                source_artifacts=["insight/social_persona_segments_clean.json#segments"],
            )
        )
    return candidates


def lane_records(lane_taxonomy: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for group_key in ("audienceLanes", "scenarioLanes", "hairTypeLanes", "problemLanes", "styleLanes", "craftLanes"):
        for lane in as_list(lane_taxonomy.get(group_key)):
            row = as_dict(lane)
            if not row:
                continue
            rows.append(
                {
                    "laneKey": as_text(row.get("laneKey")),
                    "laneType": as_text(row.get("laneType")) or group_key,
                    "label": as_text(row.get("label")),
                    "terms": clean_terms(as_list(row.get("terms")), []),
                }
            )
    return rows


def overlap_score(candidate: dict[str, Any], lane: dict[str, Any]) -> float:
    cand_terms = set(clean_terms([candidate.get("label"), *as_list(candidate.get("tfIdfTerms"))], []))
    lane_terms = set(clean_terms([lane.get("label"), *as_list(lane.get("terms"))], []))
    if not cand_terms or not lane_terms:
        return 0.0
    overlap = 0
    for cand in cand_terms:
        for term in lane_terms:
            if cand == term or cand in term or term in cand:
                overlap += 1
                break
    return overlap / max(1, min(len(cand_terms), len(lane_terms)))


def annotate_relation(candidates: list[dict[str, Any]], lane_taxonomy: dict[str, Any]) -> None:
    lanes = lane_records(lane_taxonomy)
    for candidate in candidates:
        best: tuple[float, dict[str, Any] | None] = (0.0, None)
        for lane in lanes:
            score = overlap_score(candidate, lane)
            if score > best[0]:
                best = (score, lane)
        if best[1] is None or best[0] <= 0:
            candidate["relationToExistingLane"] = "new"
            candidate["nearestExistingLane"] = None
            continue
        relation = "merge" if best[0] >= 0.34 else "rename"
        candidate["relationToExistingLane"] = relation
        candidate["nearestExistingLane"] = {
            "laneKey": best[1].get("laneKey"),
            "laneType": best[1].get("laneType"),
            "label": best[1].get("label"),
            "overlapScore": round(best[0], 4),
        }


def has_trace(candidate: dict[str, Any]) -> bool:
    return bool(
        candidate.get("supportingEvidenceRefs")
        or candidate.get("supportingFactRefs")
        or candidate.get("supportingFindingRefs")
        or candidate.get("supportingPersonaRefs")
    )


def merge_candidate(existing: dict[str, Any], incoming: dict[str, Any]) -> None:
    for key in ("supportingEvidenceRefs", "supportingFactRefs", "supportingFindingRefs", "supportingPersonaRefs", "sourceArtifacts", "tfIdfTerms"):
        existing[key] = unique_texts([*as_list(existing.get(key)), *as_list(incoming.get(key))], limit=40)
    existing["proofPowerMix"] = add_mix(proof_mix(existing.get("proofPowerMix")), proof_mix(incoming.get("proofPowerMix")))
    existing["sampleStats"] = add_stats(as_dict(existing.get("sampleStats")), as_dict(incoming.get("sampleStats")))
    existing["dataBoundary"] = data_boundary(existing["proofPowerMix"])
    existing["confidence"] = max(float(existing.get("confidence") or 0), confidence_for(existing["proofPowerMix"], existing["sampleStats"]))


def dedupe_candidates(candidates: list[dict[str, Any]], old_terms: list[str]) -> tuple[list[dict[str, Any]], int]:
    dropped_contaminated = 0
    merged: dict[str, dict[str, Any]] = {}
    for candidate in candidates:
        payload = json.dumps(candidate, ensure_ascii=False)
        if "demandStrength" in payload or contains_any(payload, old_terms):
            dropped_contaminated += 1
            continue
        if not has_trace(candidate):
            continue
        key = f"{candidate.get('laneType')}::{slugify(as_text(candidate.get('label')))}"
        if key in merged:
            merge_candidate(merged[key], candidate)
        else:
            merged[key] = candidate
    out = list(merged.values())
    for idx, candidate in enumerate(out, start=1):
        candidate["laneCandidateId"] = f"emergent_lane_{idx:03d}"
    return out, dropped_contaminated


def build_quality(candidates: list[dict[str, Any]], old_terms: list[str], dropped_contaminated: int) -> dict[str, Any]:
    count = len(candidates)
    trace_count = sum(1 for candidate in candidates if has_trace(candidate))
    direct_count = sum(1 for candidate in candidates if proof_mix(candidate.get("proofPowerMix")).get("direct", 0) > 0)
    proxy_only_count = sum(1 for candidate in candidates if candidate.get("dataBoundary") == "proxy_only")
    human_review_count = sum(1 for candidate in candidates if candidate.get("needsHumanReview") is True)
    no_trace_count = count - trace_count
    old_leakage = count_occurrences(candidates, old_terms)
    return {
        "emergentLaneCandidateCount": count,
        "emergentLaneTraceCoverageRate": round(trace_count / count, 4) if count else 0.0,
        "candidateEvidenceGroundingRate": round(trace_count / count, 4) if count else 0.0,
        "directSupportedEmergentLaneRate": round(direct_count / count, 4) if count else 0.0,
        "proxyOnlyEmergentLaneCount": proxy_only_count,
        "emergentLaneHumanReviewRequiredRate": round(human_review_count / count, 4) if count else 0.0,
        "candidateWithoutEvidenceCount": no_trace_count,
        "oldCategoryLaneLeakageCount": old_leakage,
        "dataDrivenLanePromotionRate": 0.0,
        "droppedContaminatedCandidateCount": dropped_contaminated,
        "dataGaps": [] if count else ["no_emergent_lane_candidates_from_available_inputs"],
    }


def build_merge_suggestions(candidates: list[dict[str, Any]], input_refs: dict[str, str]) -> dict[str, Any]:
    suggestions = []
    for candidate in candidates:
        if candidate.get("relationToExistingLane") not in {"merge", "rename"}:
            continue
        suggestions.append(
            {
                "laneCandidateId": candidate.get("laneCandidateId"),
                "laneType": candidate.get("laneType"),
                "candidateLabel": candidate.get("label"),
                "relationToExistingLane": candidate.get("relationToExistingLane"),
                "nearestExistingLane": candidate.get("nearestExistingLane"),
                "suggestedAction": "人工审核后合并到稳定 lane taxonomy 或保留为数据驱动候选",
                "reviewStatus": REVIEW_STATUS,
            }
        )
    return {
        "schemaVersion": SCHEMA_VERSION,
        "createdAt": now_iso(),
        "sourceMode": SOURCE_MODE,
        "inputRefs": input_refs,
        "mergeSuggestions": suggestions,
        "quality": {
            "mergeSuggestionCount": len(suggestions),
            "humanReviewRequiredRate": 1.0 if suggestions else 0.0,
        },
    }


def render_review_report(doc: dict[str, Any], merge_doc: dict[str, Any]) -> str:
    quality = as_dict(doc.get("quality"))
    lines = [
        "# Emergent Lane Review Report",
        "",
        "本报告只展示数据驱动的候选赛道，不会自动覆盖稳定 lane taxonomy。",
        "",
        "## Quality",
        "",
        f"- 候选数：{quality.get('emergentLaneCandidateCount', 0)}",
        f"- Trace 覆盖：{quality.get('emergentLaneTraceCoverageRate', 0)}",
        f"- Direct 支撑比例：{quality.get('directSupportedEmergentLaneRate', 0)}",
        f"- Proxy-only 候选数：{quality.get('proxyOnlyEmergentLaneCount', 0)}",
        f"- 人工审核要求比例：{quality.get('emergentLaneHumanReviewRequiredRate', 0)}",
        f"- 旧类目词泄露：{quality.get('oldCategoryLaneLeakageCount', 0)}",
        "",
        "## Candidates",
        "",
        "| ID | Type | Label | Boundary | Relation | Confidence |",
        "|---|---|---|---|---|---|",
    ]
    for candidate in as_list(doc.get("emergentLaneCandidates")):
        lines.append(
            "| {id} | {lane_type} | {label} | {boundary} | {relation} | {confidence} |".format(
                id=candidate.get("laneCandidateId"),
                lane_type=candidate.get("laneType"),
                label=candidate.get("label"),
                boundary=candidate.get("dataBoundary"),
                relation=candidate.get("relationToExistingLane"),
                confidence=candidate.get("confidence"),
            )
        )
    lines.extend(["", "## Merge Suggestions", ""])
    for suggestion in as_list(merge_doc.get("mergeSuggestions"))[:20]:
        nearest = as_dict(suggestion.get("nearestExistingLane"))
        lines.append(
            f"- `{suggestion.get('laneCandidateId')}` {suggestion.get('candidateLabel')} → {nearest.get('label', '未匹配')}"
        )
    if not as_list(merge_doc.get("mergeSuggestions")):
        lines.append("- 无，需要人工判断是否新增。")
    return "\n".join(lines) + "\n"


def render_gap_report(doc: dict[str, Any]) -> str:
    quality = as_dict(doc.get("quality"))
    gaps = as_list(quality.get("dataGaps"))
    lines = [
        "# Lane Taxonomy Gap Report",
        "",
        "## Current Gaps",
        "",
    ]
    if gaps:
        for gap in gaps:
            lines.append(f"- {gap}")
    else:
        lines.append("- 暂未发现阻塞性缺口；所有候选仍需人工审核后才能合并。")
    lines.extend(
        [
            "",
            "## Boundary",
            "",
            "- context-only 或 proxy-only lane 不能单独证明需求成立。",
            "- 通过人工审核前，不允许写回稳定 lane taxonomy。",
            "- 后续机会生成仍需重新校验 direct evidence、反向证据、货架承接和动作可验证性。",
        ]
    )
    return "\n".join(lines) + "\n"


def build_doc(artifact_root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    category_profile = load_json(artifact_root / INPUT_REFS["categoryProfileRef"])
    lane_taxonomy = load_json(artifact_root / INPUT_REFS["laneTaxonomyRef"])
    insight_findings = load_json(artifact_root / INPUT_REFS["insightFindingsRef"])
    clean_persona = load_json(artifact_root / INPUT_REFS["socialPersonaSegmentsCleanRef"])
    audience_groups = load_json(artifact_root / INPUT_REFS["audiencePersonaGroupsRef"])
    old_terms = old_terms_from_profile(category_profile)
    category = as_dict(category_profile.get("category"))

    candidates = []
    candidates.extend(build_finding_candidates(insight_findings, old_terms))
    candidates.extend(build_audience_candidates(audience_groups, clean_persona, old_terms))
    candidates, dropped = dedupe_candidates(candidates, old_terms)
    annotate_relation(candidates, lane_taxonomy)
    quality = build_quality(candidates, old_terms, dropped)
    input_refs = dict(INPUT_REFS)

    doc = {
        "schemaVersion": SCHEMA_VERSION,
        "taskId": artifact_root.name,
        "skillName": "opportunity-vector-optimizer",
        "artifactType": "emergent_lane_candidates",
        "createdAt": now_iso(),
        "sourceMode": SOURCE_MODE,
        "category": {
            "categoryName": category.get("categoryName", ""),
            "categoryId": category.get("categoryId", ""),
            "industryName": category.get("industryName", ""),
            "industryId": category.get("industryId", ""),
        },
        "inputRefs": input_refs,
        "generationPolicy": {
            "method": "deterministic_findings_and_persona_grouping",
            "promotionPolicy": "review_only; never writes lane_taxonomy_resolved.json",
            "personaBoundary": "audience and scenario context only",
            "keywordBoundary": "proxy trend only",
        },
        "emergentLaneCandidates": candidates,
        "quality": quality,
    }
    merge_doc = build_merge_suggestions(candidates, input_refs)
    upstreams = [artifact_root / rel for rel in INPUT_REFS.values()]
    with_lineage(doc, upstreams, artifact_root=artifact_root)
    with_lineage(merge_doc, upstreams, artifact_root=artifact_root)
    return doc, merge_doc


def build(artifact_root: Path) -> tuple[Path, Path, Path, Path]:
    doc, merge_doc = build_doc(artifact_root)
    candidates_path = artifact_root / "strategy/emergent_lane_candidates.json"
    review_path = artifact_root / "strategy/emergent_lane_review_report.md"
    merge_path = artifact_root / "strategy/lane_taxonomy_merge_suggestions.json"
    gap_path = artifact_root / "strategy/lane_taxonomy_gap_report.md"
    write_json(candidates_path, doc)
    write_json(merge_path, merge_doc)
    write_text(review_path, render_review_report(doc, merge_doc))
    write_text(gap_path, render_gap_report(doc))
    return candidates_path, review_path, merge_path, gap_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build data-driven emergent lane candidates for human review.")
    parser.add_argument("--artifact-root", required=True, help="Opportunity task artifact root.")
    args = parser.parse_args(argv)
    paths = build(Path(args.artifact_root))
    for path in paths:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
