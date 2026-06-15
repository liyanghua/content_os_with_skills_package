from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
SKILL_DIR = ROOT / "skills/reasoning/action-evaluation"
BUILD_SCRIPT = SKILL_DIR / "scripts/build_action_evaluation.py"
VALIDATE_SCRIPT = SKILL_DIR / "scripts/validate_action_evaluation.py"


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


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_action_evaluation_skill_skeleton_files_exist() -> None:
    expected = [
        "SKILL.md",
        "skill_manifest.json",
        "openclaw.yaml",
        "scripts/build_action_evaluation.py",
        "scripts/validate_action_evaluation.py",
        "templates/action_evaluation_status.json",
    ]

    for rel in expected:
        assert (SKILL_DIR / rel).exists(), rel


def test_action_evaluation_manifest_declares_skeleton_contract() -> None:
    manifest = load_json(SKILL_DIR / "skill_manifest.json")

    assert manifest["skillId"] == "action-evaluation"
    assert manifest["skillGroup"] == "reasoning"
    assert manifest["stage"] == "L2.reasoning"
    assert manifest["scripts"][0]["entry"] == "scripts/build_action_evaluation.py"
    assert manifest["scripts"][1]["entry"] == "scripts/validate_action_evaluation.py"
    assert manifest["outputs"][0]["relativePath"] == "opportunity/action_evaluation_status.json"
    output_paths = {item["relativePath"] for item in manifest["outputs"]}
    assert "opportunity/action_candidate_matrix.json" in output_paths
    assert "opportunity/action_quality_report.json" in output_paths
    assert "opportunity/action_quality_report.md" in output_paths
    produces = {item["contract"] for item in manifest["produces"]}
    assert {"ActionEvaluationStatus", "ActionCandidateMatrix", "ActionQualityReport"} <= produces
    assert "OpportunityOptimizationResult" in {item["contract"] for item in manifest["consumes"]}


def test_action_evaluation_builder_and_validator_accept_skeleton_run(tmp_path: Path) -> None:
    artifact_root = tmp_path / "artifact"
    build = run_script(BUILD_SCRIPT, "--artifact-root", str(artifact_root))
    assert build.returncode == 0, build.stdout + build.stderr

    status_path = artifact_root / "opportunity/action_evaluation_status.json"
    status = load_json(status_path)
    assert status["skillName"] == "action-evaluation"
    assert status["phase"] == "TP-P2-1-skeleton"
    assert status["skeletonReady"] is True
    assert status["outputsAvailable"]["actionCandidateMatrix"] is False
    assert status["outputsAvailable"]["actionQualityReport"] is False
    assert "opportunity/action_candidate_matrix.json" in status["nextExpectedOutputs"]
    assert status["qualityEval"]["overallPass"] is True

    validate = run_script(VALIDATE_SCRIPT, "--artifact-root", str(artifact_root))
    assert validate.returncode == 0, validate.stdout + validate.stderr
    assert "overallPass=True" in validate.stdout


def test_action_evaluation_builds_action_candidate_matrix_from_p1_intents(tmp_path: Path) -> None:
    artifact_root = tmp_path / "artifact"
    write_json(
        artifact_root / "insight/opportunity_optimization_result.json",
        {
            "taskId": "artifact",
            "validatedOpportunities": [
                {
                    "opportunityId": "opp_001",
                    "opportunityIdentityKey": "identity_001",
                    "title": "自然度与购买入口机会",
                    "businessReadiness": "validated",
                    "painJob": "担心假发感，同时找不到购买入口",
                    "reverseEvidence": ["自有商品评价不足"],
                    "verifiableActionCandidates": [
                        {
                            "actionIntentId": "opp_001::main_image_spec",
                            "actionType": "main_image_spec",
                            "reasonFromOpportunity": "需要用真人前后对比降低假发感顾虑",
                            "targetObjectHint": "自有商品主图素材",
                            "requiredEvidenceRoles": ["visualProof", "purchaseBarrier", "ownCoverage", "competitorBenchmark"],
                            "expectedBusinessEffect": "降低假发感疑虑",
                            "validationMetricIntent": "首图点击率、加购率",
                            "exitCriteriaIntent": "点击和加购无改善时停止",
                            "readinessSeed": "needs_data",
                        },
                        {
                            "actionIntentId": "opp_001::link_fission",
                            "actionType": "link_fission",
                            "reasonFromOpportunity": "验证购买入口承接",
                            "targetObjectHint": "自有 SKU/链接组",
                            "requiredEvidenceRoles": ["trendProxy", "verifiedDemand", "metricEvidence"],
                            "expectedBusinessEffect": "提升链接点击和加购",
                            "validationMetricIntent": "链接点击率、加购率、成交率",
                            "exitCriteriaIntent": "分流组无差异时停止",
                            "readinessSeed": "needs_proof",
                        },
                    ],
                }
            ],
            "candidateOpportunities": [],
            "duplicateVariants": [],
            "rejectedOpportunities": [],
        },
    )
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidenceBlocks": [
                {"evidenceId": "ev_demand_1", "type": "commentEvidence", "signalRole": "verifiedDemand", "proofPower": "direct", "claim": "用户怕假发感且找链接"},
                {"evidenceId": "ev_visual_1", "type": "contentEvidence", "signalRole": "visualProof", "proofPower": "direct", "claim": "真人试戴前后对比"},
                {"evidenceId": "ev_own_1", "type": "enterpriseEvidence", "signalRole": "ownCoverage", "proofPower": "diagnostic", "claim": "自有商品可承接"},
                {"evidenceId": "ev_comp_1", "type": "shelfEvidence", "signalRole": "competitorBenchmark", "proofPower": "proxy", "claim": "竞品主图证明"},
                {"evidenceId": "ev_metric_1", "type": "metricEvidence", "signalRole": "metricEvidence", "proofPower": "diagnostic", "claim": "点击加购指标"},
                {"evidenceId": "ev_reverse_1", "type": "enterpriseEvidence", "signalRole": "reverseEvidence", "proofPower": "reverse", "claim": "自有评价不足"},
            ]
        },
    )
    write_json(
        artifact_root / "insight/normalized_fact_matrix.json",
        {
            "factRows": [
                {"factId": "fact_demand_1", "evidenceId": "ev_demand_1", "signalRole": "verifiedDemand", "proofPower": "direct", "entityType": "content", "joinKeys": {"contentId": "c1"}},
                {"factId": "fact_visual_1", "evidenceId": "ev_visual_1", "signalRole": "visualProof", "proofPower": "direct", "entityType": "content", "joinKeys": {"contentId": "c1"}},
                {"factId": "fact_own_1", "evidenceId": "ev_own_1", "signalRole": "ownCoverage", "proofPower": "diagnostic", "entityType": "goods", "joinKeys": {"goodsId": "own_1"}},
                {"factId": "fact_comp_1", "evidenceId": "ev_comp_1", "signalRole": "competitorBenchmark", "proofPower": "proxy", "entityType": "goods", "joinKeys": {"goodsId": "comp_1"}},
                {"factId": "fact_metric_1", "evidenceId": "ev_metric_1", "signalRole": "metricEvidence", "proofPower": "diagnostic", "entityType": "metric", "joinKeys": {"goodsId": "own_1"}},
                {"factId": "fact_reverse_1", "evidenceId": "ev_reverse_1", "signalRole": "reverseEvidence", "proofPower": "reverse", "entityType": "goods", "joinKeys": {"goodsId": "own_1"}},
            ]
        },
    )
    write_json(
        artifact_root / "opportunity/score_gate_result.json",
        {"rankedOpportunityCards": [{"opportunityId": "opp_001", "scoreBand": "medium"}]},
    )

    build = run_script(BUILD_SCRIPT, "--artifact-root", str(artifact_root))
    assert build.returncode == 0, build.stdout + build.stderr

    matrix = load_json(artifact_root / "opportunity/action_candidate_matrix.json")
    assert matrix["summary"]["actionCandidateCount"] == 2
    assert matrix["quality"]["actionEvidenceBundleCompleteRate"] == 1.0
    assert matrix["quality"]["readinessFinalized"] is False
    assert matrix["quality"]["overallPass"] is True
    assert matrix["lineage"]["upstream"]

    status = load_json(artifact_root / "opportunity/action_evaluation_status.json")
    assert status["phase"] == "TP-P2-3-action-quality-report"
    assert status["outputsAvailable"]["actionCandidateMatrix"] is True
    assert status["outputsAvailable"]["actionQualityReport"] is True
    status_warning_text = " ".join(status["qualityEval"]["warnings"])
    assert "skeleton only" not in status_warning_text

    actions = {item["actionType"]: item for item in matrix["actions"]}
    assert set(actions) == {"main_image_spec", "link_fission"}
    for action in actions.values():
        assert action["actionId"].startswith("opp_001::")
        assert action["opportunityId"] == "opp_001"
        assert action["sourceActionIntentRef"]
        assert action["targetObjects"]
        assert action["actionEvidenceBundle"]["opportunityEvidenceRefs"]
        assert action["actionEvidenceBundle"]["actionSpecificEvidenceRefs"]
        assert "readiness" not in action
        assert action["readinessSeed"] in {"needs_data", "needs_proof"}
        assert action["validationMetric"]["intent"]
        assert action["exitCriteria"]["intent"]

    assert actions["main_image_spec"]["actionEvidenceBundle"]["targetObjectRefs"]
    assert actions["main_image_spec"]["actionEvidenceBundle"]["benchmarkObjectRefs"]
    assert actions["main_image_spec"]["dataRequirements"]
    assert actions["link_fission"]["analysisNeeded"]

    validate = run_script(VALIDATE_SCRIPT, "--artifact-root", str(artifact_root))
    assert validate.returncode == 0, validate.stdout + validate.stderr
    assert "actionEvidenceBundleCompleteRate=1.0" in validate.stdout

    quality = load_json(artifact_root / "opportunity/action_quality_report.json")
    assert quality["phase"] == "TP-P2-3-action-quality-report"
    assert quality["metrics"]["actionReadyOpportunityRate"] == 1.0
    assert "actionSpecificityRate" in quality["metrics"]
    assert "actionEvidenceOverlapRate" in quality["metrics"]
    assert quality["metrics"]["standaloneActionLeakageCount"] == 0
    assert quality["summary"]["readinessFinalized"] is True
    assert quality["lineage"]["upstream"]
    assert {item["readiness"] for item in quality["actions"]} <= {"action_ready", "proof_ready", "data_needed", "blocked"}
    assert "Action Quality Report" in (artifact_root / "opportunity/action_quality_report.md").read_text(encoding="utf-8")


def test_action_evaluation_separates_action_specific_refs_and_object_roles(tmp_path: Path) -> None:
    artifact_root = tmp_path / "artifact"
    write_json(
        artifact_root / "insight/opportunity_optimization_result.json",
        {
            "validatedOpportunities": [
                {
                    "opportunityId": "opp_entry",
                    "opportunityIdentityKey": "entryway_scene",
                    "sourceEvidenceRefs": ["ev_demand_1"],
                    "verifiableActionCandidates": [
                        {
                            "actionIntentId": "opp_entry::title_optimizer",
                            "actionType": "title_optimizer",
                            "reasonFromOpportunity": "用户问购买入口，但标题需要证明词承接。",
                            "targetObjectHint": "自有商品标题和首屏卖点",
                            "requiredEvidenceRoles": ["verifiedDemand", "ownCoverage", "competitorBenchmark"],
                            "validationMetricIntent": "点击率、搜索进店率、加购率",
                            "exitCriteriaIntent": "同流量口径下点击或加购无改善时停止",
                        },
                        {
                            "actionIntentId": "opp_entry::content_script",
                            "actionType": "content_script",
                            "reasonFromOpportunity": "用户问购买入口，但内容需要场景脚本承接。",
                            "targetObjectHint": "XHS/DY 场景脚本和证明镜头",
                            "requiredEvidenceRoles": ["verifiedDemand", "scenarioPreference", "contentExpressionPreference"],
                            "validationMetricIntent": "完播率、互动率、链接点击率",
                            "exitCriteriaIntent": "评论和链接点击无改善时停止",
                        },
                    ],
                }
            ],
        },
    )
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidenceBlocks": [
                {"evidenceId": "ev_demand_1", "type": "commentEvidence", "signalRole": "verifiedDemand", "proofPower": "direct", "entityType": "comment", "claim": "有链接吗"},
                {"evidenceId": "ev_keyword_1", "type": "engagementEvidence", "signalRole": "trendProxy", "proofPower": "proxy", "entityType": "keyword", "claim": "入户地垫关键词有货架活动"},
                {"evidenceId": "ev_own_1", "type": "enterpriseEvidence", "signalRole": "ownCoverage", "proofPower": "context", "entityType": "product", "joinKeys": {"goodsId": "896924077268"}, "claim": "自有商品可承接"},
                {"evidenceId": "ev_comp_1", "type": "shelfEvidence", "signalRole": "competitorBenchmark", "proofPower": "proxy", "entityType": "product", "joinKeys": {"goodsId": "709649855332"}, "claim": "竞品标题突出防滑吸水"},
                {"evidenceId": "ev_gap_1", "type": "gapEvidence", "signalRole": "reverseEvidence", "proofPower": "reverse", "entityType": "gap", "joinKeys": {"proofKey": "slip_proof"}, "claim": "防滑证明存在自有与竞品表达差异"},
                {"evidenceId": "ev_scene_1", "type": "contentEvidence", "signalRole": "scenarioPreference", "proofPower": "direct", "entityType": "content", "joinKeys": {"contentId": "note_1"}, "claim": "雨雪湿鞋进门场景"},
                {"evidenceId": "ev_expr_1", "type": "contentEvidence", "signalRole": "contentExpressionPreference", "proofPower": "direct", "entityType": "content", "joinKeys": {"contentId": "note_2"}, "claim": "脚本需要展示防滑底部和吸水过程"},
            ]
        },
    )
    write_json(
        artifact_root / "insight/normalized_fact_matrix.json",
        {
            "factRows": [
                {"factId": "fact_demand_1", "evidenceId": "ev_demand_1", "signalRole": "verifiedDemand", "proofPower": "direct", "entityType": "comment", "joinKeys": {"commentId": "comment_1"}, "textTerms": "有链接吗"},
                {"factId": "fact_keyword_1", "evidenceId": "ev_keyword_1", "signalRole": "trendProxy", "proofPower": "proxy", "entityType": "keyword", "joinKeys": {"keyword": "入户地垫"}, "textTerms": "入户地垫"},
                {"factId": "fact_own_1", "evidenceId": "ev_own_1", "signalRole": "ownCoverage", "proofPower": "context", "entityType": "product", "joinKeys": {"goodsId": "896924077268"}, "textTerms": "自有入户地垫"},
                {"factId": "fact_comp_1", "evidenceId": "ev_comp_1", "signalRole": "competitorBenchmark", "proofPower": "proxy", "entityType": "product", "joinKeys": {"goodsId": "709649855332"}, "textTerms": "竞品防滑吸水标题"},
                {"factId": "fact_gap_1", "evidenceId": "ev_gap_1", "signalRole": "reverseEvidence", "proofPower": "reverse", "entityType": "gap", "joinKeys": {"proofKey": "slip_proof"}, "textTerms": "防滑证明缺口"},
                {"factId": "fact_scene_1", "evidenceId": "ev_scene_1", "signalRole": "scenarioPreference", "proofPower": "direct", "entityType": "content", "joinKeys": {"contentId": "note_1"}, "textTerms": "雨雪湿鞋进门场景"},
                {"factId": "fact_expr_1", "evidenceId": "ev_expr_1", "signalRole": "contentExpressionPreference", "proofPower": "direct", "entityType": "content", "joinKeys": {"contentId": "note_2"}, "textTerms": "防滑底部和吸水过程镜头"},
            ]
        },
    )
    write_json(artifact_root / "opportunity/score_gate_result.json", {"rankedOpportunityCards": []})

    build = run_script(BUILD_SCRIPT, "--artifact-root", str(artifact_root))
    assert build.returncode == 0, build.stdout + build.stderr

    matrix = load_json(artifact_root / "opportunity/action_candidate_matrix.json")
    actions = {item["actionType"]: item for item in matrix["actions"]}
    title = actions["title_optimizer"]
    content = actions["content_script"]

    assert "ev_demand_1" in title["actionEvidenceBundle"]["opportunityEvidenceRefs"]
    assert "ev_demand_1" not in title["actionEvidenceBundle"]["actionSpecificEvidenceRefs"]
    assert "ev_demand_1" not in content["actionEvidenceBundle"]["actionSpecificEvidenceRefs"]
    assert "ev_gap_1" in title["actionEvidenceBundle"]["actionSpecificEvidenceRefs"]
    assert "ev_scene_1" in content["actionEvidenceBundle"]["actionSpecificEvidenceRefs"]
    assert title["ownProductTargets"][0]["objectRef"] == "ev_own_1"
    assert title["benchmarkTargets"][0]["objectRef"] == "ev_comp_1"
    assert title["referenceEvidence"][0]["objectRef"] == "ev_gap_1"
    assert all(obj["objectType"] != "gap" for obj in title["targetObjects"])

    report = load_json(artifact_root / "opportunity/action_quality_report.json")
    assert report["metrics"]["actionSpecificityRate"] == 1.0
    assert report["metrics"]["actionEvidenceOverlapRate"] == 0.0
    assert not report["diagnostics"]["overlapActions"]


def test_action_quality_report_scores_readiness_and_specificity_diagnostics(tmp_path: Path) -> None:
    artifact_root = tmp_path / "artifact"
    write_json(
        artifact_root / "opportunity/action_candidate_matrix.json",
        {
            "schemaVersion": "0.1.0",
            "taskId": "artifact",
            "skillName": "action-evaluation",
            "phase": "TP-P2-2-action-candidate-matrix",
            "actions": [
                {
                    "actionId": "opp_1::link_fission",
                    "opportunityId": "opp_1",
                    "opportunityIdentityKey": "identity_1",
                    "actionType": "link_fission",
                    "sourceActionIntentRef": "opp_1::link_fission",
                    "reasonFromOpportunity": "验证购买入口承接",
                    "targetObjects": [{"objectRef": "own_sku_1", "objectType": "product"}],
                    "benchmarkObjects": [{"objectRef": "comp_1", "objectType": "product"}],
                    "actionEvidenceBundle": {
                        "opportunityEvidenceRefs": ["ev_opp_1"],
                        "actionSpecificEvidenceRefs": ["ev_link_metric"],
                        "targetObjectRefs": ["own_sku_1"],
                        "benchmarkObjectRefs": ["comp_1"],
                        "reverseEvidenceRefs": [],
                        "missingProofTasks": [],
                    },
                    "dataRequirements": ["SKU/链接列表", "点击加购成交"],
                    "analysisNeeded": ["链接分组对比"],
                    "executionBoundary": {},
                    "validationMetric": {"intent": "链接点击率、加购率"},
                    "exitCriteria": {"intent": "无点击加购差异时停止"},
                    "readinessSeed": "needs_proof",
                },
                {
                    "actionId": "opp_1::detail_page_builder",
                    "opportunityId": "opp_1",
                    "opportunityIdentityKey": "identity_1",
                    "actionType": "detail_page_builder",
                    "sourceActionIntentRef": "opp_1::detail_page_builder",
                    "reasonFromOpportunity": "验证购买入口承接",
                    "targetObjects": [{"objectRef": "own_sku_1", "objectType": "product"}],
                    "benchmarkObjects": [],
                    "actionEvidenceBundle": {
                        "opportunityEvidenceRefs": ["ev_opp_1"],
                        "actionSpecificEvidenceRefs": ["ev_opp_1", "ev_detail_gap"],
                        "targetObjectRefs": ["own_sku_1"],
                        "benchmarkObjectRefs": [],
                        "reverseEvidenceRefs": [],
                        "missingProofTasks": ["补竞品详情页 9 图拆解"],
                    },
                    "dataRequirements": ["自有详情页 9 图拆解", "竞品详情页 9 图拆解"],
                    "analysisNeeded": ["详情页证明顺序拆解"],
                    "executionBoundary": {},
                    "validationMetric": {"intent": "详情页停留、咨询、成交"},
                    "exitCriteria": {"intent": "补证后仍无转化提升时停止"},
                    "readinessSeed": "needs_data",
                },
                {
                    "actionId": "opp_2::content_script",
                    "opportunityId": "opp_2",
                    "opportunityIdentityKey": "identity_2",
                    "actionType": "content_script",
                    "sourceActionIntentRef": "opp_2::content_script",
                    "reasonFromOpportunity": "先补内容脚本框架",
                    "targetObjects": [],
                    "benchmarkObjects": [],
                    "actionEvidenceBundle": {
                        "opportunityEvidenceRefs": ["ev_opp_2"],
                        "actionSpecificEvidenceRefs": ["ev_script_comment"],
                        "targetObjectRefs": [],
                        "benchmarkObjectRefs": [],
                        "reverseEvidenceRefs": [],
                        "missingProofTasks": ["补镜头素材和 CTA 证据"],
                    },
                    "dataRequirements": ["镜头素材", "购买入口反馈"],
                    "analysisNeeded": ["用户原话和评论场景拆解"],
                    "executionBoundary": {},
                    "validationMetric": {"intent": "互动率、点击率"},
                    "exitCriteria": {"intent": "无购买入口点击时停止"},
                    "readinessSeed": "needs_data",
                },
                {
                    "actionId": "orphan::补数",
                    "opportunityId": "",
                    "opportunityIdentityKey": "",
                    "actionType": "data_collection",
                    "sourceActionIntentRef": "orphan::补数",
                    "reasonFromOpportunity": "基础补数",
                    "targetObjects": [{"objectRef": "survey", "objectType": "research"}],
                    "benchmarkObjects": [],
                    "actionEvidenceBundle": {
                        "opportunityEvidenceRefs": ["ev_orphan_context"],
                        "actionSpecificEvidenceRefs": ["ev_research"],
                        "targetObjectRefs": ["survey"],
                        "benchmarkObjectRefs": [],
                        "reverseEvidenceRefs": [],
                        "missingProofTasks": [],
                    },
                    "dataRequirements": ["补样本"],
                    "analysisNeeded": ["补数"],
                    "executionBoundary": {},
                    "validationMetric": {"intent": "样本数"},
                    "exitCriteria": {"intent": "样本不足停止"},
                    "readinessSeed": "needs_data",
                },
            ],
            "quality": {"readinessFinalized": False, "actionEvidenceBundleCompleteRate": 1.0},
        },
    )

    build = run_script(BUILD_SCRIPT, "--artifact-root", str(artifact_root))
    assert build.returncode == 0, build.stdout + build.stderr

    report = load_json(artifact_root / "opportunity/action_quality_report.json")
    actions = {item["actionId"]: item for item in report["actions"]}
    assert actions["opp_1::link_fission"]["readiness"] == "action_ready"
    assert actions["opp_1::detail_page_builder"]["readiness"] == "proof_ready"
    assert actions["opp_1::detail_page_builder"]["actionSpecificityStatus"] == "needs_action_specific_proof"
    assert actions["opp_2::content_script"]["readiness"] == "data_needed"
    assert actions["orphan::补数"]["readiness"] == "blocked"
    assert actions["orphan::补数"]["hiddenReason"] == "standalone_action"

    metrics = report["metrics"]
    assert metrics["actionReadyOpportunityRate"] == 0.5
    assert metrics["actionSpecificityRate"] == 0.6667
    assert metrics["targetObjectSpecificityRate"] == 0.6667
    assert metrics["validationMetricCoverageRate"] == 1.0
    assert metrics["missingDataExplicitRate"] == 1.0
    assert metrics["reusedRationaleRate"] == 0.3333
    assert metrics["standaloneActionLeakageCount"] == 1
    assert metrics["actionEvidenceOverlapRate"] == 0.3333

    assert report["readinessDistribution"] == {
        "action_ready": 1,
        "proof_ready": 1,
        "data_needed": 1,
        "blocked": 1,
    }
    assert report["diagnostics"]["overlapActions"][0]["actionId"] == "opp_1::detail_page_builder"
    assert report["diagnostics"]["reusedRationaleGroups"][0]["count"] == 2

    md = (artifact_root / "opportunity/action_quality_report.md").read_text(encoding="utf-8")
    assert "actionReadyOpportunityRate" in md
    assert "actionEvidenceOverlapRate" in md
    assert "opp_1::detail_page_builder" in md

    validate = run_script(VALIDATE_SCRIPT, "--artifact-root", str(artifact_root))
    assert validate.returncode == 0, validate.stdout + validate.stderr
    assert "actionReadyOpportunityRate=0.5" in validate.stdout
