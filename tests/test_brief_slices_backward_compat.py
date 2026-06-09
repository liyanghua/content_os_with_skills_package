"""P3-7 — execution brief opportunitySlices[] must coexist with legacy top-level fields.

Single-opportunity briefs (g1) must preserve top-level fields (decisionContextRoot,
items, stats) so existing g1 contract tests stay green. Multi-opportunity briefs
(tenant_d) split work into opportunitySlices[] but still aggregate the legacy
top-level for backward compat.

Invariants:
1. opportunitySlices[*].opportunityId is unique within the brief
2. sum(slice.items) length == top-level items length
3. sum(slice.stats) == top-level stats (ready/blocked/skipped/total)
4. each slice carries its own decisionContext object (slice-scoped subset)
5. slice opportunityIds align with action_plan.opportunityHandoffs
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
TENANT_D = Path("/tmp/cross_tenant_smoke/tenant_d_multi_opportunity")

EXEC_SKILLS = (
    "title-optimizer",
    "main-image-spec",
    "detail-page-builder",
    "video-storyboard",
    "content-script",
    "link-fission-planner",
    "new-product-validation",
)


ARTIFACTS = [
    ("g1", G1),
    ("tenant_d", TENANT_D),
]


def test_brief_slices_backward_compat() -> None:
    for art_name, artifact_root in ARTIFACTS:
        if not artifact_root.exists():
            continue
        
        for skill_id in EXEC_SKILLS:
            brief_path = artifact_root / "execution" / f"{skill_id}_brief.json"
            if not brief_path.exists():
                continue
            
            brief = json.loads(brief_path.read_text(encoding="utf-8"))
            
            slices = brief.get("opportunitySlices") or []
            assert len(slices) >= 1, f"{art_name}/{skill_id}: opportunitySlices must not be empty"
            
            slice_oids = [s.get("opportunityId") for s in slices]
            assert len(slice_oids) == len(set(slice_oids)), (
                f"{art_name}/{skill_id}: opportunityId collision in slices: {slice_oids}"
            )
            
            for sl in slices:
                assert "decisionContext" in sl, f"{art_name}/{skill_id}: slice missing decisionContext"
                assert "items" in sl, f"{art_name}/{skill_id}: slice missing items"
                assert "stats" in sl, f"{art_name}/{skill_id}: slice missing stats"
            
            top_items = brief.get("items") or []
            sum_items = sum(len(s.get("items") or []) for s in slices)
            assert sum_items == len(top_items), (
                f"{art_name}/{skill_id}: slice items sum {sum_items} ≠ top-level items {len(top_items)}"
            )
            
            top_stats = brief.get("stats") or {}
            for key in ("ready", "blocked", "skipped", "total"):
                slice_sum = sum((s.get("stats") or {}).get(key, 0) for s in slices)
                assert slice_sum == top_stats.get(key, 0), (
                    f"{art_name}/{skill_id}: slice.stats.{key} sum {slice_sum} ≠ top-level {top_stats.get(key)}"
                )
            
            assert "decisionContextRoot" in brief, (
                f"{art_name}/{skill_id}: top-level decisionContextRoot missing (legacy compat)"
            )
            
            action_plan = json.loads((artifact_root / "opportunity" / "opportunity_action_plan.json").read_text())
            handoff_oids = {opp.get("opportunityId") for opp in action_plan.get("opportunityHandoffs") or []}
            assert set(slice_oids) == handoff_oids, (
                f"{art_name}/{skill_id}: slice oids {set(slice_oids)} ≠ action_plan oids {handoff_oids}"
            )