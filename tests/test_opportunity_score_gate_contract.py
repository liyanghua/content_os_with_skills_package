from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

from test_opportunity_translation_and_card_contract import add_independent_opportunity_threads, make_artifact_root, with_wig_theme_taxonomy, write_json


ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills/core/opportunity-score-gate/SKILL.md"
TEMPLATE_PATH = ROOT / "skills/core/opportunity-score-gate/templates/score_gate_result.json"
BUILDER_PATH = ROOT / "skills/core/opportunity-score-gate/scripts/build_score_gate_result.py"
VALIDATOR_PATH = ROOT / "skills/core/opportunity-score-gate/scripts/validate_score_gate_result.py"
TRANSLATION_BUILDER_PATH = ROOT / "skills/reasoning/opportunity-translation/scripts/build_opportunity_directions.py"
CARD_BUILDER_PATH = ROOT / "skills/core/opportunity-card/scripts/build_opportunity_cards.py"
PYTHON = sys.executable


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare_opportunity_artifacts(tmp_path: Path, *, with_own_products: bool, with_client_policy: bool) -> Path:
    artifact_root = make_artifact_root(tmp_path, with_own_products=with_own_products, with_client_policy=with_client_policy)
    translation_builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions")
    card_builder = load_module(CARD_BUILDER_PATH, "build_opportunity_cards")
    translation_builder.build_opportunity_directions(artifact_root=artifact_root)
    card_builder.build_opportunity_cards(artifact_root=artifact_root)
    return artifact_root


def prepare_new_chain_artifacts(tmp_path: Path, *, with_own_products: bool, with_client_policy: bool) -> Path:
    from test_insight_report_skill_contract import make_insight_artifact_root

    artifact_root = make_insight_artifact_root(tmp_path)
    resolved_path = artifact_root / "strategy/resolved_parameter_pack.json"
    resolved = json.loads(resolved_path.read_text(encoding="utf-8"))
    resolved["resolvedDimensionWeights"].update(
        {
            "contentPotential": 0.12,
            "visualConsistency": 0.1,
            "competitionGap": 0.1,
            "dataQuality": 0.1,
            "executionFeasibility": 0.1,
            "ownProductFit": 0.1,
            "clientPolicyFit": 0.08,
            "enterpriseCapabilityFit": 0.06,
            "constraintRisk": 0.04,
        }
    )
    resolved["clientOverlayStatus"] = {
        "policyAvailable": with_client_policy,
        "enterpriseDataAvailable": with_own_products,
        "clientOverlayAvailable": with_client_policy or with_own_products,
    }
    resolved["enterpriseDataStatus"] = {
        "available": with_own_products,
        "status": "available" if with_own_products else "missing_or_unavailable",
    }
    if with_client_policy:
        resolved["clientOpportunityPolicy"] = {
            "policyRules": [
                {
                    "ruleId": "rule_modify",
                    "trigger": "有自有商品承接时优先改品",
                    "recommendedActionType": "modify_existing_product",
                    "sourceRefs": ["client_policy.md"],
                }
            ]
        }
    write_json(resolved_path, resolved)
    insight_builder = load_module(ROOT / "skills/core/insight-report/scripts/build_insight_report.py", "build_insight_report_new_chain")
    insight_builder.build_insight_report(artifact_root=artifact_root, strict=True)
    return artifact_root


def test_score_gate_contract_and_template_are_upgraded() -> None:
    text = SKILL_PATH.read_text(encoding="utf-8")
    for required in (
        "Input Discovery",
        "Opportunity Evaluation Matrix",
        "Generic Track",
        "Client Overlay Track",
        "Customer Score List Contract",
        "Ranking Basis Contract",
        "Score Band Contract",
        "Gate Explanation Contract",
        "HTML Display Contract",
        "Output Contract",
        "build_score_gate_result.py",
        "validate_score_gate_result.py",
    ):
        assert required in text
    template = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
    for required in (
        "inputRefs",
        "overlayStatus",
        "scoreProfile",
        "baseScores",
        "baseGateDecision",
        "clientAdjustedScores",
        "clientAdjustedGateDecision",
        "rankedOpportunityCards",
        "displayListRef",
        "scoreExplainability",
        "qualityEval",
    ):
        assert required in template


def test_score_gate_prefers_candidate_cards_and_evaluation_matrix(tmp_path: Path) -> None:
    builder = load_module(BUILDER_PATH, "build_score_gate_result_new_chain")
    artifact_root = prepare_new_chain_artifacts(tmp_path, with_own_products=True, with_client_policy=True)

    result = builder.build_score_gate_result(artifact_root=artifact_root)

    assert result["inputRefs"]["candidateOpportunityCardsRef"] == "insight/candidate_opportunity_cards.json"
    assert result["inputRefs"]["opportunityEvaluationMatrixRef"] == "insight/opportunity_evaluation_matrix.json"
    assert result["scoreProfile"]["inputMode"] == "evaluation_matrix"
    assert result["scoreProfile"]["legacyInputMode"] is False
    assert len(result["baseScores"]) == 1
    assert len(result["clientAdjustedScores"]) == 1
    assert result["baseScores"][0]["scoreReasons"][0].startswith("baseTrack uses opportunity evaluation matrix")
    assert result["rankedOpportunityCards"][0]["dimensionHighlights"][0]["reason"]
    assert "sourceDimensionFacts" in result["rankedOpportunityCards"][0]["traceRefs"]
    assert "noEnterpriseFit" not in result["baseGateDecision"]["triggeredGates"]
    assert result["qualityEval"]["overallPass"] is True

    list_doc = json.loads((artifact_root / "opportunity/opportunity_score_list.json").read_text(encoding="utf-8"))
    assert list_doc["scoreProfile"]["inputMode"] == "evaluation_matrix"
    html = (artifact_root / "opportunity/opportunity_score_list.html").read_text(encoding="utf-8")
    for expected in ("机会评分列表", "为什么排在这里", "关键维度", "需要补什么证据", "推荐动作"):
        assert expected in html
    for forbidden in ("weightedScore", "supportingEvidenceIds", "sourceSignalId", "竞品天空树"):
        assert forbidden not in html


def test_score_gate_degrades_to_optimizer_gap_result_when_legacy_resolved_pack_missing(tmp_path: Path) -> None:
    builder = load_module(BUILDER_PATH, "build_score_gate_result_optimizer_gap")
    artifact_root = tmp_path / "entryway_gap"
    write_json(
        artifact_root / "insight/opportunity_optimization_result.json",
        {
            "taskId": artifact_root.name,
            "skillName": "opportunity-vector-optimizer",
            "validatedOpportunities": [],
            "candidateOpportunities": [
                {
                    "opportunityId": "lane_opportunity_anti_slip_safety",
                    "title": "防滑安全需求：待补用户原话证据",
                    "businessReadiness": "candidate_needs_proof",
                    "optimizationScore": 0.33,
                    "reason": "仅有代理信号，不能证明已验证需求",
                    "missingProofTasks": [{"title": "补用户原话需求证据"}],
                    "reverseEvidence": ["缺用户原话需求证据"],
                    "verifiableActionCandidates": [],
                }
            ],
            "metrics": {"opportunityCount": 1, "validatedOpportunityCount": 0},
            "quality": {"overallPass": False, "issues": ["no validated opportunity after optimization"]},
        },
    )
    write_json(artifact_root / "insight/candidate_opportunity_cards.json", {"candidateOpportunityCards": []})
    write_json(artifact_root / "insight/opportunity_evaluation_matrix.json", {"evaluations": []})

    result = builder.build_score_gate_result(artifact_root=artifact_root)

    assert result["scoreProfile"]["inputMode"] == "optimizer_gap"
    assert result["qualityEval"]["overallPass"] is False
    assert result["qualityEval"]["issues"] == ["no validated opportunity after optimization"]
    assert result["rankedOpportunityCards"] == []
    assert result["inputRefs"]["opportunityOptimizationResultRef"] == "insight/opportunity_optimization_result.json"
    assert (artifact_root / "opportunity/score_gate_result.json").exists()
    assert (artifact_root / "opportunity/opportunity_score_list.json").exists()


def test_score_gate_ranks_optimizer_validated_opportunities_without_legacy_resolved_pack(tmp_path: Path) -> None:
    builder = load_module(BUILDER_PATH, "build_score_gate_result_optimizer_validated")
    artifact_root = tmp_path / "entryway_validated"
    write_json(
        artifact_root / "insight/opportunity_optimization_result.json",
        {
            "taskId": artifact_root.name,
            "skillName": "opportunity-vector-optimizer",
            "validatedOpportunities": [
                {
                    "opportunityId": "lane_opportunity_purchase_entry",
                    "title": "入户地垫购买入口承接机会",
                    "opportunityThemeDescription": "入户地垫：规格/颜色/购买入口承接验证",
                    "businessReadiness": "validated",
                    "status": "validated",
                    "optimizationScore": 0.72,
                    "reason": "用户评论直接询问规格、颜色和链接，已形成可验证购买入口需求。",
                    "missingProofTasks": [{"title": "补 SKU 点击/加购/成交数据"}],
                    "reverseEvidence": ["仍缺自有链接转化数据"],
                    "verifiableActionCandidates": [
                        {
                            "actionType": "link_fission",
                            "expectedBusinessEffect": "验证不同购买入口承接效率",
                        }
                    ],
                }
            ],
            "candidateOpportunities": [],
            "metrics": {"opportunityCount": 1, "validatedOpportunityCount": 1},
            "quality": {"overallPass": True, "issues": []},
        },
    )
    write_json(artifact_root / "insight/candidate_opportunity_cards.json", {"candidateOpportunityCards": []})
    write_json(artifact_root / "insight/opportunity_evaluation_matrix.json", {"evaluations": []})

    result = builder.build_score_gate_result(artifact_root=artifact_root)

    assert result["scoreProfile"]["inputMode"] == "optimizer_validated"
    assert result["qualityEval"]["overallPass"] is True
    assert result["rankedOpportunityCards"]
    ranked = result["rankedOpportunityCards"][0]
    assert ranked["opportunityId"] == "lane_opportunity_purchase_entry"
    assert ranked["scoreBand"] in {"high", "medium", "low"}
    assert ranked["traceRefs"]["opportunityOptimizationResultRef"] == "insight/opportunity_optimization_result.json"
    assert result["inputRefs"]["opportunityOptimizationResultRef"] == "insight/opportunity_optimization_result.json"
    assert (artifact_root / "opportunity/score_gate_result.json").exists()
    assert (artifact_root / "opportunity/opportunity_score_list.json").exists()


def test_score_gate_uses_evaluation_gate_facts_not_card_text(tmp_path: Path) -> None:
    builder = load_module(BUILDER_PATH, "build_score_gate_result_gate_facts")
    artifact_root = prepare_new_chain_artifacts(tmp_path, with_own_products=False, with_client_policy=False)
    cards_path = artifact_root / "insight/candidate_opportunity_cards.json"
    cards = json.loads(cards_path.read_text(encoding="utf-8"))
    cards["candidateOpportunityCards"][0]["businessMeaning"] = "这里出现缺少、待补、仍需等词，但矩阵没有触发 gate。"
    write_json(cards_path, cards)
    matrix_path = artifact_root / "insight/opportunity_evaluation_matrix.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    matrix["opportunityEvaluations"][0]["candidateTriggeredGateFacts"] = []
    write_json(matrix_path, matrix)

    result = builder.build_score_gate_result(artifact_root=artifact_root)

    assert result["baseGateDecision"]["triggeredGates"] == []
    assert result["rankedOpportunityCards"][0]["triggeredGates"] == []


def test_score_gate_keeps_base_decision_when_client_overlay_missing(tmp_path: Path) -> None:
    builder = load_module(BUILDER_PATH, "build_score_gate_result")
    artifact_root = prepare_opportunity_artifacts(tmp_path, with_own_products=False, with_client_policy=False)

    result = builder.build_score_gate_result(artifact_root=artifact_root)

    assert result["overlayStatus"]["policyAvailable"] is False
    assert result["overlayStatus"]["enterpriseDataAvailable"] is False
    assert result["baseGateDecision"]["decision"] in {"evaluate", "observe", "initiate"}
    assert result["clientAdjustedGateDecision"] is None
    assert result["baseScores"][0]["weightedScore"] > 0
    assert "noEnterpriseFit" not in result["baseGateDecision"]["triggeredGates"]
    assert result["scoreProfile"]["defaultRankingBasis"] == "base"
    assert result["displayListRef"] == "opportunity/opportunity_score_list.html"
    assert result["qualityEval"]["overallPass"] is True


def test_score_gate_uses_client_overlay_only_for_client_adjusted_decision(tmp_path: Path) -> None:
    builder = load_module(BUILDER_PATH, "build_score_gate_result")
    artifact_root = prepare_opportunity_artifacts(tmp_path, with_own_products=True, with_client_policy=True)

    result = builder.build_score_gate_result(artifact_root=artifact_root)

    assert result["overlayStatus"]["policyAvailable"] is True
    assert result["overlayStatus"]["enterpriseDataAvailable"] is True
    assert result["baseGateDecision"]["decision"] in {"evaluate", "observe", "initiate"}
    assert result["clientAdjustedGateDecision"] is not None
    assert result["clientAdjustedGateDecision"]["recommendedPath"] in {"modify_existing_product", "new_product_validation", "content_validation", "link_fission_test", "observe"}
    assert "clientPolicy" in result["clientAdjustedGateDecision"]["decisionReasons"][0]
    assert result["clientAdjustedScores"]
    assert result["rankedOpportunityCards"]
    assert result["scoreProfile"]["defaultRankingBasis"] == "client_adjusted"
    assert result["rankedOpportunityCards"][0]["defaultRankingBasis"] == "client_adjusted"
    assert result["rankedOpportunityCards"][0]["scoreBand"] in {"high", "medium", "low", "blocked"}
    assert result["rankedOpportunityCards"][0]["recommendationLabel"]
    assert result["rankedOpportunityCards"][0]["dimensionHighlights"]
    assert result["rankedOpportunityCards"][0]["clientPolicyHits"]
    assert (artifact_root / "opportunity/opportunity_score_list.json").exists()
    assert (artifact_root / "opportunity/opportunity_score_list.html").exists()
    assert (artifact_root / "opportunity/opportunity_score_report.md").exists()
    html = (artifact_root / "opportunity/opportunity_score_list.html").read_text(encoding="utf-8")
    for expected in ("机会评分列表", "客户适配排序", "为什么排在这里", "需要补什么证据", "推荐动作"):
        assert expected in html
    for forbidden in ("supportingEvidenceIds", "sourceSignalId", "weightedScore", "竞品天空树"):
        assert forbidden not in html

    validator = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0
    assert "overallPass=True" in validator.stdout


def test_score_gate_scores_all_cards_and_sorts_by_client_adjusted_score(tmp_path: Path) -> None:
    builder = load_module(BUILDER_PATH, "build_score_gate_result")
    artifact_root = prepare_opportunity_artifacts(tmp_path, with_own_products=True, with_client_policy=True)
    cards_path = artifact_root / "opportunity/opportunity_cards.json"
    cards_doc = json.loads(cards_path.read_text(encoding="utf-8"))
    base_card = cards_doc["opportunityCards"][0]
    cards_doc["opportunityCards"] = []
    for index, title in enumerate(("高颅顶遮白发方向", "视觉内容验证方向", "货架修复方向"), start=1):
        card = json.loads(json.dumps(base_card, ensure_ascii=False))
        card["opportunityId"] = f"opportunity_{index:03d}"
        card["title"] = title
        card["genericOpportunityJudgement"]["what"] = title
        card["opportunityJudgement"]["what"] = title
        if index == 2:
            card["traceRefs"]["sourceEvidenceRefs"] = card["traceRefs"]["sourceEvidenceRefs"][:2]
            card["ownProductOptimization"]["actions"] = []
        if index == 3:
            card["traceRefs"]["sourceEvidenceRefs"] = card["traceRefs"]["sourceEvidenceRefs"][:1]
            card["ownProductOptimization"]["actions"] = []
            card["contentMarketingValidation"]["actions"] = []
        cards_doc["opportunityCards"].append(card)
    write_json(cards_path, cards_doc)

    result = builder.build_score_gate_result(artifact_root=artifact_root)

    assert len(result["baseScores"]) == 3
    assert len(result["clientAdjustedScores"]) == 3
    assert len(result["rankedOpportunityCards"]) == 3
    assert [item["rank"] for item in result["rankedOpportunityCards"]] == [1, 2, 3]
    ranked_scores = [item["clientAdjustedScoreTrace"]["weightedScore"] for item in result["rankedOpportunityCards"]]
    assert ranked_scores == sorted(ranked_scores, reverse=True)
    assert result["rankedOpportunityCards"][0]["opportunityId"] == "opportunity_001"
    list_doc = json.loads((artifact_root / "opportunity/opportunity_score_list.json").read_text(encoding="utf-8"))
    assert len(list_doc["items"]) == 3
    assert list_doc["scoreProfile"]["defaultRankingBasis"] == "client_adjusted"


def test_score_gate_scores_theme_cards_generated_from_insight_threads(tmp_path: Path) -> None:
    score_builder = load_module(BUILDER_PATH, "build_score_gate_result_theme_cards")
    translation_builder = load_module(TRANSLATION_BUILDER_PATH, "build_opportunity_directions_theme_cards")
    card_builder = load_module(CARD_BUILDER_PATH, "build_opportunity_cards_theme_cards")
    artifact_root = make_artifact_root(tmp_path, with_own_products=True, with_client_policy=True)
    with_wig_theme_taxonomy(artifact_root)
    add_independent_opportunity_threads(artifact_root)
    translation_builder.build_opportunity_directions(artifact_root=artifact_root)
    cards = card_builder.build_opportunity_cards(artifact_root=artifact_root)

    result = score_builder.build_score_gate_result(artifact_root=artifact_root)

    assert len(cards["opportunityCards"]) == 3
    assert len(result["rankedOpportunityCards"]) == 3
    assert {item["opportunityId"] for item in result["rankedOpportunityCards"]} == {
        "opportunity_001",
        "opportunity_002",
        "opportunity_003",
    }
    html = (artifact_root / "opportunity/opportunity_score_list.html").read_text(encoding="utf-8")
    assert "推荐动作路径" in html


def test_score_gate_validator_rejects_no_enterprise_fit_in_base_gate(tmp_path: Path) -> None:
    builder = load_module(BUILDER_PATH, "build_score_gate_result")
    artifact_root = prepare_opportunity_artifacts(tmp_path, with_own_products=False, with_client_policy=False)
    builder.build_score_gate_result(artifact_root=artifact_root)
    path = artifact_root / "opportunity/score_gate_result.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["baseGateDecision"]["triggeredGates"].append("noEnterpriseFit")
    write_json(path, data)

    validator = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert validator.returncode != 0
    assert "noEnterpriseFit must not affect baseGateDecision" in validator.stdout
