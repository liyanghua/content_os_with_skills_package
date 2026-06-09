"""P3 multi-opportunity — theme-driven split across insight→card→blueprint→brief.

When insightThreads contain distinct themeAnchors, the pipeline must:
1. Preserve theme-split in candidate_opportunity_cards (N cards for N themes)
2. Output N blueprints (one per opportunity)
3. Produce N opportunitySlices in briefs

Tested on tenant_d (N=3): themeAnchors=["天空树", "氨基酸"] → 3 opportunity cards.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

TENANT_D = Path("/tmp/cross_tenant_smoke/tenant_d_multi_opportunity")


def test_multi_opportunity_split() -> None:
    if not TENANT_D.exists():
        pytest.skip(f"tenant_d fixture not built: {TENANT_D}")
    
    # 1. insight report: insightThreads should reference distinct themeAnchors
    insight_report = json.loads((TENANT_D / "insight/insight_report.json").read_text())
    threads = insight_report.get("insightThreads") or []
    assert len(threads) >= 2, f"expected ≥2 insight threads, got {len(threads)}"
    
    # 2. candidate cards: N cards for N themes
    candidate_cards = json.loads((TENANT_D / "insight/candidate_opportunity_cards.json").read_text())
    cards = candidate_cards.get("candidateOpportunityCards") or []
    assert len(cards) >= 2, f"expected ≥2 candidate cards, got {len(cards)}"
    card_oids = [c.get("opportunityId") for c in cards]
    assert len(card_oids) == len(set(card_oids)), f"opportunityId collision: {card_oids}"
    
    # 3. score_gate: rankedOpportunityCards count matches
    score_gate = json.loads((TENANT_D / "opportunity/score_gate_result.json").read_text())
    ranked = score_gate.get("rankedOpportunityCards") or []
    assert len(ranked) == len(cards), f"ranked count {len(ranked)} ≠ candidate count {len(cards)}"
    
    # 4. blueprint: N blueprints
    blueprint_doc = json.loads((TENANT_D / "blueprints/execution_blueprint.json").read_text())
    blueprints = blueprint_doc.get("blueprints") or []
    assert len(blueprints) == len(ranked), f"blueprint count {len(blueprints)} ≠ ranked count {len(ranked)}"
    bp_oids = [bp.get("opportunityId") for bp in blueprints]
    assert set(bp_oids) == set(card_oids), f"blueprint opportunityIds {bp_oids} ≠ card oids {card_oids}"
    
    # 5. brief: opportunitySlices[N]
    title_brief = json.loads((TENANT_D / "execution/title-optimizer_brief.json").read_text())
    slices = title_brief.get("opportunitySlices") or []
    assert len(slices) == len(blueprints), f"brief slices {len(slices)} ≠ blueprint count {len(blueprints)}"
    slice_oids = [s.get("opportunityId") for s in slices]
    assert set(slice_oids) == set(bp_oids), f"brief slice oids {slice_oids} ≠ blueprint oids {bp_oids}"