#!/usr/bin/env python3
"""new-product-validation brief validator — thin shell over execution_brief_lib."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

THIS = Path(__file__).resolve()
sys.path.insert(0, str(THIS.parents[2] / "_shared"))

from execution_brief_lib import print_validate_result  # noqa: E402

SKILL_ID = "new-product-validation"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-root", required=True, type=Path)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    sys.exit(print_validate_result(SKILL_ID, args.artifact_root, args.strict))


if __name__ == "__main__":
    main()