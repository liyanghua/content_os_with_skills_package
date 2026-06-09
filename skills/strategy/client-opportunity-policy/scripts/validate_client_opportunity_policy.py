#!/usr/bin/env python3
"""Validate ClientOpportunityPolicy artifacts (config-driven)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REPO_ROOT_MARKER = "content_os"
DEFAULT_RULE_DICT_RELATIVE = (
    "skills/onboarding/templates/policy_rule_dictionary.template.json"
)


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def default_rule_dict_path() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if parent.name == REPO_ROOT_MARKER:
            return parent / DEFAULT_RULE_DICT_RELATIVE
    return here.parent.parent.parent.parent / DEFAULT_RULE_DICT_RELATIVE


def resolve_rule_dict(policy: dict[str, Any], explicit: Path | None) -> tuple[Path | None, dict[str, Any] | None]:
    if explicit is not None:
        return explicit.resolve(), load_json(explicit)
    ref = str(policy.get("ruleDictionaryRef") or "").strip()
    if ref:
        candidates = [Path(ref), default_rule_dict_path().parent.parent.parent / ref]
        for parent in Path(__file__).resolve().parents:
            if parent.name == REPO_ROOT_MARKER:
                candidates.append(parent / ref)
                break
        for cand in candidates:
            if cand.exists():
                return cand.resolve(), load_json(cand)
    fallback = default_rule_dict_path()
    if fallback.exists():
        return fallback, load_json(fallback)
    return None, None


def collect_dictionary_keys(rule_dict: dict[str, Any] | None) -> tuple[set[str], set[str], dict[str, set[str]]]:
    if not isinstance(rule_dict, dict):
        return set(), set(), {}
    rule_types = {
        str(item.get("key"))
        for item in rule_dict.get("ruleTypes", [])
        if isinstance(item, dict) and item.get("key")
    }
    actions = {
        str(item.get("key"))
        for item in rule_dict.get("recommendedActionTypes", [])
        if isinstance(item, dict) and item.get("key")
    }
    matrix_raw = rule_dict.get("ruleTypeActionMatrix") or {}
    matrix: dict[str, set[str]] = {}
    if isinstance(matrix_raw, dict):
        for key, value in matrix_raw.items():
            if isinstance(value, list):
                matrix[str(key)] = {str(item) for item in value if item}
    return rule_types, actions, matrix


def validate(artifact_root: Path, rule_dict_override: Path | None) -> tuple[bool, list[str], dict[str, Any]]:
    path = artifact_root / "strategy/client_opportunity_policy.json"
    if not path.exists():
        return False, ["missing artifact: strategy/client_opportunity_policy.json"], {}
    policy = load_json(path)
    issues: list[str] = []

    required_fields = (
        "policyId",
        "enterpriseId",
        "enterpriseName",
        "tenantManifestRef",
        "ruleDictionaryRef",
        "sourceDocs",
        "policyRules",
        "clientGuardrails",
        "linkSplitMethod",
        "qualityEval",
    )
    for field in required_fields:
        if field not in policy:
            issues.append(f"missing field: {field}")

    source_docs = as_list(policy.get("sourceDocs"))
    if not source_docs:
        issues.append("sourceDocs must not be empty")

    _, rule_dict_data = resolve_rule_dict(policy, rule_dict_override)
    rule_types, actions, matrix = collect_dictionary_keys(rule_dict_data)
    if rule_dict_data is None:
        issues.append("rule dictionary not resolvable; cannot validate ruleType/action enums")

    rules = [rule for rule in as_list(policy.get("policyRules")) if isinstance(rule, dict)]
    if not rules:
        issues.append("policyRules must not be empty")
    seen_rule_types: set[str] = set()
    for rule in rules:
        rule_id = str(rule.get("ruleId") or "<missing>")
        rule_type = str(rule.get("ruleType") or "")
        action = str(rule.get("recommendedActionType") or "")
        if not str(rule.get("trigger") or "").strip():
            issues.append(f"{rule_id} missing trigger")
        if rule_types and rule_type and rule_type not in rule_types:
            issues.append(f"{rule_id} has unsupported ruleType: {rule_type}")
        if actions and action and action not in actions:
            issues.append(f"{rule_id} has unsupported recommendedActionType: {action}")
        if rule_type in matrix and action and action not in matrix[rule_type]:
            issues.append(f"{rule_id} ruleType={rule_type} cannot pair with action={action}")
        if not as_list(rule.get("sourceRefs")):
            issues.append(f"{rule_id} missing sourceRefs")
        if rule_type:
            seen_rule_types.add(rule_type)

    guardrails_text = json.dumps(policy.get("clientGuardrails", []), ensure_ascii=False)
    if "视觉" not in guardrails_text:
        issues.append("policy must include visual-only guardrail")

    quality = policy.get("qualityEval") if isinstance(policy.get("qualityEval"), dict) else {}
    if quality.get("overallPass") is not True:
        issues.append("client policy qualityEval.overallPass is not true")

    summary = {
        "overallPass": not issues,
        "ruleCount": len(rules),
        "sourceDocCount": len(source_docs),
        "ruleTypesSeen": sorted(seen_rule_types),
    }
    return not issues, issues, summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate ClientOpportunityPolicy.")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument(
        "--rule-dict",
        type=Path,
        default=None,
        help="optional override for the policy rule dictionary; defaults to ruleDictionaryRef in the policy.",
    )
    args = parser.parse_args()
    ok, issues, summary = validate(args.artifact_root.resolve(), args.rule_dict)
    for issue in issues:
        print(f"ISSUE: {issue}")
    print(f"overallPass={ok} summary={json.dumps(summary, ensure_ascii=False)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())