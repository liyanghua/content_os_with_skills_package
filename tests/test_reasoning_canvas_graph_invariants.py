"""P5-5 — reasoning_canvas_graph.json structural invariants.

Independent of validate_reasoning_canvas.py contract checks (which we already
exercise via canvas_contract_regression.py). These are pure data invariants
the canvas builder must always honor:

1. schemaVersion is the canonical "0.1.0"
2. all node ids are unique
3. every edge.from / edge.to resolves to an existing node
4. no direct edge from {demand, trend, visual_promise} to action
5. every action node has at least one inbound edge in
   {supports, derives_from, blocks, drives, produces}
6. adjacencyMap keys are subset of node ids; values are list[str]
7. activePathByOpportunity keys are non-empty; entries are subset of node ids
8. taskId is a non-empty string (pass-through from upstream)
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CANVAS_PATHS = [
    ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/reasoning_canvas_graph.json",
    Path("/tmp/cross_tenant_smoke/tenant_a/opportunity/reasoning_canvas_graph.json"),
    Path("/tmp/cross_tenant_smoke/tenant_b/opportunity/reasoning_canvas_graph.json"),
    Path("/tmp/p5_canvas_root/opportunity/reasoning_canvas_graph.json"),
]

DIRECT_TO_ACTION_FORBIDDEN = {"demand", "trend", "visual_promise"}
ACTION_INBOUND_REQUIRED = {"supports", "derives_from", "blocks", "drives", "produces"}


def test_reasoning_canvas_graph_invariants() -> None:
    checked = 0
    for gp in CANVAS_PATHS:
        if not gp.exists():
            continue

        graph = json.loads(gp.read_text(encoding="utf-8"))

        assert graph.get("schemaVersion") == "0.1.0", (
            f"{gp}: schemaVersion mismatch: {graph.get('schemaVersion')!r}"
        )
        assert isinstance(graph.get("taskId"), str) and graph["taskId"], (
            f"{gp}: taskId must be a non-empty string"
        )

        nodes = graph.get("nodes") or []
        edges = graph.get("edges") or []
        assert nodes, f"{gp}: nodes must not be empty"

        node_ids = [n.get("id") for n in nodes]
        assert len(node_ids) == len(set(node_ids)), (
            f"{gp}: duplicate node ids found"
        )

        node_by_id = {n["id"]: n for n in nodes}
        inbound_by_target: dict[str, list[dict]] = {}
        for e in edges:
            src = e.get("from")
            dst = e.get("to")
            assert src in node_by_id, f"{gp}: edge {e.get('id')} from unresolved {src!r}"
            assert dst in node_by_id, f"{gp}: edge {e.get('id')} to unresolved {dst!r}"

            src_type = node_by_id[src].get("type")
            dst_type = node_by_id[dst].get("type")
            if dst_type == "action":
                assert src_type not in DIRECT_TO_ACTION_FORBIDDEN, (
                    f"{gp}: forbidden direct edge {src_type} -> action ({src} -> {dst})"
                )
            inbound_by_target.setdefault(dst, []).append(e)

        for n in nodes:
            if n.get("type") != "action":
                continue
            inbound_rels = {ie.get("relationType") for ie in inbound_by_target.get(n["id"], [])}
            assert inbound_rels & ACTION_INBOUND_REQUIRED, (
                f"{gp}: action node {n['id']} has no inbound edge in "
                f"{sorted(ACTION_INBOUND_REQUIRED)}; got {sorted(r for r in inbound_rels if r)}"
            )

        adjacency = graph.get("adjacencyMap") or {}
        assert isinstance(adjacency, dict), f"{gp}: adjacencyMap must be a dict"
        for k, v in adjacency.items():
            assert k in node_by_id, f"{gp}: adjacencyMap key {k!r} not a node id"
            assert isinstance(v, list), f"{gp}: adjacencyMap value for {k!r} not a list"

        active_paths = graph.get("activePathByOpportunity") or {}
        assert isinstance(active_paths, dict), f"{gp}: activePathByOpportunity must be a dict"
        assert active_paths, f"{gp}: activePathByOpportunity must not be empty"
        for opp_id, path in active_paths.items():
            assert isinstance(opp_id, str) and opp_id, (
                f"{gp}: activePathByOpportunity has empty opportunityId"
            )
            assert isinstance(path, list), f"{gp}: activePath for {opp_id} must be a list"
            for nid in path:
                assert nid in node_by_id, (
                    f"{gp}: activePath[{opp_id}] node {nid!r} not in graph nodes"
                )

        checked += 1

    assert checked > 0, "no reasoning_canvas_graph.json fixture found"