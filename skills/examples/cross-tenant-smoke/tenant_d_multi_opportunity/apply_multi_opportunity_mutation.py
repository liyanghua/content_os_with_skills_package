"""apply_multi_opportunity_mutation.py

Idempotent mutation script for the multi-opportunity smoke fixture (case G).

Given an artifact-root that holds a healthy upstream snapshot (insight +
reasoning + opportunity + strategy), mutate `strategy/resolved_parameter_pack
.json` to add a second themeAnchor + flip themeClusteringPolicy.fallbackMode
to "preserve_taxonomy_split", so build_insight_report no longer collapses the
shelf-consistency cluster (threads 003/004/005) into the high-scalp cluster
(threads 001/002/006). This produces N≥2 candidate cards downstream without
touching code.

The mutation does NOT regenerate the chain itself — case_g_multi_opportunity
_smoke.py runs build_insight_report → build_opportunity_cards → build_score
_gate_result → build_execution_blueprint → build_opportunity_action_plan →
seven briefs → opportunity-expression on the mutated root. Re-running this
script on the same root is safe (idempotent).

Usage:
    python3 apply_multi_opportunity_mutation.py --artifact-root /path/to/tenant_d
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


SECONDARY_ANCHOR = {
    "themeKey": "shelf_consistency_chain",
    "label": "货架承接与视觉承诺一致性",
    "terms": [
        "货架承接",
        "货架商品化",
        "视觉承诺",
        "商品化承接",
        "差异化",
    ],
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
    touches = {"anchor_added": 0, "fallback_set": 0, "default_fallback_set": 0}

    taxonomy = doc.setdefault("opportunityThemeTaxonomy", {})
    anchors = taxonomy.setdefault("themeAnchors", [])
    if not any(
        isinstance(a, dict) and a.get("themeKey") == SECONDARY_ANCHOR["themeKey"]
        for a in anchors
    ):
        anchors.append(dict(SECONDARY_ANCHOR))
        touches["anchor_added"] = 1

    if taxonomy.get("defaultThemeFallback") != "preserve_taxonomy_split":
        taxonomy["defaultThemeFallback"] = "preserve_taxonomy_split"
        touches["default_fallback_set"] = 1

    policy = doc.setdefault("themeClusteringPolicy", {})
    if policy.get("fallbackMode") != "preserve_taxonomy_split":
        policy["fallbackMode"] = "preserve_taxonomy_split"
        touches["fallback_set"] = 1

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
        "OK  multi-opportunity mutation applied  "
        f"anchor_added={touches['anchor_added']} "
        f"fallback_set={touches['fallback_set']} "
        f"default_fallback_set={touches['default_fallback_set']}  "
        f"root={root}"
    )


if __name__ == "__main__":
    main()