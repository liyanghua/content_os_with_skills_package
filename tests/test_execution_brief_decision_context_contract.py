"""P2 close-out: execution briefs must reverse-resolve decision context.

Brief validators must prove that ready items can reach their required
five-dimension trace and blocked items can reach the blocking material gap.
Field presence alone is not enough for Hermes acceptance.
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
TITLE_VALIDATOR = ROOT / "skills/execution/title-optimizer/scripts/validate_title_optimizer_brief.py"
MAIN_IMAGE_VALIDATOR = ROOT / "skills/execution/main-image-spec/scripts/validate_main_image_spec_brief.py"


def _stage(tmp_path: Path) -> Path:
    if not G1.is_dir() or not TITLE_VALIDATOR.is_file() or not MAIN_IMAGE_VALIDATOR.is_file():
        pytest.skip("g1 fixture or brief validators missing")
    work = tmp_path / "g1_copy"
    shutil.copytree(G1, work)
    return work


def _run(script: Path, root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(script), "--artifact-root", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_ready_item_rejects_wrong_decision_context_ref(tmp_path: Path) -> None:
    work = _stage(tmp_path)
    brief_path = work / "execution/title-optimizer_brief.json"
    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    brief["items"][0]["decisionContextRef"] = (
        "execution/title-optimizer_brief.json#decisionContextRoot/opportunity_missing"
    )
    _write_json(brief_path, brief)

    result = _run(TITLE_VALIDATOR, work)
    blob = result.stdout + result.stderr
    assert result.returncode != 0, blob
    assert "decisionContextRef" in blob


def test_ready_item_rejects_missing_required_dimension_trace(tmp_path: Path) -> None:
    work = _stage(tmp_path)
    bp_path = work / "blueprints/execution_blueprint.json"
    bp = json.loads(bp_path.read_text(encoding="utf-8"))
    fdt = bp["blueprints"][0]["sourceTrace"]["fiveDimensionTrace"]
    fdt["demand"]["qualityStatus"] = "missing"
    fdt["demand"]["signalIds"] = []
    fdt["demand"]["evidenceIds"] = []
    _write_json(bp_path, bp)

    result = _run(TITLE_VALIDATOR, work)
    blob = result.stdout + result.stderr
    assert result.returncode != 0, blob
    assert "requiredDimensions" in blob or "demand" in blob


def test_blocked_item_rejects_gap_ref_without_blocking_edge(tmp_path: Path) -> None:
    work = _stage(tmp_path)
    brief_path = work / "execution/main-image-spec_brief.json"
    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    assert brief["items"], "g1 main-image brief should contain a blocked item"
    brief["items"][0]["materialGapRefs"][0]["gapId"] = "missing_gap_id"
    _write_json(brief_path, brief)

    result = _run(MAIN_IMAGE_VALIDATOR, work)
    blob = result.stdout + result.stderr
    assert result.returncode != 0, blob
    assert "gapId" in blob
