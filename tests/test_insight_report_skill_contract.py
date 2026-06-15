from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills/core/insight-report/SKILL.md"
REPORT_TEMPLATE_PATH = ROOT / "skills/core/insight-report/templates/insight_report.json"
DECK_TEMPLATE_PATH = ROOT / "skills/core/insight-report/templates/insight_card_deck.json"
I18N_PATH = ROOT / "skills/core/insight-report/templates/i18n/zh-CN.json"
BUILDER_PATH = ROOT / "skills/core/insight-report/scripts/build_insight_report.py"
VALIDATOR_PATH = ROOT / "skills/core/insight-report/scripts/validate_insight_report.py"
PYTHON = sys.executable


def load_builder():
    spec = importlib.util.spec_from_file_location("build_insight_report", BUILDER_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_insight_artifact_root(tmp_path: Path, *, missing: str | None = None, visual_only: bool = False, no_diff: bool = False) -> Path:
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidencePackId": "pack_1",
            "taskId": "task_1",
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
                    "subType": "monthly_speed_goods",
                    "usableFor": ["shelfFit", "trendStrength"],
                    "rawExcerpt": "月增速商品：高颅顶遮白发补发片增长",
                    "facts": {
                        "goodsName": "高颅顶遮白发补发片",
                        "sellingPoint": "自然真发、轻薄透气、高颅顶遮白发。",
                        "salesRevenueMoM": "91.7",
                    },
                },
                {
                    "evidenceId": "ev_visual",
                    "type": "contentEvidence",
                    "subType": "platform_content",
                    "usableFor": ["contentPotential", "visualConsistency"],
                    "rawExcerpt": "告别扁塌头补发片才是第一步#高颅顶假发片",
                    "facts": {
                        "title": "告别扁塌头补发片才是第一步",
                        "desc": "展示高颅顶和遮发缝前后效果。",
                        "coverUrl": "https://example.com/cover.jpg",
                    },
                },
                {
                    "evidenceId": "ev_shelf",
                    "type": "shelfEvidence",
                    "subType": "monthly_speed_goods",
                    "usableFor": ["shelfFit", "trendStrength"],
                    "rawExcerpt": "高颅顶遮白发补发片，价格带 59-129，主图强调轻薄自然。",
                    "facts": {
                        "goodsName": "高颅顶遮白发补发片",
                        "sellingPoint": "轻薄自然、遮白发、高颅顶。",
                        "priceBand": "59-129",
                    },
                },
            ],
        },
    )
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "resolvedPackId": "resolved_1",
            "fallbackFlags": {"enterpriseStrategyMissing": True, "enterpriseProfileMissing": False},
            "resolvedDimensionWeights": {"demandStrength": 0.2, "trendStrength": 0.15, "shelfFit": 0.12},
            "resolvedFactWeights": {"explicitPain": 1.0, "competitorPattern": 0.6},
            "activeGates": [
                "noDemandEvidence",
                "weakDataQuality",
                "visualOnlyClaim",
                "noShelfFit",
                "noEnterpriseFit",
                "complianceRisk",
                "promiseProofGap",
            ],
            "missingStrategyInputs": ["EnterpriseOpportunityStrategy", "CategoryBestParameterPack"],
            "enterpriseIdentity": {
                "ownBrandNames": ["天空树"],
                "ownShopNames": ["天空树旗舰店", "沐妍假发旗舰店"],
                "ownShopIds": ["369140217"],
                "matchPolicy": "exact_or_alias",
            },
        },
    )
    write_json(
        artifact_root / "strategy/analysis_strategy_trace.json",
        {
            "taskId": "task_1",
            "resolvedPackId": "resolved_1",
            "fallbackFlags": {"enterpriseStrategyMissing": True},
            "activeGates": ["visualOnlyClaim", "promiseProofGap", "noEnterpriseFit"],
            "missingStrategyInputs": ["EnterpriseOpportunityStrategy"],
        },
    )
    write_json(
        artifact_root / "reasoning/demand_signals.json",
        {
            "taskId": "task_1",
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"demandStrengthCount": 1},
            "activeGates": ["visualOnlyClaim"],
            "demandSignals": [] if visual_only else [
                {
                    "signalId": "ds_1",
                    "customer": "想改善头顶扁塌和遮白发的女性用户",
                    "scenario": "刷到高颅顶刘海片内容后询问购买链接",
                    "painOrJob": "想买到自然、轻薄、能高颅顶遮白发的刘海片",
                    "desiredOutcome": "不用剪发也能快速获得自然高颅顶效果",
                    "strength": "strong",
                    "supportingEvidenceIds": ["ev_demand"],
                    "missingEvidence": ["缺少复购和评价证明"],
                    "whyThisIsDemand": "用户直接询问购买链接并表达自然高颅顶诉求。",
                    "confidence": "high",
                }
            ],
            "qualityEval": {"overallPass": True, "score": 95, "issues": []},
        },
    )
    write_json(
        artifact_root / "reasoning/trend_signals.json",
        {
            "taskId": "task_1",
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"trendStrengthCount": 1},
            "activeGates": ["weakDataQuality"],
            "trendSignals": [
                {
                    "signalId": "ts_1",
                    "trendName": "高颅顶遮白发补发片增长",
                    "businessMeaning": "高颅顶、遮白发和轻薄自然组合正在形成增长方向。",
                    "trendDirection": "growing",
                    "lifecycle": "growing",
                    "strength": "medium",
                    "supportingEvidenceIds": ["ev_trend"],
                    "missingEvidence": ["缺少连续多月验证"],
                    "whyThisIsTrend": "月增速商品出现明确增长。",
                    "whyThisIsNotDemand": "这是货架速度信号，不是用户显式需求。",
                    "confidence": "medium",
                }
            ],
            "qualityEval": {"overallPass": True, "score": 90, "issues": []},
        },
    )
    write_json(
        artifact_root / "reasoning/visual_hypotheses.json",
        {
            "taskId": "task_1",
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"visualConsistencyCount": 1},
            "activeGates": ["visualOnlyClaim", "promiseProofGap"],
            "visualPromises": [
                {
                    "promiseId": "vp_1",
                    "promise": "高颅顶和遮发缝能被即时看见",
                    "businessMeaning": "视觉内容强调补发片对头顶蓬松和遮白发的即时效果。",
                    "visualElements": ["高颅顶", "遮发缝", "前后对比"],
                    "proofPattern": "before_after",
                    "supportingEvidenceIds": ["ev_visual"],
                    "proofGapIds": ["缺少真实佩戴近景"],
                    "missingEvidence": ["缺少评论或评价证明用户确实为此购买"],
                    "whyThisIsVisualPromise": "封面和标题展示高颅顶效果。",
                    "whyThisIsNotDemand": "这是视觉承诺，不是用户显式需求。",
                    "confidence": "medium",
                }
            ],
            "visualDemandHypotheses": [
                {
                    "hypothesisId": "vh_1",
                    "hypothesis": "用户可能希望快速获得高颅顶遮白发效果",
                    "relatedPromiseIds": ["vp_1"],
                    "requiredDemandEvidence": ["评论购买意图", "评价痛点"],
                    "status": "unverified",
                }
            ],
            "qualityEval": {"overallPass": True, "score": 90, "issues": []},
        },
    )
    differentiation = [] if no_diff else ["更轻薄网底和真实近景证明"]
    write_json(
        artifact_root / "reasoning/shelf_fit_report.json",
        {
            "taskId": "task_1",
            "preflight": {"status": "passed", "issues": []},
            "evidenceCoverage": {"shelfFitCount": 1, "competitorEvidenceCount": 1},
            "activeGates": ["noEnterpriseFit"],
            "shelfFitSignals": [
                {
                    "signalId": "sf_1",
                    "opportunityDirectionRef": "高颅顶遮白发补发片",
                    "businessMeaning": "竞品已经用高颅顶、遮白发和轻薄自然承接该方向，自有货架需要差异化证明。",
                    "competitorShelfFit": "strong",
                    "ownShelfFit": "unknown",
                    "supportingEvidenceIds": ["ev_shelf"],
                    "enterpriseGap": ["缺少自有 SKU 数据"],
                    "shelfGaps": ["缺少自有商品链接和评价证明"],
                    "recommendedFixes": ["补齐高颅顶遮白发 SKU 与近景证明"],
                    "competitiveDifferentiation": {
                        "competitorAlreadyCovers": True,
                        "competitorProofLevel": "strong",
                        "competitorWeaknesses": ["评价证明不足"],
                        "parityRisk": "high" if no_diff else "medium",
                        "differentiationAngles": differentiation,
                        "ownDifferentiationReadiness": "weak" if no_diff else "medium",
                        "requiredShelfChanges": ["补齐近景主图和评价证明"],
                        "supportingCompetitorEvidenceIds": ["ev_shelf"],
                    },
                    "ownMarketPerformance": {
                        "hasOwnMarketProof": False,
                        "supportingOwnMarketEvidenceIds": [],
                        "businessMeaning": "",
                    },
                    "competitorComparison": {
                        "trueCompetitorEvidenceIds": ["ev_shelf"],
                        "competitorBrands": ["君知否"],
                        "competitorAlreadyCovers": True,
                        "differentiationRequired": True,
                    },
                }
            ],
            "qualityEval": {"overallPass": True, "score": 90, "issues": []},
        },
    )
    write_json(
        artifact_root / "metrics/metric_matrix.json",
        {
            "taskId": "task_1",
            "qualityEval": {"overallPass": True, "score": 100, "issues": []},
            "contentEngagement": {
                "summary": {
                    "contentCount": 2,
                    "likedCount": 150,
                    "collectedCount": 50,
                    "commentCount": 8,
                    "shareCount": 12,
                    "interactionCount": 220,
                },
                "topContent": [{"title": "高颅顶刘海片内容", "interactionCount": 135}],
            },
            "marketCompetition": {
                "ownMarketPerformance": {
                    "topRevenueGoods": [{"goodsName": "天空树裸感无边", "brandName": "天空树", "salesRevenue": 1000.0, "rank": 1}],
                    "topGrowthGoods": [{"goodsName": "天空树轻薄款", "brandName": "天空树", "salesRevenueMoM": 91.7}],
                },
                "trueCompetitors": {
                    "qualityStatus": "verified",
                    "topRevenueGoods": [{"goodsName": "君知否八字刘海", "brandName": "君知否", "salesRevenue": 800.0, "rank": 2}],
                    "topGrowthGoods": [{"goodsName": "君知否增长款", "brandName": "君知否", "salesRevenueMoM": 18.2}],
                },
                "ownershipResolution": {"ownershipConflicts": []},
            },
            "ownProductPerformance": {
                "summary": {
                    "ownGoodsCount": 2,
                    "observationWindow": "2026-05-10 至 2026-05-11",
                    "visitors": 220,
                    "searchVisitors": 50,
                    "goodsViewCount": 330,
                    "realAmount": 500.0,
                    "realBuyers": 10,
                    "conversionRate": 0.045455,
                    "refundAmount": 30.0,
                    "uvValue": 2.272727,
                },
                "topGoods": [{"goodsName": "自有商品 A", "realAmount": 500.0, "visitors": 220}],
                "dailyTrend": {"realAmountDirection": "growing", "visitorsDirection": "growing"},
            },
            "dataQuality": {"warnings": []},
        },
    )
    if missing:
        target = artifact_root / missing
        target.unlink()
    return artifact_root


def add_seed_theme_taxonomy(artifact_root: Path, *, include_high_scalp: bool = True) -> None:
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    resolved = json.loads(resolved_path.read_text(encoding="utf-8"))
    seed_themes = []
    if include_high_scalp:
        seed_themes.append(
            {
                "themeKey": "high_scalp_white_hair",
                "label": "高颅顶遮白发",
                "terms": ["高颅顶", "遮白发", "遮发缝", "裸感", "无边"],
            }
        )
    seed_themes.append(
        {
            "themeKey": "photo_aura",
            "label": "拍照出片",
            "terms": ["拍照出片", "氛围感", "上镜"],
        }
    )
    resolved["opportunityThemeTaxonomy"] = {
        "seedThemes": seed_themes,
        "themeAnchors": seed_themes,
        "genericStopTerms": ["假发", "刘海", "补发", "自然"],
        "defaultThemeFallback": "merge_to_primary",
        "emergentThemePolicy": {
            "enabled": True,
            "source": "insight_threads",
            "minEvidenceRefs": 1,
            "minLinkedStageCount": 2,
            "maxThemes": 5,
        },
    }
    resolved["themeClusteringPolicy"] = {
        "fallbackMode": "preserve_taxonomy_split",
        "minEvidenceRefsPerTheme": 1,
    }
    write_json(resolved_path, resolved)


def add_emergent_insight_thread(artifact_root: Path) -> None:
    report_path = artifact_root / "insight/insight_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["insightThreads"].append(
        {
            "threadId": "thread_oil_rescue_emergent",
            "headline": "早八油头急救形成独立通勤场景机会",
            "businessMeaning": "用户希望早八快速处理油头和头顶扁塌，适合作为本轮涌现主题单独验证。",
            "crossStagePattern": "demand_trend_alignment",
            "linkedDemandSignalIds": ["ds_1"],
            "linkedTrendSignalIds": ["ts_1"],
            "linkedVisualPromiseIds": [],
            "linkedShelfSignalIds": [],
            "supportingEvidenceIds": ["ev_demand", "ev_trend"],
            "confidence": "medium",
            "whatIsKnown": ["存在早八快速出门场景需求", "有增长信号可做低成本验证"],
            "whatIsHypothesis": ["仍需验证油头急救是否有独立转化"],
            "whatIsMissing": ["缺少该场景专属 SKU 或素材证明"],
            "risksAndGuardrails": ["不能只凭内容热词直接开品"],
            "recommendedNextStep": "enter_opportunity_translation",
        }
    )
    write_json(report_path, report)


def add_metric_matrix_raw_inputs(artifact_root: Path) -> None:
    write_json(
        artifact_root / "collection/collection_visual_cards.json",
        {
            "taskId": "task_1",
            "cards": [
                {"id": "c1", "title": "高颅顶刘海片", "metrics": {"likedCount": 100, "collectedCount": 20, "commentCount": 5, "shareCount": 10}},
            ],
        },
    )
    raw = lambda rows: {"code": "200", "msg": "success", "data": {"result": rows}}
    write_json(
        artifact_root / "shelf/raw/monthly_top_goods.json",
        raw(
            [
                {"goods_id": "own_1", "goods_name": "天空树裸感无边", "brand_name": "天空树", "shop_name": "天空树旗舰店", "rank": "1", "sales_revenue": "1000"},
                {"goods_id": "comp_1", "goods_name": "君知否八字刘海", "brand_name": "君知否", "shop_name": "君知否旗舰店", "rank": "2", "sales_revenue": "800"},
            ]
        ),
    )
    write_json(artifact_root / "shelf/raw/monthly_speed_goods.json", raw([]))
    write_json(artifact_root / "shelf/raw/weekly_top_goods.json", raw([]))
    write_json(artifact_root / "shelf/raw/weekly_speed_goods.json", raw([]))
    write_json(artifact_root / "shelf/raw/price_band_summary.json", raw([]))
    write_json(artifact_root / "shelf/raw/own_goods.json", raw([{"goods_id": "own_a", "name": "自有商品 A"}]))
    write_json(
        artifact_root / "shelf/raw/own_goods_metrics_nd.json",
        raw([{"goods_id": "own_a", "name": "自有商品 A", "statist_date": "2026-05-10", "visitors": "100", "real_amount": "200", "real_buyers": "4"}]),
    )


def test_skill_documents_insight_report_contract() -> None:
    text = SKILL_PATH.read_text(encoding="utf-8")
    for required in (
        "Input Discovery",
        "Preflight",
        "Cross Insight Logic",
        "Core Synthesis Contract",
        "Four Card Display Contract",
        "关键事实引用",
        "Visual Evidence Contract",
        "Reasoning Logic Contract",
        "Output Contract",
        "Card Deck Contract",
        "Effect Evaluation",
        "Downstream Handoff",
        "build_insight_report.py",
        "validate_insight_report.py",
        "insight_card_deck.html",
    ):
        assert required in text


def test_templates_contain_report_and_card_deck_fields() -> None:
    report = json.loads(REPORT_TEMPLATE_PATH.read_text(encoding="utf-8"))
    deck = json.loads(DECK_TEMPLATE_PATH.read_text(encoding="utf-8"))
    thread = report["insightThreads"][0]
    card = deck["cards"][0]

    for required in ("inputRefs", "preflight", "sourceQuality", "strategyContext", "metricMatrixRef", "metricSummary", "coreSynthesis", "crossInsightCandidates", "insightThreads", "qualityEval"):
        assert required in report
    synthesis = report["coreSynthesis"]
    for required in ("coreSummary", "coreViewpoints", "supportingLogic", "visualEvidenceAssets", "referenceFactsByStageTop5", "riskAndGapSummary"):
        assert required in synthesis
    for required in ("sourceFacts", "crossValidationMethods", "reasoningSteps", "keyEvidenceIds"):
        assert required in synthesis["supportingLogic"]
    for required in (
        "threadId",
        "headline",
        "businessMeaning",
        "crossStagePattern",
        "linkedDemandSignalIds",
        "linkedTrendSignalIds",
        "linkedVisualPromiseIds",
        "linkedShelfSignalIds",
        "supportingEvidenceIds",
        "recommendedNextStep",
    ):
        assert required in thread
    for required in ("inputRefs", "preflight", "deckSections", "cards", "qualityEval"):
        assert required in deck
    section_ids = {section["sectionId"] for section in deck["deckSections"]}
    for required in ("key_insight_viewpoint", "metric_overview", "evidence_support", "key_fact_references", "risk_gap"):
        assert required in section_ids
    for required in ("cardId", "cardType", "headline", "displayCopy", "sourceThreadIds", "traceRefs"):
        assert required in card
    assert "mediaAssets" in card
    assert "signalHints" in card
    assert "referenceFactGroups" in card


def test_i18n_contains_insight_card_labels() -> None:
    labels = json.loads(I18N_PATH.read_text(encoding="utf-8"))
    for required in (
        "pageTitle",
        "keyInsightAndViewpoint",
        "metricOverview",
        "contentEngagementMetrics",
        "marketCompetitorMetrics",
        "ownProductMetrics",
        "evidenceSupport",
        "keyFactReferences",
        "signalHint",
        "reasonUsed",
        "crossValidation",
        "keyEvidence",
        "executiveSummary",
        "fullChainInsights",
        "crossInsights",
        "sourceSummary",
        "riskAndGaps",
        "businessRisks",
        "noDemandEvidence",
        "weakDataQuality",
        "visualOnlyClaim",
        "noShelfFit",
        "noEnterpriseFit",
        "complianceRisk",
        "promiseProofGap",
        "CategoryBestParameterPack",
        "EnterpriseOpportunityStrategy",
        "known",
        "hypothesis",
        "missing",
        "nextStep",
        "traceDetails",
    ):
        assert labels[required]


def test_builder_generates_insight_report_and_card_deck(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)

    output = builder.build_insight_report(artifact_root=artifact_root, strict=True, locale="zh-CN")

    assert output["preflight"]["status"] == "passed"
    assert output["qualityEval"]["overallPass"] is True
    assert len(output["insightThreads"]) >= 3
    assert any(thread["crossStagePattern"] == "full_chain_thread" for thread in output["insightThreads"])
    assert any(thread["crossStagePattern"] == "demand_trend_alignment" for thread in output["insightThreads"])
    assert any(thread["crossStagePattern"] == "trend_shelf_commercialization" for thread in output["insightThreads"])
    synthesis = output["coreSynthesis"]
    assert synthesis["coreSummary"]["oneLineInsight"]
    assert synthesis["coreSummary"]["sourceThreadIds"]
    assert synthesis["coreSummary"]["evidenceStrength"] == "validated"
    assert len(synthesis["coreViewpoints"]) >= 1
    assert synthesis["coreViewpoints"][0]["sourceThreadIds"]
    assert synthesis["coreViewpoints"][0]["supportingEvidenceIds"]
    assert set(synthesis["supportingLogic"]["sourceFacts"]) >= {"demand", "trend", "visual", "shelf"}
    assert set(synthesis["supportingLogic"]["sourceCoverage"]) >= {"demand", "trend", "visual", "shelf"}
    assert synthesis["supportingLogic"]["crossValidationMethods"]
    assert synthesis["supportingLogic"]["reasoningSteps"]
    assert synthesis["visualEvidenceAssets"][0]["url"] == "https://example.com/cover.jpg"
    reference_groups = synthesis["referenceFactsByStageTop5"]
    assert {group["sourceStage"] for group in reference_groups} == {"demand", "trend", "visual", "shelf"}
    assert all(1 <= len(group["facts"]) <= 5 for group in reference_groups)
    assert reference_groups[0]["facts"][0]["factText"]
    assert reference_groups[0]["facts"][0]["reasonUsed"]

    for rel in (
        "insight/insight_report.json",
        "insight/insight_report.md",
        "insight/insight_card_deck.json",
        "insight/insight_card_deck.html",
        "insight/insight_eval.json",
    ):
        assert (artifact_root / rel).exists()

    deck = json.loads((artifact_root / "insight/insight_card_deck.json").read_text(encoding="utf-8"))
    html = (artifact_root / "insight/insight_card_deck.html").read_text(encoding="utf-8")
    assert deck["qualityEval"]["overallPass"] is True
    section_ids = [section["sectionId"] for section in deck["deckSections"]]
    assert section_ids == ["key_insight_viewpoint", "metric_overview", "evidence_support", "key_fact_references", "risk_gap"]
    assert [card["cardType"] for card in deck["cards"]] == [
        "key_insight_viewpoint",
        "metric_overview",
        "evidence_support",
        "key_fact_references",
        "risk_gap",
    ]
    assert len(deck["cards"]) == 5
    assert all(card["layoutRole"] == "wide" for card in deck["cards"])
    assert deck["cards"][0]["viewpoints"]
    assert not deck["cards"][0]["displayCopy"]["missing"]
    assert not deck["cards"][0]["displayCopy"]["risk"]
    assert len(deck["cards"][0]["displayCopy"]["known"]) == len(set(deck["cards"][0]["displayCopy"]["known"]))
    assert deck["cards"][0]["viewpoints"][0]["headline"] not in deck["cards"][0]["displayCopy"]["known"][1:]
    assert deck["cards"][1]["metricGroups"]["contentEngagement"]["summary"]["likedCount"] == 150
    assert deck["cards"][1]["metricGroups"]["marketCompetition"]["trueCompetitors"]["topRevenueGoods"][0]["brandName"] == "君知否"
    assert deck["cards"][1]["metricGroups"]["ownProductPerformance"]["summary"]["realAmount"] == 500.0
    source_facts = deck["cards"][2]["sourceFacts"]
    assert source_facts["demand"]["detailFacts"][0]["label"] == "用户人群"
    assert source_facts["demand"]["detailFacts"][0]["value"] == "想改善头顶扁塌和遮白发的女性用户"
    assert source_facts["trend"]["detailFacts"][1]["label"] == "变化方向"
    assert source_facts["visual"]["detailFacts"][2]["label"] == "可见元素"
    assert source_facts["shelf"]["detailFacts"][3]["label"] == "差异化"
    assert deck["cards"][2]["signalHints"]["demand"] == "显式购买意愿"
    assert deck["cards"][2]["signalHints"]["trend"] == "月环比增长"
    assert deck["cards"][2]["signalHints"]["visual"] == "自然无感视觉承诺"
    assert deck["cards"][2]["signalHints"]["shelf"] == "真实竞品差异化缺口"
    assert len(deck["cards"][3]["referenceFactGroups"]) == 4
    assert all(len(group["facts"]) <= 5 for group in deck["cards"][3]["referenceFactGroups"])
    assert deck["cards"][3]["referenceFactGroups"][0]["facts"][0]["factText"]
    assert deck["cards"][3]["referenceFactGroups"][0]["facts"][0]["reasonUsed"]
    assert deck["cards"][4]["displayCopy"]["missing"]
    assert deck["cards"][4]["displayCopy"]["risk"]
    for text in ("关键洞察和核心观点", "关键指标概览", "内容互动指标", "市场与真实竞品指标", "自有商品指标", "四类证据支持", "关键事实引用", "需求事实", "趋势事实", "视觉事实", "货架事实", "交叉验证", "关键事实", "风险与缺口", "<img"):
        assert text in html
    assert "高颅顶刘海片内容" in html
    assert "成交趋势：增长" in html
    assert "未命名商品" not in html
    assert "Reference TOP 10" not in html
    assert "下一步" not in html
    assert "查看证据追溯" not in html
    assert ".card-title { margin:10px 0 10px; font-size:30px;" in html
    assert ".viewpoints { display:grid; grid-template-columns:1fr; gap:12px;" in html
    assert ".viewpoint { display:grid; grid-template-columns:minmax(220px,.42fr) minmax(0,1fr);" in html
    assert "viewpoint-main" in html
    assert "viewpoint-support" in html
    assert ".media-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr));" in html
    for detailed_fact in ("用户人群", "想改善头顶扁塌和遮白发的女性用户", "变化方向", "growing", "可见元素", "高颅顶、遮发缝、前后对比", "差异化", "更轻薄网底和真实近景证明"):
        assert detailed_fact in html
    assert "ev_demand" not in html
    for removed in ("洞察到了什么", "交叉洞察", "四组来源摘要", "综合判断卡"):
        assert removed not in html
    assert "<span>核心观点</span>" not in html
    assert ".insight-card.wide { grid-column:1 / -1;" in html
    assert "<details open" in html
    first_two_html = html.split("关键事实引用")[0]
    for repeated_risk_label in ("风险边界", "还缺什么", "仍是假设"):
        assert repeated_risk_label not in first_two_html
    assert "需要关注的业务风险" in html
    for raw_gate in ("noDemandEvidence", "weakDataQuality", "visualOnlyClaim", "noShelfFit", "noEnterpriseFit", "complianceRisk", "promiseProofGap", "CategoryBestParameterPack", "EnterpriseOpportunityStrategy"):
        assert raw_gate not in html
    for business_risk in ("真实需求证据不足", "数据质量偏弱", "视觉内容尚不能代表真实需求", "货架承接证据不足", "自有商品承接能力尚未确认", "合规风险需要复核", "卖点承诺缺少证明素材", "品类最佳参数包仍需沉淀", "企业机会策略仍需补充"):
        assert business_risk in html
    for forbidden in ("supportingEvidenceIds", "sourceSignalId", "opportunityScore", "ranking", "priority"):
        assert forbidden not in html


def test_builder_degrades_when_resolved_parameter_pack_missing(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path, missing="strategy/resolved_parameter_pack.json")

    output = builder.build_insight_report(artifact_root=artifact_root, strict=False)

    assert output["strategyContext"]["resolvedPackId"] is None
    assert output["preflight"]["status"] == "failed"
    assert any("missing resolved" in issue for issue in output["preflight"]["issues"])
    assert output["qualityEval"]["overallPass"] is True
    assert (artifact_root / "insight/candidate_opportunity_cards.json").exists()


def test_builder_generates_candidate_opportunities_and_evaluation_matrix(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)

    output = builder.build_insight_report(artifact_root=artifact_root, strict=True, locale="zh-CN")

    candidate_path = artifact_root / "insight/candidate_opportunity_cards.json"
    candidate_html_path = artifact_root / "insight/candidate_opportunity_cards.html"
    matrix_path = artifact_root / "insight/opportunity_evaluation_matrix.json"
    eval_path = artifact_root / "insight/opportunity_evaluation_eval.json"
    for path in (candidate_path, candidate_html_path, matrix_path, eval_path):
        assert path.exists()

    candidates = json.loads(candidate_path.read_text(encoding="utf-8"))
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    assert candidates["skillName"] == "candidate-opportunity-card"
    assert len(candidates["candidateOpportunityCards"]) == 1
    card = candidates["candidateOpportunityCards"][0]
    assert card["opportunityId"] == "opportunity_001"
    # P7-D-3.1: thesis title 不再硬编码字面快照，改约束 invariant：
    # - 必须含产品域名前缀
    # - 不允许退化回旧"用 X + Y 承接"硬模板
    assert card["title"].startswith("自然轻薄刘海补发片")
    assert "用高颅顶 + 遮白发承接" not in card["title"]
    assert card["oneLineOpportunity"] == card["businessOpportunityThesis"]["title"]
    assert card["legacyTitle"] == "高颅顶遮白发方向具备跨阶段共振"
    thesis = card["businessOpportunityThesis"]
    assert thesis["validatedDemand"] == "想买到自然、轻薄、能高颅顶遮白发的刘海片"
    assert "增长" in thesis["trendOrGrowthSignal"]
    assert "评价证明" in thesis["supplyGap"]
    assert "自有商品" in thesis["ownFeasibility"]
    assert "补齐真人近景证明素材" in thesis["verifiableAction"]
    provenance = card["themeProvenance"]
    assert provenance["origin"] in {"seed", "emergent", "mixed"}
    assert provenance["sourceEvidenceRefs"]
    assert provenance["linkedSignalRefs"]["demand"] == ["ds_1"]
    assert card["linkedInsightThreadIds"]
    assert set(card["evidenceChain"]) == {"demand", "trend", "visual", "shelf"}
    assert card["metricSupport"]["contentEngagement"]["summary"]["interactionCount"] == 220
    assert card["initialActionPaths"][0] == "modify_existing_product"
    assert "sourceEvidenceRefs" in card["traceRefs"]
    assert output["downstreamHandoff"]["candidateOpportunityCardsRef"] == "insight/candidate_opportunity_cards.json"
    assert output["downstreamHandoff"]["opportunityEvaluationMatrixRef"] == "insight/opportunity_evaluation_matrix.json"

    html = candidate_html_path.read_text(encoding="utf-8")
    for expected in ("候选机会卡", "候选机会总览", "关键指标支撑", "证据与事实链", "初步验证路径", "风险与缺口"):
        assert expected in html
    assert "自然轻薄刘海补发片" in html
    assert "高颅顶遮白发方向具备跨阶段共振" not in html
    for forbidden in ("weightedScore", "supportingEvidenceIds", "sourceSignalId", "ranking", "priority", "竞品天空树"):
        assert forbidden not in html

    assert matrix["skillName"] == "opportunity-evaluation-matrix"
    assert matrix["evaluationProfile"]["genericTrackAvailable"] is True
    assert matrix["evaluationProfile"]["clientOverlayAvailable"] is False
    assert len(matrix["opportunityEvaluations"]) == 1
    evaluation = matrix["opportunityEvaluations"][0]
    assert evaluation["opportunityId"] == "opportunity_001"
    base = evaluation["baseDimensionFacts"]
    for dimension in (
        "demandStrength",
        "trendStrength",
        "contentPotential",
        "visualConsistency",
        "shelfFit",
        "competitionGap",
        "dataQuality",
        "executionFeasibility",
    ):
        assert base[dimension]["businessReason"]
        assert 0 <= base[dimension]["numericHint"] <= 1
    assert base["demandStrength"]["level"] == "strong"
    assert base["demandStrength"]["supportingEvidenceIds"]
    assert base["visualConsistency"]["level"] in {"medium", "strong"}
    assert base["shelfFit"]["supportingEvidenceIds"]
    assert evaluation["clientOverlayDimensionFacts"]["ownProductFit"]["level"] in {"unknown", "medium", "strong", "weak", "unavailable"}
    assert any(gate["gate"] == "promiseProofGap" for gate in evaluation["candidateTriggeredGateFacts"])
    assert matrix["qualityEval"]["overallPass"] is True


def test_seed_theme_is_prior_but_candidate_requires_data_support(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)
    add_seed_theme_taxonomy(artifact_root)

    builder.build_insight_report(artifact_root=artifact_root, strict=True)
    candidates = json.loads((artifact_root / "insight/candidate_opportunity_cards.json").read_text(encoding="utf-8"))

    cards = candidates["candidateOpportunityCards"]
    assert len(cards) == 1
    card = cards[0]
    assert card["themeProvenance"]["origin"] == "seed"
    assert card["themeProvenance"]["themeKey"] == "high_scalp_white_hair"
    assert card["themeProvenance"]["sourceEvidenceRefs"]
    serialized = json.dumps(cards, ensure_ascii=False)
    assert "photo_aura" not in serialized
    assert "拍照出片" not in serialized


def test_unmatched_thread_can_generate_emergent_theme_candidate(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)
    add_seed_theme_taxonomy(artifact_root, include_high_scalp=False)
    builder.build_insight_report(artifact_root=artifact_root, strict=True)
    add_emergent_insight_thread(artifact_root)

    builder.build_insight_report(artifact_root=artifact_root, strict=True)
    candidates = json.loads((artifact_root / "insight/candidate_opportunity_cards.json").read_text(encoding="utf-8"))

    card = next(
        card
        for card in candidates["candidateOpportunityCards"]
        if card["themeProvenance"]["origin"] == "emergent"
        and card["themeProvenance"]["sourceThreadIds"] == ["thread_oil_rescue_emergent"]
    )
    assert card["themeProvenance"]["sourceThreadIds"] == ["thread_oil_rescue_emergent"]
    assert card["themeProvenance"]["sourceEvidenceRefs"] == ["ev_demand", "ev_trend"]
    assert "早八油头急救" in card["themeProvenance"]["label"]
    assert card["businessOpportunityThesis"]["title"]
    assert "跨阶段共振" not in card["businessOpportunityThesis"]["title"]


def test_candidate_opportunity_generation_splits_by_category_taxonomy(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)
    from test_opportunity_translation_and_card_contract import add_independent_opportunity_threads, with_wig_theme_taxonomy

    with_wig_theme_taxonomy(artifact_root)
    builder.build_insight_report(artifact_root=artifact_root, strict=True)
    add_independent_opportunity_threads(artifact_root)

    output = builder.build_insight_report(artifact_root=artifact_root, strict=True)
    candidates = json.loads((artifact_root / "insight/candidate_opportunity_cards.json").read_text(encoding="utf-8"))

    assert len(candidates["candidateOpportunityCards"]) == 3
    titles = [card["title"] for card in candidates["candidateOpportunityCards"]]
    assert any("高颅顶" in title for title in titles)
    assert any("油头急救" in title for title in titles)
    assert any("不剪发" in title for title in titles)
    assert len(output["downstreamHandoff"]["eligibleCandidateOpportunityIds"]) == 3


def test_cli_strict_mode_fails_when_reasoning_output_missing(tmp_path: Path) -> None:
    artifact_root = make_insight_artifact_root(tmp_path, missing="reasoning/trend_signals.json")

    result = subprocess.run(
        [str(PYTHON), "-B", str(BUILDER_PATH), "--artifact-root", str(artifact_root), "--strict"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "missing trend output" in result.stdout + result.stderr


def test_builder_auto_generates_metric_matrix_when_missing(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)
    (artifact_root / "metrics/metric_matrix.json").unlink()
    add_metric_matrix_raw_inputs(artifact_root)

    output = builder.build_insight_report(artifact_root=artifact_root, strict=True)

    assert (artifact_root / "metrics/metric_matrix.json").exists()
    assert output["metricSummary"]["contentEngagement"]["contentCount"] == 1
    assert output["metricSummary"]["marketCompetition"]["trueCompetitorCount"] == 1
    assert output["metricSummary"]["ownProductPerformance"]["realAmount"] == 200.0


def test_builder_strict_mode_rejects_failed_metric_matrix(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)
    matrix_path = artifact_root / "metrics/metric_matrix.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    matrix["qualityEval"]["overallPass"] = False
    matrix["qualityEval"]["issues"] = ["market shelf metrics unavailable"]
    write_json(matrix_path, matrix)

    try:
        builder.build_insight_report(artifact_root=artifact_root, strict=True)
    except SystemExit as exc:
        assert exc.code == 1
    else:
        raise AssertionError("strict insight report must reject a failed metric matrix")


def test_visual_only_input_generates_hypothesis_not_verified_demand(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path, visual_only=True)

    output = builder.build_insight_report(artifact_root=artifact_root, strict=False)

    assert all("真实需求成立" not in thread["headline"] for thread in output["insightThreads"])
    assert any(thread["crossStagePattern"] == "gap_or_contradiction" for thread in output["insightThreads"])
    assert any("需求证据" in "；".join(thread["whatIsMissing"]) for thread in output["insightThreads"])
    assert output["coreSynthesis"]["coreSummary"]["evidenceStrength"] == "hypothesis"
    assert "待验证" in output["coreSynthesis"]["coreSummary"]["oneLineInsight"]


def test_competitor_coverage_without_differentiation_creates_gap_thread(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path, no_diff=True)

    output = builder.build_insight_report(artifact_root=artifact_root, strict=True)

    gap_threads = [thread for thread in output["insightThreads"] if thread["crossStagePattern"] == "gap_or_contradiction"]
    assert gap_threads
    assert any("同质化" in "；".join(thread["risksAndGuardrails"]) for thread in gap_threads)


def test_validator_rejects_thread_without_signal_refs(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)
    builder.build_insight_report(artifact_root=artifact_root, strict=True)
    report_path = artifact_root / "insight/insight_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["insightThreads"][0]["linkedDemandSignalIds"] = []
    report["insightThreads"][0]["linkedTrendSignalIds"] = []
    report["insightThreads"][0]["linkedVisualPromiseIds"] = []
    report["insightThreads"][0]["linkedShelfSignalIds"] = []
    write_json(report_path, report)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "must reference at least one reasoning signal" in result.stdout


def test_validator_accepts_valid_core_synthesis_with_evidence_pack_without_quality_eval(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)
    builder.build_insight_report(artifact_root=artifact_root, strict=True)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    assert "overallPass=True" in result.stdout


def test_validator_rejects_core_viewpoint_without_refs(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)
    builder.build_insight_report(artifact_root=artifact_root, strict=True)
    report_path = artifact_root / "insight/insight_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["coreSynthesis"]["coreViewpoints"][0]["sourceThreadIds"] = []
    report["coreSynthesis"]["coreViewpoints"][0]["supportingEvidenceIds"] = []
    write_json(report_path, report)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "core viewpoint must cite thread and evidence refs" in result.stdout


def test_validator_rejects_fabricated_visual_asset_url(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)
    builder.build_insight_report(artifact_root=artifact_root, strict=True)
    report_path = artifact_root / "insight/insight_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["coreSynthesis"]["visualEvidenceAssets"][0]["url"] = "https://example.com/fabricated.jpg"
    write_json(report_path, report)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "visual asset url must come from EvidencePack or visual reasoning" in result.stdout


def test_builder_uses_own_market_performance_instead_of_competitor_wording(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)
    shelf_path = artifact_root / "reasoning/shelf_fit_report.json"
    shelf = json.loads(shelf_path.read_text(encoding="utf-8"))
    signal = shelf["shelfFitSignals"][0]
    signal["businessMeaning"] = "自有品牌天空树已在市场榜单验证裸感无边方向，真实竞品对比需要看君知否、悦町等品牌。"
    signal["competitorShelfFit"] = "medium"
    signal["ownMarketPerformance"] = {
        "hasOwnMarketProof": True,
        "supportingOwnMarketEvidenceIds": ["ev_shelf"],
        "businessMeaning": "自有品牌已在市场榜单验证裸感无边方向。",
    }
    signal["competitorComparison"] = {
        "trueCompetitorEvidenceIds": ["ev_shelf"],
        "competitorBrands": ["君知否", "悦町"],
        "competitorAlreadyCovers": True,
        "differentiationRequired": True,
    }
    write_json(shelf_path, shelf)

    output = builder.build_insight_report(artifact_root=artifact_root, strict=True)
    combined = json.dumps(output, ensure_ascii=False)
    html = (artifact_root / "insight/insight_card_deck.html").read_text(encoding="utf-8")
    md = (artifact_root / "insight/insight_report.md").read_text(encoding="utf-8")

    assert "竞品天空树" not in combined + html + md
    assert "自有品牌市场承接已出现" in combined
    assert any(
        thread["crossStagePattern"] == "trend_shelf_commercialization"
        and any("自有品牌市场承接已出现" in item for item in thread["whatIsKnown"])
        for thread in output["insightThreads"]
    )


def test_insight_validator_rejects_own_brand_competitor_phrase(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_insight_artifact_root(tmp_path)
    builder.build_insight_report(artifact_root=artifact_root, strict=True)
    report_path = artifact_root / "insight/insight_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["insightThreads"][0]["businessMeaning"] = "竞品天空树已覆盖该方向。"
    write_json(report_path, report)

    result = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "own brand cannot be labeled as competitor" in result.stdout
