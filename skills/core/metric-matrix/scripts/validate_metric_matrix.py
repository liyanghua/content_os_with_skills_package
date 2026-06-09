#!/usr/bin/env python3
"""Validate observed metric matrix artifacts and ownership separation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def normalized_set(values: Any) -> set[str]:
    return {str(item).strip().casefold() for item in as_list(values) if str(item).strip()}


def validate(artifact_root: Path) -> tuple[bool, list[str], dict[str, Any]]:
    issues: list[str] = []
    matrix_path = artifact_root / "metrics/metric_matrix.json"
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    if not matrix_path.exists():
        return False, ["missing artifact: metrics/metric_matrix.json"], {}
    matrix = load_json(matrix_path)
    resolved = load_json(resolved_path) if resolved_path.exists() else {}
    identity = resolved.get("enterpriseIdentity") if isinstance(resolved.get("enterpriseIdentity"), dict) else {}
    own_brands = normalized_set(identity.get("ownBrandNames")) | normalized_set(identity.get("ownBrandAliases"))
    own_shops = normalized_set(identity.get("ownShopNames"))
    own_ids = normalized_set(identity.get("ownShopIds"))

    for group in ("contentEngagement", "marketCompetition", "ownProductPerformance", "dataQuality", "qualityEval"):
        if group not in matrix:
            issues.append(f"missing metric matrix group: {group}")

    competitors = matrix.get("marketCompetition", {}).get("trueCompetitors", {})
    for key in ("topRevenueGoods", "topGrowthGoods"):
        for item in as_list(competitors.get(key)):
            if not isinstance(item, dict):
                issues.append(f"{key} contains non-object metric row")
                continue
            brand = str(item.get("brandName") or "").strip().casefold()
            shop = str(item.get("shopName") or "").strip().casefold()
            shop_id = str(item.get("shopId") or "").strip().casefold()
            if brand in own_brands or shop in own_shops or shop_id in own_ids:
                issues.append("own brand cannot appear in true competitor metrics")

    resolution = matrix.get("marketCompetition", {}).get("ownershipResolution", {})
    for conflict in as_list(resolution.get("ownershipConflicts")):
        if isinstance(conflict, dict) and conflict.get("qualityStatus") != "ownershipConflict":
            issues.append("ownership conflict rows must keep ownershipConflict qualityStatus")

    quality = matrix.get("qualityEval") if isinstance(matrix.get("qualityEval"), dict) else {}
    if quality.get("overallPass") is not True:
        issues.append("metric matrix qualityEval.overallPass is not true")
    summary = {
        "overallPass": not issues,
        "contentCount": matrix.get("contentEngagement", {}).get("summary", {}).get("contentCount", 0),
        "ownershipConflictCount": len(as_list(resolution.get("ownershipConflicts"))),
        "ownGoodsCount": matrix.get("ownProductPerformance", {}).get("summary", {}).get("ownGoodsCount", 0),
    }
    return not issues, issues, summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate observed metric matrix.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    ok, issues, summary = validate(args.artifact_root)
    for issue in issues:
        print(f"ISSUE: {issue}")
    print(f"overallPass={ok} summary={json.dumps(summary, ensure_ascii=False)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
