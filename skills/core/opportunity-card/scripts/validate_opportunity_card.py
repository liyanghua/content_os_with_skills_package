#!/usr/bin/env python3
"""Validate business opportunity card artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


FORBIDDEN_SCORE_KEYS = {"opportunityScore", "weightedScore", "ranking", "rankedOpportunityCards", "priority"}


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


def validate(artifact_root: Path) -> tuple[bool, list[str], dict[str, Any]]:
    issues: list[str] = []
    json_path = artifact_root / "opportunity/opportunity_cards.json"
    html_path = artifact_root / "opportunity/opportunity_cards.html"
    if not json_path.exists():
        return False, ["missing artifact: opportunity/opportunity_cards.json"], {}
    if not html_path.exists():
        return False, ["missing artifact: opportunity/opportunity_cards.html"], {}
    cards_doc = load_json(json_path)
    html = html_path.read_text(encoding="utf-8")
    directions_path = artifact_root / "reasoning/opportunity_directions.json"
    directions = load_json(directions_path) if directions_path.exists() else {}
    if collect_keys(cards_doc) & FORBIDDEN_SCORE_KEYS:
        issues.append("opportunity cards must not contain score/ranking/priority keys")
    if "竞品天空树" in html or "竞品天空树" in json.dumps(cards_doc, ensure_ascii=False):
        issues.append("own brand cannot be labeled as competitor")
    for forbidden in ("supportingEvidenceIds", "sourceSignalId", "opportunityScore", "ranking", "priority"):
        if forbidden in html:
            issues.append(f"HTML main view must not expose {forbidden}")
    required_labels = ("通用机会判断", "客户适配判断", "推荐动作路径", "现有自有商品怎么优化", "是否需要开新品 / 新 SKU", "内容营销怎么验证", "货架需要补什么", "不建议立即做什么")
    for label in required_labels:
        if label not in html:
            issues.append(f"HTML missing business section: {label}")
    cards = as_list(cards_doc.get("opportunityCards"))
    if not cards:
        issues.append("no opportunity cards generated")
    themes = as_list(directions.get("opportunityThemes"))
    if themes and len(cards) != len(themes):
        issues.append("opportunityCards count must match opportunityThemes count")
    seen_threads: dict[str, str] = {}
    for card in cards:
        if not isinstance(card, dict):
            issues.append("opportunity card must be object")
            continue
        for field in ("themeId", "primaryActionPath", "recommendedPathOrder", "genericOpportunityJudgement", "clientAdaptationJudgement", "opportunityJudgement", "ownProductOptimization", "newProductOrSku", "contentMarketingValidation", "shelfRepair", "doNotDoYet"):
            if field not in card:
                issues.append(f"card missing section: {field}")
        if len(cards) >= 2:
            oid = str(card.get("opportunityId") or "")
            trace = card.get("traceRefs") if isinstance(card.get("traceRefs"), dict) else {}
            threads = [str(t) for t in as_list(trace.get("sourceInsightThreadIds")) if str(t).strip()]
            for thread_id in threads:
                owner = seen_threads.get(thread_id)
                if owner and owner != oid:
                    issues.append(
                        f"insight thread '{thread_id}' claimed by both {owner} and {oid}"
                    )
                else:
                    seen_threads[thread_id] = oid
    quality = cards_doc.get("qualityEval") if isinstance(cards_doc.get("qualityEval"), dict) else {}
    if quality.get("overallPass") is not True:
        issues.append("opportunity card qualityEval.overallPass is not true")
    summary = {"overallPass": not issues, "cardCount": len(cards)}
    return not issues, issues, summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate business opportunity cards.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    ok, issues, summary = validate(args.artifact_root)
    for issue in issues:
        print(f"ISSUE: {issue}")
    print(f"overallPass={ok} summary={json.dumps(summary, ensure_ascii=False)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
