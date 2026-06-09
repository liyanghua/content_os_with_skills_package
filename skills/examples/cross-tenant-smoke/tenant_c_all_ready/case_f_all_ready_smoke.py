"""Smoke case F: all-ready-path assertions.

Builds a synthetic all-ready tenant from a healthy upstream snapshot, then
asserts the downstream chain produces zero gaps and full green:
  - reset the artifact-root's derived layers (blueprints/execution/expression
    + opportunity_action_plan.*) so the run is reproducible
  - apply the all-ready mutation (visual.confidence=high + missingEvidence=[]
    + demandGapReport=[])
  - build blueprint -> action-plan -> 7 briefs -> expression
  - assert:
        blueprint.qualityEval.overallPass = True
        action_plan.qualityEval.overallPass = True (derivation=b1_superset)
        every handoff status = ready (no blocked / skipped)
        materialGapsRollup empty
        all brief + expression validators green
        the five-dimension trace on every brief reverse-resolves into the
        blueprint sourceTrace

Usage:
    python3 case_f_all_ready_smoke.py --upstream <healthy-root> --work <fresh-dir>

`--work` must be a writable scratch dir (e.g. under /tmp). The upstream root
is copied into it, mutated, and rebuilt; the upstream root is never touched.

Exits 0 when all assertions hold.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

THIS = Path(__file__).resolve()
FIXTURE_DIR = THIS.parent
SKILLS = THIS.parents[3]
MUTATION = FIXTURE_DIR / "apply_all_ready_mutation.py"

EXEC_SKILLS = (
    "title-optimizer",
    "main-image-spec",
    "detail-page-builder",
    "video-storyboard",
    "content-script",
    "link-fission-planner",
    "new-product-validation",
)


def load(p: Path) -> Any:
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def fail(msg: str) -> None:
    print(f"FAIL  case-F  {msg}")
    sys.exit(1)


def ok(msg: str) -> None:
    print(f"PASS  case-F  {msg}")


def run(label: str, cmd: list[str], expect_pass: bool = False) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        fail(f"{label} exited {res.returncode}\n{res.stdout[-400:]}\n{res.stderr[-400:]}")
    out = res.stdout or ""
    if expect_pass and ("overallPass" not in out[-400:] or "True" not in out[-400:]):
        fail(f"{label} did not report overallPass=True\n{out[-400:]}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", required=True, type=Path)
    ap.add_argument("--work", required=True, type=Path)
    args = ap.parse_args()

    upstream: Path = args.upstream.resolve()
    work: Path = args.work.resolve()
    if not upstream.is_dir():
        fail(f"upstream not a directory: {upstream}")

    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(upstream, work)

    for d in ("blueprints", "execution", "expression"):
        p = work / d
        if p.exists():
            shutil.rmtree(p)
        p.mkdir(parents=True, exist_ok=True)
    opp_dir = work / "opportunity"
    for f in opp_dir.glob("opportunity_action_plan.*"):
        f.unlink()

    run("mutation", [sys.executable, str(MUTATION), "--artifact-root", str(work)])

    bp_build = SKILLS / "reasoning" / "opportunity-execution-blueprint" / "scripts" / "build_execution_blueprint.py"
    bp_val = SKILLS / "reasoning" / "opportunity-execution-blueprint" / "scripts" / "validate_execution_blueprint.py"
    ap_build = SKILLS / "core" / "opportunity-action-plan" / "scripts" / "build_opportunity_action_plan.py"
    ap_val = SKILLS / "core" / "opportunity-action-plan" / "scripts" / "validate_opportunity_action_plan.py"
    expr_build = SKILLS / "core" / "opportunity-expression" / "scripts" / "build_opportunity_expression.py"
    expr_val = SKILLS / "core" / "opportunity-expression" / "scripts" / "validate_opportunity_expression.py"

    run("build blueprint", [sys.executable, str(bp_build), "--artifact-root", str(work)])
    run("build action-plan", [sys.executable, str(ap_build), "--artifact-root", str(work)])

    bp = load(work / "blueprints" / "execution_blueprint.json")
    plan = load(work / "opportunity" / "opportunity_action_plan.json")

    if (bp.get("qualityEval") or {}).get("overallPass") is not True:
        fail(f"blueprint.qualityEval.overallPass expected True, got {bp.get('qualityEval')}")
    qe = plan.get("qualityEval") or {}
    if qe.get("overallPass") is not True:
        fail(f"action_plan.qualityEval.overallPass expected True, got {qe}")
    if qe.get("derivation") != "b1_superset":
        fail(f"action_plan.qualityEval.derivation expected b1_superset, got {qe.get('derivation')!r}")
    if int(qe.get("issueCount") or 0) != 0 or int(qe.get("warningCount") or 0) != 0:
        fail(f"action_plan.qualityEval expected zero issues/warnings, got {qe}")
    ok("blueprint + action-plan qualityEval both green (b1_superset)")

    if plan.get("materialGapsRollup"):
        fail(f"materialGapsRollup expected empty, got {len(plan['materialGapsRollup'])} entries")

    handoffs = [
        h
        for opp in plan.get("opportunityHandoffs") or []
        for h in opp.get("executionHandoffs") or []
    ]
    bad = [h.get("handoffId") for h in handoffs if h.get("status") != "ready"]
    if bad:
        fail(f"all handoffs expected ready, blocked/skipped: {bad}")
    ok(f"all {len(handoffs)} handoffs ready")

    run("validate blueprint", [sys.executable, str(bp_val), "--artifact-root", str(work)], expect_pass=True)
    run("validate action-plan", [sys.executable, str(ap_val), "--artifact-root", str(work)], expect_pass=True)

    five_dim = None
    for b in bp.get("blueprints") or []:
        five_dim = ((b.get("sourceTrace") or {}).get("fiveDimensionTrace")) or five_dim
    if not five_dim or set(five_dim) < {"demand", "trend", "visual", "metric", "shelf"}:
        fail(f"blueprint sourceTrace.fiveDimensionTrace incomplete: {sorted(five_dim or {})}")

    for sk in EXEC_SKILLS:
        py_sk = sk.replace("-", "_")
        run(f"build brief/{sk}", [sys.executable, str(SKILLS / "execution" / sk / "scripts" / f"build_{py_sk}_brief.py"), "--artifact-root", str(work)])
        run(f"validate brief/{sk}", [sys.executable, str(SKILLS / "execution" / sk / "scripts" / f"validate_{py_sk}_brief.py"), "--artifact-root", str(work)], expect_pass=True)

        brief = load(work / "execution" / f"{sk}_brief.json")
        dcr = brief.get("decisionContextRoot") or {}
        if not dcr:
            fail(f"brief/{sk} missing decisionContextRoot")
        for opp_id, payload in dcr.items():
            if not (payload or {}).get("fiveDimensionTraceRef"):
                fail(f"brief/{sk} decisionContextRoot[{opp_id}] missing fiveDimensionTraceRef")
            if not (payload or {}).get("scoreSnapshotRef"):
                fail(f"brief/{sk} decisionContextRoot[{opp_id}] missing scoreSnapshotRef")
        for it in brief.get("items") or []:
            tc = it.get("traceCoverage") or {}
            for dim in tc.get("requiredDimensions") or []:
                if dim not in five_dim:
                    fail(f"brief/{sk} required dimension {dim} not resolvable in blueprint fiveDimensionTrace")
    ok("7 briefs green + required dimensions reverse-resolve to blueprint trace")

    run("build expression", [sys.executable, str(expr_build), "--artifact-root", str(work)])
    for sk in EXEC_SKILLS:
        run(f"validate expression/{sk}", [sys.executable, str(expr_val), "--artifact-root", str(work), "--skill-id", sk], expect_pass=True)
    ok("7 expression products green")

    print("OK  case-F all-ready smoke PASS")


if __name__ == "__main__":
    main()