#!/usr/bin/env python3
"""Validate audience persona group artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be object")
    return data


def validate(artifact_root: Path) -> list[str]:
    errors: list[str] = []
    path = artifact_root / "insight/audience_persona_groups.json"
    report_path = artifact_root / "insight/audience_persona_groups_report.md"
    if not path.exists():
        return [f"missing {path}"]
    if not report_path.exists():
        errors.append(f"missing {report_path}")
    doc = load_json(path)
    if doc.get("schemaVersion") != "0.1.0":
        errors.append("schemaVersion must be 0.1.0")
    if doc.get("sourcePlatform") != "xhs":
        errors.append("sourcePlatform must be xhs")
    groups = as_list(doc.get("groups"))
    quality = as_dict(doc.get("quality"))
    required_metrics = [
        "audiencePersonaGroupCount",
        "personaGroupEvidenceCoverageRate",
        "personaGroupAttributeCoverage",
        "dominantPersonaGroupCoverageRate",
        "oldCategoryPersonaLeakageCount",
        "personaGroupDemandStrengthLeakageCount",
    ]
    for key in required_metrics:
        if key not in quality:
            errors.append(f"quality.{key} required")
    if quality.get("audiencePersonaGroupCount") != len(groups):
        errors.append("audiencePersonaGroupCount must equal groups length")
    try:
        if groups and float(quality.get("personaGroupEvidenceCoverageRate") or 0) < 0.9:
            errors.append("personaGroupEvidenceCoverageRate must be >= 0.90 when groups exist")
    except (TypeError, ValueError):
        errors.append("personaGroupEvidenceCoverageRate must be numeric")
    try:
        if groups and float(quality.get("dominantPersonaGroupCoverageRate") or 0) < 0.9:
            errors.append("dominantPersonaGroupCoverageRate must be >= 0.90 when groups exist")
    except (TypeError, ValueError):
        errors.append("dominantPersonaGroupCoverageRate must be numeric")
    if quality.get("oldCategoryPersonaLeakageCount") != 0:
        errors.append("oldCategoryPersonaLeakageCount must be 0")
    if quality.get("personaGroupDemandStrengthLeakageCount") != 0:
        errors.append("personaGroupDemandStrengthLeakageCount must be 0")
    payload = json.dumps(doc, ensure_ascii=False)
    if "demandStrength" in payload:
        errors.append("audience persona groups must not contain demandStrength")
    required_group_fields = [
        "groupId",
        "label",
        "sourcePlatform",
        "proofPower",
        "userCount",
        "historyNoteCount",
        "interactionTotal",
        "attributeDistribution",
        "audienceAttributeSummary",
        "attributeCombinationDistribution",
        "dominantPersonaGroup",
        "coreNeeds",
        "scenes",
        "purchaseBarriers",
        "supportingUserRefs",
        "supportingNoteRefs",
    ]
    for index, group in enumerate(groups):
        if not isinstance(group, dict):
            errors.append(f"groups[{index}] must be object")
            continue
        for field in required_group_fields:
            if field not in group:
                errors.append(f"groups[{index}].{field} required")
        if group.get("sourcePlatform") != "xhs":
            errors.append(f"groups[{index}].sourcePlatform must be xhs")
        if group.get("proofPower") != "context":
            errors.append(f"groups[{index}].proofPower must be context")
        if not as_list(group.get("supportingUserRefs")):
            errors.append(f"groups[{index}].supportingUserRefs required")
        if not as_list(group.get("supportingNoteRefs")):
            errors.append(f"groups[{index}].supportingNoteRefs required")
        if not (as_list(group.get("coreNeeds")) or as_list(group.get("scenes"))):
            errors.append(f"groups[{index}] must bind coreNeeds or scenes")
        attr = as_dict(group.get("attributeDistribution"))
        for key in ("gender", "ageTags", "regions"):
            if key not in attr:
                errors.append(f"groups[{index}].attributeDistribution.{key} required")
        summary = as_dict(group.get("audienceAttributeSummary"))
        for key in ("gender", "ageTags", "regions", "summaryText"):
            if key not in summary:
                errors.append(f"groups[{index}].audienceAttributeSummary.{key} required")
        summary_text = str(summary.get("summaryText") or "")
        for text in ("性别：", "年龄：", "地域："):
            if text not in summary_text:
                errors.append(f"groups[{index}].audienceAttributeSummary.summaryText must contain {text}")
        combos = as_list(group.get("attributeCombinationDistribution"))
        if not combos:
            errors.append(f"groups[{index}].attributeCombinationDistribution required")
        dominant = as_dict(group.get("dominantPersonaGroup"))
        for key in ("label", "attributeCombo", "userCount", "userShare", "selectionRule", "proofPower"):
            if key not in dominant:
                errors.append(f"groups[{index}].dominantPersonaGroup.{key} required")
        if dominant.get("proofPower") != "context":
            errors.append(f"groups[{index}].dominantPersonaGroup.proofPower must be context")
        if not str(dominant.get("label") or "").endswith(str(group.get("label") or "")):
            errors.append(f"groups[{index}].dominantPersonaGroup.label must end with group label")
        dominant_combo = as_dict(dominant.get("attributeCombo"))
        for key in ("gender", "ageTag", "region"):
            if key not in dominant_combo:
                errors.append(f"groups[{index}].dominantPersonaGroup.attributeCombo.{key} required")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args()
    errors = validate(args.artifact_root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"OK {args.artifact_root / 'insight/audience_persona_groups.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
