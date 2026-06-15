from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
BUILDER = ROOT / "skills/core/opportunity-reasoning-report/scripts/build_opportunity_insight_report.py"
VALIDATOR = ROOT / "skills/core/opportunity-reasoning-report/scripts/validate_opportunity_insight_report.py"


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def make_artifact_root(tmp_path: Path) -> Path:
    root = tmp_path / "entryway_opportunity_insight"
    write_json(
        root / "strategy/category_profile.json",
        {
            "schemaVersion": "0.1.0",
            "category": {"categoryName": "入户地垫", "categoryId": "201829521", "industryName": "家居饰品"},
            "riskBoundaries": {"oldCategoryForbiddenTerms": ["假发", "高颅顶", "遮白发"]},
        },
    )
    write_json(
        root / "opportunity/opportunity_standard_gate.json",
        {
            "schemaVersion": "0.1.0",
            "artifactType": "opportunity_standard_gate",
            "category": {"categoryName": "入户地垫", "categoryId": "201829521"},
            "opportunityGateEntries": [
                {
                    "gateEntryId": "opportunity_gate_001",
                    "sceneCandidateId": "scene_rain",
                    "sceneTitle": "新家装修用户 × 雨雪湿鞋吸水场景",
                    "gateStatus": "data_needed",
                    "fiveFactorPassScore": 0.8,
                    "diagnosticFiveFactorScore": 80,
                    "canonicalScore": 69,
                    "canonicalScoreBand": "data_needed",
                    "formalOpportunityEligible": False,
                    "blockingFactors": [{"factor": "supplyCarryGap", "status": "partial"}],
                    "scoreContributors": {"supplyCarryGap": {"status": "partial", "points": 0.5}},
                    "missingForOpportunity": ["补我方与竞品的证明/表达差异拆解", "补自有商品池/店铺/货号边界证据"],
                    "gateFactors": {
                        "verifiedDemand": {"status": "pass", "summary": "有雨雪湿鞋进门吸水防滑原话。", "proofPower": "direct", "specificity": "scene_specific", "evidenceRefs": ["ev_comment_1"]},
                        "trendGrowthSignal": {"status": "pass", "summary": "吸水地垫有关键词代理增长信号。", "proofPower": "proxy", "specificity": "keyword_level", "evidenceRefs": ["ev_keyword_1"]},
                        "supplyCarryGap": {"status": "partial", "summary": "货架有承接但缺证明表达拆解。", "proofPower": "proxy", "specificity": "category_or_supply_level", "evidenceRefs": ["ev_shelf_1"]},
                        "ownFeasibility": {"status": "partial", "summary": "动作已有目标对象，但自有商品边界需补强。", "proofPower": "diagnostic", "specificity": "own_object_level", "traceRefs": [{"type": "action", "ref": "opp::link_fission", "source": "opportunity/action_candidate_matrix.json"}]},
                        "verifiableAction": {"status": "pass", "summary": "已有 link_fission ready 动作。", "proofPower": "diagnostic", "specificity": "action_specific", "traceRefs": [{"type": "action", "ref": "opp::link_fission", "source": "opportunity/action_quality_report.json"}]},
                    },
                }
            ],
            "quality": {"opportunityCandidateCount": 0, "dataNeededCount": 1, "proxyOnlyOpportunityViolationCount": 0},
        },
    )
    write_json(
        root / "insight/opportunity_optimization_result.json",
        {
            "schemaVersion": "0.1.0",
            "validatedOpportunities": [
                {
                    "opportunityId": "lane_opportunity_purchase_entry",
                    "title": "购买入口需求：链接",
                    "optimizationScore": 0.3628,
                    "businessReadiness": "validated",
                    "painJob": "用户看中入户地垫后，需要明确规格、尺寸、颜色和购买入口才能继续下单",
                    "reverseEvidence": ["缺货架承接证据"],
                    "scoreTrace": {"demand": 0.4, "trend": 0.3, "actionFeasibility": 0.5},
                }
            ],
        },
    )
    write_json(
        root / "opportunity/action_quality_report.json",
        {
            "schemaVersion": "0.1.0",
            "metrics": {"actionReadyOpportunityRate": 1.0, "actionSpecificityRate": 0.3333},
            "actions": [
                {
                    "actionId": "opp::link_fission",
                    "actionType": "link_fission",
                    "readiness": "action_ready",
                    "actionSpecificityStatus": "action_specific",
                    "validationMetric": {"intent": "链接点击率、加购率"},
                    "exitCriteria": {"intent": "无点击或加购提升则停止"},
                },
                {
                    "actionId": "opp::title_optimizer",
                    "actionType": "title_optimizer",
                    "readiness": "data_needed",
                    "actionSpecificityStatus": "needs_action_specific_proof",
                },
            ],
        },
    )
    write_json(root / "insight/insight_findings.json", {"demandConcentrations": [], "keywordDemandSignals": []})
    return root


def test_opportunity_insight_report_explains_data_needed_and_low_score(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    report = load_json(artifact_root / "opportunity/opportunity_insight_report.json")
    md = (artifact_root / "opportunity/opportunity_insight_report.md").read_text(encoding="utf-8")
    html = (artifact_root / "opportunity/opportunity_insight_report.html").read_text(encoding="utf-8")
    payload = json.dumps(report, ensure_ascii=False)

    assert report["schemaVersion"] == "0.1.0"
    assert report["artifactType"] == "opportunity_insight_report"
    assert report["summary"]["formalOpportunityCount"] == 0
    assert report["summary"]["dataNeededOpportunityCount"] == 1
    assert report["scoreExplanation"]["lowestVisibleScore"] == 69
    assert report["scoreExplanation"]["canonicalMaxScore"] == 69
    assert report["scoreExplanation"]["formalMaxScore"] is None
    assert report["scoreExplanation"]["scoreSource"] == "opportunity_standard_gate.canonicalScore"
    assert report["opportunityCandidates"][0]["canonicalScore"] == 69
    assert report["opportunityCandidates"][0]["diagnosticFiveFactorScore"] == 80
    assert report["opportunityCandidates"][0]["formalOpportunityEligible"] is False
    assert "不是正式机会" in report["summary"]["businessConclusion"]
    assert "补我方与竞品的证明/表达差异拆解" in payload
    assert "链接点击率、加购率" in payload
    assert "变量值" not in md
    assert "正式机会 1" not in md
    assert "Opportunity Insight Report" in md
    assert "<html" in html
    for forbidden in ["假发", "高颅顶", "遮白发"]:
        assert forbidden not in payload

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr
