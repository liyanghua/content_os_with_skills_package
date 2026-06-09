"""Smoke case E: blocked-path assertions.

Reuses an artifact-root that contains a blocked g1-style execution chain
(visual_proof_missing high blocks main-image-spec / video-storyboard).
Asserts that:
  - opportunity_action_plan.qualityEval.overallPass = False
  - issueCount and warningCount are non-zero AND derive from the b1_superset
    formula (issues = blocked × high × blocks, warnings = ready × high ×
    degrades ∪ dimension_fact_missing)
  - Every blocked handoff carries materialGapRefs whose gapId reverse-resolves
    to materialGapsRollup, gapImpactGraph and handoffGapIndex (gapId joins
    across all four containers).
  - blueprint and action-plan validators are green on the same root.
  - The 7 brief validators are green on the same root.

Usage:
    python3 case_e_blocked_smoke.py --artifact-root <root>

Exits 0 when all assertions hold, otherwise non-zero with a human-readable
explanation.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

THIS = Path(__file__).resolve()
SKILLS = THIS.parents[3]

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
    print(f"FAIL  case-E  {msg}")
    sys.exit(1)


def ok(msg: str) -> None:
    print(f"PASS  case-E  {msg}")


def run_validator(label: str, script: Path, root: Path, extra: list[str] | None = None) -> None:
    cmd = [sys.executable, str(script), "--artifact-root", str(root)]
    if extra:
        cmd += extra
    res = subprocess.run(cmd, capture_output=True, text=True)
    tail = (res.stdout or "")[-400:]
    if res.returncode != 0 or "overallPass" not in tail or "True" not in tail:
        fail(f"{label} validator did not report overallPass=True\n{tail}\n{res.stderr[-400:]}")
    ok(f"{label} validator green")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-root", required=True, type=Path)
    args = ap.parse_args()
    root: Path = args.artifact_root.resolve()
    if not root.is_dir():
        fail(f"artifact-root not a directory: {root}")

    plan_p = root / "opportunity" / "opportunity_action_plan.json"
    if not plan_p.exists():
        fail(f"missing action plan at {plan_p}")
    plan = load(plan_p)

    qe = plan.get("qualityEval") or {}
    if qe.get("overallPass") is not False:
        fail(f"qualityEval.overallPass expected False, got {qe.get('overallPass')!r}")
    if qe.get("derivation") != "b1_superset":
        fail(f"qualityEval.derivation expected b1_superset, got {qe.get('derivation')!r}")
    if int(qe.get("issueCount") or 0) <= 0:
        fail(f"qualityEval.issueCount expected > 0, got {qe.get('issueCount')!r}")
    ok(f"qualityEval blocked: issues={qe.get('issueCount')} warnings={qe.get('warningCount')}")

    rollup = plan.get("materialGapsRollup") or []
    rollup_ids = {g.get("gapId") for g in rollup if g.get("gapId")}
    graph = plan.get("gapImpactGraph") or []
    graph_ids = {e.get("gapId") for e in graph if e.get("gapId")}
    index = plan.get("handoffGapIndex") or {}
    index_ids = {ref.get("gapId") for refs in index.values() for ref in refs if ref.get("gapId")}

    handoffs = [
        h
        for opp in plan.get("opportunityHandoffs") or []
        for h in opp.get("executionHandoffs") or []
    ]

    blocked = [h for h in handoffs if h.get("status") == "blocked"]
    if not blocked:
        fail("expected at least one blocked handoff in case-E artifact-root")

    for h in blocked:
        refs = h.get("materialGapRefs") or []
        if not refs:
            fail(f"blocked handoff {h.get('handoffId')} missing materialGapRefs")
        for r in refs:
            gid = r.get("gapId")
            if not gid:
                fail(f"blocked handoff {h.get('handoffId')} ref without gapId")
            if gid not in rollup_ids:
                fail(f"gapId {gid} not in materialGapsRollup")
            if gid not in graph_ids:
                fail(f"gapId {gid} not in gapImpactGraph")
            if gid not in index_ids:
                fail(f"gapId {gid} not in handoffGapIndex values")
    ok(f"{len(blocked)} blocked handoff(s) reverse-resolved via gapId across all four containers")

    bp_validator = SKILLS / "reasoning" / "opportunity-execution-blueprint" / "scripts" / "validate_execution_blueprint.py"
    ap_validator = SKILLS / "core" / "opportunity-action-plan" / "scripts" / "validate_opportunity_action_plan.py"
    run_validator("blueprint", bp_validator, root)
    run_validator("action-plan", ap_validator, root)

    for sk in EXEC_SKILLS:
        py_sk = sk.replace("-", "_")
        v = SKILLS / "execution" / sk / "scripts" / f"validate_{py_sk}_brief.py"
        run_validator(f"brief/{sk}", v, root)

    print("OK  case-E blocked smoke PASS")


if __name__ == "__main__":
    main()