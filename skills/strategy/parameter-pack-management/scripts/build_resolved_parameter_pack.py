#!/usr/bin/env python3
"""Resolve industry, category, and enterprise parameter packs for one analysis run."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HIGH_RISK_GATES = {
    "noDemandEvidence",
    "weakDataQuality",
    "visualOnlyClaim",
    "noShelfFit",
    "noEnterpriseFit",
    "complianceRisk",
    "promiseProofGap",
}

DIMENSION_KEYS = [
    "demandStrength",
    "trendStrength",
    "contentPotential",
    "shelfFit",
    "ownProductFit",
    "competitionGap",
    "visualConsistency",
    "dataQuality",
    "executionFeasibility",
    "riskGate",
]


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def load_optional_json(path: Path | None) -> dict[str, Any] | None:
    if path is None:
        return None
    if not path.exists():
        return None
    return load_json(path)


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def pack_ref(pack: dict[str, Any] | None, *keys: str) -> str | None:
    if not pack:
        return None
    for key in keys:
        value = pack.get(key)
        if value not in (None, ""):
            return str(value)
    return None


def normalize_identity_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return ordered_unique([str(item).strip() for item in value if str(item).strip()])


def enterprise_identity(enterprise_profile: dict[str, Any] | None) -> dict[str, Any]:
    if not enterprise_profile:
        return {}
    identity = enterprise_profile.get("enterpriseIdentity")
    if not isinstance(identity, dict):
        return {}
    return {
        "ownBrandNames": normalize_identity_list(identity.get("ownBrandNames")),
        "ownBrandAliases": normalize_identity_list(identity.get("ownBrandAliases")),
        "ownShopNames": normalize_identity_list(identity.get("ownShopNames")),
        "ownShopIds": normalize_identity_list(identity.get("ownShopIds")),
        "matchPolicy": str(identity.get("matchPolicy") or "exact_or_alias"),
    }


def enterprise_data_status(enterprise_profile: dict[str, Any] | None) -> dict[str, Any]:
    if not enterprise_profile:
        return {
            "available": False,
            "status": "missing_or_unavailable",
            "source": None,
            "availableRefs": [],
        }
    refs = enterprise_profile.get("ownedDataRefs")
    available_refs: list[str] = []
    if isinstance(refs, dict):
        available_refs = ordered_unique([str(value).strip() for value in refs.values() if str(value).strip()])
    return {
        "available": bool(available_refs),
        "status": "available" if available_refs else "missing_or_unavailable",
        "source": "enterpriseProfile.ownedDataRefs" if available_refs else None,
        "availableRefs": available_refs,
    }


def opportunity_theme_taxonomy(category_profile: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(category_profile, dict):
        return {}
    taxonomy = category_profile.get("opportunityThemeTaxonomy")
    if isinstance(taxonomy, dict) and taxonomy:
        return dict(taxonomy)
    anchors: list[dict[str, Any]] = []
    for key, label in (
        ("demandTaxonomy", "demand"),
        ("trendTaxonomy", "trend"),
        ("visualPromiseTaxonomy", "visual"),
        ("shelfFitTaxonomy", "shelf"),
    ):
        section = category_profile.get(key)
        if not isinstance(section, dict):
            continue
        for values_key in (
            "demandTypes",
            "painTypes",
            "trendDimensions",
            "visualPromiseTypes",
            "shelfFields",
            "skuFitFields",
        ):
            values = section.get(values_key)
            if isinstance(values, list):
                for item in values:
                    text = str(item or "").strip()
                    if text:
                        anchors.append({"themeKey": f"{label}_{len(anchors) + 1:03d}", "label": text, "terms": [text]})
    if not anchors:
        return {}
    return {
        "themeAnchors": anchors,
        "genericStopTerms": [str(category_profile.get("categoryName") or "")],
        "mergeSignals": [],
        "splitSignals": [],
        "defaultThemeFallback": "merge_to_primary",
    }


def theme_clustering_policy(category: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(category, dict):
        return {}
    policy = category.get("themeClusteringPolicy")
    return dict(policy) if isinstance(policy, dict) else {}


def ordered_unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


def numeric(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        try:
            return float(stripped)
        except ValueError:
            return None
    return None


def apply_override(before: Any, override: Any) -> Any:
    if isinstance(override, str):
        text = override.strip()
        if text.startswith(("+", "-")):
            delta = numeric(text)
            base = numeric(before) or 0.0
            if delta is not None:
                return round(base + delta, 10)
        if text.startswith("cap_"):
            cap_text = text.removeprefix("cap_").split("_", 1)[0]
            cap = numeric(cap_text)
            base = numeric(before)
            if cap is not None:
                return min(base, cap) if base is not None else cap
        parsed = numeric(text)
        if parsed is not None:
            return parsed
        return override
    return override


def append_trace(
    trace: list[dict[str, Any]],
    *,
    source: str,
    target: str,
    field: str,
    before: Any,
    after: Any,
    reason: str,
    evidence_refs: list[Any] | None = None,
) -> None:
    trace.append(
        {
            "source": source,
            "target": target,
            "field": field,
            "before": before,
            "after": after,
            "reason": reason,
            "evidenceRefs": evidence_refs or [],
        }
    )


def apply_mapping_overrides(
    target_map: dict[str, Any],
    overrides: dict[str, Any],
    trace: list[dict[str, Any]],
    *,
    source: str,
    target_name: str,
    reason: str,
) -> None:
    for field, override in overrides.items():
        before = target_map.get(field)
        after = apply_override(before, override)
        target_map[field] = after
        append_trace(
            trace,
            source=source,
            target=target_name,
            field=str(field),
            before=before,
            after=after,
            reason=reason,
        )


def gate_name(entry: Any) -> str | None:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        value = entry.get("gate") or entry.get("gateId") or entry.get("name")
        return str(value) if value not in (None, "") else None
    return None


def gate_action(entry: Any) -> str:
    if isinstance(entry, str):
        return "activate"
    if isinstance(entry, dict):
        return str(entry.get("action") or "activate")
    return "activate"


def apply_gate_overrides(
    active_gates: list[str],
    overrides: list[Any],
    trace: list[dict[str, Any]],
    *,
    source: str,
    reason: str,
) -> list[str]:
    gates = list(active_gates)
    for override in overrides:
        name = gate_name(override)
        if not name:
            continue
        action = gate_action(override)
        before = name in gates
        action_lower = action.lower()

        if action_lower in {"deactivate", "disable", "relax", "remove"}:
            if source == "enterpriseStrategy" and name in HIGH_RISK_GATES:
                append_trace(
                    trace,
                    source=source,
                    target="activeGates",
                    field=name,
                    before="active" if before else "inactive",
                    after="kept_active" if before else "kept_inactive",
                    reason=f"enterprise override cannot relax high-risk gate: {name}",
                )
                continue
            gates = [gate for gate in gates if gate != name]
            append_trace(
                trace,
                source=source,
                target="activeGates",
                field=name,
                before="active" if before else "inactive",
                after="inactive",
                reason=reason,
            )
            continue

        if name not in gates:
            gates.append(name)
        append_trace(
            trace,
            source=source,
            target="activeGates",
            field=name,
            before="active" if before else "inactive",
            after="active",
            reason=reason,
        )
    return ordered_unique(gates)


def normalize_dimension_weights(industry: dict[str, Any]) -> dict[str, Any]:
    weights = dict(industry.get("dimensionWeights") or industry.get("weights") or {})
    for key in DIMENSION_KEYS:
        weights.setdefault(key, 0)
    return weights


def category_reason(category: dict[str, Any]) -> str:
    return str(category.get("reason") or "category best parameter pack override")


def enterprise_reason(enterprise: dict[str, Any]) -> str:
    reasons = enterprise.get("calibrationReasons")
    if isinstance(reasons, list) and reasons:
        return "; ".join(str(item) for item in reasons)
    return str(enterprise.get("reason") or "enterprise strategy override")


APPEND_SUFFIX = "__append"
REPLACE_SUFFIX = "__replace"


def deep_leaf_merge(
    base: Any,
    override: Any,
    *,
    source: str,
    base_path: str,
    source_map: dict[str, str],
    ops: list[dict[str, Any]],
) -> Any:
    """Recursively merge override into base; record per-leaf source and operations.

    Conventions:
      - dict + dict → recurse
      - "<key>__append": <list> → union into base[key] (preserving order)
      - "<key>__replace": <value> → force-replace base[key] regardless of base type
      - any other leaf → overwrite base[key]
    """
    if not isinstance(override, dict):
        if base != override:
            ops.append({"source": source, "field": base_path or "<root>", "op": "replace", "before": base, "after": override})
            if base_path:
                source_map[base_path] = source
        return override
    if not isinstance(base, dict):
        base = {}
    merged = dict(base)
    for key, value in override.items():
        if key.endswith(APPEND_SUFFIX) or key.endswith(REPLACE_SUFFIX):
            continue
        full_path = f"{base_path}.{key}" if base_path else key
        if isinstance(value, dict):
            base_value = merged.get(key) if isinstance(merged.get(key), dict) else {}
            merged[key] = deep_leaf_merge(
                base_value,
                value,
                source=source,
                base_path=full_path,
                source_map=source_map,
                ops=ops,
            )
        else:
            before = merged.get(key)
            merged[key] = value
            if before != value:
                ops.append({"source": source, "field": full_path, "op": "replace", "before": before, "after": value})
            source_map[full_path] = source
    for key, value in override.items():
        if key.endswith(APPEND_SUFFIX):
            target = key[: -len(APPEND_SUFFIX)]
            full_path = f"{base_path}.{target}" if base_path else target
            existing = list(merged.get(target) or []) if isinstance(merged.get(target), list) else []
            additions = list(value) if isinstance(value, list) else []
            merged_list = ordered_unique([str(x) if not isinstance(x, (dict, list)) else x for x in existing + additions])
            ops.append({"source": source, "field": full_path, "op": "append", "before": existing, "after": merged_list})
            source_map[full_path] = source
            merged[target] = merged_list
        elif key.endswith(REPLACE_SUFFIX):
            target = key[: -len(REPLACE_SUFFIX)]
            full_path = f"{base_path}.{target}" if base_path else target
            before = merged.get(target)
            merged[target] = value
            ops.append({"source": source, "field": full_path, "op": "force_replace", "before": before, "after": value})
            source_map[full_path] = source
    return merged


def merge_visual_expression_policy(
    industry: dict[str, Any] | None,
    category: dict[str, Any] | None,
    tenant: dict[str, Any] | None,
) -> tuple[dict[str, Any], dict[str, str], list[dict[str, Any]], dict[str, bool]]:
    """Three-layer leaf-merge for visualExpressionPolicy.

    Returns (mergedPolicy, sourceMap, mergeOps, layerPresence).
    Layer presence is reported separately so callers can compute fallback flags.
    """
    industry_pack = industry or {}
    industry_policy = industry_pack.get("visualExpressionPolicy") if isinstance(industry_pack, dict) else None
    category_policy = category if isinstance(category, dict) else None
    tenant_policy = tenant if isinstance(tenant, dict) else None

    presence = {
        "industry": bool(industry_policy),
        "category": bool(category_policy),
        "tenant": bool(tenant_policy),
    }

    if not any(presence.values()):
        return {}, {}, [], presence

    source_map: dict[str, str] = {}
    ops: list[dict[str, Any]] = []
    merged: dict[str, Any] = {}

    if industry_policy:
        merged = deep_leaf_merge(merged, industry_policy, source="industry", base_path="", source_map=source_map, ops=ops)
    if category_policy:
        merged = deep_leaf_merge(merged, category_policy, source="category", base_path="", source_map=source_map, ops=ops)
    if tenant_policy:
        merged = deep_leaf_merge(merged, tenant_policy, source="tenant", base_path="", source_map=source_map, ops=ops)
    return merged, source_map, ops, presence


def merge_scenario_policy(
    industry: dict[str, Any] | None,
    tenant: dict[str, Any] | None,
) -> tuple[dict[str, Any], dict[str, str], list[dict[str, Any]], dict[str, bool]]:
    industry_pack = industry or {}
    industry_policy = industry_pack.get("scenarioPolicy") if isinstance(industry_pack, dict) else None
    tenant_policy = tenant if isinstance(tenant, dict) else None
    presence = {
        "industry": bool(industry_policy),
        "tenant": bool(tenant_policy),
    }
    if not any(presence.values()):
        return {}, {}, [], presence
    source_map: dict[str, str] = {}
    ops: list[dict[str, Any]] = []
    merged: dict[str, Any] = {}
    if industry_policy:
        merged = deep_leaf_merge(merged, industry_policy, source="industry", base_path="", source_map=source_map, ops=ops)
    if tenant_policy:
        merged = deep_leaf_merge(merged, tenant_policy, source="tenant", base_path="", source_map=source_map, ops=ops)
    return merged, source_map, ops, presence


def extract_tenant_visual_override(client_policy: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(client_policy, dict):
        return None
    overrides = client_policy.get("tenantOverrides")
    if not isinstance(overrides, dict):
        return None
    visual = overrides.get("visualExpression")
    if not isinstance(visual, dict):
        return None
    data = visual.get("data")
    return data if isinstance(data, dict) else None


def extract_tenant_scenario_override(client_policy: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(client_policy, dict):
        return None
    overrides = client_policy.get("tenantOverrides")
    if not isinstance(overrides, dict):
        return None
    scenario = overrides.get("scenarioPolicy")
    if not isinstance(scenario, dict):
        return None
    data = scenario.get("data")
    return data if isinstance(data, dict) else scenario


def resolve_parameter_pack(
    *,
    industry: dict[str, Any],
    category: dict[str, Any] | None,
    enterprise: dict[str, Any] | None,
    enterprise_profile: dict[str, Any] | None = None,
    enterprise_profile_ref: str | None = None,
    client_policy: dict[str, Any] | None = None,
    client_policy_ref: str | None = None,
    category_profile: dict[str, Any] | None = None,
    category_visual_policy: dict[str, Any] | None = None,
    category_visual_policy_ref: str | None = None,
    task_id: str = "",
) -> tuple[dict[str, Any], dict[str, Any]]:
    base_ref = pack_ref(industry, "packId", "id") or "industry_default_v1"
    category_ref = pack_ref(category, "packId", "id")
    enterprise_ref = pack_ref(enterprise, "strategyId", "id")
    profile_ref = enterprise_profile_ref or pack_ref(enterprise_profile, "profileId", "enterpriseId", "id")
    client_ref = client_policy_ref or pack_ref(client_policy, "policyId", "id")
    identity = enterprise_identity(enterprise_profile)
    data_status = enterprise_data_status(enterprise_profile)
    policy_available = bool(client_policy)
    overlay_status = {
        "policyAvailable": policy_available,
        "enterpriseDataAvailable": bool(data_status.get("available")),
        "clientOverlayAvailable": policy_available or bool(data_status.get("available")),
    }

    fallback_flags = {
        "categoryStrategyFallback": category is None,
        "enterpriseStrategyMissing": enterprise is None,
        "enterpriseProfileMissing": enterprise_profile is None,
        "clientPolicyMissing": not policy_available,
        "evidenceMappingFallback": False,
    }
    theme_taxonomy = opportunity_theme_taxonomy(category_profile)
    clustering_policy = theme_clustering_policy(category)
    fallback_flags["opportunityThemeTaxonomyFallback"] = not bool(theme_taxonomy)
    missing_inputs: list[str] = []
    if category is None:
        missing_inputs.append("CategoryBestParameterPack")
    if enterprise is None:
        missing_inputs.append("EnterpriseOpportunityStrategy")
    if enterprise_profile is None:
        missing_inputs.append("EnterpriseProfile")
    if not policy_available:
        missing_inputs.append("ClientOpportunityPolicy")
    if category_profile and not category_profile.get("industryId"):
        missing_inputs.append(f"CategoryProfile.industryId assumed {base_ref}")
    if not theme_taxonomy:
        missing_inputs.append("OpportunityThemeTaxonomy")

    dimension_weights = normalize_dimension_weights(industry)
    fact_weights = dict(industry.get("factWeights") or {})
    thresholds = dict(industry.get("thresholds") or {})
    active_gates = [str(gate) for gate in industry.get("gateRules", [])]
    trace_entries: list[dict[str, Any]] = []

    append_trace(
        trace_entries,
        source="industryDefault",
        target="dimensionWeights",
        field="*",
        before=None,
        after=dimension_weights,
        reason=f"loaded base industry pack {base_ref}",
    )
    append_trace(
        trace_entries,
        source="industryDefault",
        target="factWeights",
        field="*",
        before=None,
        after=fact_weights,
        reason=f"loaded base industry pack {base_ref}",
    )
    append_trace(
        trace_entries,
        source="industryDefault",
        target="activeGates",
        field="*",
        before=None,
        after=active_gates,
        reason=f"loaded base industry pack {base_ref}",
    )
    append_trace(
        trace_entries,
        source="categoryProfile" if theme_taxonomy else "industryDefault",
        target="opportunityThemeTaxonomy",
        field="*",
        before=None,
        after=theme_taxonomy,
        reason="loaded category opportunity theme taxonomy"
        if theme_taxonomy
        else "missing opportunity theme taxonomy; downstream must use conservative fallback",
    )
    append_trace(
        trace_entries,
        source="categoryBest" if clustering_policy else "industryDefault",
        target="themeClusteringPolicy",
        field="*",
        before=None,
        after=clustering_policy,
        reason="loaded category theme clustering policy"
        if clustering_policy
        else "missing theme clustering policy; downstream must use conservative fallback",
    )

    if category is None:
        append_trace(
            trace_entries,
            source="categoryBest",
            target="dimensionWeights",
            field="*",
            before=dimension_weights,
            after=dimension_weights,
            reason="missing category pack; kept industry defaults",
        )
    else:
        reason = category_reason(category)
        apply_mapping_overrides(
            dimension_weights,
            dict(category.get("dimensionOverrides") or category.get("weights") or {}),
            trace_entries,
            source="categoryBest",
            target_name="dimensionWeights",
            reason=reason,
        )
        apply_mapping_overrides(
            fact_weights,
            dict(category.get("factOverrides") or {}),
            trace_entries,
            source="categoryBest",
            target_name="factWeights",
            reason=reason,
        )
        apply_mapping_overrides(
            thresholds,
            dict(category.get("thresholdOverrides") or category.get("thresholds") or {}),
            trace_entries,
            source="categoryBest",
            target_name="thresholds",
            reason=reason,
        )
        gate_overrides = category.get("gateOverrides")
        if gate_overrides is None:
            gate_overrides = category.get("categoryGates") or category.get("gateRules") or []
        active_gates = apply_gate_overrides(
            active_gates,
            gate_overrides if isinstance(gate_overrides, list) else [],
            trace_entries,
            source="categoryBest",
            reason=reason,
        )

    if enterprise is None:
        append_trace(
            trace_entries,
            source="enterpriseStrategy",
            target="dimensionWeights",
            field="*",
            before=dimension_weights,
            after=dimension_weights,
            reason="missing enterprise strategy; mark enterprise unknown",
        )
    else:
        reason = enterprise_reason(enterprise)
        apply_mapping_overrides(
            dimension_weights,
            dict(enterprise.get("dimensionOverrides") or enterprise.get("weightOverrides") or {}),
            trace_entries,
            source="enterpriseStrategy",
            target_name="dimensionWeights",
            reason=reason,
        )
        apply_mapping_overrides(
            fact_weights,
            dict(enterprise.get("factOverrides") or {}),
            trace_entries,
            source="enterpriseStrategy",
            target_name="factWeights",
            reason=reason,
        )
        apply_mapping_overrides(
            thresholds,
            dict(enterprise.get("thresholdOverrides") or {}),
            trace_entries,
            source="enterpriseStrategy",
            target_name="thresholds",
            reason=reason,
        )
        gate_overrides = enterprise.get("gateOverrides") or []
        active_gates = apply_gate_overrides(
            active_gates,
            gate_overrides if isinstance(gate_overrides, list) else [],
            trace_entries,
            source="enterpriseStrategy",
            reason=reason,
        )

    if enterprise_profile is None:
        append_trace(
            trace_entries,
            source="enterpriseProfile",
            target="enterpriseIdentity",
            field="*",
            before=None,
            after={},
            reason="missing enterprise profile; ownership separation unknown",
        )
    else:
        append_trace(
            trace_entries,
            source="enterpriseProfile",
            target="enterpriseIdentity",
            field="*",
            before=None,
            after=identity,
            reason=f"loaded enterprise identity from {profile_ref or 'enterprise profile'}",
        )

    if not policy_available:
        append_trace(
            trace_entries,
            source="clientOpportunityPolicy",
            target="clientOverlayStatus",
            field="*",
            before=None,
            after=overlay_status,
            reason="missing client opportunity policy; keep generic track only",
        )
    else:
        append_trace(
            trace_entries,
            source="clientOpportunityPolicy",
            target="clientOverlayStatus",
            field="*",
            before=None,
            after=overlay_status,
            reason=f"loaded optional client opportunity policy from {client_ref or 'client policy'}",
        )

    tenant_visual_override = extract_tenant_visual_override(client_policy)
    visual_policy, visual_source_map, visual_ops, visual_presence = merge_visual_expression_policy(
        industry,
        category_visual_policy,
        tenant_visual_override,
    )
    fallback_flags["visualExpressionPolicyMissing"] = not any(visual_presence.values())
    if not any(visual_presence.values()):
        missing_inputs.append("VisualExpressionPolicy")
    if visual_presence["industry"]:
        append_trace(
            trace_entries,
            source="industryDefault",
            target="visualExpressionPolicy",
            field="*",
            before=None,
            after={"layerLoaded": "industry"},
            reason=f"industry visualExpressionPolicy loaded from {base_ref}",
        )
    if visual_presence["category"]:
        append_trace(
            trace_entries,
            source="categoryBest",
            target="visualExpressionPolicy",
            field="*",
            before=None,
            after={"layerLoaded": "category", "ref": category_visual_policy_ref},
            reason="category visualExpressionPolicy override applied",
        )
    if visual_presence["tenant"]:
        append_trace(
            trace_entries,
            source="tenantOverrides",
            target="visualExpressionPolicy",
            field="*",
            before=None,
            after={"layerLoaded": "tenant"},
            reason="tenant visualExpressionPolicy override applied via client_policy.tenantOverrides.visualExpression",
        )
    for op in visual_ops:
        append_trace(
            trace_entries,
            source=f"visualExpressionPolicy.{op['source']}",
            target="visualExpressionPolicy",
            field=op["field"],
            before=op["before"],
            after=op["after"],
            reason=f"leaf-merge {op['op']}",
        )

    tenant_scenario_override = extract_tenant_scenario_override(client_policy)
    scenario_policy, scenario_source_map, scenario_ops, scenario_presence = merge_scenario_policy(
        industry,
        tenant_scenario_override,
    )
    fallback_flags["scenarioPolicyMissing"] = not any(scenario_presence.values())
    if not any(scenario_presence.values()):
        missing_inputs.append("ScenarioPolicy")
    if scenario_presence["industry"]:
        append_trace(
            trace_entries,
            source="industryDefault",
            target="scenarioPolicy",
            field="*",
            before=None,
            after={"layerLoaded": "industry"},
            reason=f"industry scenarioPolicy loaded from {base_ref}",
        )
    if scenario_presence["tenant"]:
        append_trace(
            trace_entries,
            source="tenantOverrides",
            target="scenarioPolicy",
            field="*",
            before=None,
            after={"layerLoaded": "tenant"},
            reason="tenant scenarioPolicy override applied via client_policy.tenantOverrides.scenarioPolicy",
        )
    for op in scenario_ops:
        append_trace(
            trace_entries,
            source=f"scenarioPolicy.{op['source']}",
            target="scenarioPolicy",
            field=op["field"],
            before=op["before"],
            after=op["after"],
            reason=f"leaf-merge {op['op']}",
        )

    created_at = now_iso()
    category_id = ""
    if category_profile:
        category_id = str(category_profile.get("categoryId") or "")
    if not category_id and category:
        category_id = str(category.get("categoryId") or "")
    resolved_pack_id = "_".join(
        part for part in ("resolved", category_id, enterprise_ref or "enterprise_unknown") if part
    )

    resolved = {
        "resolvedPackId": resolved_pack_id,
        "taskId": task_id,
        "baseIndustryPackRef": base_ref,
        "categoryPackRef": category_ref,
        "enterpriseStrategyRef": enterprise_ref,
        "enterpriseProfileRef": profile_ref,
        "enterpriseIdentity": identity,
        "clientOpportunityPolicyRef": client_ref if policy_available else None,
        "clientOpportunityPolicy": client_policy if policy_available else {},
        "clientOverlayStatus": overlay_status,
        "enterpriseDataStatus": data_status,
        "opportunityThemeTaxonomy": theme_taxonomy,
        "themeClusteringPolicy": clustering_policy,
        "fallbackFlags": fallback_flags,
        "resolvedDimensionWeights": dimension_weights,
        "resolvedFactWeights": fact_weights,
        "thresholds": thresholds,
        "activeGates": ordered_unique(active_gates),
        "visualExpressionPolicy": visual_policy,
        "visualExpressionPolicySourceMap": visual_source_map,
        "visualExpressionPolicyLayerPresence": visual_presence,
        "scenarioPolicy": scenario_policy,
        "scenarioPolicySourceMap": scenario_source_map,
        "scenarioPolicyLayerPresence": scenario_presence,
        "categoryVisualPolicyRef": category_visual_policy_ref,
        "resolutionTrace": trace_entries,
        "missingStrategyInputs": ordered_unique(missing_inputs),
        "createdAt": created_at,
    }

    trace = {
        "taskId": task_id,
        "resolvedPackId": resolved_pack_id,
        "strategyRefs": {
            "baseIndustryPackRef": base_ref,
            "categoryPackRef": category_ref,
            "enterpriseStrategyRef": enterprise_ref,
            "enterpriseProfileRef": profile_ref,
            "clientOpportunityPolicyRef": client_ref if policy_available else None,
            "categoryVisualPolicyRef": category_visual_policy_ref,
        },
        "fallbackFlags": fallback_flags,
        "appliedOverrides": trace_entries,
        "activeGates": resolved["activeGates"],
        "missingStrategyInputs": resolved["missingStrategyInputs"],
        "policyTrace": {
            "visualExpressionPolicy": visual_source_map,
            "visualExpressionPolicyLayerPresence": visual_presence,
            "scenarioPolicy": scenario_source_map,
            "scenarioPolicyLayerPresence": scenario_presence,
        },
        "reasoningConsumers": [
            "demand-analysis",
            "trend-insight",
            "visual-demand-probe",
            "shelf-fit-analysis",
        ],
        "downstreamConsumers": [
            "insight-report",
            "opportunity-score-gate",
            "opportunity-execution-blueprint",
        ],
    }
    return resolved, trace


def main() -> None:
    parser = argparse.ArgumentParser(description="Build ResolvedParameterPack and AnalysisStrategyTrace.")
    parser.add_argument("--industry-pack", type=Path, required=True)
    parser.add_argument("--category-pack", type=Path)
    parser.add_argument("--enterprise-strategy", type=Path)
    parser.add_argument("--enterprise-profile", type=Path)
    parser.add_argument("--client-policy", type=Path)
    parser.add_argument("--category-profile", type=Path)
    parser.add_argument(
        "--category-visual-policy",
        type=Path,
        help="Optional category-level visualExpressionPolicy override JSON, e.g. categories/<id>/visual_expression_policy.override.json",
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--task-id", default="")
    args = parser.parse_args()

    category_profile = load_optional_json(args.category_profile)
    client_policy_path = args.client_policy or (args.output_dir / "client_opportunity_policy.json")
    category_visual_policy = load_optional_json(args.category_visual_policy)
    resolved, trace = resolve_parameter_pack(
        industry=load_json(args.industry_pack),
        category=load_optional_json(args.category_pack),
        enterprise=load_optional_json(args.enterprise_strategy),
        enterprise_profile=load_optional_json(args.enterprise_profile),
        enterprise_profile_ref=str(args.enterprise_profile) if args.enterprise_profile else None,
        client_policy=load_optional_json(client_policy_path),
        client_policy_ref=str(client_policy_path) if client_policy_path.exists() else None,
        category_profile=category_profile,
        category_visual_policy=category_visual_policy,
        category_visual_policy_ref=str(args.category_visual_policy) if args.category_visual_policy else None,
        task_id=args.task_id,
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_json(args.output_dir / "resolved_parameter_pack.json", resolved)
    write_json(args.output_dir / "analysis_strategy_trace.json", trace)

    print(f"resolved parameter pack: {args.output_dir / 'resolved_parameter_pack.json'}")
    print(f"analysis strategy trace: {args.output_dir / 'analysis_strategy_trace.json'}")
    print(
        "fallbackFlags="
        f"{resolved['fallbackFlags']} activeGates={len(resolved['activeGates'])} "
        f"dimensionWeights={len(resolved['resolvedDimensionWeights'])}"
    )


if __name__ == "__main__":
    main()
