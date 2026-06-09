"""apply_enumerate_mode_mutation.py

Idempotent mutation script for the enumerate-threads smoke fixture (case H / H2).

Given an artifact-root that holds a healthy upstream snapshot, mutate
`strategy/resolved_parameter_pack.json` to set
`crossInsightDiscoveryPolicy.mode = "enumerate"` (with sane defaults), so
build_insight_report switches from the legacy 6-template path to the
cartesian-enumerate path. This fattens the candidate-thread pool from 6 to
maxThreads (default 24) without touching code.

The mutation does NOT regenerate the chain — case_h_enumerate_threads_smoke
.py / case_h2_enumerate_plus_split_smoke.py run the full chain on the
mutated root. Re-running this script on the same root is safe (idempotent).

Usage:
    python3 apply_enumerate_mode_mutation.py --artifact-root /path/to/tenant_e
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ENUMERATE_DEFAULTS: dict[str, Any] = {
    "minIntersectStrength": 0.2,
    "termWeight": 1,
    "evidenceWeight": 3,
    "patternBonus": {
        "full_chain_thread": 5,
        "demand_shelf_fit": 3,
        "demand_trend_alignment": 2,
    },
    "mergeJaccardThreshold": 0.65,
    "maxThreads": 24,
    "minThreads": 6,
    "threadIdPrefix": "enumerate",
}


def load(p: Path) -> Any:
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def dump(p: Path, payload: Any) -> None:
    with p.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def mutate_resolved_pack(root: Path) -> dict[str, int]:
    p = root / "strategy" / "resolved_parameter_pack.json"
    if not p.exists():
        raise SystemExit(f"missing resolved_parameter_pack.json at {p}")
    doc = load(p)
    touches = {"mode_set": 0, "enumerate_filled": 0}

    policy = doc.setdefault("crossInsightDiscoveryPolicy", {})
    if policy.get("mode") != "enumerate":
        policy["mode"] = "enumerate"
        touches["mode_set"] = 1

    enumerate_cfg = policy.setdefault("enumerate", {})
    for key, default in ENUMERATE_DEFAULTS.items():
        if key not in enumerate_cfg:
            enumerate_cfg[key] = (
                dict(default) if isinstance(default, dict) else default
            )
            touches["enumerate_filled"] += 1

    dump(p, doc)
    return touches


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-root", required=True, type=Path)
    args = ap.parse_args()
    root: Path = args.artifact_root.resolve()
    if not root.is_dir():
        raise SystemExit(f"artifact-root not a directory: {root}")
    touches = mutate_resolved_pack(root)
    print(
        "OK  enumerate-mode mutation applied  "
        f"mode_set={touches['mode_set']} "
        f"enumerate_filled={touches['enumerate_filled']}  "
        f"root={root}"
    )


if __name__ == "__main__":
    main()