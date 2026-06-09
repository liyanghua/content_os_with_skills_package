#!/usr/bin/env python3
"""validate_reasoning_canvas: check graph integrity contract.

Contract:
  - node id must be unique
  - every edge from/to must resolve to an existing node
  - every action node must have at least one inbound edge of relationType
    in {supports, derives_from, blocks, drives}
  - no direct edge from {demand, trend, visual_promise} to action
    (must pass through an opportunity node first)
  - blocks edges: target node status must not be 'ready' or 'supported'
  - schemaVersion must match
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "0.1.0"
ALLOWED_NODE_TYPES = {"scenario", "demand", "trend", "visual_promise", "opportunity",
                       "fact", "gap", "action", "expression"}
ALLOWED_RELATIONS = {"supports", "derives_from", "blocks", "degrades", "renders",
                      "drives", "produces", "verifies", "fulfills", "scopes_to"}
DIRECT_TO_ACTION_FORBIDDEN = {"demand", "trend", "visual_promise"}
ACTION_INBOUND_REQUIRED = {"supports", "derives_from", "blocks", "drives", "produces"}


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def validate(graph: dict[str, Any]) -> tuple[list[str], list[str]]:
    issues: list[str] = []
    warnings: list[str] = []

    sv = graph.get("schemaVersion")
    if sv != SCHEMA_VERSION:
        issues.append(f"schemaVersion mismatch: got {sv!r}, expected {SCHEMA_VERSION!r}")

    nodes = graph.get("nodes") or []
    edges = graph.get("edges") or []

    node_by_id: dict[str, dict[str, Any]] = {}
    for node in nodes:
        if not isinstance(node, dict):
            issues.append("node entry is not an object")
            continue
        nid = node.get("id")
        if not isinstance(nid, str) or not nid:
            issues.append(f"node missing id: {node!r}")
            continue
        if nid in node_by_id:
            issues.append(f"duplicate node id: {nid}")
            continue
        ntype = node.get("type")
        if ntype not in ALLOWED_NODE_TYPES:
            issues.append(f"node {nid} has unknown type: {ntype!r}")
        node_by_id[nid] = node

    inbound_by_target: dict[str, list[dict[str, Any]]] = {}
    edge_ids: set[str] = set()
    for edge in edges:
        if not isinstance(edge, dict):
            issues.append("edge entry is not an object")
            continue
        eid = edge.get("id")
        if not isinstance(eid, str) or not eid:
            issues.append(f"edge missing id: {edge!r}")
            continue
        if eid in edge_ids:
            issues.append(f"duplicate edge id: {eid}")
        edge_ids.add(eid)

        rel = edge.get("relationType")
        if rel not in ALLOWED_RELATIONS:
            issues.append(f"edge {eid} unknown relationType: {rel!r}")

        src = edge.get("from")
        dst = edge.get("to")
        if src not in node_by_id:
            issues.append(f"edge {eid} from unresolved node: {src!r}")
            continue
        if dst not in node_by_id:
            issues.append(f"edge {eid} to unresolved node: {dst!r}")
            continue

        src_type = node_by_id[src].get("type")
        dst_type = node_by_id[dst].get("type")

        if dst_type == "action" and src_type in DIRECT_TO_ACTION_FORBIDDEN:
            issues.append(
                f"edge {eid}: forbidden direct {src_type} -> action "
                f"(must traverse an opportunity node)"
            )

        if rel == "blocks":
            tgt_status = node_by_id[dst].get("status")
            if tgt_status in {"ready", "supported"}:
                issues.append(
                    f"edge {eid}: 'blocks' targets node {dst} with status "
                    f"{tgt_status!r}; blocked nodes must not be ready/supported"
                )

        inbound_by_target.setdefault(dst, []).append(edge)

    for nid, node in node_by_id.items():
        if node.get("type") != "action":
            continue
        inbound_rels = {e.get("relationType") for e in inbound_by_target.get(nid, [])}
        if not (inbound_rels & ACTION_INBOUND_REQUIRED):
            issues.append(
                f"action node {nid} has no inbound edge in {sorted(ACTION_INBOUND_REQUIRED)}; "
                f"got {sorted(r for r in inbound_rels if r)}"
            )

    # P6-A guardrails (§5.4): violations emit warnings (may upgrade to issues in P7)
    _check_guardrails(node_by_id, inbound_by_target, warnings)

    adjacency = graph.get("adjacencyMap")
    if isinstance(adjacency, dict):
        for nid, outbound in adjacency.items():
            if nid not in node_by_id:
                warnings.append(f"adjacencyMap key {nid!r} not in nodes")
            if not isinstance(outbound, list):
                warnings.append(f"adjacencyMap value for {nid!r} is not a list")

    qe = graph.get("qualityEval") or {}
    if qe.get("derivation") != "canvas_graph_contract":
        warnings.append(
            f"qualityEval.derivation expected 'canvas_graph_contract', got {qe.get('derivation')!r}"
        )

    return issues, warnings


def _check_guardrails(
    node_by_id: dict[str, dict[str, Any]],
    inbound_by_target: dict[str, list[dict[str, Any]]],
    warnings: list[str]
) -> None:
    """P6-A: check §5.4 guardrails (opportunity fact入边 / action反查gap|opp / action三类可达)."""
    
    # guardrail_4: opportunity节点必须有≥1条来自fact节点的入边
    for nid, node in node_by_id.items():
        if node.get("type") != "opportunity":
            continue
        inbound = inbound_by_target.get(nid, [])
        has_fact_inbound = any(
            node_by_id.get(e.get("from"), {}).get("type") == "fact"
            for e in inbound
        )
        if not has_fact_inbound:
            status = node.get("status", "unknown")
            warnings.append(
                f"[guardrail_4] opportunity node {nid} has no inbound edge from fact nodes "
                f"(status={status}; should be 'hypothesis' if no fact support)"
            )
    
    # guardrail_5_5: action节点必须能BFS反查到≥1个gap节点 OR ≥1个opportunity节点+supports链路
    # guardrail_7: action节点必须能BFS反查到scenario + (user_fact|competitor_fact|own_fact) + (gap|opportunity)
    fact_types = {"fact"}  # 在当前schema中只有"fact"，未细分user_fact等子类型
    
    for nid, node in node_by_id.items():
        if node.get("type") != "action":
            continue
        
        reachable = _bfs_reverse(nid, inbound_by_target, node_by_id)
        reachable_types = {node_by_id[n].get("type") for n in reachable if n in node_by_id}
        
        # guardrail_5_5
        has_gap = "gap" in reachable_types
        has_opportunity = "opportunity" in reachable_types
        if not has_gap and not has_opportunity:
            warnings.append(
                f"[guardrail_5_5] action node {nid} cannot BFS-reverse reach any gap or opportunity node"
            )
        
        # guardrail_7
        missing_types = []
        if "scenario" not in reachable_types:
            missing_types.append("scenario")
        if not (reachable_types & fact_types):
            missing_types.append("fact")
        if not (reachable_types & {"gap", "opportunity"}):
            missing_types.append("gap_or_opportunity")
        
        if missing_types:
            warnings.append(
                f"[guardrail_7] action node {nid} missing reverse-reachable node types: {missing_types}"
            )


def _bfs_reverse(
    start: str,
    inbound_by_target: dict[str, list[dict[str, Any]]],
    node_by_id: dict[str, dict[str, Any]]
) -> set[str]:
    """BFS反向遍历图，返回从start可反向到达的所有节点id集合（不含start自身）."""
    visited = set()
    queue = [start]
    visited.add(start)
    
    while queue:
        current = queue.pop(0)
        for edge in inbound_by_target.get(current, []):
            src = edge.get("from")
            if src and src in node_by_id and src not in visited:
                visited.add(src)
                queue.append(src)
    
    visited.discard(start)
    return visited


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--artifact-root", required=True)
    p.add_argument("--graph-path", default=None,
                   help="override path; defaults to <artifact-root>/opportunity/reasoning_canvas_graph.json")
    args = p.parse_args(argv)

    root = Path(args.artifact_root)
    graph_path = Path(args.graph_path) if args.graph_path else root / "opportunity" / "reasoning_canvas_graph.json"
    if not graph_path.exists():
        print(f"FAIL  graph not found: {graph_path}")
        return 2

    graph = load_json(graph_path)
    issues, warnings = validate(graph)

    if issues:
        print(f"FAIL  reasoning_canvas_graph contract violated ({len(issues)} issue(s)):")
        for line in issues:
            print(f"  - {line}")
        for line in warnings:
            print(f"  ! {line}")
        return 1

    if warnings:
        print(f"OK    reasoning_canvas_graph contract holds (with {len(warnings)} warning(s)):")
        for line in warnings:
            print(f"  ! {line}")
    else:
        print("OK    reasoning_canvas_graph contract holds")
    return 0


if __name__ == "__main__":
    sys.exit(main())