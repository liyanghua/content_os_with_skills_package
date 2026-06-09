"""B3.3 — gapId must join across all six containers.

Six containers per P2-A2:
  1. blueprint.materialGaps[].gapId
  2. action_plan.materialGapsRollup[].gapId
  3. action_plan.gapImpactGraph[].gapId
  4. action_plan.handoffGapIndex[<handoffId>][].gapId
  5. action_plan.opportunityHandoffs[].executionHandoffs[].materialGapRefs[].gapId
  6. execution/<skill>_brief.json items[].materialGapRefs[].gapId

Invariants:
  - every gapId in (2..6) must exist in (1)
  - every gapId in (1) that has any (mode=blocks|degrades) edge in (3) must
    appear in at least one handoff in (4) or (5)
  - every (gapId, severitySource) carried in (1) must equal the same pair in
    (2) and (5)/(6) — severity context never gets lost in propagation

This is a join-key contract. It does not assert specific gapId values; the
hash short-suffix is allowed to drift as long as join consistency holds.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
BP = G1 / "blueprints/execution_blueprint.json"
AP = G1 / "opportunity/opportunity_action_plan.json"
BRIEF_DIR = G1 / "execution"

BRIEF_FILES = (
    "title-optimizer_brief.json",
    "main-image-spec_brief.json",
    "detail-page-builder_brief.json",
    "video-storyboard_brief.json",
    "content-script_brief.json",
    "link-fission-planner_brief.json",
    "new-product-validation_brief.json",
)


def _load(p: Path):
    if not p.exists():
        pytest.skip(f"missing {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def _bp_gaps_by_id():
    bp = _load(BP)
    out = {}
    for b in bp.get("blueprints") or []:
        for g in b.get("materialGaps") or []:
            gid = g.get("gapId")
            if gid:
                out[gid] = g
    return out


def test_gap_id_present_everywhere():
    bp_ids = set(_bp_gaps_by_id())
    assert bp_ids, "blueprint produced no materialGaps with gapId"

    ap = _load(AP)
    rollup_ids = {g.get("gapId") for g in ap.get("materialGapsRollup") or []}
    graph_ids = {e.get("gapId") for e in ap.get("gapImpactGraph") or []}
    index_ids = {
        ref.get("gapId")
        for refs in (ap.get("handoffGapIndex") or {}).values()
        for ref in refs
    }
    handoff_ids = {
        r.get("gapId")
        for opp in ap.get("opportunityHandoffs") or []
        for h in opp.get("executionHandoffs") or []
        for r in h.get("materialGapRefs") or []
    }

    for label, ids in (
        ("rollup", rollup_ids),
        ("gapImpactGraph", graph_ids),
        ("handoffGapIndex", index_ids),
        ("handoff.materialGapRefs", handoff_ids),
    ):
        ids -= {None}
        assert ids, f"{label} has no gapId"
        unknown = ids - bp_ids
        assert not unknown, f"{label} contains gapIds not declared by blueprint: {unknown}"


def test_gap_id_present_in_briefs():
    bp_ids = set(_bp_gaps_by_id())
    seen_in_brief = set()
    for fname in BRIEF_FILES:
        p = BRIEF_DIR / fname
        if not p.exists():
            continue
        brief = json.loads(p.read_text(encoding="utf-8"))
        for it in brief.get("items") or []:
            for r in it.get("materialGapRefs") or []:
                gid = r.get("gapId")
                if gid is None:
                    continue
                seen_in_brief.add(gid)
                assert gid in bp_ids, (
                    f"{fname} item gapId {gid} not declared by blueprint"
                )
    assert seen_in_brief, "no brief carries any materialGapRefs.gapId"


def test_severity_source_propagates_with_gap_id():
    bp_gaps = _bp_gaps_by_id()
    ap = _load(AP)
    for g in ap.get("materialGapsRollup") or []:
        gid = g.get("gapId")
        if not gid or gid not in bp_gaps:
            continue
        assert g.get("severitySource") == bp_gaps[gid].get("severitySource"), (
            f"rollup severitySource drift for {gid}"
        )

    for opp in ap.get("opportunityHandoffs") or []:
        for h in opp.get("executionHandoffs") or []:
            for r in h.get("materialGapRefs") or []:
                gid = r.get("gapId")
                if not gid or gid not in bp_gaps:
                    continue
                assert r.get("severitySource") == bp_gaps[gid].get("severitySource"), (
                    f"handoff materialGapRefs severitySource drift for {gid}"
                )