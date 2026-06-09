"""B3.5 — all-ready fixture must produce zero-gap green chain.

Runs the F-case smoke harness in dry mode on a /tmp scratch root: copies the
g1 healthy upstream, applies the all-ready mutation, rebuilds the chain,
asserts:

  blueprint.qualityEval.overallPass    = True
  action_plan.qualityEval.overallPass  = True   (derivation=b1_superset)
  action_plan.handoffTallies.blocked   = 0
  every executionHandoff.status        = "ready"
  materialGapsRollup is empty

Treats absent g1 fixture / unavailable harness as skip rather than fail.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
HARNESS = (
    ROOT
    / "skills/examples/cross-tenant-smoke/tenant_c_all_ready/case_f_all_ready_smoke.py"
)


def test_all_ready_chain_is_zero_gap(tmp_path: Path):
    if not UPSTREAM.is_dir() or not HARNESS.is_file():
        pytest.skip("g1 upstream or all-ready harness missing")

    work = tmp_path / "tenant_c_all_ready_run"
    res = subprocess.run(
        [sys.executable, str(HARNESS), "--upstream", str(UPSTREAM), "--work", str(work)],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        pytest.fail(
            "all-ready harness failed\n"
            f"STDOUT:\n{res.stdout[-2000:]}\nSTDERR:\n{res.stderr[-2000:]}"
        )

    plan = json.loads((work / "opportunity/opportunity_action_plan.json").read_text(encoding="utf-8"))
    qe = plan.get("qualityEval") or {}
    assert qe.get("overallPass") is True, f"action plan not all-ready: {qe}"
    assert qe.get("derivation") == "b1_superset"
    assert qe.get("issueCount") == 0, f"all-ready issueCount expected 0: {qe}"
    assert plan.get("handoffTallies", {}).get("blocked") == 0
    assert not plan.get("materialGapsRollup")

    bp = json.loads((work / "blueprints/execution_blueprint.json").read_text(encoding="utf-8"))
    for b in bp.get("blueprints") or []:
        bqe = b.get("qualityEval") or {}
        if bqe:
            assert bqe.get("overallPass") is True, f"blueprint {b.get('blueprintId')} not green"

    for opp in plan.get("opportunityHandoffs") or []:
        for h in opp.get("executionHandoffs") or []:
            assert h.get("status") == "ready", (
                f"all-ready run produced non-ready handoff {h.get('handoffId')}: {h.get('status')}"
            )