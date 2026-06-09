#!/usr/bin/env python3
"""opportunity-expression validator — checks one or all skillId expression docs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

THIS = Path(__file__).resolve()
sys.path.insert(0, str(THIS.parent))

from expression_lib import ALL_SKILL_IDS, SKILL_REGISTRY, print_validate_result  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Validate opportunity-expression artifacts")
    p.add_argument("--artifact-root", required=True, type=Path)
    p.add_argument("--skill-id", default=None)
    p.add_argument("--strict", action="store_true",
                   help="treat sourceRef-not-found as issue instead of warning")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    targets = [args.skill_id] if args.skill_id else list(ALL_SKILL_IDS)
    for sid in targets:
        if sid not in SKILL_REGISTRY:
            print(f"ERROR: unknown skillId {sid}", file=sys.stderr)
            sys.exit(2)

    rc = 0
    for sid in targets:
        rc |= print_validate_result(sid, args.artifact_root, args.strict)
    sys.exit(rc)


if __name__ == "__main__":
    main()