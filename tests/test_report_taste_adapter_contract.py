from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
BUILDER = ROOT / "skills/core/report-taste-adapter/scripts/build_report_taste_adapter.py"


def test_report_taste_adapter_outputs_business_artifacts_without_new_scoring(tmp_path: Path) -> None:
    if not G1.is_dir():
        pytest.skip("g1 fixture missing")

    import shutil
    work_root = tmp_path / "work"
    shutil.copytree(G1, work_root, dirs_exist_ok=True)

    result = subprocess.run(
        [sys.executable, "-B", str(BUILDER), "--artifact-root", str(work_root)],
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    md_path = work_root / "insight/insight_report_taste.md"
    html_path = work_root / "insight/insight_report_artifact.html"
    assert md_path.exists()
    assert html_path.exists()

    md = md_path.read_text(encoding="utf-8")
    html = html_path.read_text(encoding="utf-8")
    blob = md + "\n" + html

    assert "一句话判断" in md
    assert "本轮证据覆盖范围" in md
    assert "ev_" in blob or "ds_" in blob or "ts_" in blob
    assert "<!doctype html>" in html.lower()

    forbidden = ("opportunityId", "rankedOpportunityCards", "scoreBand", "baseScore", "clientAdjustedScore")
    for token in forbidden:
        assert token not in blob
