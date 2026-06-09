"""B3.8 — openclaw / hermes descriptor adapters must report drift=0.

Both adapters expose a `--check` mode that exits non-zero on drift and prints
"drift={N}" on the last line. The contract:

  - openclaw_loader.py --check  -> exit 0  AND  "drift=0"
  - hermes_loader.py   --check  -> exit 0  AND  "drift=0"

A change-detector test would assert specific descriptor contents. This is an
invariant test: as long as derived YAML/manifests are kept in sync with the
canonical source, both checks return drift=0. Adding new skills cannot
regress this; only forgetting to re-derive can.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
OPENCLAW = ROOT / "skills/adapters/openclaw_loader.py"
HERMES = ROOT / "skills/adapters/hermes_loader.py"


def _check(script: Path) -> tuple[int, str]:
    if not script.is_file():
        pytest.skip(f"missing adapter script {script}")
    res = subprocess.run(
        [sys.executable, str(script), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return res.returncode, (res.stdout or "") + (res.stderr or "")


def _drift_value(blob: str) -> int | None:
    m = re.search(r"drift\s*=\s*(\d+)", blob)
    return int(m.group(1)) if m else None


def test_openclaw_loader_no_drift():
    code, blob = _check(OPENCLAW)
    drift = _drift_value(blob)
    assert code == 0, f"openclaw_loader --check exit={code}\n{blob[-500:]}"
    assert drift == 0, f"openclaw_loader drift={drift}\n{blob[-500:]}"


def test_hermes_loader_no_drift():
    code, blob = _check(HERMES)
    drift = _drift_value(blob)
    assert code == 0, f"hermes_loader --check exit={code}\n{blob[-500:]}"
    assert drift == 0, f"hermes_loader drift={drift}\n{blob[-500:]}"