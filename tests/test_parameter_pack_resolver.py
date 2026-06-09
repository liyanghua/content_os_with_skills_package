from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "skills/strategy/parameter-pack-management/scripts/build_resolved_parameter_pack.py"


def load_resolver():
    spec = importlib.util.spec_from_file_location("build_resolved_parameter_pack", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def industry_pack() -> dict:
    return {
        "packId": "industry_default_v1",
        "packType": "industryDefault",
        "industryId": "commerce_default",
        "dimensionWeights": {
            "demandStrength": 0.18,
            "trendStrength": 0.12,
            "contentPotential": 0.12,
            "shelfFit": 0.12,
            "ownProductFit": 0.12,
            "competitionGap": 0.10,
            "visualConsistency": 0.08,
            "dataQuality": 0.08,
            "executionFeasibility": 0.08,
        },
        "factWeights": {
            "explicitPain": 1.0,
            "contentEngagement": 0.4,
            "transactionEvidence": 0.9,
        },
        "thresholds": {"initiate": 0.72},
        "gateRules": ["noDemandEvidence", "weakDataQuality", "promiseProofGap"],
    }


def test_resolver_falls_back_to_industry_pack_without_optional_layers() -> None:
    resolver = load_resolver()

    resolved, trace = resolver.resolve_parameter_pack(
        industry=industry_pack(),
        category=None,
        enterprise=None,
        enterprise_profile=None,
        category_profile={"categoryId": "50023285", "categoryName": "刘海片"},
        task_id="task_1",
    )

    assert resolved["baseIndustryPackRef"] == "industry_default_v1"
    assert resolved["categoryPackRef"] is None
    assert resolved["enterpriseStrategyRef"] is None
    assert resolved["fallbackFlags"]["categoryStrategyFallback"] is True
    assert resolved["fallbackFlags"]["enterpriseStrategyMissing"] is True
    assert resolved["fallbackFlags"]["enterpriseProfileMissing"] is True
    assert resolved["fallbackFlags"]["clientPolicyMissing"] is True
    assert "CategoryBestParameterPack" in resolved["missingStrategyInputs"]
    assert "EnterpriseOpportunityStrategy" in resolved["missingStrategyInputs"]
    assert "EnterpriseProfile" in resolved["missingStrategyInputs"]
    assert "ClientOpportunityPolicy" in resolved["missingStrategyInputs"]
    assert resolved["enterpriseProfileRef"] is None
    assert resolved["enterpriseIdentity"] == {}
    assert resolved["clientOpportunityPolicyRef"] is None
    assert resolved["clientOpportunityPolicy"] == {}
    assert resolved["clientOverlayStatus"]["policyAvailable"] is False
    assert resolved["clientOverlayStatus"]["clientOverlayAvailable"] is False
    assert resolved["enterpriseDataStatus"]["available"] is False
    assert resolved["resolvedDimensionWeights"]["trendStrength"] == 0.12
    assert resolved["resolvedFactWeights"]["explicitPain"] == 1.0
    assert resolved["activeGates"] == ["noDemandEvidence", "weakDataQuality", "promiseProofGap"]
    assert trace["fallbackFlags"] == resolved["fallbackFlags"]


def test_resolver_applies_category_overrides_and_records_trace() -> None:
    resolver = load_resolver()
    category = {
        "packId": "category_50023285_pack_v1",
        "packType": "categoryBest",
        "dimensionOverrides": {"visualConsistency": "+0.04", "trendStrength": 0.16},
        "factOverrides": {"contentEngagement": "cap_0.3", "realPersonTryOn": 0.85},
        "thresholdOverrides": {"initiate": 0.78},
        "gateOverrides": [{"gate": "colorMismatchRisk", "action": "activate"}],
    }

    resolved, trace = resolver.resolve_parameter_pack(
        industry=industry_pack(),
        category=category,
        enterprise=None,
        enterprise_profile=None,
        category_profile={"categoryId": "50023285"},
        task_id="task_2",
    )

    assert resolved["categoryPackRef"] == "category_50023285_pack_v1"
    assert resolved["resolvedDimensionWeights"]["visualConsistency"] == 0.12
    assert resolved["resolvedDimensionWeights"]["trendStrength"] == 0.16
    assert resolved["resolvedFactWeights"]["contentEngagement"] == 0.3
    assert resolved["resolvedFactWeights"]["realPersonTryOn"] == 0.85
    assert resolved["thresholds"]["initiate"] == 0.78
    assert "colorMismatchRisk" in resolved["activeGates"]
    fields = {(item["source"], item["target"], item["field"]) for item in trace["appliedOverrides"]}
    assert ("categoryBest", "dimensionWeights", "visualConsistency") in fields
    assert ("categoryBest", "factWeights", "contentEngagement") in fields


def test_resolver_merges_category_theme_taxonomy_and_clustering_policy() -> None:
    resolver = load_resolver()
    category_profile = {
        "categoryId": "children-desk-mat",
        "categoryName": "儿童桌垫",
        "opportunityThemeTaxonomy": {
            "themeAnchors": [
                {"themeKey": "anti_stain_clean", "label": "防污易清洁", "terms": ["防污", "易清洁", "可擦写"]},
                {"themeKey": "eye_protection", "label": "护眼", "terms": ["护眼", "柔和", "防眩光"]},
            ],
            "genericStopTerms": ["桌垫", "儿童", "学习"],
            "mergeSignals": ["同一使用场景", "共享证据链"],
            "splitSignals": ["功能诉求不同", "材质证明不同"],
            "defaultThemeFallback": "merge_to_primary",
        },
    }
    category = {
        "packId": "category_children_desk_mat_pack_v1",
        "packType": "categoryBest",
        "categoryId": "children-desk-mat",
        "themeClusteringPolicy": {
            "minEvidenceRefsPerTheme": 1,
            "strongPatternPriority": ["full_chain_thread", "demand_shelf_fit"],
            "splitPreference": ["scene", "product_form"],
            "fallbackMode": "merge_to_primary",
        },
    }

    resolved, trace = resolver.resolve_parameter_pack(
        industry=industry_pack(),
        category=category,
        enterprise=None,
        enterprise_profile=None,
        category_profile=category_profile,
        task_id="task_theme_taxonomy",
    )

    assert resolved["opportunityThemeTaxonomy"]["themeAnchors"][0]["themeKey"] == "anti_stain_clean"
    assert resolved["opportunityThemeTaxonomy"]["genericStopTerms"] == ["桌垫", "儿童", "学习"]
    assert resolved["themeClusteringPolicy"]["splitPreference"] == ["scene", "product_form"]
    assert resolved["fallbackFlags"]["opportunityThemeTaxonomyFallback"] is False
    assert any(
        item["source"] == "categoryProfile"
        and item["target"] == "opportunityThemeTaxonomy"
        for item in trace["appliedOverrides"]
    )


def test_enterprise_overrides_can_adjust_weights_and_tighten_gates() -> None:
    resolver = load_resolver()
    enterprise = {
        "strategyId": "enterprise_strategy_1",
        "dimensionOverrides": {"ownProductFit": "+0.05", "dataQuality": "-0.02"},
        "factOverrides": {"proofAssetCapability": 0.9},
        "thresholdOverrides": {"observe": 0.45},
        "gateOverrides": [{"gate": "noEnterpriseFit", "action": "activate"}],
        "calibrationReasons": ["enterprise has strong proof assets"],
    }

    resolved, trace = resolver.resolve_parameter_pack(
        industry=industry_pack(),
        category=None,
        enterprise=enterprise,
        enterprise_profile=None,
        category_profile={"categoryId": "50023285"},
        task_id="task_3",
    )

    assert resolved["enterpriseStrategyRef"] == "enterprise_strategy_1"
    assert resolved["resolvedDimensionWeights"]["ownProductFit"] == 0.17
    assert resolved["resolvedDimensionWeights"]["dataQuality"] == 0.06
    assert resolved["resolvedFactWeights"]["proofAssetCapability"] == 0.9
    assert resolved["thresholds"]["observe"] == 0.45
    assert "noEnterpriseFit" in resolved["activeGates"]
    assert any(item["source"] == "enterpriseStrategy" for item in trace["appliedOverrides"])


def test_enterprise_cannot_silently_relax_high_risk_gate() -> None:
    resolver = load_resolver()
    enterprise = {
        "strategyId": "enterprise_strategy_1",
        "gateOverrides": [{"gate": "promiseProofGap", "action": "deactivate"}],
    }

    resolved, trace = resolver.resolve_parameter_pack(
        industry=industry_pack(),
        category=None,
        enterprise=enterprise,
        enterprise_profile=None,
        category_profile={"categoryId": "50023285"},
        task_id="task_4",
    )

    assert "promiseProofGap" in resolved["activeGates"]
    guardrail_entries = [
        item for item in trace["appliedOverrides"]
        if item["source"] == "enterpriseStrategy" and item["field"] == "promiseProofGap"
    ]
    assert guardrail_entries
    assert guardrail_entries[0]["after"] == "kept_active"
    assert "cannot relax" in guardrail_entries[0]["reason"]


def test_resolver_merges_enterprise_profile_identity_without_strategy_overrides() -> None:
    resolver = load_resolver()
    enterprise_profile = {
        "enterpriseId": "sky_tree",
        "enterpriseName": "天空树",
        "version": "0.1.0",
        "enterpriseIdentity": {
            "ownBrandNames": ["天空树"],
            "ownBrandAliases": ["Sky Tree"],
            "ownShopNames": ["天空树旗舰店", "沐妍假发旗舰店"],
            "ownShopIds": ["369140217"],
            "matchPolicy": "exact_or_alias",
        },
        "ownedDataRefs": {
            "ownGoodsRef": "shelf/raw/own_goods.json",
            "ownGoodsMetricsRef": "shelf/raw/own_goods_metrics_nd.json",
        },
    }

    resolved, trace = resolver.resolve_parameter_pack(
        industry=industry_pack(),
        category=None,
        enterprise=None,
        enterprise_profile=enterprise_profile,
        enterprise_profile_ref="strategy/enterprise_profile.json",
        category_profile={"categoryId": "50023285"},
        task_id="task_5",
    )

    assert resolved["enterpriseProfileRef"] == "strategy/enterprise_profile.json"
    assert resolved["fallbackFlags"]["enterpriseProfileMissing"] is False
    assert "EnterpriseProfile" not in resolved["missingStrategyInputs"]
    assert resolved["enterpriseIdentity"]["ownBrandNames"] == ["天空树"]
    assert resolved["enterpriseIdentity"]["ownShopNames"] == ["天空树旗舰店", "沐妍假发旗舰店"]
    assert resolved["enterpriseIdentity"]["ownShopIds"] == ["369140217"]
    assert resolved["enterpriseIdentity"]["matchPolicy"] == "exact_or_alias"
    assert resolved["enterpriseDataStatus"]["available"] is True
    assert resolved["enterpriseDataStatus"]["status"] == "available"
    assert resolved["resolvedDimensionWeights"]["ownProductFit"] == 0.12
    assert any(
        item["source"] == "enterpriseProfile"
        and item["target"] == "enterpriseIdentity"
        and item["field"] == "*"
        for item in trace["appliedOverrides"]
    )


def test_resolver_merges_optional_client_policy_as_overlay_not_required() -> None:
    resolver = load_resolver()
    client_policy = {
        "policyId": "sky_tree_policy_v1",
        "enterpriseId": "sky_tree",
        "version": "0.1.0",
        "policyRules": [
            {
                "ruleId": "rule_modify_existing_product",
                "ruleType": "productDecision",
                "trigger": "有自有商品承接时优先改品",
                "recommendedActionType": "modify_existing_product",
                "sourceRefs": ["content-os/docs/clients_policy/天空树洞察助手逻辑.md"],
            }
        ],
        "clientGuardrails": ["不得仅凭视觉热度开品"],
    }

    resolved, trace = resolver.resolve_parameter_pack(
        industry=industry_pack(),
        category=None,
        enterprise=None,
        enterprise_profile=None,
        client_policy=client_policy,
        client_policy_ref="strategy/client_opportunity_policy.json",
        category_profile={"categoryId": "50023285"},
        task_id="task_6",
    )

    assert resolved["clientOpportunityPolicyRef"] == "strategy/client_opportunity_policy.json"
    assert resolved["clientOpportunityPolicy"]["policyId"] == "sky_tree_policy_v1"
    assert resolved["fallbackFlags"]["clientPolicyMissing"] is False
    assert "ClientOpportunityPolicy" not in resolved["missingStrategyInputs"]
    assert resolved["clientOverlayStatus"]["policyAvailable"] is True
    assert resolved["clientOverlayStatus"]["enterpriseDataAvailable"] is False
    assert resolved["clientOverlayStatus"]["clientOverlayAvailable"] is True
    assert resolved["enterpriseDataStatus"]["available"] is False
    assert any(
        item["source"] == "clientOpportunityPolicy"
        and item["target"] == "clientOverlayStatus"
        and item["field"] == "*"
        for item in trace["appliedOverrides"]
    )
