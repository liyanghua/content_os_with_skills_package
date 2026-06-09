"""B3.1 — five-dimension trace must be complete and have valid qualityStatus.

Contract invariants tied to the P2-A1 protocol:
  blueprint.sourceTrace.fiveDimensionTrace must surface all five dimension
  keys (demand/trend/visual/metric/shelf) and every dimension must report a
  qualityStatus from the supported|partial|missing tri-state. Anything else
  is a protocol violation, not a baseline drift.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
BP = G1 / "blueprints/execution_blueprint.json"

DIMS = ("demand", "trend", "visual", "metric", "shelf")
QUALITY = {"supported", "partial", "missing"}


def _five_dim_traces():
    if not BP.exists():
        pytest.skip("g1 blueprint not present")
    bp = json.loads(BP.read_text(encoding="utf-8"))
    out = []
    for b in bp.get("blueprints") or []:
        st = b.get("sourceTrace") or {}
        fdt = st.get("fiveDimensionTrace")
        if fdt is not None:
            out.append((b.get("blueprintId"), fdt))
    return out


def test_five_dimensions_present():
    traces = _five_dim_traces()
    assert traces, "no fiveDimensionTrace produced by builder"
    for bid, fdt in traces:
        missing = set(DIMS) - set(fdt.keys())
        assert not missing, f"{bid} missing dimensions: {sorted(missing)}"


def test_quality_status_tri_valued():
    for bid, fdt in _five_dim_traces():
        for d in DIMS:
            qs = (fdt.get(d) or {}).get("qualityStatus")
            assert qs in QUALITY, f"{bid}.{d}.qualityStatus invalid: {qs!r}"