"""P5-2 — mainImageSlotPlan completeness invariants.

Each scenario in execution_blueprint.json must carry a complete main-image
slot plan derived from industry_default templates. Invariants:

1. mainImageSlotPlan.slotCount equals len(slots)
2. slots[*].slotIndex is 1..N consecutive (no gaps, no duplicates)
3. each slot has slotPurpose (non-empty string from template)
4. each slot has at least one of evidenceRefs or gapRefs (not both empty)
5. blocked slots (no evidenceRefs) carry gapRefs to explain the missing proof
6. ready slots (with evidenceRefs) may also carry gapRefs but must have proof

g1 covers the typical flow (6 slots populated by industry_default template).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
TENANT_D = Path("/tmp/cross_tenant_smoke/tenant_d_multi_opportunity")

ARTIFACTS = [("g1", G1), ("tenant_d", TENANT_D)]


def _load_blueprints(root: Path) -> list[dict]:
    bp_path = root / "blueprints" / "execution_blueprint.json"
    if not bp_path.exists():
        return []
    doc = json.loads(bp_path.read_text(encoding="utf-8"))
    return doc.get("blueprints") or []


def test_main_image_slot_plan_completeness() -> None:
    checked = 0
    for art_name, root in ARTIFACTS:
        if not root.exists():
            continue
        for bp in _load_blueprints(root):
            opp_id = bp.get("opportunityId")
            for sc in bp.get("scenarios") or []:
                scen_id = sc.get("scenarioId")
                mip = sc.get("mainImageSlotPlan")
                assert mip is not None, (
                    f"{art_name}/{opp_id}/{scen_id}: mainImageSlotPlan missing"
                )

                slots = mip.get("slots") or []
                assert slots, f"{art_name}/{opp_id}/{scen_id}: empty mainImageSlotPlan.slots"

                slot_count = mip.get("slotCount")
                assert slot_count == len(slots), (
                    f"{art_name}/{opp_id}/{scen_id}: slotCount={slot_count} != len(slots)={len(slots)}"
                )

                indices = [s.get("slotIndex") for s in slots]
                expected = list(range(1, len(slots) + 1))
                assert indices == expected, (
                    f"{art_name}/{opp_id}/{scen_id}: slotIndex not 1..N consecutive: {indices}"
                )

                for sl in slots:
                    idx = sl.get("slotIndex")
                    purpose = sl.get("slotPurpose")
                    assert isinstance(purpose, str) and purpose, (
                        f"{art_name}/{opp_id}/{scen_id}/slot{idx}: slotPurpose must be non-empty string"
                    )

                    ev_refs = sl.get("evidenceRefs") or []
                    gap_refs = sl.get("gapRefs") or []
                    assert isinstance(ev_refs, list), f"slot{idx}: evidenceRefs must be a list"
                    assert isinstance(gap_refs, list), f"slot{idx}: gapRefs must be a list"

                    assert ev_refs or gap_refs, (
                        f"{art_name}/{opp_id}/{scen_id}/slot{idx} ({purpose}): "
                        f"both evidenceRefs and gapRefs empty (must have at least one)"
                    )

                checked += 1

    assert checked > 0, "no scenario with mainImageSlotPlan found"