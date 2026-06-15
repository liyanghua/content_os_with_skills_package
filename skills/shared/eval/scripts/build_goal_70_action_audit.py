#!/usr/bin/env python3
"""Audit whether the entryway-mat chain meets the >70 + 3 action-card goal."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


OLD_CATEGORY_TERMS = [
    "假发",
    "刘海",
    "高颅顶",
    "遮白发",
    "发片",
    "补发",
    "发际线",
]


def _read_json(path: Path) -> Any:
    if not path.exists() or not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _read_text(path: Path) -> str:
    if not path.exists() or not path.is_file():
        return ""
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _to_number(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return default
    return default


def _first_number(entry: dict[str, Any], keys: list[str]) -> float | None:
    for key in keys:
        if key in entry:
            value = _to_number(entry.get(key), default=-1)
            if value >= 0:
                return value
    conclusion = _as_dict(entry.get("conclusion"))
    for key in keys:
        if key in conclusion:
            value = _to_number(conclusion.get(key), default=-1)
            if value >= 0:
                return value
    return None


def _is_formal_opportunity(entry: dict[str, Any]) -> bool:
    if entry.get("formalOpportunityEligible") is True:
        return True
    status = str(entry.get("gateStatus") or entry.get("status") or entry.get("businessReadiness") or "")
    if status in {"formal_opportunity", "validated", "validated_opportunity", "opportunity_ready"}:
        return True
    conclusion = _as_dict(entry.get("conclusion"))
    if conclusion.get("visibleInBusinessBrief") is True and _to_number(conclusion.get("score")) > 70:
        return True
    return False


def _collect_gate_entries(standard_gate: Any) -> list[dict[str, Any]]:
    doc = _as_dict(standard_gate)
    entries = _as_list(doc.get("opportunityGateEntries"))
    if entries:
        return [_as_dict(item) for item in entries]
    formal = _as_list(doc.get("formalOpportunities"))
    candidates = _as_list(doc.get("candidateOpportunities"))
    return [_as_dict(item) for item in [*formal, *candidates]]


def _business_visible_opportunity_count(brief: Any) -> int:
    doc = _as_dict(brief)
    groups_value = doc.get("opportunityGroups")
    if isinstance(groups_value, dict):
        groups = [
            *_as_list(groups_value.get("validatedOpportunities")),
            *_as_list(groups_value.get("candidateOpportunities")),
        ]
    else:
        groups = _as_list(groups_value)
    details = _as_list(doc.get("opportunityDetails"))
    visible = 0
    for item in [*groups, *details]:
        group = _as_dict(item)
        if group.get("visibleInBusinessBrief") is False:
            continue
        if str(group.get("hiddenReason") or ""):
            continue
        score = _first_number(group, ["canonicalScore", "score", "totalScore"])
        if score is not None and score > 70:
            visible += 1
            continue
        if str(group.get("businessReadiness") or group.get("gateStatus") or "") in {
            "formal_opportunity",
            "validated",
            "validated_opportunity",
            "opportunity_ready",
        }:
            visible += 1
    return visible


def _has_action_specific_cause(card: dict[str, Any]) -> bool:
    if str(card.get("actionSpecificityStatus") or "") != "action_specific":
        return False
    rationale = str(card.get("actionRationale") or card.get("rationale") or "").strip()
    if len(rationale) < 12:
        return False
    has_target = bool(
        card.get("targetScopeLabel")
        or _as_list(card.get("targetProducts"))
        or _as_list(card.get("targetObjects"))
        or _as_list(card.get("ownProductTargets"))
    )
    if not has_target:
        return False
    if not str(card.get("validationMetric") or "").strip():
        return False
    if not str(card.get("exitCriteria") or "").strip():
        return False
    has_specific_evidence = bool(
        _as_list(card.get("benchmarkProducts"))
        or _as_list(card.get("benchmarkObjects"))
        or _as_dict(card.get("actionEvidenceBundle")).get("actionSpecificEvidenceRefs")
    )
    for section in _as_list(card.get("sections")):
        title = str(_as_dict(section).get("title") or "")
        if "依据" in title or "证据" in title:
            has_specific_evidence = True
    return has_specific_evidence


def _count_old_category_terms(root: Path) -> tuple[int, dict[str, int]]:
    haystack = ""
    for rel in ["opportunity/business_brief.json", "opportunity/business_brief.html"]:
        path = root / rel
        if path.suffix == ".json":
            doc = _read_json(path)
            if doc is not None:
                haystack += json.dumps(doc, ensure_ascii=False)
        else:
            haystack += _read_text(path)
    counts = {term: haystack.count(term) for term in OLD_CATEGORY_TERMS}
    return sum(counts.values()), {k: v for k, v in counts.items() if v}


def _metric(actual: float | int | None, target: str, passed: bool) -> dict[str, Any]:
    return {
        "actual": actual,
        "target": target,
        "status": "passed" if passed else "failed",
    }


def build_audit(artifact_root: Path | str) -> dict[str, Any]:
    root = Path(artifact_root)
    standard_gate = _read_json(root / "opportunity/opportunity_standard_gate.json")
    action_quality = _read_json(root / "opportunity/action_quality_report.json")
    brief = _read_json(root / "opportunity/business_brief.json")

    entries = _collect_gate_entries(standard_gate)
    formal_entries = [entry for entry in entries if _is_formal_opportunity(entry)]
    formal_scores = [
        score
        for score in (_first_number(entry, ["canonicalScore", "score", "totalScore"]) for entry in formal_entries)
        if score is not None
    ]
    formal_count = len(formal_entries)
    max_formal_score = round(max(formal_scores), 4) if formal_scores else 0

    action_quality_doc = _as_dict(action_quality)
    action_metrics = _as_dict(action_quality_doc.get("metrics"))
    action_summary = _as_dict(action_quality_doc.get("summary"))
    brief_doc = _as_dict(brief)
    action_cards = [_as_dict(card) for card in _as_list(brief_doc.get("actionCards"))]
    visible_action_count = int(
        _to_number(action_summary.get("visibleActionCardCount"), default=len(action_cards))
        or len(action_cards)
    )
    specific_action_cards = sum(1 for card in action_cards if _has_action_specific_cause(card))

    old_leakage_count, old_leakage_terms = _count_old_category_terms(root)
    standard_quality = _as_dict(_as_dict(standard_gate).get("quality"))
    old_opportunity_leakage = int(_to_number(standard_quality.get("oldCategoryOpportunityLeakageCount"), default=0))

    action_specificity_rate = round(_to_number(action_metrics.get("actionSpecificityRate")), 4)
    action_evidence_overlap_rate = round(_to_number(action_metrics.get("actionEvidenceOverlapRate")), 4)
    target_object_specificity_rate = round(_to_number(action_metrics.get("targetObjectSpecificityRate")), 4)
    validation_metric_coverage_rate = round(_to_number(action_metrics.get("validationMetricCoverageRate")), 4)
    business_visible_count = _business_visible_opportunity_count(brief)

    metrics = {
        "formalOpportunityCount": _metric(formal_count, ">= 1", formal_count >= 1),
        "maxFormalOpportunityScore": _metric(max_formal_score, "> 70", max_formal_score > 70),
        "businessBriefVisibleOpportunityCount": _metric(
            business_visible_count,
            ">= 1",
            business_visible_count >= 1,
        ),
        "visibleActionCardCount": _metric(visible_action_count, ">= 3", visible_action_count >= 3),
        "visibleActionCardsWithSpecificCauseAnalysis": _metric(
            specific_action_cards,
            ">= 3",
            specific_action_cards >= 3,
        ),
        "actionSpecificityRate": _metric(
            action_specificity_rate,
            ">= 0.85",
            action_specificity_rate >= 0.85,
        ),
        "actionEvidenceOverlapRate": _metric(
            action_evidence_overlap_rate,
            "<= 0.10",
            action_evidence_overlap_rate <= 0.10,
        ),
        "targetObjectSpecificityRate": _metric(
            target_object_specificity_rate,
            "== 1.0",
            target_object_specificity_rate == 1.0,
        ),
        "validationMetricCoverageRate": _metric(
            validation_metric_coverage_rate,
            "== 1.0",
            validation_metric_coverage_rate == 1.0,
        ),
        "oldCategoryOpportunityLeakageCount": _metric(
            old_opportunity_leakage,
            "== 0",
            old_opportunity_leakage == 0,
        ),
        "oldCategoryTermLeakageCount": _metric(
            old_leakage_count,
            "== 0",
            old_leakage_count == 0,
        ),
    }

    gaps: list[str] = []
    below_target = {
        "formalOpportunityCount",
        "maxFormalOpportunityScore",
        "businessBriefVisibleOpportunityCount",
        "visibleActionCardCount",
        "visibleActionCardsWithSpecificCauseAnalysis",
        "actionSpecificityRate",
        "targetObjectSpecificityRate",
        "validationMetricCoverageRate",
    }
    above_target = {
        "actionEvidenceOverlapRate",
        "oldCategoryOpportunityLeakageCount",
        "oldCategoryTermLeakageCount",
    }
    for name, item in metrics.items():
        if item["status"] == "passed":
            continue
        if name in above_target:
            gaps.append(f"{name} above target")
        elif name in below_target:
            gaps.append(f"{name} below target")
        else:
            gaps.append(f"{name} failed")

    status = "passed" if not gaps else "failed"
    return {
        "schemaVersion": "goal-70-action-audit/v1",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "artifactRoot": str(root),
        "status": status,
        "goal": {
            "formalOpportunityCount": ">= 1",
            "maxFormalOpportunityScore": "> 70",
            "visibleActionCardCount": ">= 3",
            "visibleActionCardsWithSpecificCauseAnalysis": ">= 3",
            "oldCategoryTermLeakageCount": "0",
        },
        "metrics": metrics,
        "gaps": gaps,
        "diagnostics": {
            "formalOpportunityIds": [entry.get("opportunityId") for entry in formal_entries],
            "oldCategoryTermHits": old_leakage_terms,
            "sourceFiles": {
                "standardGate": "opportunity/opportunity_standard_gate.json",
                "actionQuality": "opportunity/action_quality_report.json",
                "businessBrief": "opportunity/business_brief.json",
                "businessBriefHtml": "opportunity/business_brief.html",
            },
        },
    }


def _markdown_table(metrics: dict[str, Any]) -> str:
    lines = ["| Metric | Actual | Target | Status |", "| --- | ---: | --- | --- |"]
    for name, item in metrics.items():
        lines.append(f"| `{name}` | `{item['actual']}` | `{item['target']}` | `{item['status']}` |")
    return "\n".join(lines)


def render_markdown(audit: dict[str, Any]) -> str:
    gaps = audit.get("gaps") or []
    gap_lines = "\n".join(f"- {gap}" for gap in gaps) if gaps else "- None"
    return (
        "# Goal 70 Action Audit\n\n"
        f"- status: `{audit['status']}`\n"
        f"- artifactRoot: `{audit['artifactRoot']}`\n"
        f"- createdAt: `{audit['createdAt']}`\n\n"
        "## Metrics\n\n"
        f"{_markdown_table(audit['metrics'])}\n\n"
        "## Gaps\n\n"
        f"{gap_lines}\n"
    )


def write_audit_outputs(artifact_root: Path | str, audit: dict[str, Any]) -> dict[str, Path]:
    root = Path(artifact_root)
    output_dir = root / "evaluation"
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "goal_70_action_audit.json"
    md_path = output_dir / "goal_70_action_audit.md"
    json_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(audit), encoding="utf-8")
    return {"json": json_path, "markdown": md_path}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build goal-70 action audit report.")
    parser.add_argument("--artifact-root", required=True, help="Artifact root to audit.")
    args = parser.parse_args()

    root = Path(args.artifact_root)
    audit = build_audit(root)
    outputs = write_audit_outputs(root, audit)
    print(json.dumps({"status": audit["status"], "outputs": {k: str(v) for k, v in outputs.items()}}, ensure_ascii=False))
    return 0 if audit["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
