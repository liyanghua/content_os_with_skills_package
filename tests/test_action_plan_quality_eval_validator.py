"""P2 close-out: action-plan qualityEval must be strictly derived by B1.

The validator is the last line of defense against fake-green action plans.
It must reject both count drift and derivation drift in the active schema.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
VALIDATOR = ROOT / "skills/core/opportunity-action-plan/scripts/validate_opportunity_action_plan.py"


def _stage(tmp_path: Path) -> Path:
    if not G1.is_dir() or not VALIDATOR.is_file():
        pytest.skip("g1 fixture or action-plan validator missing")
    work = tmp_path / "g1_copy"
    shutil.copytree(G1, work)
    return work


def _run(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(VALIDATOR), "--artifact-root", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )


def _write_plan(root: Path, plan: dict) -> None:
    path = root / "opportunity/opportunity_action_plan.json"
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_validator_rejects_quality_eval_warning_count_drift(tmp_path: Path) -> None:
    work = _stage(tmp_path)
    plan_path = work / "opportunity/opportunity_action_plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan["qualityEval"]["warningCount"] = int(plan["qualityEval"].get("warningCount") or 0) + 1
    _write_plan(work, plan)

    result = _run(work)
    blob = result.stdout + result.stderr
    assert result.returncode != 0, blob
    assert "warningCount" in blob


def test_validator_rejects_quality_eval_derivation_drift(tmp_path: Path) -> None:
    work = _stage(tmp_path)
    plan_path = work / "opportunity/opportunity_action_plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan["qualityEval"]["derivation"] = "compat_v1"
    _write_plan(work, plan)

    result = _run(work)
    blob = result.stdout + result.stderr
    assert result.returncode != 0, blob
    assert "derivation" in blob
