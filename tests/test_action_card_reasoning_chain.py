"""P5-5 — action-card 推理链 line traces back to graph.activePathByOpportunity.

Each action card block in reasoning_canvas_report.md ends with a "推理链 · "
line of the form:

    - 推理链 · 机会卡 opportunity_001 ← 需求卡 ds_001 ← 趋势卡 ts_001 ← ...

Invariants:

1. The chain exists for every action card block.
2. The chain mentions an opportunity id (`opportunity_xxx`) that resolves to
   `activePathByOpportunity` in reasoning_canvas_graph.json (i.e. the chain
   is grounded in the graph, not free text).
3. At least one mid-chain id (e.g. ds_001 / ts_001 / vp_001) appears as a
   substring of some node id in graph.nodes (i.e. evidence ids are real).

This wires the human-readable narrative back to the machine-readable graph,
which is the whole point of the P5 canvas split.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PAIRS = [
    (
        ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/reasoning_canvas_report.md",
        ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/reasoning_canvas_graph.json",
    ),
    (
        Path("/tmp/cross_tenant_smoke/tenant_a/opportunity/reasoning_canvas_report.md"),
        Path("/tmp/cross_tenant_smoke/tenant_a/opportunity/reasoning_canvas_graph.json"),
    ),
    (
        Path("/tmp/cross_tenant_smoke/tenant_b/opportunity/reasoning_canvas_report.md"),
        Path("/tmp/cross_tenant_smoke/tenant_b/opportunity/reasoning_canvas_graph.json"),
    ),
    (
        Path("/tmp/p5_canvas_root/opportunity/reasoning_canvas_report.md"),
        Path("/tmp/p5_canvas_root/opportunity/reasoning_canvas_graph.json"),
    ),
]

ACTION_PRIMARY_RE = re.compile(r"^\s*-\s+\*\*动作卡：[^*]+\*\*")
REASONING_CHAIN_RE = re.compile(r"^\s*-\s+推理链\s+·\s+(.+)$")
OPP_ID_RE = re.compile(r"opportunity_\d+")
EVIDENCE_TOKEN_RE = re.compile(r"\b(ds_\d+|ts_\d+|vp_\d+|sf_\d+|opportunity_\d+)\b")


def _action_blocks(lines: list[str]) -> list[list[str]]:
    blocks: list[list[str]] = []
    cur: list[str] = []
    in_action_section = False
    for ln in lines:
        if ln.startswith("### 动作卡"):
            in_action_section = True
            continue
        if in_action_section and ln.startswith("### "):
            if cur:
                blocks.append(cur); cur = []
            in_action_section = False
            continue
        if not in_action_section:
            continue
        if ACTION_PRIMARY_RE.match(ln):
            if cur:
                blocks.append(cur)
            cur = [ln]
        else:
            if cur:
                cur.append(ln)
    if cur:
        blocks.append(cur)
    return blocks


def test_action_card_reasoning_chain() -> None:
    checked = 0
    for md_path, graph_path in PAIRS:
        if not md_path.exists() or not graph_path.exists():
            continue

        graph = json.loads(graph_path.read_text(encoding="utf-8"))
        active_paths = graph.get("activePathByOpportunity") or {}
        graph_blob = json.dumps(graph, ensure_ascii=False)

        lines = md_path.read_text(encoding="utf-8").splitlines()
        blocks = _action_blocks(lines)
        assert blocks, f"{md_path}: no action card blocks"

        for blk in blocks:
            head = blk[0]
            chain_line = next((ln for ln in blk if REASONING_CHAIN_RE.match(ln)), None)
            assert chain_line is not None, (
                f"{md_path}: action card missing 推理链 line\nhead={head}"
            )

            m = REASONING_CHAIN_RE.match(chain_line)
            chain_text = m.group(1) if m else ""

            opp_match = OPP_ID_RE.search(chain_text)
            assert opp_match, (
                f"{md_path}: 推理链 line lacks opportunity_xxx id:\n{chain_line}"
            )
            opp_id = opp_match.group(0)
            assert opp_id in active_paths, (
                f"{md_path}: 推理链 references {opp_id} but graph.activePathByOpportunity "
                f"has only {sorted(active_paths.keys())}"
            )

            tokens = set(EVIDENCE_TOKEN_RE.findall(chain_text))
            tokens.discard(opp_id)
            if tokens:
                grounded = [t for t in tokens if t in graph_blob]
                assert grounded, (
                    f"{md_path}: 推理链 mid-tokens {sorted(tokens)} not grounded in any "
                    f"graph node id; chain_line={chain_line}"
                )

        checked += 1

    assert checked > 0, "no canvas md/graph fixture pair found"