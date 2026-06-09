"""P3-4 — score_gate_result.rankedOpportunityCards[*].rank must be 1..N consecutive.

When score_gate outputs N ranked cards, their rank field must be [1, 2, ..., N]
without gaps or duplicates. This ensures downstream can index by rank-1 safely.

Invariant tested across g1 (N=1) and tenant_d (N=3).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/score_gate_result.json"
TENANT_D = Path("/tmp/cross_tenant_smoke/tenant_d_multi_opportunity/opportunity/score_gate_result.json")


FIXTURES = [
    ("g1", G1),
    ("tenant_d", TENANT_D),
]


def test_rank_continuity() -> None:
    for name, fixture_path in FIXTURES:
        if not fixture_path.exists():
            continue
        
        doc = json.loads(fixture_path.read_text(encoding="utf-8"))
        ranked = doc.get("rankedOpportunityCards") or []
        
        assert len(ranked) > 0, f"{name}: rankedOpportunityCards must not be empty"
        
        observed_ranks = [card.get("rank") for card in ranked]
        expected_ranks = list(range(1, len(ranked) + 1))
        
        assert observed_ranks == expected_ranks, (
            f"{name}: rank sequence broken: expected {expected_ranks}, got {observed_ranks}"
        )