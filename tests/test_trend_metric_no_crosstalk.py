"""B3.2 — trend / metric must not bleed into demand / shelf dimensions.

Invariant:
  fiveDimensionTrace.demand.signalIds  ∩ trend.signalIds  = ∅
  fiveDimensionTrace.shelf.signalIds   ∩ trend.signalIds  = ∅
  fiveDimensionTrace.shelf.evidenceIds ∩ trend.evidenceIds = ∅

  metric.sourceMetricRefs  ⊂ {refs to metrics/metric_matrix.json or candidate
                              card metricSupport}
  metric.sourceMetricRefs  ∩ shelf.signalIds  = ∅
  metric.dimensionFactRefs ⊂ refs into opportunity_evaluation_matrix.json

If a trend signal id appears under demand or shelf the trace is contaminated;
any such crosstalk indicates the builder lost dimension provenance.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
BP = G1 / "blueprints/execution_blueprint.json"


def _traces():
    if not BP.exists():
        pytest.skip("g1 blueprint not present")
    bp = json.loads(BP.read_text(encoding="utf-8"))
    out = []
    for b in bp.get("blueprints") or []:
        fdt = (b.get("sourceTrace") or {}).get("fiveDimensionTrace")
        if fdt:
            out.append((b.get("blueprintId"), fdt))
    return out


def test_trend_does_not_bleed_into_demand_or_shelf():
    for bid, fdt in _traces():
        trend_sigs = set((fdt.get("trend") or {}).get("signalIds") or [])
        demand_sigs = set((fdt.get("demand") or {}).get("signalIds") or [])
        shelf_sigs = set((fdt.get("shelf") or {}).get("signalIds") or [])
        assert trend_sigs.isdisjoint(demand_sigs), f"{bid} trend signals leaked into demand"
        assert trend_sigs.isdisjoint(shelf_sigs), f"{bid} trend signals leaked into shelf"

        trend_ev = set((fdt.get("trend") or {}).get("evidenceIds") or [])
        shelf_ev = set((fdt.get("shelf") or {}).get("evidenceIds") or [])
        assert trend_ev.isdisjoint(shelf_ev), f"{bid} trend evidence leaked into shelf"


def test_metric_refs_are_not_signal_ids():
    for bid, fdt in _traces():
        metric_refs = (fdt.get("metric") or {}).get("sourceMetricRefs") or []
        shelf_sigs = set((fdt.get("shelf") or {}).get("signalIds") or [])
        for r in metric_refs:
            assert isinstance(r, str), f"{bid} metric.sourceMetricRefs entry not str"
            assert r not in shelf_sigs, f"{bid} metric ref {r} collides with shelf signalIds"


def test_metric_dimension_facts_point_at_evaluation_matrix():
    for bid, fdt in _traces():
        for ref in (fdt.get("metric") or {}).get("dimensionFactRefs") or []:
            assert "opportunity_evaluation_matrix" in ref, (
                f"{bid} metric dimensionFactRef does not target evaluation matrix: {ref}"
            )