#!/usr/bin/env python3
"""canvas_contract_regression.py — tamper-regression for reasoning_canvas_graph.

Goal: prove that validate_reasoning_canvas catches structural breakage of the
canvas graph contract (schemaVersion / forbidden direct edges / action orphan
/ blocks pointing at a ready node), so future hand-edits cannot silently let
a corrupt canvas pass.

Cases (4 total):
  - canvas__schema_version_bump     bump schemaVersion to a non-canonical value
  - canvas__direct_demand_to_action insert a demand -> action edge bypass
  - canvas__action_orphan           strip all inbound edges of one action node
  - canvas__blocks_targets_ready    flip a blocks-edge target status to ready

Usage:
    python3 content_os/scripts/canvas_contract_regression.py --artifact-root <root>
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

def tamper_schema_version_bump(root: Path) -> None:
    gp = root / "opportunity" / "reasoning_canvas_graph.json"
    g = load(gp)
    g["schemaVersion"] = "0.99.0"
    dump(gp, g)


def tamper_direct_demand_to_action(root: Path) -> None:
    gp = root / "opportunity" / "reasoning_canvas_graph.json"
    g = load(gp)
    demand_id = next((n["id"] for n in g["nodes"] if n.get("type") == "demand"), None)
    action_id = next((n["id"] for n in g["nodes"] if n.get("type") == "action"), None)
    if not demand_id or not action_id:
        raise RuntimeError("fixture missing demand or action node to tamper")
    g["edges"].append({
        "id":           "regression__demand_to_action_direct",
        "from":         demand_id,
        "to":           action_id,
        "relationType": "supports",
        "weight":       0.5,
        "evidenceRefs": [],
        "ruleId":       "__regression_fabricated__",
    })
    dump(gp, g)


def tamper_action_orphan(root: Path) -> None:
    gp = root / "opportunity" / "reasoning_canvas_graph.json"
    g = load(gp)
    action_ids = [n["id"] for n in g["nodes"] if n.get("type") == "action"]
    if not action_ids:
        raise RuntimeError("fixture missing action node to tamper")
    target = action_ids[0]
    g["edges"] = [e for e in g["edges"] if e.get("to") != target]
    dump(gp, g)


def tamper_blocks_targets_ready(root: Path) -> None:
    gp = root / "opportunity" / "reasoning_canvas_graph.json"
    g = load(gp)
    blocks_edge = next((e for e in g["edges"] if e.get("relationType") == "blocks"), None)
    if not blocks_edge:
        raise RuntimeError("fixture missing 'blocks' edge to tamper")
    target = blocks_edge["to"]
    for n in g["nodes"]:
        if n.get("id") == target:
            n["status"] = "ready"
            break
    dump(gp, g)


CASES: list[dict] = [
    {
        "id":              "canvas__schema_version_bump",
        "tamper":          tamper_schema_version_bump,
        "expect_keywords": ("schemaVersion mismatch",),
    },
    {
        "id":              "canvas__direct_demand_to_action",
        "tamper":          tamper_direct_demand_to_action,
        "expect_keywords": ("forbidden direct",),
    },
    {
        "id":              "canvas__action_orphan",
        "tamper":          tamper_action_orphan,
        "expect_keywords": ("has no inbound edge",),
    },
    {
        "id":              "canvas__blocks_targets_ready",
        "tamper":          tamper_blocks_targets_ready,
        "expect_keywords": ("blocked nodes must not be ready/supported",),
    },
]


def baseline_passes(real_root: Path, tmp_root: Path) -> tuple[bool, str]:
    mirror(real_root, tmp_root)
    rc, out = run_validator(tmp_root)
    if rc != 0:
        return False, f"baseline canvas validator failed (rc={rc}):\n{out}"
    return True, ""


def run_case(case: dict, real_root: Path, tmp_root: Path) -> tuple[bool, str]:
    mirror(real_root, tmp_root)
    case["tamper"](tmp_root)
    rc, out = run_validator(tmp_root)
    if rc == 0:
        return False, f"validator should have failed but exited 0\n--- output ---\n{out}"
    missing = [k for k in case["expect_keywords"] if k not in out]
    if missing:
        return False, (
            f"validator failed (rc={rc}) but missing expected keyword(s) {missing}\n"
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

    tmp_dir = Path(tempfile.mkdtemp(prefix="canvas_regression_"))
    try:
        tmp_root = tmp_dir / "artifact_root"

        ok, msg = baseline_passes(real_root, tmp_root)
        if not ok:
            print(f"FAIL  baseline (clean mirror) does not pass:\n{msg}")
            sys.exit(3)
        print("PASS  baseline (clean mirror) reasoning_canvas validator green")

        failures: list[str] = []
        for case in CASES:
            ok, msg = run_case(case, real_root, tmp_root)
            if ok:
                print(f"PASS  {case['id']}  validator caught tampering")
            else:
                failures.append(f"{case['id']}\n{msg}")
                print(f"FAIL  {case['id']}\n{msg}")

        if failures:
            print(f"\n{len(failures)} canvas regression case(s) FAILED")
            sys.exit(4)
        print(f"\nALL {len(CASES)} canvas regression cases PASS")
    finally:
        if not args.keep:
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()