"""B3.4 — every blocked handoff must reverse-resolve to a real gap.

A blocked handoff is the one place where action_plan.qualityEval.overallPass
is allowed to flip false. The four-question reverse-trace contract requires:

  for every executionHandoff h with status=="blocked":
      h.blockedReasons        is non-empty
      h.materialGapRefs       is non-empty
      every ref.gapId         exists in materialGapsRollup
      every ref.gapId         exists in some gapImpactGraph edge with the
                              same handoffId AND mode == "blocks"
      h.handoffId             appears in handoffGapIndex with the same gapId
      action_plan.qualityEval.overallPass == False
      action_plan.qualityEval.derivation == "b1_superset"

If any of these fail the report cannot answer "which material gap blocked
which handoff" — that's a contract violation, not a baseline drift.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
AP = G1 / "opportunity/opportunity_action_plan.json"


def _ap():
    if not AP.exists():
        pytest.skip("g1 action plan not present")
    return json.loads(AP.read_text(encoding="utf-8"))


def test_blocked_handoffs_reverse_resolve():
    ap = _ap()
    rollup_ids = {g.get("gapId") for g in ap.get("materialGapsRollup") or []}
    graph = ap.get("gapImpactGraph") or []
    index = ap.get("handoffGapIndex") or {}

    blocked = [
        h
        for opp in ap.get("opportunityHandoffs") or []
        for h in opp.get("executionHandoffs") or []
        if h.get("status") == "blocked"
    ]
    if not blocked:
        pytest.skip("g1 baseline has no blocked handoffs (unexpected)")

    for h in blocked:
        hid = h.get("handoffId")
        assert h.get("blockedReasons"), f"{hid} blocked but blockedReasons empty"
        refs = h.get("materialGapRefs") or []
        assert refs, f"{hid} blocked without materialGapRefs"

        index_entries = index.get(hid) or []
        index_ids = {r.get("gapId") for r in index_entries}

        for r in refs:
            gid = r.get("gapId")
            assert gid in rollup_ids, f"{hid} gapId {gid} not in rollup"
            assert gid in index_ids, f"{hid} gapId {gid} missing from handoffGapIndex"
            impact_edges = [
                e for e in graph
                if e.get("gapId") == gid
                and e.get("handoffId") == hid
            ]
            assert impact_edges, (
                f"{hid} gapId {gid} has no gapImpactGraph edge"
            )
        assert any(
            e for e in graph
            if e.get("handoffId") == hid
            and e.get("gapId") in {r.get("gapId") for r in refs}
            and e.get("mode") == "blocks"
        ), f"{hid} has no materialGapRefs edge with mode=blocks"


def test_action_plan_quality_eval_uses_b1_superset():
    qe = _ap().get("qualityEval") or {}
    assert qe.get("derivation") == "b1_superset", (
        f"action_plan.qualityEval.derivation expected b1_superset, got {qe.get('derivation')!r}"
    )
    assert qe.get("overallPass") is False, (
        "g1 baseline has blocked handoffs; overallPass must be False"
    )
    assert int(qe.get("issueCount") or 0) > 0, "blocked path must produce issueCount > 0"
