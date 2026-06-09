from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "skills/core/data-collection/scripts/validate_mediacrawler_manifest.py"
RAW_TEMPLATE = ROOT / "skills/core/data-collection/templates/raw_data_manifest.json"
COLLECTION_TEMPLATE = ROOT / "skills/core/data-collection/templates/collection_plan.json"


def test_mediacrawler_templates_do_not_require_inner_content_os_runtime() -> None:
    for arg, path in (
        ("--collection-plan", COLLECTION_TEMPLATE),
        ("--raw-manifest", RAW_TEMPLATE),
    ):
        result = subprocess.run(
            [sys.executable, str(VALIDATOR), arg, str(path)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr

