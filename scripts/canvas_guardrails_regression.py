#!/usr/bin/env python3
"""canvas_guardrails_regression.py — tamper-regression for §5.4 guardrails.

Goal: prove that validate_reasoning_canvas §5.4 guardrails catch violations:
  - guardrail_4: opportunity must have ≥1 inbound edge from fact nodes
  - guardrail_5_5: action must BFS-reverse reach ≥1 gap OR ≥1 opportunity
  - guardrail_7: action must BFS-reverse reach scenario + fact + (gap|opportunity)

Cases (5 total):
  - g3_baseline                      g1 baseline should emit ≤N warnings, 0 issues
  - g3__opportunity_no_fact          strip all fact→opportunity edges for one opportunity
  - g3__action_no_gap_no_opp         create isolated trend→action single chain
  - g3__action_no_scenario           action cannot reverse-reach scenario
  - g3__action_no_fact               action cannot reverse-reach any fact node

Usage:
    python3 content_os/scripts/canvas_guardrails_regression.py --artifact-root <root>
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILLS = REPO / "skills"
CANVAS_VALIDATE = SKILLS / "core" / "opportunity-reasoning-canvas" / "scripts" / "validate_reasoning_canvas.py"

# g1 baseline允许的warning数量上限（在baseline首次跑通时锁定，超出N+5才告警）
BASELINE_WARNING_THRESHOLD = 5


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def dump(p: Path, payload) -> None:
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def mirror(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def run_validator(root: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(CANVAS_VALIDATE), "--artifact-root", str(root)],
        capture_output=True, text=True
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


# ---------------------------------------------------------------------------
# tamper functions
# ---------------------------------------------------------------------------

def tamper_opportunity_no_fact(root: Path) -> None:
    """剥去所有 fact→opportunity 边（其中一个 opportunity）."""
    gp = root / "opportunity" / "reasoning_canvas_graph.json"
    g = load(gp)
    opp_id = next((n["id"] for n in g["nodes"] if n.get("type") == "opportunity"), None)
    if not opp_id:
        raise RuntimeError("fixture missing opportunity node to tamper")
    
    # 移除所有来自fact节点指向该opportunity的边
    fact_ids = {n["id"] for n in g["nodes"] if n.get("type") == "fact"}
    g["edges"] = [
        e for e in g["edges"]
        if not (e.get("from") in fact_ids and e.get("to") == opp_id)
    ]
    dump(gp, g)


def tamper_action_no_gap_no_opp(root: Path) -> None:
    """制造一个孤立的 trend→action 单链（action无法反查到gap或opportunity）."""
    gp = root / "opportunity" / "reasoning_canvas_graph.json"
    g = load(gp)
    
    trend_id = next((n["id"] for n in g["nodes"] if n.get("type") == "trend"), None)
    if not trend_id:
        raise RuntimeError("fixture missing trend node to tamper")
    
    # 创建一个新的action节点，只被trend支持，无gap/opportunity上游
    new_action_id = "regression__isolated_action"
    g["nodes"].append({
        "id": new_action_id,
        "type": "action",
        "layer": "expression",
        "title": "isolated action for regression",
        "status": "blocked",
        "details": {},
        "businessView": {},
        "sourceRefPrefix": "__regression__",
    })
    
    g["edges"].append({
        "id": "regression__trend_to_isolated_action",
        "from": trend_id,
        "to": new_action_id,
        "relationType": "supports",
        "weight": 0.5,
        "evidenceRefs": [],
        "ruleId": "__regression__",
    })
    dump(gp, g)


def tamper_action_no_scenario(root: Path) -> None:
    """让一个action节点无法反向到达scenario（剥去scenario→...链路）."""
    gp = root / "opportunity" / "reasoning_canvas_graph.json"
    g = load(gp)
    
    action_ids = [n["id"] for n in g["nodes"] if n.get("type") == "action"]
    if not action_ids:
        raise RuntimeError("fixture missing action node to tamper")
    target_action = action_ids[0]
    
    # 找到scenario节点
    scenario_ids = {n["id"] for n in g["nodes"] if n.get("type") == "scenario"}
    if not scenario_ids:
        raise RuntimeError("fixture missing scenario node")
    
    # 剥去所有从scenario出发的边（阻断action反向到scenario的路径）
    g["edges"] = [
        e for e in g["edges"]
        if e.get("from") not in scenario_ids
    ]
    dump(gp, g)


def tamper_action_no_fact(root: Path) -> None:
    """让一个action节点无法反向到达任何fact节点."""
    gp = root / "opportunity" / "reasoning_canvas_graph.json"
    g = load(gp)
    
    action_ids = [n["id"] for n in g["nodes"] if n.get("type") == "action"]
    if not action_ids:
        raise RuntimeError("fixture missing action node to tamper")
    target_action = action_ids[0]
    
    # 找到所有fact节点
    fact_ids = {n["id"] for n in g["nodes"] if n.get("type") == "fact"}
    if not fact_ids:
        raise RuntimeError("fixture missing fact nodes")
    
    # 剥去所有从fact出发的边
    g["edges"] = [
        e for e in g["edges"]
        if e.get("from") not in fact_ids
    ]
    dump(gp, g)


CASES: list[dict] = [
    {
        "id":              "g3__opportunity_no_fact",
        "tamper":          tamper_opportunity_no_fact,
        "expect_keywords": ("[guardrail_4]", "no inbound edge from fact"),
    },
    {
        "id":              "g3__action_no_gap_no_opp",
        "tamper":          tamper_action_no_gap_no_opp,
        "expect_keywords": ("[guardrail_5_5]", "cannot BFS-reverse reach any gap or opportunity"),
    },
    {
        "id":              "g3__action_no_scenario",
        "tamper":          tamper_action_no_scenario,
        "expect_keywords": ("[guardrail_7]", "missing reverse-reachable node types", "scenario"),
    },
    {
        "id":              "g3__action_no_fact",
        "tamper":          tamper_action_no_fact,
        "expect_keywords": ("[guardrail_7]", "missing reverse-reachable node types", "fact"),
    },
]


def baseline_passes(real_root: Path, tmp_root: Path) -> tuple[bool, str]:
    """g3 baseline: g1数据在P6-A规则下应0 issue + ≤N warnings."""
    mirror(real_root, tmp_root)
    rc, out = run_validator(tmp_root)
    
    # rc=0表示无issue（warnings不影响exit code）
    if rc != 0:
        return False, f"baseline canvas validator failed (rc={rc}):\n{out}"
    
    # 统计warning数量
    warning_count = out.count("!")
    if warning_count > BASELINE_WARNING_THRESHOLD:
        return False, (
            f"baseline warning count ({warning_count}) exceeds threshold "
            f"({BASELINE_WARNING_THRESHOLD}):\n{out}"
        )
    
    return True, f"baseline: 0 issues, {warning_count} warnings (≤{BASELINE_WARNING_THRESHOLD})"


def run_case(case: dict, real_root: Path, tmp_root: Path) -> tuple[bool, str]:
    """tamper case: validator应产生warning且包含期望的关键字."""
    mirror(real_root, tmp_root)
    case["tamper"](tmp_root)
    rc, out = run_validator(tmp_root)
    
    # P6-A guardrails违反应产生warning，但不应使rc!=0（仍是contract-pass）
    # 检查output中是否包含期望的warning关键字
    missing = [k for k in case["expect_keywords"] if k not in out]
    if missing:
        return False, (
            f"validator output missing expected keyword(s) {missing}\n"
            f"--- output ---\n{out}"
        )
    
    return True, ""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-root", required=True, type=Path)
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()

    real_root = args.artifact_root.resolve()
    if not (real_root / "opportunity" / "reasoning_canvas_graph.json").exists():
        print(f"FAIL  artifact-root missing reasoning_canvas_graph.json: {real_root}", file=sys.stderr)
        sys.exit(2)

    tmp_dir = Path(tempfile.mkdtemp(prefix="canvas_guardrails_regression_"))
    try:
        tmp_root = tmp_dir / "artifact_root"

        ok, msg = baseline_passes(real_root, tmp_root)
        if not ok:
            print(f"FAIL  g3 baseline:\n{msg}")
            sys.exit(3)
        print(f"PASS  g3_baseline  {msg}")

        failures: list[str] = []
        for case in CASES:
            ok, msg = run_case(case, real_root, tmp_root)
            if ok:
                print(f"PASS  {case['id']}  validator caught guardrail violation")
            else:
                failures.append(f"{case['id']}\n{msg}")
                print(f"FAIL  {case['id']}\n{msg}")

        if failures:
            print(f"\n{len(failures)} canvas guardrails regression case(s) FAILED")
            sys.exit(4)
        print(f"\nALL {len(CASES)} guardrails regression cases PASS (g3 baseline + 4 tamper)")
    finally:
        if not args.keep:
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()