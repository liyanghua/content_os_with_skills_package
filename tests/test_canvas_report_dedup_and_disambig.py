"""P5-5 — reasoning_canvas_report.md fold + disambiguation invariants.

The canvas markdown must:

1. Be physically deduped: every primary card line within a layer section is
   structurally distinct (either different scenarioKey/severity/sourceRef
   suffix, or folded under a single primary line via <details>).
2. Carry disambiguation suffix on GAP cards: severity (高/中/低) + 8-hex
   sourceRef short hash, so the same gap text appearing across multiple
   evidence sources is visibly distinguishable.
3. Action cards always end their bullet block with a "推理链 · " line that
   traces 机会卡 → ... → 我方事实, derived from active path.
4. shelf-side vs content-side action cards must NOT collapse into a single
   primary line — at minimum the visible labels differ (货架 / 内容).
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CANVAS_MD_PATHS = [
    ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/reasoning_canvas_report.md",
    Path("/tmp/cross_tenant_smoke/tenant_a/opportunity/reasoning_canvas_report.md"),
    Path("/tmp/cross_tenant_smoke/tenant_b/opportunity/reasoning_canvas_report.md"),
    Path("/tmp/p5_canvas_root/opportunity/reasoning_canvas_report.md"),
]

GAP_PRIMARY_RE = re.compile(
    r"^\s*-\s+\*\*GAP 卡：[^*]*?·\s+(高|中|低)\s+·\s+[0-9a-f]{8}\*\*"
)
ACTION_PRIMARY_RE = re.compile(r"^\s*-\s+\*\*动作卡：[^*]+\*\*")
REASONING_CHAIN_RE = re.compile(r"^\s*-\s+推理链\s+·\s+")
FOLD_DETAILS_RE = re.compile(r"<details><summary>展开同类卡片\s+\d+\s+张</summary>")


def _split_action_blocks(lines: list[str]) -> list[list[str]]:
    blocks: list[list[str]] = []
    cur: list[str] = []
    in_action_section = False
    for ln in lines:
        if ln.startswith("### 动作卡"):
            in_action_section = True
            continue
        if in_action_section and ln.startswith("### "):
            if cur:
                blocks.append(cur)
                cur = []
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


def test_canvas_report_dedup_and_disambig() -> None:
    checked = 0
    for mp in CANVAS_MD_PATHS:
        if not mp.exists():
            continue
        text = mp.read_text(encoding="utf-8")
        lines = text.splitlines()

        gap_primaries = [ln for ln in lines if ln.startswith("- **GAP 卡：")]
        assert gap_primaries, f"{mp}: no GAP primary line found"
        for ln in gap_primaries:
            assert GAP_PRIMARY_RE.match(ln), (
                f"{mp}: GAP primary line missing disambig suffix (severity + 8-hex hash):\n{ln}"
            )

        gap_section_idx = next(
            (i for i, ln in enumerate(lines) if ln.startswith("### GAP 卡")),
            None,
        )
        action_section_idx = next(
            (i for i, ln in enumerate(lines) if ln.startswith("### 动作卡")),
            None,
        )
        if gap_section_idx is not None and action_section_idx is not None:
            gap_segment = "\n".join(lines[gap_section_idx:action_section_idx])
            assert FOLD_DETAILS_RE.search(gap_segment), (
                f"{mp}: GAP section must contain at least one fold "
                f"<details><summary>展开同类卡片 N 张</summary> block"
            )

        action_blocks = _split_action_blocks(lines)
        assert action_blocks, f"{mp}: no action card blocks found"
        for blk in action_blocks:
            head = blk[0]
            tail_has_chain = any(REASONING_CHAIN_RE.match(ln) for ln in blk)
            assert tail_has_chain, (
                f"{mp}: action card missing 推理链 line:\nhead={head}\nblock={blk!r}"
            )

        action_heads = [b[0] for b in action_blocks]
        action_signatures = set(action_heads)
        assert len(action_signatures) == len(action_heads), (
            f"{mp}: action card primary lines repeat verbatim "
            f"(violates fold/disambig contract):\n" + "\n".join(action_heads)
        )

        checked += 1

    assert checked > 0, "no reasoning_canvas_report.md fixture found"