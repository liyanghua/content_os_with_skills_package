from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
BLUEPRINT_BUILDER = ROOT / "skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py"
BLUEPRINT_VALIDATOR = ROOT / "skills/reasoning/opportunity-execution-blueprint/scripts/validate_execution_blueprint.py"
ACTION_PLAN_BUILDER = ROOT / "skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py"
ACTION_PLAN_VALIDATOR = ROOT / "skills/core/opportunity-action-plan/scripts/validate_opportunity_action_plan.py"


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def run_script(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [PYTHON, "-B", str(script), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def make_p2_action_artifacts(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "artifact"
    write_json(
        artifact_root / "opportunity/score_gate_result.json",
        {
            "taskId": "artifact",
            "rankedOpportunityCards": [
                {
                    "opportunityId": "lane_opp_1",
                    "scoreBand": "high",
                    "recommendedPath": "modify_existing_product",
                    "baseScoreTrace": {"decision": "evaluate"},
                    "clientAdjustedScoreTrace": {"decision": "evaluate"},
                },
                {
                    "opportunityId": "lane_opp_2",
                    "scoreBand": "medium",
                    "recommendedPath": "content_validation",
                    "baseScoreTrace": {"decision": "evaluate"},
                    "clientAdjustedScoreTrace": {"decision": "evaluate"},
                },
            ],
        },
    )
    write_json(
        artifact_root / "insight/candidate_opportunity_cards.json",
        {"taskId": "artifact", "candidateOpportunityCards": []},
    )
    write_json(artifact_root / "reasoning/demand_signals.json", {"demandSignals": []})
    write_json(artifact_root / "reasoning/visual_hypotheses.json", {"visualPromises": []})
    write_json(artifact_root / "reasoning/shelf_fit_report.json", {"shelfFitSignals": []})
    write_json(artifact_root / "reasoning/trend_signals.json", {"trendSignals": []})
    write_json(artifact_root / "metrics/metric_matrix.json", {})
    write_json(artifact_root / "insight/opportunity_evaluation_matrix.json", {"opportunityEvaluations": []})
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "categoryRefs": ["test_category"],
            "clientOpportunityPolicy": {"tenantId": "tenant_test"},
        },
    )
    write_json(
        artifact_root / "opportunity/action_candidate_matrix.json",
        {
            "schemaVersion": "0.1.0",
            "taskId": "artifact",
            "skillName": "action-evaluation",
            "phase": "TP-P2-2-action-candidate-matrix",
            "actions": [
                {
                    "actionId": "lane_opp_1::title_optimizer",
                    "opportunityId": "lane_opp_1",
                    "opportunityIdentityKey": "identity_1",
                    "actionType": "title_optimizer",
                    "sourceActionIntentRef": "lane_opp_1::title_optimizer",
                    "reasonFromOpportunity": "标题需要承接发量焦虑和自然感",
                    "targetObjects": [{"objectRef": "own_1", "objectType": "product"}],
                    "benchmarkObjects": [{"objectRef": "comp_1", "objectType": "product"}],
                    "actionEvidenceBundle": {
                        "opportunityEvidenceRefs": ["ev_opp_1"],
                        "actionSpecificEvidenceRefs": ["ev_title_1"],
                        "targetObjectRefs": ["own_1"],
                        "benchmarkObjectRefs": ["comp_1"],
                        "reverseEvidenceRefs": [],
                        "missingProofTasks": [],
                    },
                    "dataRequirements": ["标题、点击、加购"],
                    "analysisNeeded": ["标题词承接对比"],
                    "validationMetric": {"intent": "点击率、加购率"},
                    "exitCriteria": {"intent": "无改善时停止"},
                    "readinessSeed": "needs_proof",
                },
                {
                    "actionId": "lane_opp_1::link_fission",
                    "opportunityId": "lane_opp_1",
                    "opportunityIdentityKey": "identity_1",
                    "actionType": "link_fission",
                    "sourceActionIntentRef": "lane_opp_1::link_fission",
                    "reasonFromOpportunity": "验证购买入口承接",
                    "targetObjects": [{"objectRef": "own_1", "objectType": "product"}],
                    "benchmarkObjects": [],
                    "actionEvidenceBundle": {
                        "opportunityEvidenceRefs": ["ev_opp_1"],
                        "actionSpecificEvidenceRefs": ["ev_link_1"],
                        "targetObjectRefs": ["own_1"],
                        "benchmarkObjectRefs": [],
                        "reverseEvidenceRefs": [],
                        "missingProofTasks": [],
                    },
                    "dataRequirements": ["SKU/链接列表", "点击加购成交"],
                    "analysisNeeded": ["链接分组对比"],
                    "validationMetric": {"intent": "链接点击率、加购率"},
                    "exitCriteria": {"intent": "分组无差异时停止"},
                    "readinessSeed": "needs_proof",
                },
                {
                    "actionId": "lane_opp_2::content_script",
                    "opportunityId": "lane_opp_2",
                    "opportunityIdentityKey": "identity_2",
                    "actionType": "content_script",
                    "sourceActionIntentRef": "lane_opp_2::content_script",
                    "reasonFromOpportunity": "内容脚本需要补用户原话和购买入口",
                    "targetObjects": [{"objectRef": "content_1", "objectType": "content"}],
                    "benchmarkObjects": [],
                    "actionEvidenceBundle": {
                        "opportunityEvidenceRefs": ["ev_opp_2"],
                        "actionSpecificEvidenceRefs": [],
                        "targetObjectRefs": ["content_1"],
                        "benchmarkObjectRefs": [],
                        "reverseEvidenceRefs": [],
                        "missingProofTasks": ["补镜头素材和 CTA 证据"],
                    },
                    "dataRequirements": ["用户原话", "镜头素材", "购买入口反馈"],
                    "analysisNeeded": ["内容互动和入口点击拆分"],
                    "validationMetric": {"intent": "完播率、入口点击率"},
                    "exitCriteria": {"intent": "无互动和点击改善时停止"},
                    "readinessSeed": "needs_data",
                },
            ],
            "quality": {"readinessFinalized": False, "overallPass": True},
        },
    )
    write_json(
        artifact_root / "opportunity/action_quality_report.json",
        {
            "schemaVersion": "0.1.0",
            "taskId": "artifact",
            "skillName": "action-evaluation",
            "phase": "TP-P2-3-action-quality-report",
            "actions": [
                {
                    "actionId": "lane_opp_1::title_optimizer",
                    "opportunityId": "lane_opp_1",
                    "actionType": "title_optimizer",
                    "readiness": "action_ready",
                    "readinessReasons": ["动作证据齐备"],
                    "actionSpecificityStatus": "action_specific",
                },
                {
                    "actionId": "lane_opp_1::link_fission",
                    "opportunityId": "lane_opp_1",
                    "actionType": "link_fission",
                    "readiness": "proof_ready",
                    "readinessReasons": ["仍需小流量验证"],
                    "actionSpecificityStatus": "action_specific",
                },
                {
                    "actionId": "lane_opp_2::content_script",
                    "opportunityId": "lane_opp_2",
                    "actionType": "content_script",
                    "readiness": "data_needed",
                    "readinessReasons": ["缺镜头素材和 CTA 证据"],
                    "actionSpecificityStatus": "needs_action_specific_proof",
                },
            ],
            "quality": {"overallPass": True, "issues": []},
        },
    )
    return artifact_root


def test_tp_p2_4_blueprint_prefers_action_candidate_matrix(tmp_path: Path) -> None:
    artifact_root = make_p2_action_artifacts(tmp_path)

    result = run_script(BLUEPRINT_BUILDER, "--artifact-root", str(artifact_root))
    assert result.returncode == 0, result.stdout + result.stderr
    validator = run_script(BLUEPRINT_VALIDATOR, "--artifact-root", str(artifact_root))
    assert validator.returncode == 0, validator.stdout + validator.stderr

    blueprint = load_json(artifact_root / "blueprints/execution_blueprint.json")
    assert blueprint["inputRefs"]["actionCandidateMatrixRef"].endswith(
        "opportunity/action_candidate_matrix.json"
    )
    assert blueprint["qualityEval"]["metrics"]["blueprintFromCandidateMatrixRate"] == 1.0

    scenarios = [
        scenario
        for bp in blueprint["blueprints"]
        for scenario in bp["scenarios"]
    ]
    action_ids = {
        action["actionId"]
        for action in load_json(artifact_root / "opportunity/action_candidate_matrix.json")["actions"]
    }
    assert len(scenarios) == len(action_ids)
    assert {scenario["sourceActionId"] for scenario in scenarios} == action_ids
    assert all(scenario["scenarioSource"] == "action_candidate_matrix" for scenario in scenarios)
    assert all("actionCandidatePtr" in scenario["sourceAction"] for scenario in scenarios)


def test_tp_p2_4_action_plan_handoffs_reference_actions_without_recomputing_readiness(tmp_path: Path) -> None:
    artifact_root = make_p2_action_artifacts(tmp_path)
    assert run_script(BLUEPRINT_BUILDER, "--artifact-root", str(artifact_root)).returncode == 0

    result = run_script(ACTION_PLAN_BUILDER, "--artifact-root", str(artifact_root))
    assert result.returncode == 0, result.stdout + result.stderr
    validator = run_script(ACTION_PLAN_VALIDATOR, "--artifact-root", str(artifact_root))
    assert validator.returncode == 0, validator.stdout + validator.stderr

    plan = load_json(artifact_root / "opportunity/opportunity_action_plan.json")
    assert plan["inputRefs"]["actionCandidateMatrixRef"].endswith(
        "opportunity/action_candidate_matrix.json"
    )
    assert plan["inputRefs"]["actionQualityReportRef"].endswith(
        "opportunity/action_quality_report.json"
    )
    assert plan["qualityEval"]["metrics"]["actionPlanRecomputeReadinessCount"] == 0

    handoffs = [
        handoff
        for opp in plan["opportunityHandoffs"]
        for handoff in opp["executionHandoffs"]
    ]
    assert {handoff["actionId"] for handoff in handoffs} == {
        "lane_opp_1::title_optimizer",
        "lane_opp_1::link_fission",
        "lane_opp_2::content_script",
    }
    readiness_by_action = {handoff["actionId"]: handoff["actionReadiness"] for handoff in handoffs}
    assert readiness_by_action == {
        "lane_opp_1::title_optimizer": "action_ready",
        "lane_opp_1::link_fission": "proof_ready",
        "lane_opp_2::content_script": "data_needed",
    }
    status_by_action = {handoff["actionId"]: handoff["status"] for handoff in handoffs}
    assert status_by_action["lane_opp_1::title_optimizer"] == "ready"
    assert status_by_action["lane_opp_1::link_fission"] == "ready"
    assert status_by_action["lane_opp_2::content_script"] == "blocked"
    assert all("actionCandidatePtr" in handoff["inputs"] for handoff in handoffs)
    assert all("actionQualityPtr" in handoff["inputs"] for handoff in handoffs)
