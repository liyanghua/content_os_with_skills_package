from __future__ import annotations

import json
from pathlib import Path

from skills.shared.eval.scripts.build_run_eval_report import build_report


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_l2_report_exposes_lane_first_identity_metrics(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    vectors = [
        {
            "opportunityId": "lane_opportunity_purchase_entry",
            "opportunityIdentityKey": "identity:purchase_entry",
            "proxyOnly": False,
            "dimensions": {
                "ownCoverage": {"value": {}},
                "keywordDemand": {"score": 0.3},
                "demandCluster": {"score": 0.8},
                "reverseEvidence": {"value": []},
            },
        },
        {
            "opportunityId": "lane_opportunity_price_barrier",
            "opportunityIdentityKey": "identity:price_barrier",
            "proxyOnly": False,
            "dimensions": {
                "ownCoverage": {"value": {}},
                "keywordDemand": {"score": 0.3},
                "demandCluster": {"score": 0.8},
                "reverseEvidence": {"value": []},
            },
        },
    ]
    write_json(
        root / "insight/opportunity_vector_matrix.json",
        {
            "quality": {
                "legacyCardDerivedCandidateRate": 0.25,
                "laneSpaceDiscoveryCandidateCount": 2,
                "laneCandidateCount": 3,
            },
            "opportunityVectors": vectors,
        },
    )
    write_json(
        root / "insight/opportunity_optimization_result.json",
        {
            "metrics": {
                "visibleOpportunityCount": 2,
                "validatedOpportunityCount": 2,
                "candidateOpportunityCount": 1,
                "duplicateVariantCount": 1,
                "rejectedOpportunityCount": 0,
                "duplicateOpportunityRate": 0.3333,
                "duplicateByLaneOverlapRate": 0.3333,
                "validDistinctOpportunityCount": 2,
                "distinctOpportunityRate": 0.6667,
                "qualifiedOpportunityRate": 0.6667,
                "legacyCardDerivedCandidateRate": 0.25,
                "laneSpaceDiscoveryCandidateCount": 2,
                "distinctOpportunityIdentityCount": 3,
                "validatedOpportunityWithCandidateRate": 1.0,
                "ownCoverageFalseOpportunityCount": 0,
                "proxyOnlyCandidateCount": 0,
            },
            "validatedOpportunities": [],
            "duplicateVariants": [],
        },
    )

    report = build_report(root, "tp_p1_5_fixture")
    opportunity_quality = report.L2.opportunityQuality

    assert opportunity_quality.candidateOpportunityCount == 1
    assert opportunity_quality.validDistinctOpportunityCount == 2
    assert opportunity_quality.distinctOpportunityRate == 0.6667
    assert opportunity_quality.qualifiedOpportunityRate == 0.6667
    assert opportunity_quality.legacyCardDerivedCandidateRate == 0.25
    assert opportunity_quality.laneSpaceDiscoveryCandidateCount == 2
    assert opportunity_quality.distinctOpportunityIdentityCount == 3
    assert opportunity_quality.validatedOpportunityWithCandidateRate == 1.0


def test_l2_report_exposes_action_executability_when_action_quality_exists(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    write_json(
        root / "opportunity/action_quality_report.json",
        {
            "summary": {"actionCandidateCount": 4, "visibleActionCardCount": 4},
            "metrics": {
                "actionReadyOpportunityRate": 0.5,
                "actionSpecificityRate": 0.75,
                "targetObjectSpecificityRate": 1.0,
                "validationMetricCoverageRate": 0.8,
                "missingDataExplicitRate": 1.0,
                "reusedRationaleRate": 0.25,
                "standaloneActionLeakageCount": 0,
                "actionEvidenceOverlapRate": 0.1,
            },
            "readinessDistribution": {
                "action_ready": 1,
                "proof_ready": 1,
                "data_needed": 1,
                "blocked": 1,
            },
        },
    )

    report = build_report(root, "tp_p2_6_fixture")
    action_executability = report.L2.actionExecutability

    assert action_executability.available is True
    assert action_executability.actionCandidateCount == 4
    assert action_executability.visibleActionCardCount == 4
    assert action_executability.actionReadyOpportunityRate == 0.5
    assert action_executability.actionSpecificityRate == 0.75
    assert action_executability.targetObjectSpecificityRate == 1.0
    assert action_executability.validationMetricCoverageRate == 0.8
    assert action_executability.missingDataExplicitRate == 1.0
    assert action_executability.reusedRationaleRate == 0.25
    assert action_executability.standaloneActionLeakageCount == 0
    assert action_executability.actionEvidenceOverlapRate == 0.1
    assert action_executability.readinessDistribution["blocked"] == 1


def test_l2_action_executability_is_not_available_when_action_quality_missing(tmp_path: Path) -> None:
    report = build_report(tmp_path / "artifact", "tp_p2_6_missing_fixture")

    action_executability = report.L2.actionExecutability
    assert action_executability.available is False
    assert action_executability.actionReadyOpportunityRate is None
    assert action_executability.standaloneActionLeakageCount is None


def test_l2_brief_quality_reads_e2e_business_brief_json_action_cards(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    write_json(
        root / "opportunity/business_brief.json",
        {
            "briefMode": "e2e_direct_p1_p2",
            "oneLineConclusions": [
                {
                    "painStatement": "雨雪湿鞋进门后需要吸水防滑证明。",
                    "opportunityFramework": [{"label": "需求证据", "value": "评论原话"}],
                }
            ],
            "actionCards": [
                {
                    "actionId": "a1",
                    "actionReadiness": "action_ready",
                    "executionBoundary": "小样验证",
                    "dataRequirements": ["SKU/链接列表"],
                    "targetProducts": [{"goodsId": "896924077268"}],
                    "benchmarkProducts": [{"goodsId": "709649855332"}],
                },
                {
                    "actionId": "a2",
                    "actionSpecificityStatus": "action_specific",
                    "executionBoundary": "同流量测试",
                    "dataRequirements": ["标题点击数据"],
                    "targetProducts": [{"goodsId": "896924077268"}],
                },
                {
                    "actionId": "a3",
                    "readinessLabel": "可立即行动",
                    "executionBoundary": "内容小样",
                    "dataRequirements": ["评论和链接点击"],
                    "contentAssetTargets": [{"goodsId": "note_1"}],
                    "referenceEvidence": [{"evidenceRef": "ev_gap_1"}],
                },
            ],
            "materialTodos": [{"title": "证明材料"}],
        },
    )
    (root / "opportunity/business_brief.html").parent.mkdir(parents=True, exist_ok=True)
    (root / "opportunity/business_brief.html").write_text(
        "<html><body><h1>商业洞察简报</h1><p>没有 action-card class</p></body></html>",
        encoding="utf-8",
    )

    report = build_report(root, "e2e_brief_fixture")
    brief = report.L2.briefQuality

    assert brief.available is True
    assert brief.hasConclusionCard is True
    assert brief.hasPainStatement is True
    assert brief.hasOpportunityFramework is True
    assert brief.actionCardCount == 3
    assert brief.allActionsHaveStatus == 1.0
    assert brief.allActionsHaveExecBoundary == 1.0
    assert brief.allActionsHaveDataRequirements == 1.0
    assert brief.productCardCount == 4
    assert brief.materialCardCount == 1


def test_l0_uses_e2e_required_artifact_set_when_standard_gate_and_action_quality_exist(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    for rel in [
        "evidence/evidence_pack.json",
        "insight/normalized_fact_matrix.json",
        "insight/insight_findings.json",
        "strategy/emergent_lane_candidates.json",
        "strategy/scene_candidate_matrix.json",
        "insight/opportunity_optimization_result.json",
        "opportunity/opportunity_standard_gate.json",
        "opportunity/action_candidate_matrix.json",
        "opportunity/action_quality_report.json",
        "opportunity/business_brief.json",
    ]:
        payload = {"lineage": {"upstream": [{"path": "collection/raw.json", "sha256": ""}]}}
        if rel == "opportunity/action_quality_report.json":
            payload["quality"] = {"overallPass": True, "issues": []}
        if rel == "opportunity/opportunity_standard_gate.json":
            payload["quality"] = {
                "oldCategoryOpportunityLeakageCount": 0,
                "proxyOnlyOpportunityViolationCount": 0,
                "dataGaps": [],
            }
        if rel == "opportunity/business_brief.json":
            payload["briefMode"] = "e2e_direct_p1_p2"
            payload["actionCards"] = [{"actionId": "a1"}]
        write_json(root / rel, payload)
    write_json(root / "collection/raw.json", {"ok": True})

    report = build_report(root, "e2e_l0_fixture")

    assert report.L0.artifactCoverageRate == 1.0
    assert report.L0.qualityEvalOverallPassRate == 1.0
    assert set(report.L0.artifactPresence) == {
        "evidence_pack",
        "normalized_fact_matrix",
        "insight_findings",
        "emergent_lane_candidates",
        "scene_candidate_matrix",
        "opportunity_optimization_result",
        "opportunity_standard_gate",
        "action_candidate_matrix",
        "action_quality_report",
        "business_brief",
    }
