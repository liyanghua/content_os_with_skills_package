from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
BUILDER = ROOT / "skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py"
VALIDATOR = ROOT / "skills/core/opportunity-reasoning-report/scripts/validate_e2e_business_brief.py"


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def make_artifact_root(tmp_path: Path) -> Path:
    root = tmp_path / "entryway_brief"
    write_json(
        root / "strategy/category_profile.json",
        {
            "category": {"categoryName": "入户地垫", "categoryId": "201829521", "industryName": "家居饰品"},
            "riskBoundaries": {"oldCategoryForbiddenTerms": ["假发", "高颅顶", "遮白发"]},
            "proofStandards": [
                {"proofKey": "anti_slip", "label": "防滑", "requiredEvidence": ["真实使用场景", "材质/底部结构"]},
                {"proofKey": "water_absorption", "label": "吸水", "requiredEvidence": ["雨雪天/湿鞋场景", "吸水演示素材"]},
            ],
        },
    )
    write_json(
        root / "opportunity/opportunity_insight_report.json",
        {
            "summary": {
                "formalOpportunityCount": 0,
                "dataNeededOpportunityCount": 1,
                "businessConclusion": "当前没有达到正式机会门槛的机会；这些场景不是正式机会，应作为待补证机会候选继续验证。",
            },
            "scoreExplanation": {
                "lowestVisibleScore": 36,
                "canonicalMaxScore": 69,
                "formalMaxScore": None,
                "scoreSource": "opportunity_standard_gate.canonicalScore",
                "optimizerTitle": "购买入口需求：链接",
                "painJob": "用户看中入户地垫后，需要明确规格、尺寸、颜色和购买入口才能继续下单",
                "gateReason": "1 个场景仍是 data_needed，缺自有/竞品承接证明和对象边界时，不应进入正式机会展示。",
                "reverseEvidence": ["缺货架承接证据"],
            },
            "opportunityCandidates": [
                {
                    "gateEntryId": "opportunity_gate_001",
                    "sceneTitle": "新家装修用户 × 雨雪湿鞋吸水场景",
                    "gateStatus": "data_needed",
                    "fiveFactorPassScore": 0.8,
                    "diagnosticFiveFactorScore": 80,
                    "canonicalScore": 69,
                    "canonicalScoreBand": "data_needed",
                    "formalOpportunityEligible": False,
                    "blockingFactors": [{"factor": "supplyCarryGap", "status": "partial"}],
                        "missingForOpportunity": ["补我方与竞品的证明/表达差异拆解", "补自有商品池/店铺/货号边界证据"],
                        "factorSummary": {
                            "verifiedDemand": {"summary": "有雨雪湿鞋进门吸水防滑原话。", "status": "pass"},
                        "trendGrowthSignal": {"summary": "吸水地垫有搜索趋势信号。", "status": "pass"},
                        "supplyCarryGap": {"summary": "货架有承接但缺证明表达拆解。", "status": "partial"},
                        "ownFeasibility": {"summary": "动作已有目标对象，但自有商品边界需补强。", "status": "partial"},
                        "verifiableAction": {"summary": "已有 link_fission ready 动作。", "status": "pass"},
                    },
                }
            ],
            "actionReadinessSummary": {
                "metrics": {"actionReadyOpportunityRate": 1.0, "actionSpecificityRate": 0.3333},
                "actions": [
                    {
                        "actionId": "opp::link_fission",
                        "actionType": "link_fission",
                        "actionTypeLabel": "链接分流测试",
                        "readiness": "action_ready",
                        "readinessLabel": "可立即行动",
                        "actionSpecificityStatus": "action_specific",
                        "validationMetric": "链接点击率、加购率",
                        "exitCriteria": "无点击或加购提升则停止",
                    }
                ],
            },
        },
    )
    write_json(
        root / "opportunity/action_candidate_matrix.json",
        {
            "actions": [
                {
                    "actionId": "opp::link_fission",
                    "actionType": "link_fission",
                    "reasonFromOpportunity": "链接裂变/分流测试用于验证购买入口。",
                    "targetObjectIntent": "自有 SKU/货号/链接组与购买入口分流方案",
                    "dataRequirements": ["SKU/货号/链接列表"],
                    "analysisNeeded": ["按词/价/图/人/场/性设计链接分组"],
                    "validationMetric": {"intent": "链接点击率、加购率"},
                    "exitCriteria": {"intent": "无点击或加购提升则停止"},
                    "targetObjects": [
                        {"objectRef": "ev_own_1", "objectType": "product", "label": "入户地垫 SKU 896924077268"},
                        {"objectRef": "ev_gap_1", "objectType": "gap", "label": "防滑证明 / 竞品已有防滑表达，当前自有商品文本未覆盖"},
                    ],
                    "ownProductTargets": [
                        {"objectRef": "ev_own_1", "objectType": "product", "label": "入户地垫 SKU 896924077268"}
                    ],
                    "referenceEvidence": [
                        {"objectRef": "ev_gap_1", "objectType": "gap", "label": "防滑证明 / 竞品已有防滑表达，当前自有商品文本未覆盖"}
                    ],
                    "benchmarkTargets": [
                        {"objectRef": "ev_comp_1", "objectType": "product", "label": "竞品防滑吸水地垫"}
                    ],
                    "actionEvidenceBundle": {
                        "opportunityEvidenceRefs": ["ev_1"],
                        "actionSpecificEvidenceRefs": ["ev_2"],
                        "targetObjectRefs": ["goods_1"],
                        "benchmarkObjectRefs": ["goods_2"],
                    },
                }
            ]
        },
    )
    write_json(
        root / "opportunity/action_quality_report.json",
        {
            "actions": [
                {
                    "actionId": "opp::link_fission",
                    "actionType": "link_fission",
                    "readiness": "action_ready",
                    "actionSpecificityStatus": "action_specific",
                    "validationMetric": {"intent": "链接点击率、加购率"},
                    "exitCriteria": {"intent": "无点击或加购提升则停止"},
                }
            ],
            "metrics": {"actionSpecificityRate": 1.0},
        },
    )
    return root


def make_formal_artifact_root(tmp_path: Path) -> Path:
    root = tmp_path / "entryway_formal_direct"
    write_json(
        root / "strategy/category_profile.json",
        {
            "category": {"categoryName": "入户地垫", "categoryId": "201829521", "industryName": "家居饰品"},
            "riskBoundaries": {"oldCategoryForbiddenTerms": ["假发", "高颅顶", "遮白发"]},
            "proofStandards": [
                {"proofKey": "anti_slip", "label": "防滑", "requiredEvidence": ["底部防滑结构", "湿鞋踩踏演示"]},
                {"proofKey": "water_absorption", "label": "吸水", "requiredEvidence": ["雨雪湿鞋场景", "吸水演示素材"]},
            ],
        },
    )
    write_json(
        root / "strategy/lane_taxonomy_resolved.json",
        {
            "audienceLanes": [{"laneKey": "home_entry_household", "label": "家用入户/玄关人群"}],
            "scenarioLanes": [{"laneKey": "entryway_door_scene", "label": "入户门/玄关进门场景"}],
        },
    )
    write_json(
        root / "strategy/scene_candidate_matrix.json",
        {
            "sceneCandidates": [
                {
                    "sceneCandidateId": "scene_candidate_001",
                    "title": "待确认人群 × 关键词代理：入户地垫",
                    "sceneDimensions": {
                        "audienceRole": {"value": "待确认人群"},
                        "taskTrigger": {"value": "进门、出门或玄关换鞋时，需要地垫承接灰尘、水渍和第一眼软装效果"},
                        "usageContext": {"value": "关键词代理：入户地垫"},
                        "constraints": {"value": "门口容易带水、带泥，且购买入口/尺寸信息不清晰"},
                        "desiredOutcome": {"value": "让入户动线更干净、安全且符合家居审美"},
                        "concernsProofStandard": {"value": "需要证明防滑、吸水、不卡门和易清洁"},
                    },
                }
            ]
        },
    )
    write_json(
        root / "reasoning/reasoning_card_graph.json",
        {
            "nodes": [
                {
                    "id": "scene::scene_candidate_001",
                    "type": "scene",
                    "title": "新家装修/玄关软装用户 × 入户门/玄关进门场景",
                    "status": "pass",
                },
                {
                    "id": "opportunity::opportunity_gate_001",
                    "type": "opportunity",
                    "title": "新家装修/玄关软装用户 × 入户门/玄关进门场景",
                    "status": "pass",
                },
            ],
            "edges": [],
        },
    )
    write_json(
        root / "insight/social_persona_segments.json",
        {
            "segments": [
                {
                    "name": "XHS 品类相关用户画像",
                    "genderRatio": "女95% / 男5%",
                    "regions": ["Zhejiang11%", "Shandong11%", "Henan10%"],
                    "engagementSummary": {"userCount": 62, "noteCount": 396, "totalInteraction": 33820},
                    "quality": {"sampleUserCount": 62, "sampledHistoryNoteCount": 396},
                }
            ]
        },
    )
    write_json(
        root / "insight/insight_findings.json",
        {
            "demandConcentrations": [
                {
                    "findingId": "finding_demand_concentration_001",
                    "sourcePlatform": "xhs",
                    "directDemandFactCount": 36,
                    "evidenceCount": 36,
                    "channels": ["xhs"],
                    "topTerms": [
                        {"term": "入户地垫", "tfIdfScore": 4.2},
                        {"term": "链接", "tfIdfScore": 2.1},
                        {"term": "色差", "tfIdfScore": 1.8},
                    ],
                    "engagementStats": {"subCommentCount": {"sum": 38}},
                }
            ],
            "scenarioPreferences": [
                {
                    "findingId": "finding_scenario_preference_001",
                    "sourcePlatform": "xhs",
                    "sampleUserCount": 62,
                    "sampledHistoryNoteCount": 396,
                    "filteredMerchantCount": 13,
                    "topTerms": [
                        {"term": "入户门"},
                        {"term": "玄关进门场景"},
                        {"term": "雨雪湿鞋吸水场景"},
                    ],
                }
            ],
            "keywordDemandSignals": [
                {"findingId": "finding_keyword_signal_001", "keyword": "入户地垫", "proxyOnly": True},
                {"findingId": "finding_keyword_signal_002", "keyword": "门口地垫", "proxyOnly": True},
            ],
            "competitiveReferenceFindings": [
                {
                    "findingId": "finding_competitive_reference_001",
                    "factCount": 120,
                    "metrics": {
                        "salesRevenue": {"sum": 7977231.16},
                        "salesRevenueMoM": {"count": 57, "sum": 49.4483, "max": 16.4354},
                    },
                }
            ],
        },
    )
    write_json(
        root / "shelf/raw/monthly_speed_goods.json",
        {
            "data": {
                "result": [
                    {
                        "goods_id": "848302645985",
                        "goods_name": "入户门防滑吸水地垫",
                        "rank": 3,
                        "week_rank": 2,
                        "sales_revenue": "312738.9000",
                        "sales_revenue_month_month": "6.0710",
                        "sales_revenue_yearonyear": "1.3800",
                        "statist_date": "2026-05-01",
                    },
                    {
                        "goods_id": "985263899625",
                        "goods_name": "玄关耐磨刮泥地垫",
                        "rank": 13,
                        "week_rank": 4,
                        "sales_revenue": "76166.8000",
                        "sales_revenue_month_month": "4.2243",
                        "statist_date": "2026-05-01",
                    },
                ]
            }
        },
    )
    write_json(
        root / "shelf/raw/weekly_top_goods.json",
        {
            "data": {
                "result": [
                    {
                        "goods_id": "896924077268",
                        "goods_name": "自有入户地垫",
                        "rank": 1,
                        "last_week_rank": 1,
                        "statist_date": "2026-06-01",
                    },
                    {
                        "goods_id": "1044965099287",
                        "goods_name": "门口刮泥吸水地垫",
                        "rank": 2,
                        "last_week_rank": 3,
                        "statist_date": "2026-06-01",
                    },
                ]
            }
        },
    )
    write_json(
        root / "keyword/raw/ads_industry_keywords_summary_m.json",
        {
            "data": {
                "result": [
                    {
                        "keyword": "pvc地垫",
                        "search_popularity": "12953",
                        "pay_buyers_count": "1728",
                        "click_rate": "1.0507",
                        "pay_rate": "0.127",
                    },
                    {
                        "keyword": "脚垫",
                        "search_popularity": "7503",
                        "demand_supply_ratio": "2.44",
                        "pay_buyers_count": "1182",
                        "pay_rate": "0.225",
                    },
                ]
            }
        },
    )
    write_json(
        root / "keyword/raw/bluekeyword_trend_入户地垫.json",
        {
            "data": {
                "result": [
                    {
                        "date": "2026-06-01",
                        "keyword": "入户地垫",
                        "search_popularity_tread": "2500",
                        "click_rate": "1.14",
                        "demand_supply_ratio": "0.24",
                    },
                    {
                        "date": "2026-06-07",
                        "keyword": "入户地垫",
                        "search_popularity_tread": "2500",
                        "click_rate": "1.21",
                        "demand_supply_ratio": "0.33",
                    },
                ]
            }
        },
    )
    write_json(
        root / "opportunity/opportunity_insight_report.json",
        {
            "summary": {"formalOpportunityCount": 1, "dataNeededOpportunityCount": 0},
            "scoreExplanation": {
                "formalMaxScore": 88,
                "canonicalMaxScore": 88,
                "scoreSource": "opportunity_standard_gate.canonicalScore",
                "optimizerTitle": "购买入口需求：链接",
                "painJob": "用户看中入户地垫后，需要明确规格、尺寸、颜色和购买入口才能继续下单",
            },
            "opportunityCandidates": [
                {
                    "gateEntryId": "opportunity_gate_001",
                    "sceneCandidateId": "scene_candidate_001",
                    "sceneTitle": "待确认人群 × 关键词代理：入户地垫",
                    "gateStatus": "opportunity_candidate",
                    "diagnosticFiveFactorScore": 88,
                    "canonicalScore": 88,
                    "canonicalScoreBand": "formal_high",
                    "formalOpportunityEligible": True,
                    "scoreContributors": {
                        "verifiedDemand": {"status": "pass", "points": 1.0, "proofPower": "direct", "specificity": "scene_specific"},
                        "trendGrowthSignal": {"status": "pass", "points": 1.0, "proofPower": "proxy", "specificity": "category_or_keyword_level"},
                        "supplyCarryGap": {"status": "pass", "points": 1.0, "proofPower": "diagnostic", "specificity": "category_or_supply_level"},
                        "ownFeasibility": {"status": "pass", "points": 1.0, "proofPower": "diagnostic", "specificity": "own_object_level"},
                        "verifiableAction": {"status": "pass", "points": 1.0, "proofPower": "diagnostic", "specificity": "action_specific"},
                    },
                    "factorSummary": {
                        "verifiedDemand": {"summary": "评论原话出现购买入口、尺寸和入户使用场景。", "status": "pass", "evidenceRefs": ["ev_001"]},
                        "trendGrowthSignal": {"summary": "入户地垫、门口地垫有搜索和货架趋势信号。", "status": "pass", "evidenceRefs": ["ev_kw_001"]},
                        "supplyCarryGap": {"summary": "竞品已覆盖防滑/吸水/门缝高度证明，自有文本仍有缺口。", "status": "pass", "evidenceRefs": ["ev_gap_001"]},
                        "ownFeasibility": {"summary": "已绑定自有 SKU 与链接组，可做小样。", "status": "pass", "evidenceRefs": ["ev_own_001"]},
                        "verifiableAction": {"summary": "已有链接、标题、内容三类可验证动作。", "status": "pass", "evidenceRefs": ["ev_action_001"]},
                    },
                }
            ],
            "actionReadinessSummary": {
                "actions": [
                    {"actionId": "opp::link_fission", "actionType": "link_fission", "readiness": "action_ready", "actionSpecificityStatus": "action_specific", "validationMetric": "链接点击率、加购率", "exitCriteria": "无加购提升则停止"},
                    {"actionId": "opp::title_optimizer", "actionType": "title_optimizer", "readiness": "action_ready", "actionSpecificityStatus": "action_specific", "validationMetric": "点击率、搜索进店率", "exitCriteria": "点击无改善则停止"},
                    {"actionId": "opp::content_script", "actionType": "content_script", "readiness": "action_ready", "actionSpecificityStatus": "action_specific", "validationMetric": "完播率、评论购买询问", "exitCriteria": "无购买询问则停止"},
                ]
            },
        },
    )
    shared_rationale = "同一段泛化行动依据：围绕机会做小样验证。"
    write_json(
        root / "opportunity/action_candidate_matrix.json",
        {
            "actions": [
                {
                    "actionId": "opp::link_fission",
                    "opportunityId": "opportunity_gate_001",
                    "actionType": "link_fission",
                    "actionRationale": shared_rationale,
                    "targetObjectIntent": "自有 SKU/货号/链接组与购买入口分流方案",
                    "dataRequirements": ["SKU/货号/链接列表", "点击、加购、成交、退款指标"],
                    "analysisNeeded": ["按词/价/图/人/场/性设计链接分组"],
                    "validationMetric": {"intent": "链接点击率、加购率"},
                    "exitCriteria": {"intent": "无加购提升则停止"},
                    "ownProductTargets": [{"objectRef": "ev_own_1", "objectType": "product", "label": "入户地垫 SKU 896924077268"}],
                    "referenceEvidence": [{"objectRef": "ev_gap_1", "objectType": "gap", "label": "防滑证明缺口"}],
                    "benchmarkTargets": [{"objectRef": "ev_comp_1", "objectType": "product", "label": "竞品防滑吸水地垫"}],
                    "actionEvidenceBundle": {"actionSpecificEvidenceRefs": ["ev_link_1"], "targetObjectRefs": ["goods_1"], "benchmarkObjectRefs": ["goods_2"]},
                },
                {
                    "actionId": "opp::title_optimizer",
                    "opportunityId": "opportunity_gate_001",
                    "actionType": "title_optimizer",
                    "actionRationale": shared_rationale,
                    "targetObjectIntent": "自有商品标题、链接名或首屏卖点表达",
                    "dataRequirements": ["自有商品标题、点击、加购数据", "竞品标题参照"],
                    "analysisNeeded": ["对比标题关键词和证明词承接差异"],
                    "validationMetric": {"intent": "点击率、搜索进店率"},
                    "exitCriteria": {"intent": "点击无改善则停止"},
                    "ownProductTargets": [{"objectRef": "ev_own_1", "objectType": "product", "label": "入户地垫 SKU 896924077268"}],
                    "referenceEvidence": [{"objectRef": "ev_gap_2", "objectType": "gap", "label": "标题证明词缺口"}],
                    "benchmarkTargets": [{"objectRef": "ev_comp_1", "objectType": "product", "label": "竞品防滑吸水地垫"}],
                    "actionEvidenceBundle": {"actionSpecificEvidenceRefs": ["ev_title_1"], "targetObjectRefs": ["goods_1"], "benchmarkObjectRefs": ["goods_2"]},
                },
                {
                    "actionId": "opp::content_script",
                    "opportunityId": "opportunity_gate_001",
                    "actionType": "content_script",
                    "actionRationale": shared_rationale,
                    "targetObjectIntent": "XHS/DY 内容脚本框架、场景证明任务和购买入口表达",
                    "dataRequirements": ["用户原话和评论场景", "购买入口/CTA 证据"],
                    "analysisNeeded": ["提取用户原话、场景和镜头证明"],
                    "validationMetric": {"intent": "完播率、评论购买询问"},
                    "exitCriteria": {"intent": "无购买询问则停止"},
                    "ownProductTargets": [{"objectRef": "ev_own_1", "objectType": "product", "label": "入户地垫 SKU 896924077268"}],
                    "contentAssetTargets": [{"objectRef": "ev_note_1", "objectType": "content", "label": "入户门地垫内容笔记"}],
                    "referenceEvidence": [{"objectRef": "ev_gap_3", "objectType": "gap", "label": "场景证明镜头缺口"}],
                    "benchmarkTargets": [{"objectRef": "ev_comp_1", "objectType": "product", "label": "竞品防滑吸水地垫"}],
                    "actionEvidenceBundle": {"actionSpecificEvidenceRefs": ["ev_content_1"], "targetObjectRefs": ["note_1"], "benchmarkObjectRefs": ["goods_2"]},
                },
            ]
        },
    )
    write_json(root / "opportunity/action_quality_report.json", {"actions": [], "metrics": {"actionSpecificityRate": 1.0}})
    return root


def test_e2e_business_brief_renders_candidates_and_action_cards(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    doc = load_json(artifact_root / "opportunity/business_brief.json")
    score_list = load_json(artifact_root / "opportunity/opportunity_score_list.json")
    md = (artifact_root / "opportunity/business_brief.md").read_text(encoding="utf-8")
    html = (artifact_root / "opportunity/business_brief.html").read_text(encoding="utf-8")
    payload = json.dumps(doc, ensure_ascii=False)

    assert doc["briefMode"] == "e2e_direct_p1_p2"
    assert doc["opportunityGroups"]["validatedOpportunities"] == []
    assert doc["opportunityGroups"]["candidateOpportunities"]
    assert doc["opportunityGroups"]["candidateOpportunities"][0]["score"] == 69
    assert doc["opportunityGroups"]["candidateOpportunities"][0]["diagnosticFiveFactorScore"] == 80
    assert doc["oneLineConclusions"][0]["score"] == 69
    assert doc["oneLineConclusions"][0]["canonicalScore"] == 69
    assert doc["oneLineConclusions"][0]["visibleInBusinessBrief"] is False
    assert score_list["source"] == "business_brief.canonical_opportunity_groups"
    assert score_list["items"][0]["score"] == 69
    assert score_list["items"][0]["diagnosticFiveFactorScore"] == 80
    assert score_list["items"][0]["formalOpportunityEligible"] is False
    assert doc["actionCards"]
    first_action = doc["actionCards"][0]
    assert [item["title"] for item in first_action["targetProducts"]] == ["入户地垫 SKU 896924077268"]
    assert first_action["referenceEvidence"][0]["title"] == "防滑证明 / 竞品已有防滑表达，当前自有商品文本未覆盖"
    assert "防滑证明" not in json.dumps(first_action["targetProducts"], ensure_ascii=False)
    assert "待补证机会候选" in md
    assert "动作卡系列" in md
    assert "链接分流测试" in payload
    assert "裂变依据" in payload
    assert "做法" in payload
    assert "变量值" not in payload + md + html
    assert "正式机会 1" not in md + html
    assert "不是正式机会" in payload
    for forbidden in ["假发", "高颅顶", "遮白发"]:
        assert forbidden not in payload + md + html

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr


def test_e2e_business_brief_resolves_formal_opportunity_to_concrete_scene_and_score_dimensions(tmp_path: Path) -> None:
    artifact_root = make_formal_artifact_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    doc = load_json(artifact_root / "opportunity/business_brief.json")
    md = (artifact_root / "opportunity/business_brief.md").read_text(encoding="utf-8")
    html = (artifact_root / "opportunity/business_brief.html").read_text(encoding="utf-8")
    payload = json.dumps(doc, ensure_ascii=False)

    conclusion = doc["oneLineConclusions"][0]
    assert conclusion["personaDescription"] == "新家装修/玄关软装用户"
    assert conclusion["scenarioDescription"] == "入户门/玄关进门场景"
    assert "新家装修/玄关软装用户 × 入户门/玄关进门场景" in conclusion["opportunityThemeDescription"]
    assert "待确认人群" not in payload + md + html
    assert "关键词代理" not in payload + md + html

    detail = doc["opportunityDetails"][0]
    assert detail["title"] == "正式机会卡：新家装修/玄关软装用户 × 入户门/玄关进门场景"
    detail_text = json.dumps(detail, ensure_ascii=False)
    for label in ["已验证需求", "趋势/增长信号", "当前供给承接缺口", "我方可执行性", "可验证动作"]:
        assert label in detail_text
    assert len(conclusion["opportunityStrengthScoreContributors"]) == 5

    rationales = [card["actionRationale"] for card in doc["actionCards"]]
    assert len(rationales) == 3
    assert len(set(rationales)) == 3
    assert "链接分流" in rationales[0]
    assert "标题" in rationales[1]
    assert "脚本" in rationales[2]
    assert not all("同一段泛化行动依据" in rationale for rationale in rationales)

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr


def test_e2e_business_brief_detail_uses_insight_signals_and_concrete_action_operations(tmp_path: Path) -> None:
    artifact_root = make_formal_artifact_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    doc = load_json(artifact_root / "opportunity/business_brief.json")
    md = (artifact_root / "opportunity/business_brief.md").read_text(encoding="utf-8")
    html = (artifact_root / "opportunity/business_brief.html").read_text(encoding="utf-8")
    payload = json.dumps(doc, ensure_ascii=False)

    scene_definition = doc["oneLineConclusions"][0]["sceneDefinition"]
    assert "新家装修/玄关软装用户" in scene_definition["audienceRole"]
    assert "62 位 XHS 作者" in scene_definition["audienceRole"]
    assert "女95% / 男5%" in scene_definition["audienceRole"]
    assert "搜索趋势信号" not in scene_definition["usageContext"]
    assert "入户门" in scene_definition["usageContext"]
    assert "雨雪湿鞋吸水场景" in scene_definition["usageContext"]

    detail_text = json.dumps(doc["opportunityDetails"], ensure_ascii=False)
    assert "XHS 内容/评论中有 36 条直接需求证据" in detail_text
    assert "月度增速商品" in detail_text
    assert "关键词变化" in detail_text
    assert "防滑证明缺口" in detail_text
    assert "分值：1.0" in detail_text
    assert "证据力：direct" in detail_text
    assert "来源：" in detail_text

    action_cards = doc["actionCards"]
    for card in action_cards:
        assert card["concreteOperations"], card["actionId"]
    title_card = next(card for card in action_cards if card["actionType"] == "title_optimizer")
    operation_text = json.dumps(title_card["concreteOperations"], ensure_ascii=False)
    assert "入户地垫 SKU 896924077268" in operation_text
    assert "标题改法" in operation_text
    assert "首屏改法" in operation_text
    assert "防滑" in operation_text
    assert "吸水" in operation_text
    assert "具体操作" in md + html
    assert "标题改法" in md + html
    assert "首屏改法" in md + html
    assert "围绕目标对象做小样验证，不扩大到正式投放" not in payload


def test_e2e_business_brief_renders_sourced_market_trend_cards(tmp_path: Path) -> None:
    artifact_root = make_formal_artifact_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    doc = load_json(artifact_root / "opportunity/business_brief.json")
    md = (artifact_root / "opportunity/business_brief.md").read_text(encoding="utf-8")
    html = (artifact_root / "opportunity/business_brief.html").read_text(encoding="utf-8")
    payload = json.dumps(doc, ensure_ascii=False)

    trend_cards = doc["marketTrendBrief"]
    source_classes = {card.get("sourceClass") for card in trend_cards}
    assert {"social_media_signal", "shelf_growth_signal", "keyword_trend_signal"}.issubset(source_classes)
    assert len(trend_cards) >= 3
    for card in trend_cards:
        assert card["title"]
        assert card["summary"]
        assert card["evidenceStatus"] in {"available", "data_gap"}
        assert card.get("sourceRefs") or card.get("dataGap")
    assert "社媒需求信号" in md + html
    assert "货架增长信号" in md + html
    assert "关键词变化信号" in md + html
    assert "搜索和货架代理显示入户地垫有承接潜力" not in payload


def test_e2e_business_brief_validator_accepts_formal_opportunity_outputs(tmp_path: Path) -> None:
    artifact_root = tmp_path / "entryway_formal_brief"
    write_json(
        artifact_root / "opportunity/business_brief.json",
        {
            "schemaVersion": "1.0.0",
            "briefMode": "e2e_direct_p1_p2",
            "opportunityGroups": {
                "validatedOpportunities": [
                    {
                        "opportunityId": "opp_entryway_001",
                        "title": "雨雪进门吸水防滑承接机会",
                        "score": 86,
                        "canonicalScore": 86,
                    }
                ],
                "candidateOpportunities": [],
            },
            "actionCards": [
                {
                    "actionId": "opp_entryway_001::link_fission",
                    "actionType": "link_fission",
                    "actionTypeLabel": "链接分流测试",
                    "actionReadiness": "action_ready",
                    "dataRequirements": ["SKU/链接组"],
                    "validationMetric": "链接点击率、加购率",
                    "actionRationale": "裂变依据：吸水防滑证明缺口；做法：按词、价、图、人、场、性设计链接分组。",
                    "targetProducts": [{"goodsId": "896924077268", "title": "入户门防滑吸水地垫"}],
                    "concreteOperations": [
                        {"label": "目标商品", "value": "入户门防滑吸水地垫"},
                        {"label": "链接组拆法", "value": "拆入户/玄关软装组、防滑吸水组、可裁剪不卡门组。"},
                    ],
                }
            ],
            "oneLineConclusions": [
                {
                    "personaDescription": "新家装修/玄关软装用户",
                    "scenarioDescription": "雨雪进门吸水防滑场景",
                    "opportunityThemeDescription": "入户地垫｜新家装修/玄关软装用户 × 雨雪进门吸水防滑场景",
                    "sceneDefinition": {
                        "audienceRole": "新家装修/玄关软装用户：62 位 XHS 作者；女95% / 男5%；典型角色是正在布置玄关的家庭采购/装修决策者。",
                        "usageContext": "入户门/玄关进门场景；雨雪湿鞋吸水场景；泥沙带入和换鞋动线。",
                    },
                    "opportunityStrengthScoreContributors": [
                        {"dimension": "已验证需求", "scoringBasis": "分值：1.0；证据力：direct；依据：XHS 内容/评论中有 36 条直接需求证据；来源：insight/insight_findings.json#finding_demand_concentration_001"},
                        {"dimension": "趋势/增长信号", "scoringBasis": "分值：1.0；证据力：proxy；依据：货架增长信号和关键词变化信号；来源：shelf/raw/monthly_speed_goods.json"},
                        {"dimension": "当前供给承接缺口", "scoringBasis": "分值：1.0；证据力：diagnostic；依据：防滑证明缺口；来源：ev_gap"},
                        {"dimension": "我方可执行性", "scoringBasis": "分值：1.0；证据力：diagnostic；依据：目标 SKU 已绑定；来源：ev_own"},
                        {"dimension": "可验证动作", "scoringBasis": "分值：1.0；证据力：diagnostic；依据：链接分流测试；来源：action"},
                    ],
                }
            ],
            "marketTrendBrief": [
                {
                    "sourceClass": "social_media_signal",
                    "title": "社媒需求信号",
                    "summary": "XHS 评论/内容中出现入户地垫、尺寸和购买入口需求。",
                    "businessMeaning": "用于判断真实表达和场景切口。",
                    "evidenceStatus": "available",
                    "sourceRefs": ["insight/insight_findings.json#finding_demand_concentration_001"],
                },
                {
                    "sourceClass": "shelf_growth_signal",
                    "title": "货架增长信号",
                    "summary": "月度增速商品和周度榜单显示承接对象存在。",
                    "businessMeaning": "用于判断供给承接和竞品参考。",
                    "evidenceStatus": "available",
                    "sourceRefs": ["shelf/raw/monthly_speed_goods.json"],
                },
                {
                    "sourceClass": "keyword_trend_signal",
                    "title": "关键词变化信号",
                    "summary": "关键词月度搜索和日趋势可作为趋势代理。",
                    "businessMeaning": "用于判断搜索侧变化，不单独证明需求。",
                    "evidenceStatus": "available",
                    "sourceRefs": ["keyword/raw/ads_industry_keywords_summary_m.json"],
                },
            ],
            "opportunityDetails": [
                {
                    "title": "正式机会卡：雨雪进门吸水防滑承接机会",
                    "sections": [
                        {
                            "title": "机会判断维度",
                            "rows": [
                                {"label": "已验证需求", "value": "pass"},
                                {"label": "趋势/增长信号", "value": "pass"},
                                {"label": "当前供给承接缺口", "value": "pass"},
                                {"label": "我方可执行性", "value": "pass"},
                                {"label": "可验证动作", "value": "pass"},
                            ],
                        },
                        {
                            "title": "机会强度评分",
                            "rows": [
                                {
                                    "label": "已验证需求",
                                    "value": "分值：1.0；证据力：direct；依据：XHS 内容/评论中有 36 条直接需求证据；来源：insight/insight_findings.json#finding_demand_concentration_001",
                                }
                            ],
                        },
                    ],
                }
            ],
        },
    )
    (artifact_root / "opportunity/business_brief.md").parent.mkdir(parents=True, exist_ok=True)
    (artifact_root / "opportunity/business_brief.md").write_text(
        "# 商业洞察简报\n\n## 正式机会\n\n雨雪进门吸水防滑承接机会\n\n## 动作卡系列\n\n链接分流测试\n",
        encoding="utf-8",
    )
    (artifact_root / "opportunity/business_brief.html").write_text(
        "<html><body><h1>商业洞察简报</h1><h2>正式机会</h2><h2>动作卡系列</h2></body></html>",
        encoding="utf-8",
    )

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert validator.returncode == 0, validator.stdout + validator.stderr


def test_e2e_business_brief_validator_blocks_abstract_detail_and_actions(tmp_path: Path) -> None:
    artifact_root = tmp_path / "entryway_abstract_detail_brief"
    write_json(
        artifact_root / "opportunity/business_brief.json",
        {
            "schemaVersion": "1.0.0",
            "briefMode": "e2e_direct_p1_p2",
            "oneLineConclusions": [
                {
                    "personaDescription": "新家装修/玄关软装用户",
                    "scenarioDescription": "雨雪进门吸水防滑场景",
                    "opportunityThemeDescription": "入户地垫｜新家装修/玄关软装用户 × 雨雪进门吸水防滑场景",
                    "sceneDefinition": {
                        "audienceRole": "新家装修/玄关软装用户",
                        "usageContext": "搜索趋势信号：入户地垫",
                    },
                    "opportunityStrengthScoreContributors": [
                        {"dimension": "已验证需求", "scoringBasis": "status=pass；points=1.0"},
                        {"dimension": "趋势/增长信号", "scoringBasis": "status=pass；points=1.0"},
                        {"dimension": "当前供给承接缺口", "scoringBasis": "status=pass；points=1.0"},
                        {"dimension": "我方可执行性", "scoringBasis": "status=pass；points=1.0"},
                        {"dimension": "可验证动作", "scoringBasis": "status=pass；points=1.0"},
                    ],
                }
            ],
            "marketTrendBrief": [
                {
                    "sourceClass": "social_media_signal",
                    "title": "社媒需求信号",
                    "summary": "XHS 内容/评论中出现入户地垫需求。",
                    "businessMeaning": "用于判断真实表达。",
                    "evidenceStatus": "available",
                    "sourceRefs": ["insight/insight_findings.json#finding_demand_concentration_001"],
                },
                {
                    "sourceClass": "shelf_growth_signal",
                    "title": "货架增长信号",
                    "summary": "月度增速商品显示承接对象存在。",
                    "businessMeaning": "用于判断供给承接。",
                    "evidenceStatus": "available",
                    "sourceRefs": ["shelf/raw/monthly_speed_goods.json"],
                },
                {
                    "sourceClass": "keyword_trend_signal",
                    "title": "关键词变化信号",
                    "summary": "关键词日趋势可作为趋势代理。",
                    "businessMeaning": "用于判断搜索侧变化。",
                    "evidenceStatus": "available",
                    "sourceRefs": ["keyword/raw/ads_industry_keywords_summary_m.json"],
                },
            ],
            "opportunityGroups": {
                "validatedOpportunities": [
                    {
                        "opportunityId": "opp_entryway_001",
                        "title": "雨雪进门吸水防滑承接机会",
                        "score": 86,
                        "canonicalScore": 86,
                        "formalOpportunityEligible": True,
                    }
                ],
                "candidateOpportunities": [],
            },
            "opportunityDetails": [
                {
                    "title": "正式机会卡：雨雪进门吸水防滑承接机会",
                    "sections": [
                        {
                            "title": "机会判断维度",
                            "rows": [
                                {"label": "已验证需求", "value": "有直接用户表达支撑。"},
                                {"label": "趋势/增长信号", "value": "有趋势信号。"},
                                {"label": "当前供给承接缺口", "value": "有供给缺口。"},
                                {"label": "我方可执行性", "value": "具备承接可行性。"},
                                {"label": "可验证动作", "value": "已有动作。"},
                            ],
                        },
                        {"title": "机会强度评分", "rows": [{"label": "已验证需求", "value": "status=pass；points=1.0"}]},
                    ],
                }
            ],
            "actionCards": [
                {
                    "actionId": "opp_entryway_001::title_optimizer",
                    "actionType": "title_optimizer",
                    "actionTypeLabel": "标题与首屏表达优化",
                    "actionReadiness": "action_ready",
                    "dataRequirements": ["标题数据"],
                    "validationMetric": "点击率",
                    "actionRationale": "标题表达依据：需要优化标题和首屏。",
                }
            ],
        },
    )
    (artifact_root / "opportunity/business_brief.md").parent.mkdir(parents=True, exist_ok=True)
    (artifact_root / "opportunity/business_brief.md").write_text(
        "# 商业洞察简报\n\n## 正式机会\n\n雨雪进门吸水防滑承接机会\n\n## 动作卡系列\n\n标题与首屏表达优化\n",
        encoding="utf-8",
    )
    (artifact_root / "opportunity/business_brief.html").write_text(
        "<html><body><h1>商业洞察简报</h1><h2>正式机会</h2><h2>动作卡系列</h2></body></html>",
        encoding="utf-8",
    )

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert validator.returncode == 2
    assert "formal scene audience missing concrete persona evidence" in validator.stdout
    assert "formal scene usageContext is not concrete enough" in validator.stdout
    assert "opportunity scoring basis missing business-readable evidence" in validator.stdout
    assert "action concreteOperations missing" in validator.stdout


def test_e2e_business_brief_validator_blocks_generic_market_trend(tmp_path: Path) -> None:
    artifact_root = tmp_path / "entryway_bad_trend_brief"
    write_json(
        artifact_root / "opportunity/business_brief.json",
        {
            "schemaVersion": "1.0.0",
            "briefMode": "e2e_direct_p1_p2",
            "oneLineConclusions": [
                {
                    "personaDescription": "新家装修/玄关软装用户",
                    "scenarioDescription": "雨雪进门吸水防滑场景",
                    "opportunityThemeDescription": "入户地垫｜新家装修/玄关软装用户 × 雨雪进门吸水防滑场景",
                    "opportunityStrengthScoreContributors": [
                        {"dimension": "已验证需求"},
                        {"dimension": "趋势/增长信号"},
                        {"dimension": "当前供给承接缺口"},
                        {"dimension": "我方可执行性"},
                        {"dimension": "可验证动作"},
                    ],
                }
            ],
            "marketTrendBrief": [
                {
                    "trend": "趋势：搜索和货架代理显示入户地垫有承接潜力，但不能单独证明需求成立。",
                    "scenarioDemand": "场景：新家装修/玄关软装、入户门/玄关进门。",
                    "visualAttraction": "视觉吸引点：需要补防滑、吸水证明素材。",
                }
            ],
            "opportunityGroups": {
                "validatedOpportunities": [
                    {
                        "opportunityId": "opp_entryway_001",
                        "title": "雨雪进门吸水防滑承接机会",
                        "score": 86,
                        "canonicalScore": 86,
                    }
                ],
                "candidateOpportunities": [],
            },
            "actionCards": [
                {
                    "actionId": "opp_entryway_001::link_fission",
                    "actionTypeLabel": "链接分流测试",
                    "actionReadiness": "action_ready",
                    "dataRequirements": ["SKU/链接组"],
                    "validationMetric": "链接点击率、加购率",
                    "actionRationale": "裂变依据：吸水防滑证明缺口；做法：按词、价、图、人、场、性设计链接分组。",
                }
            ],
            "opportunityDetails": [
                {
                    "title": "正式机会卡：雨雪进门吸水防滑承接机会",
                    "sections": [
                        {
                            "title": "机会判断维度",
                            "rows": [
                                {"label": "已验证需求", "value": "pass"},
                                {"label": "趋势/增长信号", "value": "pass"},
                                {"label": "当前供给承接缺口", "value": "pass"},
                                {"label": "我方可执行性", "value": "pass"},
                                {"label": "可验证动作", "value": "pass"},
                            ],
                        }
                    ],
                }
            ],
        },
    )
    (artifact_root / "opportunity/business_brief.md").parent.mkdir(parents=True, exist_ok=True)
    (artifact_root / "opportunity/business_brief.md").write_text(
        "# 商业洞察简报\n\n## 市场趋势\n\n- 趋势：搜索和货架代理显示入户地垫有承接潜力\n\n## 正式机会\n\n雨雪进门吸水防滑承接机会\n\n## 动作卡系列\n\n链接分流测试\n",
        encoding="utf-8",
    )
    (artifact_root / "opportunity/business_brief.html").write_text(
        "<html><body><h1>商业洞察简报</h1><h2>市场趋势</h2><p>趋势：搜索和货架代理显示入户地垫有承接潜力</p><h2>正式机会</h2><h2>动作卡系列</h2></body></html>",
        encoding="utf-8",
    )

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert validator.returncode == 2
    assert "marketTrendBrief missing source class" in validator.stdout
    assert "generic market trend wording leaked" in validator.stdout


def test_e2e_business_brief_validator_blocks_vague_formal_scene_and_reused_rationales(tmp_path: Path) -> None:
    artifact_root = tmp_path / "entryway_bad_brief"
    write_json(
        artifact_root / "opportunity/business_brief.json",
        {
            "schemaVersion": "1.0.0",
            "briefMode": "e2e_direct_p1_p2",
            "oneLineConclusions": [
                {
                    "personaDescription": "待确认人群",
                    "scenarioDescription": "关键词代理：入户地垫",
                    "opportunityThemeDescription": "入户地垫｜待确认人群 × 关键词代理：入户地垫",
                }
            ],
            "opportunityGroups": {
                "validatedOpportunities": [
                    {
                        "opportunityId": "opp_bad",
                        "title": "待确认人群 × 关键词代理：入户地垫",
                        "score": 88,
                        "canonicalScore": 88,
                        "formalOpportunityEligible": True,
                    }
                ],
                "candidateOpportunities": [],
            },
            "opportunityDetails": [{"title": "正式机会卡：待确认人群 × 关键词代理：入户地垫", "sections": []}],
            "actionCards": [
                {
                    "actionId": "a1",
                    "actionTypeLabel": "链接分流测试",
                    "actionReadiness": "action_ready",
                    "dataRequirements": ["SKU/链接组"],
                    "validationMetric": "点击率",
                    "actionRationale": "同一段泛化行动依据",
                },
                {
                    "actionId": "a2",
                    "actionTypeLabel": "标题与首屏表达优化",
                    "actionReadiness": "action_ready",
                    "dataRequirements": ["标题数据"],
                    "validationMetric": "点击率",
                    "actionRationale": "同一段泛化行动依据",
                },
                {
                    "actionId": "a3",
                    "actionTypeLabel": "内容种草脚本",
                    "actionReadiness": "proof_ready",
                    "dataRequirements": ["内容数据"],
                    "validationMetric": "互动率",
                    "actionRationale": "同一段泛化行动依据",
                },
            ],
        },
    )
    (artifact_root / "opportunity/business_brief.md").parent.mkdir(parents=True, exist_ok=True)
    (artifact_root / "opportunity/business_brief.md").write_text(
        "# 商业洞察简报\n\n## 正式机会\n\n待确认人群 × 关键词代理：入户地垫\n\n## 动作卡系列\n\n同一段泛化行动依据\n",
        encoding="utf-8",
    )
    (artifact_root / "opportunity/business_brief.html").write_text(
        "<html><body><h1>商业洞察简报</h1><h2>正式机会</h2><p>待确认人群 × 关键词代理：入户地垫</p><h2>动作卡系列</h2></body></html>",
        encoding="utf-8",
    )

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert validator.returncode == 2
    assert "vague formal opportunity wording leaked" in validator.stdout
    assert "opportunity detail missing judgment dimension" in validator.stdout
    assert "action rationales are not distinct enough" in validator.stdout
