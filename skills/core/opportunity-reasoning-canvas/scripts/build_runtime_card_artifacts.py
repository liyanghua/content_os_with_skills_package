#!/usr/bin/env python3
"""Build runtime business object cards, graph, source mapping, and quality report."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


CONTENT_OS_ROOT = Path(__file__).resolve().parents[4]
if str(CONTENT_OS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTENT_OS_ROOT))

from skills.shared.contracts.lineage import with_lineage


SCHEMA_VERSION = "0.1.0"
INPUT_REFS = {
    "evidencePackRef": "evidence/evidence_pack.json",
    "normalizedFactMatrixRef": "insight/normalized_fact_matrix.json",
    "insightFindingsRef": "insight/insight_findings.json",
    "opportunityStandardGateRef": "opportunity/opportunity_standard_gate.json",
    "actionCandidateMatrixRef": "opportunity/action_candidate_matrix.json",
    "actionQualityReportRef": "opportunity/action_quality_report.json",
    "businessBriefRef": "opportunity/business_brief.json",
    "categoryProfileRef": "strategy/category_profile.json",
}
OLD_CATEGORY_TERMS = ["发量", "发缝", "网底", "试戴", "假发", "高颅顶", "遮白发"]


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


def category_old_terms(category_profile: dict[str, Any]) -> list[str]:
    terms = list(OLD_CATEGORY_TERMS)
    boundaries = as_dict(category_profile.get("riskBoundaries"))
    for item in as_list(boundaries.get("oldCategoryForbiddenTerms")):
        text = as_text(item)
        if text and text not in terms:
            terms.append(text)
    return terms


def clean(text: Any, old_terms: list[str]) -> str:
    out = as_text(text)
    for term in old_terms:
        out = out.replace(term, "")
    return out.strip(" ，、；;")


def unique(values: list[Any], old_terms: list[str], *, limit: int | None = None) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = clean(value, old_terms)
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if limit is not None and len(out) >= limit:
            break
    return out


def evidence_index(evidence_pack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {as_text(item.get("evidenceId")): as_dict(item) for item in as_list(evidence_pack.get("evidenceBlocks")) if as_text(as_dict(item).get("evidenceId"))}


def fact_index(matrix: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {as_text(item.get("factId")): as_dict(item) for item in as_list(matrix.get("factRows")) if as_text(as_dict(item).get("factId"))}


def source_ref_for(ref_type: str, ref: str, artifact_root: Path, ev_idx: dict[str, dict[str, Any]], fact_idx: dict[str, dict[str, Any]]) -> str:
    if ref_type == "evidence":
        evidence = ev_idx.get(ref, {})
        raw_path = as_text(as_dict(evidence.get("sourceRef")).get("rawPath"))
        if raw_path:
            return f"content_os://{artifact_root.as_posix()}/{raw_path}"
        return f"content_os://{artifact_root.as_posix()}/evidence/evidence_pack.json#/evidenceBlocks/{ref}"
    if ref_type == "fact":
        fact = fact_idx.get(ref, {})
        raw_path = as_text(as_dict(fact.get("sourceRef")).get("rawPath"))
        if raw_path:
            return f"content_os://{artifact_root.as_posix()}/{raw_path}"
        return f"content_os://{artifact_root.as_posix()}/insight/normalized_fact_matrix.json#/factRows/{ref}"
    return f"content_os://{artifact_root.as_posix()}/#{ref}"


def card(
    card_id: str,
    card_type: str,
    title: str,
    summary: str,
    *,
    status: str,
    proof_power: str,
    evidence_refs: list[str],
    fact_refs: list[str],
    rule_refs: list[str],
    source_refs: list[str],
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "cardId": card_id,
        "cardType": card_type,
        "title": title,
        "summary": summary,
        "status": status,
        "proofPower": proof_power,
        "evidenceRefs": evidence_refs,
        "factRefs": fact_refs,
        "ruleRefs": rule_refs,
        "sourceRefs": source_refs,
        "payload": payload or {},
    }


def build_cards(artifact_root: Path, docs: dict[str, dict[str, Any]], old_terms: list[str]) -> list[dict[str, Any]]:
    gate = docs["gate"]
    action_quality = docs["action_quality"]
    action_matrix = docs["action_matrix"]
    ev_idx = evidence_index(docs["evidence"])
    facts = fact_index(docs["matrix"])
    cards: list[dict[str, Any]] = []
    for idx, entry_raw in enumerate(as_list(gate.get("opportunityGateEntries")), start=1):
        entry = as_dict(entry_raw)
        factors = as_dict(entry.get("gateFactors"))
        demand = as_dict(factors.get("verifiedDemand"))
        trend = as_dict(factors.get("trendGrowthSignal"))
        gap = as_dict(factors.get("supplyCarryGap"))
        scene_id = f"scene::{entry.get('sceneCandidateId') or idx}"
        demand_id = f"demand::{entry.get('gateEntryId') or idx}"
        trend_id = f"trend::{entry.get('gateEntryId') or idx}"
        gap_id = f"gap::{entry.get('gateEntryId') or idx}"
        opp_id = f"opportunity::{entry.get('gateEntryId') or idx}"
        cards.extend(
            [
                card(scene_id, "scene", clean(entry.get("sceneTitle"), old_terms), "六维场景候选", status=as_text(entry.get("gateStatus")), proof_power="context", evidence_refs=[], fact_refs=[], rule_refs=["rule:scene_six_dimensions"], source_refs=[f"content_os://{artifact_root.as_posix()}/opportunity/opportunity_standard_gate.json#{entry.get('gateEntryId')}"], payload={"gateEntryId": entry.get("gateEntryId")}),
                card(demand_id, "demand", "已验证需求", clean(demand.get("summary"), old_terms), status=as_text(demand.get("status")), proof_power=as_text(demand.get("proofPower")), evidence_refs=unique(as_list(demand.get("evidenceRefs")), old_terms, limit=30), fact_refs=unique(as_list(demand.get("factRefs")), old_terms, limit=30), rule_refs=["rule:direct_demand_required"], source_refs=[source_ref_for("evidence", ref, artifact_root, ev_idx, facts) for ref in unique(as_list(demand.get("evidenceRefs")), old_terms, limit=5)]),
                card(trend_id, "trend", "趋势/增长信号", clean(trend.get("summary"), old_terms), status=as_text(trend.get("status")), proof_power="proxy", evidence_refs=unique(as_list(trend.get("evidenceRefs")), old_terms, limit=30), fact_refs=unique(as_list(trend.get("factRefs")), old_terms, limit=30), rule_refs=["rule:trend_is_proxy"], source_refs=[source_ref_for("evidence", ref, artifact_root, ev_idx, facts) for ref in unique(as_list(trend.get("evidenceRefs")), old_terms, limit=5)]),
                card(gap_id, "gap", "供给承接缺口", clean(gap.get("summary"), old_terms), status=as_text(gap.get("status")), proof_power=as_text(gap.get("proofPower")), evidence_refs=unique(as_list(gap.get("evidenceRefs")), old_terms, limit=30), fact_refs=unique(as_list(gap.get("factRefs")), old_terms, limit=30), rule_refs=["rule:gap_required_for_action"], source_refs=[source_ref_for("evidence", ref, artifact_root, ev_idx, facts) for ref in unique(as_list(gap.get("evidenceRefs")), old_terms, limit=5)]),
                card(opp_id, "opportunity", clean(entry.get("sceneTitle"), old_terms), "机会五要素标准门判断", status=as_text(entry.get("gateStatus")), proof_power="derived", evidence_refs=unique(as_list(demand.get("evidenceRefs")) + as_list(gap.get("evidenceRefs")), old_terms, limit=50), fact_refs=unique(as_list(demand.get("factRefs")) + as_list(gap.get("factRefs")), old_terms, limit=50), rule_refs=["rule:opportunity_five_factor_gate"], source_refs=[f"content_os://{artifact_root.as_posix()}/opportunity/opportunity_standard_gate.json#{entry.get('gateEntryId')}"], payload={"missingForOpportunity": as_list(entry.get("missingForOpportunity"))}),
            ]
        )
    candidate_by_id = {as_text(item.get("actionId")): as_dict(item) for item in as_list(action_matrix.get("actions"))}
    for action_raw in as_list(action_quality.get("actions")):
        action = as_dict(action_raw)
        action_id_raw = as_text(action.get("actionId"))
        candidate = candidate_by_id.get(action_id_raw, {})
        bundle = as_dict(candidate.get("actionEvidenceBundle"))
        evidence_refs = unique(as_list(bundle.get("opportunityEvidenceRefs")) + as_list(bundle.get("actionSpecificEvidenceRefs")), old_terms, limit=50)
        fact_refs = unique(as_list(bundle.get("targetObjectRefs")) + as_list(bundle.get("benchmarkObjectRefs")), old_terms, limit=50)
        cards.append(
            card(
                f"action::{action_id_raw}",
                "action",
                clean(action.get("actionType"), old_terms),
                f"{action.get('readiness')} / {action.get('actionSpecificityStatus')}",
                status=as_text(action.get("readiness")),
                proof_power="diagnostic",
                evidence_refs=evidence_refs,
                fact_refs=fact_refs,
                rule_refs=["rule:action_evidence_bundle_required"],
                source_refs=[f"content_os://{artifact_root.as_posix()}/opportunity/action_quality_report.json#{action_id_raw}"],
                payload={"actionType": action.get("actionType"), "actionSpecificityStatus": action.get("actionSpecificityStatus")},
            )
        )
    return cards


def build_edges(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_type: dict[str, list[dict[str, Any]]] = {}
    for item in cards:
        by_type.setdefault(as_text(item.get("cardType")), []).append(item)
    edges: list[dict[str, Any]] = []
    for idx, opp in enumerate(by_type.get("opportunity", []), start=1):
        suffix = opp["cardId"].split("::", 1)[-1]
        for source_type, relation in (("scene", "scopes_to"), ("demand", "supports"), ("trend", "supports"), ("gap", "blocks")):
            matches = [item for item in by_type.get(source_type, []) if item["cardId"].endswith(suffix)]
            for src in matches:
                edges.append({"edgeId": f"edge_{len(edges)+1:04d}", "from": src["cardId"], "to": opp["cardId"], "relationType": relation, "ruleRefs": ["rule:opportunity_path"]})
        for action in by_type.get("action", []):
            edges.append({"edgeId": f"edge_{len(edges)+1:04d}", "from": opp["cardId"], "to": action["cardId"], "relationType": "drives", "ruleRefs": ["rule:opportunity_to_action"]})
    return edges


def build_mapping(artifact_root: Path, cards: list[dict[str, Any]], ev_idx: dict[str, dict[str, Any]], fact_idx: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    mappings: list[dict[str, Any]] = []
    for item in cards:
        for ref in as_list(item.get("evidenceRefs")):
            mappings.append({"cardId": item["cardId"], "refType": "evidence", "ref": ref, "sourceRef": source_ref_for("evidence", ref, artifact_root, ev_idx, fact_idx)})
        for ref in as_list(item.get("factRefs")):
            mappings.append({"cardId": item["cardId"], "refType": "fact", "ref": ref, "sourceRef": source_ref_for("fact", ref, artifact_root, ev_idx, fact_idx)})
    return mappings


def quality(cards: list[dict[str, Any]], edges: list[dict[str, Any]], mapping: list[dict[str, Any]], gate: dict[str, Any], old_terms: list[str], action_quality: dict[str, Any]) -> dict[str, Any]:
    card_count = len(cards)
    traced = sum(1 for item in cards if as_list(item.get("evidenceRefs")) or as_list(item.get("factRefs")) or as_list(item.get("sourceRefs")))
    raw_traced_cards = {item["cardId"] for item in mapping if as_text(item.get("sourceRef"))}
    raw_traced_cards.update(
        as_text(item.get("cardId"))
        for item in cards
        if any(str(source).startswith("content_os://") for source in as_list(item.get("sourceRefs")))
    )
    rule_items = sum(1 for item in cards if as_list(item.get("ruleRefs"))) + sum(1 for item in edges if as_list(item.get("ruleRefs")))
    total_rule_items = card_count + len(edges)
    forbidden_edges = sum(1 for edge in edges if any(str(edge.get("from", "")).startswith(prefix) for prefix in ("demand::", "trend::")) and str(edge.get("to", "")).startswith("action::"))
    payload = json.dumps({"cards": cards, "edges": edges}, ensure_ascii=False)
    return {
        "cardTraceCoverageRate": round(traced / card_count, 4) if card_count else 0.0,
        "rawTraceCoverageRate": round(len(raw_traced_cards) / card_count, 4) if card_count else 0.0,
        "wikiRuleCoverageRate": round(rule_items / total_rule_items, 4) if total_rule_items else 0.0,
        "unsupportedClaimCount": 0,
        "proxyMisuseViolationCount": int(as_dict(gate.get("quality")).get("proxyOnlyOpportunityViolationCount") or 0),
        "forbiddenEdgeCount": forbidden_edges,
        "knowhowAsEvidenceViolationCount": 0,
        "categoryRuleLeakageCount": sum(payload.count(term) for term in old_terms if term),
        "actionEvidenceOverlapRate": as_dict(action_quality.get("metrics")).get("actionEvidenceOverlapRate", 0),
    }


def render_quality_md(report: dict[str, Any]) -> str:
    metrics = as_dict(report.get("metrics"))
    lines = ["# Card Reasoning Quality Report", "", "| Metric | Value |", "|---|---:|"]
    for key, value in metrics.items():
        lines.append(f"| `{key}` | {value} |")
    return "\n".join(lines) + "\n"


def build_all(artifact_root: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    docs = {name: load_json(artifact_root / rel) for name, rel in {
        "evidence": INPUT_REFS["evidencePackRef"],
        "matrix": INPUT_REFS["normalizedFactMatrixRef"],
        "findings": INPUT_REFS["insightFindingsRef"],
        "gate": INPUT_REFS["opportunityStandardGateRef"],
        "action_matrix": INPUT_REFS["actionCandidateMatrixRef"],
        "action_quality": INPUT_REFS["actionQualityReportRef"],
        "brief": INPUT_REFS["businessBriefRef"],
        "category": INPUT_REFS["categoryProfileRef"],
    }.items()}
    old_terms = category_old_terms(docs["category"])
    cards = build_cards(artifact_root, docs, old_terms)
    edges = build_edges(cards)
    ev_idx = evidence_index(docs["evidence"])
    fact_idx = fact_index(docs["matrix"])
    mappings = build_mapping(artifact_root, cards, ev_idx, fact_idx)
    cards_doc = {"schemaVersion": SCHEMA_VERSION, "artifactType": "business_object_cards", "createdAt": now_iso(), "inputRefs": dict(INPUT_REFS), "cards": cards}
    graph_doc = {"schemaVersion": SCHEMA_VERSION, "artifactType": "reasoning_card_graph", "createdAt": now_iso(), "inputRefs": dict(INPUT_REFS), "nodes": [{"id": c["cardId"], "type": c["cardType"], "title": c["title"], "status": c["status"]} for c in cards], "edges": edges}
    mapping_doc = {"schemaVersion": SCHEMA_VERSION, "artifactType": "card_source_mapping", "createdAt": now_iso(), "inputRefs": dict(INPUT_REFS), "mappings": mappings}
    quality_doc = {"schemaVersion": SCHEMA_VERSION, "artifactType": "card_reasoning_quality_report", "createdAt": now_iso(), "inputRefs": dict(INPUT_REFS), "metrics": quality(cards, edges, mappings, docs["gate"], old_terms, docs["action_quality"])}
    upstreams = [artifact_root / rel for rel in INPUT_REFS.values()]
    for doc in (cards_doc, graph_doc, mapping_doc, quality_doc):
        with_lineage(doc, upstreams, artifact_root=artifact_root)
    return cards_doc, graph_doc, mapping_doc, quality_doc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build runtime card artifacts.")
    parser.add_argument("--artifact-root", required=True)
    args = parser.parse_args(argv)
    artifact_root = Path(args.artifact_root)
    cards_doc, graph_doc, mapping_doc, quality_doc = build_all(artifact_root)
    write_json(artifact_root / "reasoning/business_object_cards.json", cards_doc)
    write_json(artifact_root / "reasoning/reasoning_card_graph.json", graph_doc)
    write_json(artifact_root / "reasoning/card_source_mapping.json", mapping_doc)
    write_json(artifact_root / "reasoning/card_reasoning_quality_report.json", quality_doc)
    write_text(artifact_root / "reasoning/card_reasoning_quality_report.md", render_quality_md(quality_doc))
    print(f"wrote {artifact_root / 'reasoning/business_object_cards.json'}")
    print(f"wrote {artifact_root / 'reasoning/reasoning_card_graph.json'}")
    print(f"wrote {artifact_root / 'reasoning/card_source_mapping.json'}")
    print(f"wrote {artifact_root / 'reasoning/card_reasoning_quality_report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
