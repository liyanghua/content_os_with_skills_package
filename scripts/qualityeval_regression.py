#!/usr/bin/env python3
"""qualityeval_regression.py — tamper-regression for qualityEval derivation.

Goal: prove that qualityEval in execution_blueprint.json /
opportunity_action_plan.json is *derived* from materialGaps × gap_impact_map
× handoff state, NOT hardcoded. We do this by mirroring an artifact-root
into a tmp dir, mutating one file, running the corresponding validator,
and asserting that the validator (a) exits non-zero and (b) prints an
expected mismatch keyword.

Why this matters: the validators already recompute qualityEval and compare
it against the declared one. This script simply codifies that contract as
a repeatable check, so future hand-edits or regressions trip immediately.

Cases (4 total):
  - blueprint__fake_green                 force qualityEval green; gaps unchanged
  - blueprint__lie_issue_count_high       inflate qualityEval.issueCount
  - action_plan__fake_green_after_block   block a handoff but keep qualityEval green
  - action_plan__lie_issue_count_high     inflate qualityEval.issueCount

Usage:
    python3 content_os/scripts/qualityeval_regression.py --artifact-root <root>
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

REPO = Path(__file__).resolve().parents[1]
SKILLS = REPO / "skills"
BP_VALIDATE = SKILLS / "reasoning" / "opportunity-execution-blueprint" / "scripts" / "validate_execution_blueprint.py"
AP_VALIDATE = SKILLS / "core" / "opportunity-action-plan" / "scripts" / "validate_opportunity_action_plan.py"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def dump(p: Path, payload) -> None:
    p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def mirror(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def run_validator(script: Path, root: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(script), "--artifact-root", str(root)],
        capture_output=True, text=True
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


# ---------------------------------------------------------------------------
# tamper functions
# ---------------------------------------------------------------------------

def tamper_blueprint_fake_green(root: Path) -> None:
    bp_path = root / "blueprints" / "execution_blueprint.json"
    payload = load(bp_path)
    payload["qualityEval"] = {
        "overallPass": True,
        "score": 100,
        "warningCount": 0,
        "issueCount": 0,
        "issues": [],
        "warnings": [],
    }
    dump(bp_path, payload)


def tamper_blueprint_lie_issue_count_high(root: Path) -> None:
    bp_path = root / "blueprints" / "execution_blueprint.json"
    payload = load(bp_path)
    qe = payload.get("qualityEval") or {}
    qe["issueCount"] = 99
    qe["issues"] = (qe.get("issues") or []) + ["__regression_fabricated__"]
    qe["overallPass"] = False
    payload["qualityEval"] = qe
    dump(bp_path, payload)


def tamper_action_plan_fake_green_after_block(root: Path) -> None:
    """Reverse-direction tamper for the post-P0-1 world.

    After the build's promote_blocked_by_gaps step runs, no ready handoff is
    left carrying a high+blocks gap edge — they have all been promoted to
    blocked. So the failure mode we exercise here is the *opposite*: pick
    one already-blocked handoff, lie that it's ready (clear blockedReasons,
    flip its gapImpactGraph edge, fix tallies), but keep qualityEval still
    declaring the original failure counts. The validator must trip on
    issueCount mismatch (declared=N vs derived-from-graph=N-1).
    """
    ap_path = root / "opportunity" / "opportunity_action_plan.json"
    plan = load(ap_path)

    blocking_edge_for: dict[str, dict] = {}
    for edge in plan.get("gapImpactGraph") or []:
        if edge.get("severity") == "high" and edge.get("mode") == "blocks":
            hid = edge.get("handoffId")
            if hid:
                blocking_edge_for[hid] = edge

    target_hid = None
    for opp in plan.get("opportunityHandoffs") or []:
        for ho in opp.get("executionHandoffs") or []:
            if ho.get("status") == "blocked" and ho.get("handoffId") in blocking_edge_for:
                ho["status"] = "ready"
                ho["blockedReasons"] = []
                target_hid = ho.get("handoffId")
                break
        if target_hid:
            break
    if not target_hid:
        raise RuntimeError("no blocked handoff with a high+blocks gap edge to tamper")

    tallies = plan.get("handoffTallies") or {}
    tallies["ready"] = (tallies.get("ready") or 0) + 1
    tallies["blocked"] = max(0, (tallies.get("blocked") or 0) - 1)
    plan["handoffTallies"] = tallies

    for edge in plan.get("gapImpactGraph") or []:
        if edge.get("handoffId") == target_hid:
            edge["handoffStatus"] = "ready"

    dump(ap_path, plan)


def tamper_action_plan_lie_issue_count_high(root: Path) -> None:
    ap_path = root / "opportunity" / "opportunity_action_plan.json"
    plan = load(ap_path)
    qe = plan.get("qualityEval") or {}
    qe["issueCount"] = 99
    qe["issues"] = (qe.get("issues") or []) + ["__regression_fabricated__"]
    plan["qualityEval"] = qe
    dump(ap_path, plan)


CASES: list[dict] = [
    {
        "id": "blueprint__fake_green",
        "validator": BP_VALIDATE,
        "tamper": tamper_blueprint_fake_green,
        "expect_keywords": ("qualityEval.warningCount mismatch with gap_impact_map derivation",),
    },
    {
        "id": "blueprint__lie_issue_count_high",
        "validator": BP_VALIDATE,
        "tamper": tamper_blueprint_lie_issue_count_high,
        "expect_keywords": ("qualityEval.issueCount mismatch with gap_impact_map derivation",),
    },
    {
        "id": "action_plan__fake_green_after_block",
        "validator": AP_VALIDATE,
        "tamper": tamper_action_plan_fake_green_after_block,
        "expect_keywords": ("qualityEval.issueCount mismatch",),
    },
    {
        "id": "action_plan__lie_issue_count_high",
        "validator": AP_VALIDATE,
        "tamper": tamper_action_plan_lie_issue_count_high,
        "expect_keywords": ("qualityEval.issueCount mismatch",),
    },
]


def baseline_passes(real_root: Path, tmp_root: Path) -> tuple[bool, str]:
    mirror(real_root, tmp_root)
    rc1, out1 = run_validator(BP_VALIDATE, tmp_root)
    if rc1 != 0:
        return False, f"baseline blueprint validator failed (rc={rc1}):\n{out1}"
    rc2, out2 = run_validator(AP_VALIDATE, tmp_root)
    if rc2 != 0:
        return False, f"baseline action-plan validator failed (rc={rc2}):\n{out2}"
    return True, ""


def run_case(case: dict, real_root: Path, tmp_root: Path) -> tuple[bool, str]:
    mirror(real_root, tmp_root)
    case["tamper"](tmp_root)
    rc, out = run_validator(case["validator"], tmp_root)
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
    ap.add_argument("--keep", action="store_true",
                    help="keep tmp mirrors for inspection")
    args = ap.parse_args()

    real_root = args.artifact_root.resolve()
    if not (real_root / "blueprints" / "execution_blueprint.json").exists():
        print(f"FAIL  artifact-root missing blueprint: {real_root}", file=sys.stderr)
        sys.exit(2)
    if not (real_root / "opportunity" / "opportunity_action_plan.json").exists():
        print(f"FAIL  artifact-root missing action plan: {real_root}", file=sys.stderr)
        sys.exit(2)

    tmp_dir = Path(tempfile.mkdtemp(prefix="qe_regression_"))
    try:
        tmp_root = tmp_dir / "artifact_root"

        ok, msg = baseline_passes(real_root, tmp_root)
        if not ok:
            print(f"FAIL  baseline (clean mirror) does not pass:\n{msg}")
            sys.exit(3)
        print("PASS  baseline (clean mirror) blueprint+action-plan validators both green")

        failures: list[str] = []
        for case in CASES:
            ok, msg = run_case(case, real_root, tmp_root)
            if ok:
                print(f"PASS  {case['id']}  validator caught tampering")
            else:
                failures.append(f"{case['id']}\n{msg}")
                print(f"FAIL  {case['id']}\n{msg}")

        if failures:
            print(f"\n{len(failures)} qualityEval regression case(s) FAILED")
            sys.exit(4)
        print(f"\nALL {len(CASES)} qualityEval regression cases PASS")
    finally:
        if not args.keep:
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()