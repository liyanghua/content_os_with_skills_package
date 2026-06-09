#!/usr/bin/env python3
"""new-product-validation brief builder — thin shell over execution_brief_lib."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

THIS = Path(__file__).resolve()
sys.path.insert(0, str(THIS.parents[2] / "_shared"))

from execution_brief_lib import write_brief  # noqa: E402

SKILL_ID = "new-product-validation"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-root", required=True, type=Path)
    args = ap.parse_args()
    out = write_brief(SKILL_ID, args.artifact_root)
    print(f"OK  wrote {out}")


if __name__ == "__main__":
    main()