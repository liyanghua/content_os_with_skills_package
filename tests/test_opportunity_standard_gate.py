from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
BUILDER = ROOT / "skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py"
VALIDATOR = ROOT / "skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_standard_gate.py"
FACTOR_KEYS = {
    "verifiedDemand",
    "trendGrowthSignal",
    "supplyCarryGap",
    "ownFeasibility",
    "verifiableAction",
}


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def make_artifact_root(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "entryway_opportunity_gate"
    write_json(
        artifact_root / "strategy/category_profile.json",
        {
            "schemaVersion": "0.1.0",
            "category": {"categoryName": "入户地垫", "categoryId": "201829521"},
            "riskBoundaries": {"oldCategoryForbiddenTerms": ["假发", "高颅顶", "遮白发"]},
        },
    )
    write_json(
        artifact_root / "strategy/scene_candidate_matrix.json",
        {
            "schemaVersion": "0.1.0",
            "artifactType": "scene_candidate_matrix",
            "sceneCandidates": [
                {
                    "sceneCandidateId": "scene_rain_entry",
                    "title": "新家装修用户 × 雨雪湿鞋吸水场景",
                    "sceneStatus": "scene_supported",
                    "sceneDimensions": {
                        "audienceRole": {"value": "女 · Age 30 · 浙江 · 新家装修用户", "status": "supported", "traceRefs": [{"type": "personaGroup", "ref": "aud_1", "source": "insight/audience_persona_groups.json"}]},
                        "taskTrigger": {"value": "雨雪天湿鞋进门", "status": "supported", "traceRefs": [{"type": "laneCandidate", "ref": "lane_scene_1", "source": "strategy/emergent_lane_candidates.json"}]},
                        "usageContext": {"value": "玄关门口", "status": "supported", "traceRefs": [{"type": "laneCandidate", "ref": "lane_scene_1", "source": "strategy/emergent_lane_candidates.json"}]},
                        "constraints": {"value": "不能打滑、不能积水", "status": "supported", "traceRefs": [{"type": "laneCandidate", "ref": "lane_problem_1", "source": "strategy/emergent_lane_candidates.json"}]},
                        "desiredOutcome": {"value": "快速吸水并减少地面水渍", "status": "supported", "traceRefs": [{"type": "laneCandidate", "ref": "lane_scene_1", "source": "strategy/emergent_lane_candidates.json"}]},
                        "concernsProofStandard": {"value": "需要防滑吸水证明", "status": "supported", "traceRefs": [{"type": "laneCandidate", "ref": "lane_problem_1", "source": "strategy/emergent_lane_candidates.json"}]},
                    },
                },
                {
                    "sceneCandidateId": "scene_proxy_only",
                    "title": "颜值用户 × 高级感门口装饰场景",
                    "sceneStatus": "scene_supported",
                    "sceneDimensions": {
                        "audienceRole": {"value": "颜值氛围型家居用户", "status": "supported", "traceRefs": []},
                        "taskTrigger": {"value": "换季软装", "status": "supported", "traceRefs": []},
                        "usageContext": {"value": "门口展示", "status": "supported", "traceRefs": []},
                        "constraints": {"value": "要好看", "status": "supported", "traceRefs": []},
                        "desiredOutcome": {"value": "提升高级感", "status": "supported", "traceRefs": []},
                        "concernsProofStandard": {"value": "需要买家秀证明", "status": "supported", "traceRefs": []},
                    },
                },
            ],
        },
    )
    write_json(
        artifact_root / "insight/insight_findings.json",
        {
            "schemaVersion": "0.1.0",
            "demandConcentrations": [
                {
                    "findingId": "finding_direct_rain",
                    "summary": "用户原话集中在雨雪天湿鞋进门后的吸水防滑。",
                    "topTerms": ["雨雪", "湿鞋", "进门", "吸水", "防滑"],
                    "supportingFactRefs": ["fact_direct_rain"],
                    "supportingEvidenceRefs": ["ev_comment_rain"],
                    "proofPowerMix": {"direct": 2, "proxy": 0, "context": 0, "reverse": 0},
                }
            ],
            "purchaseBarriers": [
                {
                    "findingId": "finding_barrier_slip",
                    "barrierTerm": "打滑",
                    "summary": "负向表达集中在打滑和积水。",
                    "supportingFactRefs": ["fact_direct_rain"],
                    "supportingEvidenceRefs": ["ev_comment_rain"],
                    "proofPowerMix": {"direct": 1, "proxy": 0, "context": 0, "reverse": 0},
                }
            ],
            "negativeExpressionFindings": [],
            "keywordDemandSignals": [
                {
                    "findingId": "finding_keyword_rain",
                    "keyword": "吸水地垫",
                    "summary": "关键词代理信号：吸水地垫。",
                    "metricStats": {"aggregateRevenue": {"sum": 1000}, "goodsCount": {"sum": 12}},
                    "supportingFactRefs": ["fact_keyword_1"],
                    "supportingEvidenceRefs": ["ev_keyword_1"],
                    "proofPowerMix": {"direct": 0, "proxy": 1, "context": 0, "reverse": 0},
                    "proxyOnly": True,
                }
            ],
            "shelfGapFindings": [
                {
                    "findingId": "finding_shelf_gap",
                    "summary": "货架有防滑吸水商品，但缺少证明表达。",
                    "supportingFactRefs": ["fact_shelf_1"],
                    "supportingEvidenceRefs": ["ev_shelf_1"],
                    "proofPowerMix": {"direct": 0, "proxy": 1, "context": 0, "reverse": 1},
                }
            ],
            "ownCoverageFindings": [
                {
                    "findingId": "finding_own_goods",
                    "summary": "自有商品池有可承接 SKU。",
                    "supportingFactRefs": ["fact_own_1"],
                    "supportingEvidenceRefs": ["ev_own_1"],
                    "proofPowerMix": {"direct": 0, "proxy": 1, "context": 0, "reverse": 0},
                }
            ],
        },
    )
    write_json(
        artifact_root / "insight/normalized_fact_matrix.json",
        {
            "schemaVersion": "0.1.0",
            "factRows": [
                {"factId": "fact_direct_rain", "evidenceId": "ev_comment_rain", "proofPower": "direct", "signalRole": "demand_direct", "textTerms": "雨雪 湿鞋 进门 吸水 防滑 打滑"},
                {"factId": "fact_keyword_1", "evidenceId": "ev_keyword_1", "proofPower": "proxy", "signalRole": "trend_proxy", "textTerms": "吸水地垫"},
                {"factId": "fact_own_1", "evidenceId": "ev_own_1", "proofPower": "proxy", "signalRole": "own_coverage", "textTerms": "自有商品 防滑 吸水"},
            ],
        },
    )
    write_json(
        artifact_root / "opportunity/action_candidate_matrix.json",
        {
            "schemaVersion": "0.1.0",
            "actions": [
                {
                    "actionId": "opp_rain::link_fission",
                    "opportunityId": "opp_rain",
                    "actionType": "link_fission",
                    "targetObjects": [{"objectRef": "goods_1", "objectType": "own_goods", "label": "防滑吸水地垫 SKU"}],
                    "actionEvidenceBundle": {
                        "opportunityEvidenceRefs": ["ev_comment_rain"],
                        "actionSpecificEvidenceRefs": ["ev_own_1"],
                        "targetObjectRefs": ["goods_1"],
                        "benchmarkObjectRefs": [],
                        "reverseEvidenceRefs": ["ev_shelf_1"],
                        "missingProofTasks": [],
                    },
                    "validationMetric": {"intent": "链接点击率、加购率"},
                    "exitCriteria": {"intent": "无点击或加购提升则停止"},
                }
            ],
        },
    )
    write_json(
        artifact_root / "opportunity/action_quality_report.json",
        {
            "schemaVersion": "0.1.0",
            "actions": [
                {
                    "actionId": "opp_rain::link_fission",
                    "opportunityId": "opp_rain",
                    "actionType": "link_fission",
                    "readiness": "action_ready",
                    "actionSpecificityStatus": "action_specific",
                    "targetObjectCount": 1,
                    "actionSpecificEvidenceCount": 1,
                    "validationMetric": {"intent": "链接点击率、加购率"},
                    "exitCriteria": {"intent": "无点击或加购提升则停止"},
                }
            ],
            "metrics": {"actionReadyOpportunityRate": 1.0, "actionSpecificityRate": 1.0},
        },
    )
    return artifact_root


def test_opportunity_standard_gate_applies_five_factor_rules(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    gate = load_json(artifact_root / "opportunity/opportunity_standard_gate.json")
    report = (artifact_root / "opportunity/opportunity_standard_gate_report.md").read_text(encoding="utf-8")
    payload = json.dumps(gate, ensure_ascii=False)

    assert gate["schemaVersion"] == "0.1.0"
    assert gate["artifactType"] == "opportunity_standard_gate"
    assert gate["quality"]["opportunityGateTraceCoverageRate"] >= 0.9
    assert gate["quality"]["proxyOnlyOpportunityViolationCount"] == 0
    assert gate["quality"]["oldCategoryOpportunityLeakageCount"] == 0
    assert "demandStrength" not in payload
    for forbidden in ["假发", "高颅顶", "遮白发"]:
        assert forbidden not in payload

    entries = gate["opportunityGateEntries"]
    assert len(entries) == 2
    rain_entry = next(entry for entry in entries if entry["sceneCandidateId"] == "scene_rain_entry")
    proxy_entry = next(entry for entry in entries if entry["sceneCandidateId"] == "scene_proxy_only")

    assert rain_entry["gateStatus"] == "opportunity_candidate"
    assert set(rain_entry["gateFactors"]) == FACTOR_KEYS
    assert rain_entry["gateFactors"]["verifiedDemand"]["status"] == "pass"
    assert rain_entry["gateFactors"]["verifiedDemand"]["specificity"] == "scene_specific"
    assert rain_entry["gateFactors"]["verifiedDemand"]["evidenceRefs"] == ["ev_comment_rain"]
    assert rain_entry["gateFactors"]["trendGrowthSignal"]["proofPower"] == "proxy"
    assert rain_entry["gateFactors"]["verifiableAction"]["status"] == "pass"
    assert rain_entry["missingForOpportunity"] == []

    assert proxy_entry["gateStatus"] in {"scene_hypothesis", "data_needed"}
    assert proxy_entry["gateFactors"]["verifiedDemand"]["status"] != "pass"
    assert "补场景相关用户原话需求证据" in proxy_entry["missingForOpportunity"]

    assert "Opportunity Standard Gate Report" in report
    assert "五要素" in report

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr


def test_partial_own_feasibility_keeps_action_trace_when_own_findings_missing(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)
    findings = load_json(artifact_root / "insight/insight_findings.json")
    findings["ownCoverageFindings"] = []
    write_json(artifact_root / "insight/insight_findings.json", findings)

    result = subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    gate = load_json(artifact_root / "opportunity/opportunity_standard_gate.json")
    entry = next(item for item in gate["opportunityGateEntries"] if item["sceneCandidateId"] == "scene_rain_entry")
    own_factor = entry["gateFactors"]["ownFeasibility"]

    assert own_factor["status"] == "partial"
    assert own_factor["traceRefs"]
    assert any(ref["type"] == "action" for ref in own_factor["traceRefs"])


def test_data_needed_entry_uses_canonical_score_below_visible_threshold(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)
    findings = load_json(artifact_root / "insight/insight_findings.json")
    findings["shelfGapFindings"][0]["proofPowerMix"] = {"direct": 0, "proxy": 1, "context": 0, "reverse": 0}
    write_json(artifact_root / "insight/insight_findings.json", findings)

    result = subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    gate = load_json(artifact_root / "opportunity/opportunity_standard_gate.json")
    entry = next(item for item in gate["opportunityGateEntries"] if item["sceneCandidateId"] == "scene_rain_entry")

    assert entry["gateStatus"] == "data_needed"
    assert entry["diagnosticFiveFactorScore"] == 90
    assert entry["canonicalScore"] < 70
    assert entry["canonicalScore"] == 69
    assert entry["canonicalScoreBand"] == "data_needed"
    assert entry["formalOpportunityEligible"] is False
    assert "supplyCarryGap" in [item["factor"] for item in entry["blockingFactors"]]
    assert entry["scoreContributors"]["supplyCarryGap"]["status"] == "partial"
    assert entry["scoreContributors"]["supplyCarryGap"]["points"] == 0.5
