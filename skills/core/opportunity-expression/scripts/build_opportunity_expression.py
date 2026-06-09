#!/usr/bin/env python3
"""opportunity-expression — build expression docs for one or all skill ids.

Reads execution/<skillId>_brief.json + canonical upstream docs, resolves every
ptr in slice, assembles a deterministic prompt from templates/prompt_templates.json,
and emits expression/<skillId>_expression.json.

This script never calls any LLM. The downstream runtime (hermes / openclaw)
is expected to feed `draftPrompt` into its own model.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

THIS = Path(__file__).resolve()
sys.path.insert(0, str(THIS.parent))

from expression_lib import (  # noqa: E402
    ALL_SKILL_IDS,
    SKILL_REGISTRY,
    detect_default_templates_path,
    write_expression,
)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build opportunity-expression artifacts")
    p.add_argument("--artifact-root", required=True, type=Path)
    p.add_argument("--skill-id", default=None,
                   help=f"build for one skillId; default: build for all of {','.join(ALL_SKILL_IDS)}")
    p.add_argument("--templates", type=Path, default=None,
                   help="override path to prompt_templates.json (default: skill templates/)")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    templates = args.templates or detect_default_templates_path(THIS.parent)

    targets = [args.skill_id] if args.skill_id else list(ALL_SKILL_IDS)
    for sid in targets:
        if sid not in SKILL_REGISTRY:
            print(f"ERROR: unknown skillId {sid}", file=sys.stderr)
            sys.exit(2)

    for sid in targets:
        try:
            out = write_expression(sid, args.artifact_root, templates)
        except FileNotFoundError as e:
            print(f"SKIP  {sid}: {e}")
            continue
        print(f"OK  wrote {out}")


if __name__ == "__main__":
    main()