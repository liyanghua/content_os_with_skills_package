"""P3 per-opportunity isolation — gaps/edges/handoffs must not cross opportunity boundaries.

Multi-opportunity pipelines must maintain strict isolation:
1. gapImpactGraph: edge.opportunityId must match handoffId prefix
2. handoffGapIndexByOpportunity: bucket[oppId] must not contain entries from other opps
3. materialGapsRollup: gapId must only appear in edges for the same opportunityId

Tested on tenant_d (N=3).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

TENANT_D = Path("/tmp/cross_tenant_smoke/tenant_d_multi_opportunity")


def test_per_opportunity_isolation() -> None:
    if not TENANT_D.exists():
        pytest.skip(f"tenant_d fixture not built: {TENANT_D}")
    
    action_plan = json.loads((TENANT_D / "opportunity/opportunity_action_plan.json").read_text())
    
    # 1. gapImpactGraph: edge.opportunityId == handoffId prefix
    edges = action_plan.get("gapImpactGraph") or []
    for edge in edges:
        edge_oid = edge.get("opportunityId")
        handoff_id = edge.get("handoffId") or ""
        if "__" in handoff_id:
            handoff_oid = handoff_id.split("__", 1)[0]
            assert edge_oid == handoff_oid, (
                f"edge crosses opportunity boundary: edge.opportunityId={edge_oid} "
                f"but handoffId prefix={handoff_oid}"
            )
    
    # 2. handoffGapIndexByOpportunity: no cross-opp leaks
    hgio = action_plan.get("handoffGapIndexByOpportunity") or {}
    for bucket_oid, bucket in hgio.items():
        for composite_key, entries in bucket.items():
            # key format: <oppId>::<skillId>
            if "::" in composite_key:
                key_oid = composite_key.split("::", 1)[0]
                assert key_oid == bucket_oid, (
                    f"handoffGapIndexByOpportunity[{bucket_oid}] key '{composite_key}' "
                    f"has mismatched opportunityId prefix"
                )
            for entry in entries:
                if isinstance(entry, dict):
                    entry_hid = entry.get("handoffId") or ""
                    if "__" in entry_hid:
                        entry_hid_oid = entry_hid.split("__", 1)[0]
                        assert entry_hid_oid == bucket_oid, (
                            f"handoffGapIndexByOpportunity[{bucket_oid}] leaks handoffId "
                            f"'{entry_hid}' from opportunity '{entry_hid_oid}'"
                        )
    
    # 3. materialGapsRollup: gapId only in edges for same opportunityId
    gaps_rollup = action_plan.get("materialGapsRollup") or []
    gap_to_oid = {g.get("gapId"): g.get("opportunityId") for g in gaps_rollup if g.get("gapId")}
    
    for edge in edges:
        gap_id = edge.get("gapId")
        edge_oid = edge.get("opportunityId")
        if gap_id in gap_to_oid:
            gap_oid = gap_to_oid[gap_id]
            assert gap_oid == edge_oid, (
                f"gapImpactGraph references gap '{gap_id}' (from opportunity {gap_oid}) "
                f"in edge for opportunity {edge_oid}"
            )