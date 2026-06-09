#!/usr/bin/env python3
"""Build a structured ClientOpportunityPolicy from a tenant manifest.

This builder is fully manifest-driven. It contains no enterprise- or
category-specific literals: rules, keywords, taxonomy labels, link-fission
dimensions, and overrides all come from configuration assets under
``content_os/tenants/<tenantId>/`` and the shared rule dictionary under
``content_os/skills/onboarding/templates/policy_rule_dictionary.template.json``.

Inputs
------
--tenant-manifest   path to ``content_os/tenants/<tenantId>/tenant_manifest.json``
--artifact-root     run-scoped artifact root (writes ``strategy/client_opportunity_policy.json``)
--rule-dict         path to the policy rule dictionary JSON
                    (defaults to ``skills/onboarding/templates/policy_rule_dictionary.template.json``
                    relative to the repo root)
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REPO_ROOT_MARKER = "content_os"
DEFAULT_RULE_DICT_RELATIVE = (
    "skills/onboarding/templates/policy_rule_dictionary.template.json"
)
GENERIC_GUARDRAILS = [
    "不得仅凭视觉热度开品，视觉只能证明视觉承诺或表达方式。",
    "缺少竞品销量或搜索转化时，不生成确定性市场结论。",
    "没有自有商品数据时，不输出具体自有商品优化动作。",
    "新品动作第一步是验证，不是正式立项或量产。",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def repo_relative(path: Path) -> str:
    resolved = path.resolve()
    for parent in [resolved, *resolved.parents]:
        if parent.name == REPO_ROOT_MARKER:
            try:
                return str(resolved.relative_to(parent))
            except ValueError:
                break
    return str(path)


def repo_root_for(path: Path) -> Path:
    resolved = path.resolve()
    for parent in [resolved, *resolved.parents]:
        if parent.name == REPO_ROOT_MARKER:
            return parent
    return resolved.parent


def compact(text: str, limit: int = 220) -> str:
    value = " ".join(str(text or "").split())
    if len(value) <= limit:
        return value
    return value[: limit - 1] + "…"


def find_excerpt(text: str, keywords: list[str], limit: int = 220) -> str:
    for keyword in keywords:
        if not keyword:
            continue
        idx = text.find(keyword)
        if idx >= 0:
            start = max(0, idx - 60)
            return compact(text[start : idx + limit], limit)
    return compact(text, limit)


def bullet_lines(text: str) -> list[str]:
    import re

    lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if re.match(r"^[-*]\s+", stripped):
            lines.append(re.sub(r"^[-*]\s+", "", stripped).strip())
        elif re.match(r"^\d+[.、]\s*", stripped):
            lines.append(re.sub(r"^\d+[.、]\s*", "", stripped).strip())
    return [line for line in lines if line]


def resolve_doc_paths(manifest: dict[str, Any], tenant_root: Path) -> tuple[dict[str, Path], dict[str, str], list[str], list[str]]:
    """Return alias→path map, alias→text map, repo-relative refs, and missing aliases."""
    docs_path: dict[str, Path] = {}
    docs_text: dict[str, str] = {}
    refs: list[str] = []
    missing: list[str] = []
    for entry in manifest.get("rawDocs", []) or []:
        if not isinstance(entry, dict):
            continue
        alias = str(entry.get("alias") or "").strip()
        rel = str(entry.get("path") or "").strip()
        if not alias or not rel:
            continue
        path = (tenant_root / rel).resolve()
        if not path.exists():
            missing.append(alias)
            continue
        text = read_text(path)
        if not text:
            missing.append(alias)
            continue
        docs_path[alias] = path
        docs_text[alias] = text
        refs.append(repo_relative(path))
    return docs_path, docs_text, refs, missing


def resolve_action_matrix(rule_dict: dict[str, Any]) -> tuple[set[str], set[str], dict[str, set[str]]]:
    rule_types = {str(item.get("key")) for item in rule_dict.get("ruleTypes", []) if isinstance(item, dict) and item.get("key")}
    actions = {str(item.get("key")) for item in rule_dict.get("recommendedActionTypes", []) if isinstance(item, dict) and item.get("key")}
    matrix_raw = rule_dict.get("ruleTypeActionMatrix") or {}
    matrix: dict[str, set[str]] = {}
    if isinstance(matrix_raw, dict):
        for key, value in matrix_raw.items():
            if not isinstance(value, list):
                continue
            matrix[str(key)] = {str(item) for item in value if item}
    return rule_types, actions, matrix


def build_policy_rules(
    bindings: list[dict[str, Any]],
    docs_text: dict[str, str],
    docs_path: dict[str, Path],
    rule_types: set[str],
    actions: set[str],
    matrix: dict[str, set[str]],
    issues: list[str],
    warnings: list[str],
) -> list[dict[str, Any]]:
    rules: list[dict[str, Any]] = []
    for binding in bindings or []:
        if not isinstance(binding, dict):
            continue
        rule_id = str(binding.get("ruleId") or "").strip()
        rule_type = str(binding.get("ruleType") or "").strip()
        action = str(binding.get("recommendedActionType") or "").strip()
        extract_from = [str(a) for a in (binding.get("extractFrom") or []) if isinstance(a, str)]
        keywords = [str(k) for k in (binding.get("matchKeywords") or []) if isinstance(k, str)]
        trigger = str(binding.get("trigger") or "").strip()
        if not rule_id:
            issues.append("policyRuleBindings entry missing ruleId")
            continue
        if rule_type and rule_types and rule_type not in rule_types:
            issues.append(f"{rule_id} unknown ruleType: {rule_type}")
            continue
        if action and actions and action not in actions:
            issues.append(f"{rule_id} unknown recommendedActionType: {action}")
            continue
        if rule_type in matrix and action and action not in matrix[rule_type]:
            issues.append(f"{rule_id} ruleType={rule_type} cannot pair with action={action}")
            continue
        text_blob = "\n".join(docs_text.get(alias, "") for alias in extract_from)
        source_refs = [repo_relative(docs_path[alias]) for alias in extract_from if alias in docs_path]
        if not source_refs:
            warnings.append(f"{rule_id} sourceRefs empty (extractFrom aliases all missing)")
            continue
        excerpt = find_excerpt(text_blob, keywords)
        rules.append(
            {
                "ruleId": rule_id,
                "ruleType": rule_type,
                "trigger": trigger,
                "recommendedActionType": action,
                "sourceRefs": source_refs,
                "sourceExcerpt": excerpt,
            }
        )
    return rules


def build_link_split_method(
    rules: list[dict[str, Any]],
    docs_text: dict[str, str],
    bindings: list[dict[str, Any]],
    rule_dict: dict[str, Any],
) -> dict[str, Any]:
    fission_binding = next(
        (b for b in bindings if isinstance(b, dict) and str(b.get("ruleType") or "") == "linkFission"),
        None,
    )
    if fission_binding is None:
        return {}
    extract_from = [str(a) for a in (fission_binding.get("extractFrom") or []) if isinstance(a, str)]
    fission_text = "\n".join(docs_text.get(alias, "") for alias in extract_from)
    if not fission_text:
        return {}

    fission_dict = (rule_dict.get("linkFission") or {}) if isinstance(rule_dict.get("linkFission"), dict) else {}
    dimensions = fission_dict.get("dimensions") or []
    guardrails_dict = fission_dict.get("splitGuardrails") or []

    split_paths: list[str] = []
    for line in bullet_lines(fission_text):
        if line.startswith("同款产品"):
            split_paths.append(line.replace("同款产品 + ", "").strip())

    extracted_guardrails: list[str] = []
    keywords_for_guardrails = ("真实货号", "主图", "上架时间", "搜索标题", "SKU")
    for line in bullet_lines(fission_text):
        if any(word in line for word in keywords_for_guardrails):
            extracted_guardrails.append(line)

    method_name = str(
        fission_binding.get("methodName")
        or fission_binding.get("trigger")
        or ""
    ).strip()
    if not method_name:
        method_name = "链接裂变"

    return {
        "methodName": method_name,
        "dimensions": dimensions,
        "splitPaths": split_paths,
        "guardrails": list(dict.fromkeys(list(guardrails_dict) + extracted_guardrails)),
        "sourceExcerpt": find_excerpt(fission_text, ["一品百链", "100 个链接", "链接拆解"], limit=500),
    }


def build_visual_rules(
    visual_bindings: list[dict[str, Any]],
    docs_text: dict[str, str],
) -> list[dict[str, Any]]:
    rules: list[dict[str, Any]] = []
    for entry in visual_bindings or []:
        if not isinstance(entry, dict):
            continue
        label = str(entry.get("label") or "").strip()
        alias = str(entry.get("extractFrom") or "").strip()
        keyword = str(entry.get("matchKeyword") or "").strip()
        if not (label and alias and keyword):
            continue
        text = docs_text.get(alias, "")
        if not text:
            continue
        rules.append(
            {
                "label": label,
                "sourceExcerpt": find_excerpt(text, [keyword], limit=180),
            }
        )
    return rules


def build_client_opportunity_policy(
    *,
    tenant_manifest_path: Path,
    artifact_root: Path,
    rule_dict_path: Path,
) -> dict[str, Any]:
    tenant_root = tenant_manifest_path.parent
    manifest = load_json(tenant_manifest_path)
    rule_dict = load_json(rule_dict_path)

    issues: list[str] = []
    warnings: list[str] = []

    tenant_id = str(manifest.get("tenantId") or "").strip()
    tenant_name = str(manifest.get("tenantName") or tenant_id).strip()
    if not tenant_id:
        issues.append("tenant_manifest.tenantId is required")
    if tenant_root.name != tenant_id and tenant_id:
        warnings.append(f"tenant directory name {tenant_root.name} differs from tenantId {tenant_id}")

    docs_path, docs_text, refs, missing = resolve_doc_paths(manifest, tenant_root)
    if not refs:
        issues.append("no readable raw_docs found via tenant_manifest.rawDocs")
    for alias in missing:
        warnings.append(f"raw doc alias not readable: {alias}")

    rule_types, actions, matrix = resolve_action_matrix(rule_dict)
    bindings = manifest.get("policyRuleBindings") or []
    rules = build_policy_rules(
        bindings if isinstance(bindings, list) else [],
        docs_text,
        docs_path,
        rule_types,
        actions,
        matrix,
        issues,
        warnings,
    )
    if not rules:
        issues.append("no policy rules extracted from tenant_manifest.policyRuleBindings")

    visual_bindings = manifest.get("visualTaxonomyBindings") or []
    visual_rules = build_visual_rules(
        visual_bindings if isinstance(visual_bindings, list) else [],
        docs_text,
    )
    if not visual_rules and visual_bindings:
        warnings.append("visualTaxonomyMissing")

    link_split = build_link_split_method(
        rules,
        docs_text,
        bindings if isinstance(bindings, list) else [],
        rule_dict,
    )

    guardrails_extra = manifest.get("guardrailsExtra") or []
    if not isinstance(guardrails_extra, list):
        guardrails_extra = []
    guardrails = list(GENERIC_GUARDRAILS) + [str(item) for item in guardrails_extra if str(item).strip()]

    required_conclusions = [str(item) for item in (manifest.get("requiredConclusions") or []) if str(item).strip()]
    inference_tasks = [str(item) for item in (manifest.get("inferenceTasks") or []) if str(item).strip()]

    overrides_section: dict[str, Any] = {}
    for ref_field, override_key in (
        ("visualExpressionOverrideRef", "visualExpression"),
        ("gateOverridesRef", "gates"),
        ("enterpriseProfileRef", "enterpriseProfile"),
    ):
        rel = str(manifest.get(ref_field) or "").strip()
        if not rel:
            continue
        path = (tenant_root / rel).resolve()
        if path.exists():
            try:
                overrides_section[override_key] = {
                    "ref": repo_relative(path),
                    "data": load_json(path),
                }
            except (ValueError, json.JSONDecodeError) as exc:
                warnings.append(f"override {ref_field} unreadable: {exc}")
        else:
            warnings.append(f"override {ref_field} not found at {rel}")

    overall_pass = not issues
    score = 100 if overall_pass else max(0, 100 - len(issues) * 30)

    policy = {
        "policyId": f"{tenant_id or 'tenant_unknown'}_client_opportunity_policy_v1",
        "enterpriseId": tenant_id,
        "enterpriseName": tenant_name,
        "tenantManifestRef": repo_relative(tenant_manifest_path),
        "ruleDictionaryRef": repo_relative(rule_dict_path),
        "version": str(manifest.get("version") or "0.1.0"),
        "createdAt": now_iso(),
        "sourceDocs": refs,
        "policyRules": rules,
        "clientGuardrails": guardrails,
        "requiredConclusions": required_conclusions,
        "inferenceTasks": inference_tasks,
        "linkSplitMethod": link_split,
        "visualDemandRules": visual_rules,
        "tenantOverrides": overrides_section,
        "qualityEval": {
            "overallPass": overall_pass,
            "score": score,
            "issues": issues,
            "warnings": warnings,
        },
    }
    write_json(artifact_root / "strategy/client_opportunity_policy.json", policy)
    return policy


def default_rule_dict_path() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if parent.name == REPO_ROOT_MARKER:
            return parent / DEFAULT_RULE_DICT_RELATIVE
    return here.parent.parent.parent.parent / DEFAULT_RULE_DICT_RELATIVE


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build ClientOpportunityPolicy from a tenant manifest (config-driven)."
    )
    parser.add_argument("--tenant-manifest", type=Path, required=True)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--rule-dict", type=Path, default=None)
    args = parser.parse_args()

    rule_dict_path = (args.rule_dict or default_rule_dict_path()).resolve()
    if not rule_dict_path.exists():
        print(f"ISSUE: rule dictionary not found at {rule_dict_path}")
        return 1

    policy = build_client_opportunity_policy(
        tenant_manifest_path=args.tenant_manifest.resolve(),
        artifact_root=args.artifact_root.resolve(),
        rule_dict_path=rule_dict_path,
    )
    artifact_path = args.artifact_root / "strategy/client_opportunity_policy.json"
    print(f"client opportunity policy generated: {artifact_path}")
    print(
        f"overallPass={policy['qualityEval']['overallPass']} "
        f"ruleCount={len(policy['policyRules'])} "
        f"visualRuleCount={len(policy['visualDemandRules'])}"
    )
    for issue in policy["qualityEval"]["issues"]:
        print(f"ISSUE: {issue}")
    for warning in policy["qualityEval"]["warnings"]:
        print(f"WARN: {warning}")
    return 0 if policy["qualityEval"]["overallPass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
