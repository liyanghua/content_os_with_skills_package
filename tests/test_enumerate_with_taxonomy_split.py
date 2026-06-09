"""P7-A — enumerate + preserve_taxonomy_split + secondary anchor → multi-card.

When enumerate mode is combined with preserve_taxonomy_split fallbackMode and
a secondary demand anchor mutation, the pipeline must produce ≥2 opportunity
cards with distinct linkedInsightThreadIds sourced from different demand signals.

This test mirrors case-H2 smoke fixture: g1 inputs + enumerate policy +
preserve_taxonomy_split + secondary anchor ds_005 injection.

Invariants:
- candidate_opportunity_cards count >= 2
- each card has distinct opportunityId
- each card's linkedInsightThreadIds sourced from different demand signals
- business_brief.oneLineConclusions list length >= 2
- reasoning_canvas opportunityChains >= 2
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TENANT_H2 = Path("/tmp/p7_h2_work")


def test_enumerate_with_split_produces_multi_cards() -> None:
    if not TENANT_H2.exists():
        pytest.skip(f"tenant_h2 fixture not built: {TENANT_H2}")
    
    candidate_cards_path = TENANT_H2 / "insight/candidate_opportunity_cards.json"
    if not candidate_cards_path.exists():
        pytest.skip(f"candidate_opportunity_cards.json missing: {candidate_cards_path}")
    
    candidate_cards = json.loads(candidate_cards_path.read_text(encoding="utf-8"))
    cards = candidate_cards.get("candidateOpportunityCards") or []
    assert len(cards) >= 2, f"expected >=2 candidate cards with enumerate+split, got {len(cards)}"
    
    card_oids = [c.get("opportunityId") for c in cards]
    assert len(card_oids) == len(set(card_oids)), f"opportunityId collision: {card_oids}"


def test_enumerate_with_split_per_card_distinct_demand() -> None:
    if not TENANT_H2.exists():
        pytest.skip(f"tenant_h2 fixture not built: {TENANT_H2}")
    
    candidate_cards_path = TENANT_H2 / "insight/candidate_opportunity_cards.json"
    insight_report_path = TENANT_H2 / "insight/insight_report.json"
    
    if not candidate_cards_path.exists() or not insight_report_path.exists():
        pytest.skip(f"missing required artifacts in {TENANT_H2}")
    
    candidate_cards = json.loads(candidate_cards_path.read_text(encoding="utf-8"))
    insight_report = json.loads(insight_report_path.read_text(encoding="utf-8"))
    
    cards = candidate_cards.get("candidateOpportunityCards") or []
    threads = insight_report.get("insightThreads") or []
    
    if len(cards) < 2:
        pytest.skip(f"only {len(cards)} cards, cannot verify per-card demand isolation")
    
    thread_map = {t.get("threadId"): t for t in threads}
    
    card_demands = []
    for card in cards:
        linked_threads = card.get("linkedInsightThreadIds") or []
        demand_set = set()
        for tid in linked_threads:
            thread = thread_map.get(tid)
            if thread:
                demand_set.update(thread.get("linkedDemandSignalIds") or [])
        card_demands.append(demand_set)
    
    # Each card should have at least one demand
    for i, demands in enumerate(card_demands):
        assert demands, f"card {i} has no linked demand signals"
    
    # Cards should have distinct primary demands (not fully overlapping)
    for i in range(len(card_demands)):
        for j in range(i + 1, len(card_demands)):
            assert card_demands[i] != card_demands[j], (
                f"cards {i} and {j} have identical demand sets: {card_demands[i]}"
            )


def test_enumerate_with_split_business_brief_multi_conclusions() -> None:
    if not TENANT_H2.exists():
        pytest.skip(f"tenant_h2 fixture not built: {TENANT_H2}")
    
    brief_path = TENANT_H2 / "opportunity/business_brief.json"
    if not brief_path.exists():
        pytest.skip(f"business_brief.json missing: {brief_path}")
    
    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    conclusions = brief.get("oneLineConclusions") or []
    assert len(conclusions) >= 2, (
        f"expected >=2 oneLineConclusions with multi-card, got {len(conclusions)}"
    )


def test_enumerate_with_split_canvas_multi_chains() -> None:
    if not TENANT_H2.exists():
        pytest.skip(f"tenant_h2 fixture not built: {TENANT_H2}")
    
    canvas_path = TENANT_H2 / "opportunity/reasoning_card_report.json"
    if not canvas_path.exists():
        pytest.skip(f"reasoning_card_report.json missing: {canvas_path}")
    
    canvas = json.loads(canvas_path.read_text(encoding="utf-8"))
    chains = canvas.get("opportunityChains") or []
    assert len(chains) >= 2, (
        f"expected >=2 opportunityChains with multi-card, got {len(chains)}"
    )
    
    chain_oids = [ch.get("opportunityId") for ch in chains]
    assert len(chain_oids) == len(set(chain_oids)), (
        f"opportunityId collision in chains: {chain_oids}"
    )