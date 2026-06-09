"""P5-2 — blueprint.scenarios[*].targetItemSelection projection invariants.

Each scenario in execution_blueprint.json must carry a deterministic
target-item projection derived from metric_matrix.json:

1. selfTopK[*].goodsId is non-empty and resolves to a row in metric_matrix
2. competitorBenchmarks[*].goodsId resolves to a row in metric_matrix
3. selectionRule is a non-empty string (deterministic / replayable)
4. selfTopK and competitorBenchmarks do not overlap on goodsId
5. themeAnchorTerms is a list (may be empty when fallback)
6. evidenceRefs is a list

g1 is the canonical fixture (it has metrics/metric_matrix.json). Other
artifact roots are checked best-effort and skipped if they lack metrics.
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


def _load_metric_goodsids(root: Path) -> set[str]:
    metric_path = root / "metrics" / "metric_matrix.json"
    if not metric_path.exists():
        return set()
    doc = json.loads(metric_path.read_text(encoding="utf-8"))
    rows = doc.get("rows") or doc.get("items") or doc.get("matrix") or []
    out: set[str] = set()
    for r in rows:
        gid = r.get("goodsId") or r.get("itemId") or r.get("id")
        if gid is not None:
            out.add(str(gid))
    return out


def test_target_item_selection_projection() -> None:
    checked = 0
    for art_name, root in ARTIFACTS:
        if not root.exists():
            continue
        blueprints = _load_blueprints(root)
        if not blueprints:
            continue
        metric_ids = _load_metric_goodsids(root)

        for bp in blueprints:
            opp_id = bp.get("opportunityId")
            scenarios = bp.get("scenarios") or []
            for sc in scenarios:
                tis = sc.get("targetItemSelection")
                assert tis is not None, (
                    f"{art_name}/{opp_id}/{sc.get('scenarioId')}: "
                    f"targetItemSelection missing"
                )

                self_top = tis.get("selfTopK") or []
                comp_bench = tis.get("competitorBenchmarks") or []

                assert isinstance(self_top, list), "selfTopK must be a list"
                assert isinstance(comp_bench, list), "competitorBenchmarks must be a list"

                assert isinstance(tis.get("selectionRule"), str) and tis["selectionRule"], (
                    f"{art_name}/{opp_id}: selectionRule must be a non-empty string"
                )
                assert isinstance(tis.get("themeAnchorTerms"), list), (
                    f"{art_name}/{opp_id}: themeAnchorTerms must be a list"
                )
                assert isinstance(tis.get("evidenceRefs"), list), (
                    f"{art_name}/{opp_id}: evidenceRefs must be a list"
                )

                for entry in self_top:
                    gid = str(entry.get("goodsId") or "")
                    assert gid, f"{art_name}/{opp_id}: selfTopK item missing goodsId"
                    if metric_ids:
                        assert gid in metric_ids, (
                            f"{art_name}/{opp_id}: selfTopK goodsId {gid} not in metric_matrix"
                        )

                for entry in comp_bench:
                    gid = str(entry.get("goodsId") or "")
                    assert gid, f"{art_name}/{opp_id}: competitor item missing goodsId"
                    if metric_ids:
                        assert gid in metric_ids, (
                            f"{art_name}/{opp_id}: competitor goodsId {gid} not in metric_matrix"
                        )

                self_ids = {str(e.get("goodsId")) for e in self_top}
                comp_ids = {str(e.get("goodsId")) for e in comp_bench}
                overlap = self_ids & comp_ids
                assert not overlap, (
                    f"{art_name}/{opp_id}: self/competitor goodsId overlap: {overlap}"
                )
                checked += 1

    assert checked > 0, "no blueprint with targetItemSelection found in any fixture"