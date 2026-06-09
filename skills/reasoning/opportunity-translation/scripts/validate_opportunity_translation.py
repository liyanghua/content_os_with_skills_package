#!/usr/bin/env python3
"""Validate opportunity translation action artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


FORBIDDEN_SCORE_KEYS = {"opportunityScore", "weightedScore", "ranking", "rankedOpportunityCards", "priority"}
STRONG_EXECUTION_WORDS = ("直接上线", "正式推广", "正式投入", "立即量产", "立即立项", "必须推进")
ACTION_GROUPS = (
    "ownProductOptimizationActions",
    "newProductActions",
    "contentMarketingActions",
    "shelfRepairActions",
    "capabilityBuildActions",
    "doNotDoYet",
)


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def collect_keys(value: Any) -> set[str]:
    keys: set[str] = set()
    if isinstance(value, dict):
        for key, child in value.items():
            keys.add(str(key))
            keys.update(collect_keys(child))
    elif isinstance(value, list):
        for child in value:
            keys.update(collect_keys(child))
    return keys


def recursive_text(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(recursive_text(child) for child in value.values())
    if isinstance(value, list):
        return " ".join(recursive_text(child) for child in value)
    if isinstance(value, (str, int, float)):
        return str(value)
    return ""


def validate(artifact_root: Path) -> tuple[bool, list[str], dict[str, Any]]:
    issues: list[str] = []
    path = artifact_root / "reasoning/opportunity_directions.json"
    if not path.exists():
        return False, ["missing artifact: reasoning/opportunity_directions.json"], {}
    directions = load_json(path)
    if collect_keys(directions) & FORBIDDEN_SCORE_KEYS:
        issues.append("opportunity translation must not contain score/ranking/priority keys")

    action_mix = directions.get("opportunityActionMix") if isinstance(directions.get("opportunityActionMix"), dict) else {}
    themes = as_list(directions.get("opportunityThemes"))
    if not themes:
        issues.append("opportunityThemes must contain at least one theme")
    for theme in themes:
        if not isinstance(theme, dict):
            issues.append("opportunity theme must be object")
            continue
        theme_id = str(theme.get("themeId") or "<missing>")
        if not as_list(theme.get("linkedInsightThreadIds")):
            issues.append(f"{theme_id} must cite linked insight thread ids")
        if not (as_list(theme.get("sourceEvidenceRefs")) or as_list(theme.get("sourceMetricRefs"))):
            issues.append(f"{theme_id} must cite evidence or metric refs")
        if not as_list(theme.get("recommendedPathOrder")):
            issues.append(f"{theme_id} must contain recommendedPathOrder")
        if not str(theme.get("primaryActionPath") or "").strip():
            issues.append(f"{theme_id} must contain primaryActionPath")
        if "content" in theme_id.lower():
            issues.append(f"{theme_id} must not be a mechanical content-action theme")
    for group in ACTION_GROUPS:
        if group not in action_mix:
            issues.append(f"missing action group: {group}")

    actions = [action for group in ACTION_GROUPS for action in as_list(action_mix.get(group)) if isinstance(action, dict)]
    if not actions:
        issues.append("no opportunity action generated")
    for action in actions:
        action_id = str(action.get("actionId") or "<missing>")
        if not as_list(action.get("sourceInsightThreadIds")):
            issues.append(f"{action_id} must cite source insight thread ids")
        if not (as_list(action.get("sourceEvidenceRefs")) or as_list(action.get("sourceMetricRefs"))):
            issues.append(f"{action_id} must cite evidence or metric refs")
        if not as_list(action.get("executionSteps")):
            issues.append(f"{action_id} must contain execution steps")
        if not str(action.get("validationMetric") or "").strip():
            issues.append(f"{action_id} must contain validation metric")

    if directions.get("enterpriseActionMode") == "ka_default_validation":
        text = recursive_text(actions)
        if any(word in text for word in STRONG_EXECUTION_WORDS):
            issues.append("KA default mode cannot contain strong execution wording")
    for new_action in as_list(action_mix.get("newProductActions")):
        if not isinstance(new_action, dict):
            continue
        text = recursive_text(new_action)
        if "新品验证" not in text and "新 SKU" not in text:
            issues.append("new product action must be framed as validation or new SKU hypothesis")
        if "正式立项" in text or "立即量产" in text:
            issues.append("new product action cannot be formal launch or immediate mass production")

    quality = directions.get("qualityEval") if isinstance(directions.get("qualityEval"), dict) else {}
    if quality.get("overallPass") is not True:
        issues.append("opportunity translation qualityEval.overallPass is not true")
    summary = {
        "overallPass": not issues,
        "enterpriseActionMode": directions.get("enterpriseActionMode"),
        "ownProductOptimizationActions": len(as_list(action_mix.get("ownProductOptimizationActions"))),
        "newProductActions": len(as_list(action_mix.get("newProductActions"))),
        "contentMarketingActions": len(as_list(action_mix.get("contentMarketingActions"))),
    }
    return not issues, issues, summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate opportunity action directions.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    ok, issues, summary = validate(args.artifact_root)
    for issue in issues:
        print(f"ISSUE: {issue}")
    print(f"overallPass={ok} summary={json.dumps(summary, ensure_ascii=False)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
