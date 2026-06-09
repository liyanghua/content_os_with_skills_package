from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TRANSLATION_SKILL_PATH = ROOT / "skills/reasoning/opportunity-translation/SKILL.md"
TRANSLATION_TEMPLATE_PATH = ROOT / "skills/reasoning/opportunity-translation/templates/opportunity_directions.json"
TRANSLATION_BUILDER_PATH = ROOT / "skills/reasoning/opportunity-translation/scripts/build_opportunity_directions.py"
TRANSLATION_VALIDATOR_PATH = ROOT / "skills/reasoning/opportunity-translation/scripts/validate_opportunity_translation.py"
CARD_SKILL_PATH = ROOT / "skills/core/opportunity-card/SKILL.md"
CARD_TEMPLATE_PATH = ROOT / "skills/core/opportunity-card/templates/opportunity_cards.json"
CARD_BUILDER_PATH = ROOT / "skills/core/opportunity-card/scripts/build_opportunity_cards.py"
CARD_VALIDATOR_PATH = ROOT / "skills/core/opportunity-card/scripts/validate_opportunity_card.py"
PYTHON = sys.executable


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def add_independent_opportunity_threads(artifact_root: Path) -> None:
    report_path = artifact_root / "insight/insight_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["insightThreads"].extend(
        [
            {
                "threadId": "thread_high_scalp_shelf",
                "headline": "高颅顶遮白发方向已有货架承接",
                "businessMeaning": "高颅顶遮白发仍属于同一商品方向，需要补主图和评价证明。",
                "crossStagePattern": "demand_shelf_fit",
                "supportingEvidenceIds": ["ev_demand", "ev_shelf"],
                "confidence": "medium",
                "whatIsKnown": ["同方向已有商品承接"],
                "whatIsHypothesis": ["自有商品证明需要补齐"],
                "whatIsMissing": ["近景主图和评价证明"],
                "risksAndGuardrails": ["不要把视觉承诺直接写成效果保证"],
                "recommendedNextStep": "enter_opportunity_translation",
            },
            {
                "threadId": "thread_oil_rescue",
                "headline": "油头急救与早八快速出门形成独立场景机会",
                "businessMeaning": "用户希望快速遮住油头和扁塌，适合单独验证懒人快速出门场景。",
                "crossStagePattern": "full_chain_thread",
                "supportingEvidenceIds": ["ev_oil_rescue"],
                "confidence": "medium",
                "whatIsKnown": ["油头急救是独立使用场景"],
                "whatIsHypothesis": ["需要验证用户是否愿意购买专门承接该场景的 SKU"],
                "whatIsMissing": ["缺少该场景成交验证"],
                "risksAndGuardrails": ["不能只凭内容互动开新品"],
                "recommendedNextStep": "enter_opportunity_translation",
            },
            {
                "threadId": "thread_no_cut_bangs",
                "headline": "不剪发换刘海适合低风险造型验证",
                "businessMeaning": "不剪发也能换刘海是另一类风格尝鲜需求，应与遮白发场景分开验证。",
                "crossStagePattern": "demand_visual_alignment",
                "supportingEvidenceIds": ["ev_no_cut_bangs"],
                "confidence": "medium",
                "whatIsKnown": ["用户希望低风险换造型"],
                "whatIsHypothesis": ["需要验证具体风格偏好和转化"],
                "whatIsMissing": ["缺少风格 SKU 点击与咨询数据"],
                "risksAndGuardrails": ["视觉偏好不能直接升级成需求结论"],
                "recommendedNextStep": "enter_opportunity_translation",
            },
        ]
    )
    write_json(report_path, report)

    evidence_path = artifact_root / "evidence/evidence_pack.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    evidence["evidenceBlocks"].extend(
        [
            {
                "evidenceId": "ev_oil_rescue",
                "type": "commentEvidence",
                "usableFor": ["demandStrength"],
                "rawExcerpt": "早八来不及洗头，想要一个油头急救、三分钟快速出门的刘海片。",
                "facts": {"content": "油头急救，三分钟快速出门。"},
            },
            {
                "evidenceId": "ev_no_cut_bangs",
                "type": "commentEvidence",
                "usableFor": ["demandStrength"],
                "rawExcerpt": "不想剪头发但想换刘海，最好可以低风险换造型。",
                "facts": {"content": "不剪发换刘海，低风险换造型。"},
            },
        ]
    )
    write_json(evidence_path, evidence)


def with_wig_theme_taxonomy(artifact_root: Path) -> None:
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    resolved = json.loads(resolved_path.read_text(encoding="utf-8"))
    resolved["opportunityThemeTaxonomy"] = {
        "seedThemes": [
            {"themeKey": "high_scalp_white_hair", "label": "高颅顶遮白发", "terms": ["高颅顶", "遮白发", "遮发缝", "裸感", "无边"]},
            {"themeKey": "oil_rescue", "label": "油头急救", "terms": ["油头", "急救", "早八", "快速出门", "三分钟"]},
            {"themeKey": "no_cut_style", "label": "不剪发换刘海", "terms": ["不剪发", "换刘海", "换造型", "风格尝鲜"]},
        ],
        "themeAnchors": [
            {"themeKey": "high_scalp_white_hair", "label": "高颅顶遮白发", "terms": ["高颅顶", "遮白发", "遮发缝", "裸感", "无边"]},
            {"themeKey": "oil_rescue", "label": "油头急救", "terms": ["油头", "急救", "早八", "快速出门", "三分钟"]},
            {"themeKey": "no_cut_style", "label": "不剪发换刘海", "terms": ["不剪发", "换刘海", "换造型", "风格尝鲜"]},
        ],
        "genericStopTerms": ["刘海", "假发", "补发", "自然"],
        "mergeSignals": ["共享证据链", "同一商品方向"],
        "splitSignals": ["独立使用场景", "独立购买理由"],
        "defaultThemeFallback": "merge_to_primary",
    }
    resolved["themeClusteringPolicy"] = {
        "strongPatternPriority": ["full_chain_thread", "demand_shelf_fit", "trend_shelf_commercialization"],
        "minEvidenceRefsPerTheme": 1,
        "splitPreference": ["scene", "product_form"],
        "fallbackMode": "merge_to_primary",
    }
    write_json(resolved_path, resolved)


def make_children_desk_mat_artifact_root(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "desk_task"
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "resolvedPackId": "resolved_children_desk_mat",
            "enterpriseIdentity": {},
            "fallbackFlags": {"enterpriseStrategyMissing": True, "enterpriseProfileMissing": True, "opportunityThemeTaxonomyFallback": False},
            "activeGates": ["promiseProofGap"],
            "missingStrategyInputs": ["EnterpriseOpportunityStrategy"],
            "clientOpportunityPolicy": {},
            "clientOverlayStatus": {"policyAvailable": False, "enterpriseDataAvailable": False, "clientOverlayAvailable": False},
            "enterpriseDataStatus": {"available": False, "status": "missing_or_unavailable"},
            "opportunityThemeTaxonomy": {
                "themeAnchors": [
                    {"themeKey": "anti_stain_clean", "label": "防污易清洁", "terms": ["防污", "易清洁", "可擦写", "污渍"]},
                    {"themeKey": "eye_protection", "label": "护眼", "terms": ["护眼", "柔和", "防眩光", "反光"]},
                    {"themeKey": "anti_slip_safety", "label": "防滑安全", "terms": ["防滑", "安全", "无味"]},
                ],
                "genericStopTerms": ["儿童", "桌垫", "学习", "桌面"],
                "mergeSignals": ["同一使用场景"],
                "splitSignals": ["功能诉求不同"],
                "defaultThemeFallback": "merge_to_primary",
            },
            "themeClusteringPolicy": {
                "strongPatternPriority": ["full_chain_thread", "demand_shelf_fit"],
                "minEvidenceRefsPerTheme": 1,
                "splitPreference": ["scene", "product_form"],
                "fallbackMode": "merge_to_primary",
            },
        },
    )
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidencePackId": "desk_pack",
            "evidenceBlocks": [
                {"evidenceId": "ev_clean", "type": "commentEvidence", "rawExcerpt": "孩子画笔弄脏桌面，希望桌垫防污易清洁，可擦写。"},
                {"evidenceId": "ev_eye", "type": "commentEvidence", "rawExcerpt": "台灯下反光刺眼，想要护眼柔和不反光的儿童桌垫。"},
            ],
        },
    )
    write_json(
        artifact_root / "insight/insight_report.json",
        {
            "taskId": "desk_task",
            "coreSynthesis": {
                "coreSummary": {
                    "oneLineInsight": "儿童桌垫存在防污易清洁与护眼两个独立验证方向",
                    "businessMeaning": "防污和护眼指向不同购买理由，需要分别验证。",
                    "evidenceStrength": "validated",
                    "sourceThreadIds": ["thread_clean", "thread_eye"],
                    "supportingEvidenceIds": ["ev_clean", "ev_eye"],
                },
                "riskAndGapSummary": {"risks": [], "gaps": [], "boundaries": []},
            },
            "insightThreads": [
                {
                    "threadId": "thread_clean",
                    "headline": "防污易清洁儿童桌垫形成独立机会",
                    "businessMeaning": "家长希望桌面污渍能快速擦掉，适合验证防污可擦写材质。",
                    "crossStagePattern": "full_chain_thread",
                    "supportingEvidenceIds": ["ev_clean"],
                    "recommendedNextStep": "enter_opportunity_translation",
                },
                {
                    "threadId": "thread_eye",
                    "headline": "护眼柔和不反光儿童桌垫形成独立机会",
                    "businessMeaning": "家长担心台灯反光和视觉刺激，适合验证护眼柔和材质。",
                    "crossStagePattern": "demand_shelf_fit",
                    "supportingEvidenceIds": ["ev_eye"],
                    "recommendedNextStep": "enter_opportunity_translation",
                },
            ],
            "qualityEval": {"overallPass": True, "score": 95, "issues": []},
        },
    )
    write_json(
        artifact_root / "metrics/metric_matrix.json",
        {
            "taskId": "desk_task",
            "contentEngagement": {"summary": {"interactionCount": 120}, "topContent": []},
            "marketCompetition": {"trueCompetitors": {"topRevenueGoods": []}},
            "ownProductPerformance": {"summary": {"ownGoodsCount": 0}, "topGoods": []},
            "qualityEval": {"overallPass": True, "score": 100, "issues": []},
        },
    )
    return artifact_root


def make_artifact_root(
    tmp_path: Path,
    *,
    with_own_products: bool = True,
    visual_only: bool = False,
    with_client_policy: bool = False,
) -> Path:
    artifact_root = tmp_path / "task"
    client_policy = {
        "policyId": "sky_tree_policy_v1",
        "policyRules": [
            {
                "ruleId": "rule_modify_existing_product",
                "ruleType": "productDecision",
                "trigger": "有自有商品承接时优先改品",
                "recommendedActionType": "modify_existing_product",
                "sourceRefs": ["content-os/docs/clients_policy/天空树洞察助手逻辑.md"],
            },
            {
                "ruleId": "rule_link_fission",
                "ruleType": "linkFission",
                "trigger": "高潜方向可以拆词价图人场卖点做链接裂变测试",
                "recommendedActionType": "link_fission_test",
                "sourceRefs": ["content-os/docs/clients_policy/天空树洞察助手逻辑.md"],
            },
        ],
        "clientGuardrails": ["不得仅凭视觉热度开品"],
    }
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "resolvedPackId": "resolved_1",
            "enterpriseIdentity": {
                "ownBrandNames": ["天空树"],
                "ownShopNames": ["天空树旗舰店"],
                "ownShopIds": ["369140217"],
                "matchPolicy": "exact_or_alias",
            },
            "fallbackFlags": {"enterpriseStrategyMissing": True, "enterpriseProfileMissing": False},
            "activeGates": ["visualOnlyClaim", "promiseProofGap", "noEnterpriseFit"],
            "missingStrategyInputs": ["EnterpriseOpportunityStrategy"],
            "clientOpportunityPolicyRef": "strategy/client_opportunity_policy.json" if with_client_policy else None,
            "clientOpportunityPolicy": client_policy if with_client_policy else {},
            "clientOverlayStatus": {
                "policyAvailable": with_client_policy,
                "enterpriseDataAvailable": with_own_products,
                "clientOverlayAvailable": with_client_policy or with_own_products,
            },
            "enterpriseDataStatus": {
                "available": with_own_products,
                "status": "available" if with_own_products else "missing_or_unavailable",
            },
        },
    )
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidencePackId": "pack_1",
            "evidenceBlocks": [
                {
                    "evidenceId": "ev_demand",
                    "type": "commentEvidence",
                    "usableFor": ["demandStrength"],
                    "rawExcerpt": "想要自然一点的高颅顶刘海片，有链接吗？",
                    "facts": {"content": "想要自然一点的高颅顶刘海片，有链接吗？"},
                },
                {
                    "evidenceId": "ev_trend",
                    "type": "shelfEvidence",
                    "usableFor": ["trendStrength", "shelfFit"],
                    "rawExcerpt": "月增速商品：高颅顶遮白发补发片增长。",
                    "facts": {"goodsName": "高颅顶遮白发补发片", "salesRevenueMoM": "91.7"},
                },
                {
                    "evidenceId": "ev_visual",
                    "type": "contentEvidence",
                    "usableFor": ["visualConsistency"],
                    "rawExcerpt": "封面展示高颅顶和遮发缝前后对比。",
                    "facts": {"title": "高颅顶遮白发前后对比", "coverUrl": "https://example.com/cover.jpg"},
                },
                {
                    "evidenceId": "ev_shelf",
                    "type": "shelfEvidence",
                    "usableFor": ["shelfFit"],
                    "rawExcerpt": "竞品用轻薄自然、高颅顶遮白发承接，价格带 90-230。",
                    "facts": {"goodsName": "轻薄高颅顶遮白发刘海片", "priceBand": "90-230"},
                },
            ],
        },
    )
    write_json(
        artifact_root / "insight/insight_report.json",
        {
            "taskId": "task_1",
            "metricMatrixRef": "metrics/metric_matrix.json",
            "coreSynthesis": {
                "coreSummary": {
                    "oneLineInsight": "高颅顶遮白发方向具备跨阶段共振",
                    "businessMeaning": "需求、趋势、视觉承诺和货架承接指向同一方向。",
                    "evidenceStrength": "validated" if not visual_only else "hypothesis",
                    "recommendedNextStep": "enter_opportunity_translation",
                    "sourceThreadIds": ["thread_001"],
                    "supportingEvidenceIds": ["ev_demand", "ev_trend", "ev_visual", "ev_shelf"],
                },
                "coreViewpoints": [
                    {
                        "viewpointId": "viewpoint_001",
                        "headline": "高颅顶遮白发方向具备跨阶段共振",
                        "whyItMatters": "显式需求、增长趋势、视觉承诺和货架交易共同指向同一方向。",
                        "whatSupportsIt": ["用户询问购买链接", "月增速商品增长", "视觉展示可见效果", "货架存在交易承接"],
                        "whatRemainsHypothesis": ["自有商品证明素材和评价证明仍需补齐"],
                        "sourceThreadIds": ["thread_001"],
                        "supportingEvidenceIds": ["ev_demand", "ev_trend", "ev_visual", "ev_shelf"],
                        "confidence": "medium",
                    }
                ],
                "riskAndGapSummary": {
                    "risks": ["视觉承诺不能直接证明真实需求"],
                    "gaps": ["缺少自有商品主图近景和评价证明"],
                    "boundaries": ["新品动作只能作为验证假设"],
                },
            },
            "insightThreads": [
                {
                    "threadId": "thread_001",
                    "headline": "高颅顶遮白发方向具备跨阶段共振",
                    "businessMeaning": "可先围绕自有商品做低成本验证，再判断是否扩展新品 SKU。",
                    "crossStagePattern": "full_chain_thread",
                    "supportingEvidenceIds": ["ev_demand", "ev_trend", "ev_visual", "ev_shelf"],
                    "confidence": "medium",
                    "whatIsKnown": ["用户有显式需求", "货架已有交易承接"],
                    "whatIsHypothesis": ["视觉承诺需要真实佩戴证明"],
                    "whatIsMissing": ["自有商品证明素材不足"],
                    "risksAndGuardrails": ["不要把视觉热度直接升级为需求"],
                    "recommendedNextStep": "enter_opportunity_translation",
                }
            ],
            "qualityEval": {"overallPass": True, "score": 95, "issues": []},
        },
    )
    own_product = {
        "summary": {
            "ownGoodsCount": 2 if with_own_products else 0,
            "observationWindow": "2026-05-10 至 2026-05-13",
            "visitors": 220 if with_own_products else 0,
            "realAmount": 500.0 if with_own_products else 0.0,
            "realBuyers": 10 if with_own_products else 0,
            "conversionRate": 0.045455 if with_own_products else 0.0,
            "uvValue": 2.27 if with_own_products else 0.0,
        },
        "topGoods": [
            {
                "goodsId": "own_a",
                "goodsName": "假发女片头顶法式刘海补发增发量真发遮白发蓬松高颅顶轻薄假刘海",
                "realAmount": 500.0,
                "visitors": 220,
                "realBuyers": 10,
            }
        ]
        if with_own_products
        else [],
        "dailyTrend": {"realAmountDirection": "growing" if with_own_products else "unknown"},
    }
    write_json(
        artifact_root / "metrics/metric_matrix.json",
        {
            "taskId": "task_1",
            "contentEngagement": {
                "summary": {"contentCount": 2, "likedCount": 150, "collectedCount": 50, "commentCount": 8, "shareCount": 12, "interactionCount": 220},
                "topContent": [{"title": "高颅顶遮白发前后对比", "interactionCount": 135}],
            },
            "marketCompetition": {
                "ownMarketPerformance": {
                    "topRevenueGoods": [
                        {"goodsId": "own_market_1", "goodsName": "天空树裸感无边高颅顶遮白发刘海补发片", "brandName": "天空树", "salesRevenue": 1000.0}
                    ]
                    if with_own_products
                    else [],
                    "topGrowthGoods": [],
                },
                "trueCompetitors": {
                    "qualityStatus": "verified",
                    "topRevenueGoods": [{"goodsId": "comp_1", "goodsName": "君知否八字刘海高颅顶遮白发", "brandName": "君知否", "salesRevenue": 800.0}],
                    "topGrowthGoods": [{"goodsId": "comp_growth", "goodsName": "君知否增长款", "brandName": "君知否", "salesRevenueMoM": 18.2}],
                },
                "priceBands": [{"priceBand": "90-230", "salesRevenue": 1800.0}],
                "ownershipResolution": {"ownershipConflicts": []},
            },
            "ownProductPerformance": own_product,
            "dataQuality": {"warnings": []},
            "qualityEval": {"overallPass": True, "score": 100, "issues": []},
        },
    )
    return artifact_root


def test_skill_contracts_and_templates_are_upgraded() -> None:
    translation_text = TRANSLATION_SKILL_PATH.read_text(encoding="utf-8")
    for required in ("Input Discovery", "Preflight", "Opportunity Theme Contract", "Action Decision Logic", "Output Contract", "Effect Evaluation", "build_opportunity_directions.py", "validate_opportunity_translation.py"):
        assert required in translation_text
    directions = json.loads(TRANSLATION_TEMPLATE_PATH.read_text(encoding="utf-8"))
    for required in ("inputRefs", "preflight", "enterpriseActionMode", "opportunityThemes", "opportunityActionMix", "qualityEval"):
        assert required in directions
    for required in ("genericTrack", "clientOverlayTrack", "clientOverlayStatus"):
        assert required in directions
    for required in ("ownProductOptimizationActions", "newProductActions", "contentMarketingActions", "shelfRepairActions", "capabilityBuildActions", "doNotDoYet"):
        assert required in directions["opportunityActionMix"]
    for required in ("genericProductActions", "genericContentActions", "genericShelfActions", "genericValidationActions"):
        assert required in directions["genericTrack"]
    for required in ("clientPolicyMatchedActions", "clientSpecificContentValidationActions"):
        assert required in directions["clientOverlayTrack"]

    card_text = CARD_SKILL_PATH.read_text(encoding="utf-8")
    for required in ("Input Discovery", "Preflight", "Opportunity Theme Granularity", "Action Path Display", "Output Contract", "Effect Evaluation", "build_opportunity_cards.py", "validate_opportunity_card.py"):
        assert required in card_text
    cards = json.loads(CARD_TEMPLATE_PATH.read_text(encoding="utf-8"))
    for required in ("inputRefs", "preflight", "opportunityCards", "qualityEval"):
        assert required in cards
    card = cards["opportunityCards"][0]
    for required in ("themeId", "primaryActionPath", "recommendedPathOrder", "genericOpportunityJudgement", "clientAdaptationJudgement", "opportunityJudgement", "ownProductOptimization", "newProductOrSku", "contentMarketingValidation", "shelfRepair", "doNotDoYet"):
        assert required in card


def test_translation_prioritizes_own_product_optimization_when_own_products_exist(tmp_path: Path) -> None:
    builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    artifact_root = make_artifact_root(tmp_path, with_own_products=True)

    directions = builder.build_opportunity_directions(artifact_root=artifact_root)

    assert directions["enterpriseActionMode"] in {"ka_default_validation", "enterprise_evidence_enhanced"}
    assert directions["clientOverlayStatus"]["enterpriseDataAvailable"] is True
    assert directions["genericTrack"]["genericProductActions"]
    action_mix = directions["opportunityActionMix"]
    assert action_mix["ownProductOptimizationActions"]
    own_action = action_mix["ownProductOptimizationActions"][0]
    assert own_action["actionType"] == "ownProductOptimizationAction"
    assert own_action["linkedOwnProductRefs"][0]["goodsId"] == "own_a"
    assert "主图" in "；".join(own_action["executionSteps"])
    assert "标题" in "；".join(own_action["executionSteps"])
    assert "详情" in "；".join(own_action["executionSteps"])
    assert own_action["sourceInsightThreadIds"] == ["thread_001"]
    assert own_action["sourceEvidenceRefs"]
    assert own_action["sourceMetricRefs"]
    assert action_mix["shelfRepairActions"]
    assert action_mix["contentMarketingActions"]

    result = subprocess.run(
        [str(PYTHON), "-B", str(TRANSLATION_VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0
    assert "overallPass=True" in result.stdout


def test_translation_generates_new_product_and_content_actions_without_own_product_fit(tmp_path: Path) -> None:
    builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    artifact_root = make_artifact_root(tmp_path, with_own_products=False)

    directions = builder.build_opportunity_directions(artifact_root=artifact_root)

    assert directions["clientOverlayStatus"]["enterpriseDataAvailable"] is False
    assert directions["enterpriseDataStatus"]["status"] == "missing_or_unavailable"
    assert directions["genericTrack"]["genericProductActions"]
    mix = directions["opportunityActionMix"]
    assert not mix["ownProductOptimizationActions"]
    assert mix["newProductActions"]
    assert mix["contentMarketingActions"]
    new_action = mix["newProductActions"][0]
    assert new_action["actionType"] == "newProductAction"
    assert "新品验证" in new_action["businessRationale"]
    assert "正式立项" not in json.dumps(new_action, ensure_ascii=False)
    assert "立即量产" not in json.dumps(new_action, ensure_ascii=False)
    assert mix["capabilityBuildActions"] or mix["doNotDoYet"]


def test_missing_client_policy_does_not_downgrade_generic_track(tmp_path: Path) -> None:
    builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    artifact_root = make_artifact_root(tmp_path, with_own_products=False, with_client_policy=False)

    directions = builder.build_opportunity_directions(artifact_root=artifact_root)

    assert directions["clientOverlayStatus"]["policyAvailable"] is False
    assert directions["clientOverlayTrack"]["clientPolicyMatchedActions"] == []
    assert directions["genericTrack"]["genericProductActions"]
    assert directions["qualityEval"]["overallPass"] is True
    assert not any("客户策略" in issue for issue in directions["qualityEval"]["issues"])


def test_client_policy_overlay_adds_matched_actions_without_required_enterprise_data(tmp_path: Path) -> None:
    builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    artifact_root = make_artifact_root(tmp_path, with_own_products=False, with_client_policy=True)

    directions = builder.build_opportunity_directions(artifact_root=artifact_root)

    overlay = directions["clientOverlayTrack"]
    assert directions["clientOverlayStatus"]["policyAvailable"] is True
    assert directions["clientOverlayStatus"]["enterpriseDataAvailable"] is False
    assert overlay["clientPolicyMatchedActions"]
    assert overlay["clientPolicyMatchedActions"][0]["productDecisionType"] in {"new_product_validation", "link_fission_test", "content_validation"}
    assert overlay["clientPolicyMatchedActions"][0]["clientPolicyMatched"] is True
    assert overlay["clientPolicyMatchedActions"][0]["clientPolicyRuleRefs"]
    assert not directions["opportunityActionMix"]["ownProductOptimizationActions"]


def test_validator_rejects_strong_execution_in_ka_default_mode(tmp_path: Path) -> None:
    builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    artifact_root = make_artifact_root(tmp_path, with_own_products=True)
    builder.build_opportunity_directions(artifact_root=artifact_root)
    path = artifact_root / "reasoning/opportunity_directions.json"
    directions = json.loads(path.read_text(encoding="utf-8"))
    directions["enterpriseActionMode"] = "ka_default_validation"
    directions["opportunityActionMix"]["ownProductOptimizationActions"][0]["executionSteps"].append("可直接上线正式推广")
    write_json(path, directions)

    result = subprocess.run(
        [str(PYTHON), "-B", str(TRANSLATION_VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "KA default mode cannot contain strong execution wording" in result.stdout


def test_opportunity_card_renders_business_action_path_without_scores(tmp_path: Path) -> None:
    translation_builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    card_builder = load_module(CARD_BUILDER_PATH, "build_opportunity_cards")
    artifact_root = make_artifact_root(tmp_path, with_own_products=True)
    translation_builder.build_opportunity_directions(artifact_root=artifact_root)

    cards = card_builder.build_opportunity_cards(artifact_root=artifact_root)

    assert cards["qualityEval"]["overallPass"] is True
    assert len(cards["opportunityCards"]) == 1
    card = cards["opportunityCards"][0]
    assert card["genericOpportunityJudgement"]["status"] == "available"
    assert card["clientAdaptationJudgement"]["policyAvailable"] is False
    assert card["ownProductOptimization"]["actions"]
    assert card["contentMarketingValidation"]["actions"]
    assert card["shelfRepair"]["actions"]
    assert card["doNotDoYet"]["items"]
    html = (artifact_root / "opportunity/opportunity_cards.html").read_text(encoding="utf-8")
    for text in ("通用机会判断", "客户适配判断", "未提供客户策略", "现有自有商品怎么优化", "是否需要开新品 / 新 SKU", "内容营销怎么验证", "货架需要补什么", "不建议立即做什么"):
        assert text in html
    for forbidden in ("opportunityScore", "ranking", "priority", "竞品天空树", "supportingEvidenceIds", "sourceSignalId"):
        assert forbidden not in html

    result = subprocess.run(
        [str(PYTHON), "-B", str(CARD_VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0
    assert "overallPass=True" in result.stdout


def test_opportunity_card_renders_candidate_cards_when_new_chain_artifacts_exist(tmp_path: Path) -> None:
    from test_insight_report_skill_contract import make_insight_artifact_root

    insight_builder = load_module(ROOT / "skills/core/insight-report/scripts/build_insight_report.py", "build_insight_report_for_card_renderer")
    card_builder = load_module(CARD_BUILDER_PATH, "build_opportunity_cards_candidate_renderer")
    artifact_root = make_insight_artifact_root(tmp_path)
    insight_builder.build_insight_report(artifact_root=artifact_root, strict=True)

    cards = card_builder.build_opportunity_cards(artifact_root=artifact_root)

    assert cards["skillName"] == "opportunity-card"
    assert cards["inputRefs"]["candidateOpportunityCardsRef"] == "insight/candidate_opportunity_cards.json"
    assert cards["preflight"]["inputMode"] == "candidate_opportunity_cards"
    assert len(cards["opportunityCards"]) == 1
    card = cards["opportunityCards"][0]
    # P7-D-3.1: thesis title 不再硬编码字面快照，改约束 invariant
    assert card["title"].startswith("自然轻薄刘海补发片")
    assert "用高颅顶 + 遮白发承接" not in card["title"]
    assert card["businessOpportunityThesis"]["title"] == card["title"]
    assert card["themeProvenance"]["origin"] == "emergent"
    assert card["legacyTitle"] == "高颅顶遮白发方向具备跨阶段共振"
    assert card["displaySummary"]["oneLineOpportunity"]
    assert card["metricSupport"]["contentEngagement"]
    assert card["evidenceFactChain"]["demand"]
    assert card["actionPathDisplay"]["paths"][0]["path"] == "modify_existing_product"
    html = (artifact_root / "opportunity/opportunity_cards.html").read_text(encoding="utf-8")
    for text in ("候选机会卡", "候选机会总览", "关键指标支撑", "证据与事实链", "初步验证路径", "风险与缺口"):
        assert text in html
    assert "自然轻薄刘海补发片" in html
    assert "高颅顶遮白发方向具备跨阶段共振" not in html
    for forbidden in ("weightedScore", "supportingEvidenceIds", "sourceSignalId", "ranking", "priority", "竞品天空树"):
        assert forbidden not in html


def test_translation_accepts_seed_themes_without_legacy_theme_anchors(tmp_path: Path) -> None:
    builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions_seed_themes")
    artifact_root = make_artifact_root(tmp_path, with_own_products=True)
    with_wig_theme_taxonomy(artifact_root)
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    resolved = json.loads(resolved_path.read_text(encoding="utf-8"))
    resolved["opportunityThemeTaxonomy"].pop("themeAnchors")
    write_json(resolved_path, resolved)
    add_independent_opportunity_threads(artifact_root)

    directions = builder.build_opportunity_directions(artifact_root=artifact_root)

    themes = directions["opportunityThemes"]
    assert {theme["themeKey"] for theme in themes} == {
        "high_scalp_white_hair",
        "oil_rescue",
        "no_cut_style",
    }


def test_opportunity_card_shows_client_policy_hit_when_available(tmp_path: Path) -> None:
    translation_builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    card_builder = load_module(CARD_BUILDER_PATH, "build_opportunity_cards")
    artifact_root = make_artifact_root(tmp_path, with_own_products=True, with_client_policy=True)
    translation_builder.build_opportunity_directions(artifact_root=artifact_root)

    cards = card_builder.build_opportunity_cards(artifact_root=artifact_root)

    card = cards["opportunityCards"][0]
    assert card["clientAdaptationJudgement"]["policyAvailable"] is True
    assert card["clientAdaptationJudgement"]["matchedActions"]
    html = (artifact_root / "opportunity/opportunity_cards.html").read_text(encoding="utf-8")
    assert "客户策略命中" in html
    assert "有自有商品承接时优先改品" in html
    assert "rule_modify_existing_product" not in html


def test_translation_clusters_related_threads_and_splits_independent_opportunity_themes(tmp_path: Path) -> None:
    builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    artifact_root = make_artifact_root(tmp_path, with_own_products=True)
    with_wig_theme_taxonomy(artifact_root)
    add_independent_opportunity_threads(artifact_root)

    directions = builder.build_opportunity_directions(artifact_root=artifact_root)

    themes = directions["opportunityThemes"]
    assert len(themes) == 3
    high_scalp = next(theme for theme in themes if "高颅顶" in theme["title"])
    oil_rescue = next(theme for theme in themes if "油头急救" in theme["title"])
    no_cut = next(theme for theme in themes if "不剪发" in theme["title"])
    assert high_scalp["linkedInsightThreadIds"] == ["thread_001", "thread_high_scalp_shelf"]
    assert oil_rescue["linkedInsightThreadIds"] == ["thread_oil_rescue"]
    assert no_cut["linkedInsightThreadIds"] == ["thread_no_cut_bangs"]
    assert high_scalp["actionPaths"]["ownProductOptimizationActions"]
    assert high_scalp["actionPaths"]["contentMarketingActions"]
    assert high_scalp["actionPaths"]["shelfRepairActions"]
    assert high_scalp["primaryActionPath"] == "modify_existing_product"
    assert high_scalp["recommendedPathOrder"][0] == "modify_existing_product"
    assert all("content" not in theme["themeId"] for theme in themes)


def test_opportunity_card_builds_one_card_per_theme_and_keeps_actions_inside_cards(tmp_path: Path) -> None:
    translation_builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    card_builder = load_module(CARD_BUILDER_PATH, "build_opportunity_cards")
    artifact_root = make_artifact_root(tmp_path, with_own_products=True)
    with_wig_theme_taxonomy(artifact_root)
    add_independent_opportunity_threads(artifact_root)
    translation_builder.build_opportunity_directions(artifact_root=artifact_root)

    cards = card_builder.build_opportunity_cards(artifact_root=artifact_root)

    assert len(cards["opportunityCards"]) == 3
    assert {card["themeId"] for card in cards["opportunityCards"]} == {"theme_001", "theme_002", "theme_003"}
    assert all(card["primaryActionPath"] for card in cards["opportunityCards"])
    assert all(card["recommendedPathOrder"] for card in cards["opportunityCards"])
    assert not any(card["title"] == "内容营销怎么验证" for card in cards["opportunityCards"])
    html = (artifact_root / "opportunity/opportunity_cards.html").read_text(encoding="utf-8")
    for text in ("高颅顶遮白发", "油头急救", "不剪发换刘海", "推荐动作路径"):
        assert text in html


def test_translation_uses_category_taxonomy_for_non_wig_category_without_hardcoded_wig_terms(tmp_path: Path) -> None:
    builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    artifact_root = make_children_desk_mat_artifact_root(tmp_path)

    directions = builder.build_opportunity_directions(artifact_root=artifact_root)

    themes = directions["opportunityThemes"]
    assert len(themes) == 2
    assert {theme["themeKey"] for theme in themes} == {"anti_stain_clean", "eye_protection"}
    assert any("防污易清洁" in theme["title"] for theme in themes)
    assert any("护眼" in theme["title"] for theme in themes)
    serialized = json.dumps(directions, ensure_ascii=False)
    for forbidden in ("高颅顶", "遮白发", "油头急救", "不剪发换刘海"):
        assert forbidden not in serialized


def test_translation_fallback_without_taxonomy_merges_to_primary_theme(tmp_path: Path) -> None:
    builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    artifact_root = make_artifact_root(tmp_path, with_own_products=True)
    add_independent_opportunity_threads(artifact_root)

    directions = builder.build_opportunity_directions(artifact_root=artifact_root)

    assert len(directions["opportunityThemes"]) == 1
    assert directions["opportunityThemes"][0]["linkedInsightThreadIds"] == [
        "thread_001",
        "thread_high_scalp_shelf",
        "thread_oil_rescue",
        "thread_no_cut_bangs",
    ]
