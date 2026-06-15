from __future__ import annotations

import json
from pathlib import Path

from skills.shared.eval.scripts.build_goal_70_action_audit import build_audit, write_audit_outputs


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def action_card(action_id: str, action_type: str) -> dict:
    return {
        "actionId": action_id,
        "actionType": action_type,
        "title": f"{action_type} action",
        "actionReadiness": "action_ready",
        "actionSpecificityStatus": "action_specific",
        "actionRationale": f"{action_type} uses its own action-specific proof, not the opportunity summary.",
        "targetScopeLabel": "自有 SKU 896924077268 的标题/链接/内容表达",
        "targetProducts": [{"goodsId": "896924077268", "title": "入户地垫 SKU"}],
        "benchmarkProducts": [{"goodsId": "709649855332", "title": "竞品标杆"}],
        "validationMetric": "点击率、加购率、成交率",
        "exitCriteria": "同流量口径下无改善则停止",
        "sections": [
            {
                "title": "行动依据",
                "rows": [
                    {
                        "label": "动作专属原因",
                        "value": f"{action_type} 的依据来自动作对象和竞品差异。",
                    }
                ],
            }
        ],
    }


def test_goal_audit_passes_when_formal_opportunity_and_three_specific_actions_exist(
    tmp_path: Path,
) -> None:
    root = tmp_path / "artifact"
    write_json(
        root / "opportunity/opportunity_standard_gate.json",
        {
            "opportunityGateEntries": [
                {
                    "opportunityId": "opportunity_gate_001",
                    "gateStatus": "formal_opportunity",
                    "formalOpportunityEligible": True,
                    "canonicalScore": 76,
                    "gateFactors": {
                        "verifiedDemand": {"status": "pass"},
                        "trendGrowthSignal": {"status": "pass"},
                        "supplyCarryGap": {"status": "pass"},
                        "ownFeasibility": {"status": "pass"},
                        "verifiableAction": {"status": "pass"},
                    },
                }
            ],
            "quality": {"oldCategoryOpportunityLeakageCount": 0},
        },
    )
    write_json(
        root / "opportunity/action_quality_report.json",
        {
            "summary": {"visibleActionCardCount": 3, "actionCandidateCount": 3},
            "metrics": {
                "actionSpecificityRate": 1.0,
                "actionEvidenceOverlapRate": 0.0,
                "targetObjectSpecificityRate": 1.0,
                "validationMetricCoverageRate": 1.0,
            },
            "actions": [
                {"actionId": "a1", "actionSpecificityStatus": "action_specific"},
                {"actionId": "a2", "actionSpecificityStatus": "action_specific"},
                {"actionId": "a3", "actionSpecificityStatus": "action_specific"},
            ],
        },
    )
    write_json(
        root / "opportunity/business_brief.json",
        {
            "opportunityGroups": [
                {
                    "opportunityId": "opportunity_gate_001",
                    "visibleInBusinessBrief": True,
                    "score": 76,
                }
            ],
            "actionCards": [
                action_card("a1", "link_fission"),
                action_card("a2", "title_optimizer"),
                action_card("a3", "content_script"),
            ],
        },
    )
    (root / "opportunity/business_brief.html").write_text(
        "<html><body>入户地垫正式机会</body></html>",
        encoding="utf-8",
    )

    audit = build_audit(root)

    assert audit["status"] == "passed"
    assert audit["metrics"]["formalOpportunityCount"]["actual"] == 1
    assert audit["metrics"]["maxFormalOpportunityScore"]["actual"] == 76
    assert audit["metrics"]["visibleActionCardsWithSpecificCauseAnalysis"]["actual"] == 3
    assert audit["metrics"]["oldCategoryTermLeakageCount"]["actual"] == 0


def test_goal_audit_counts_e2e_validated_opportunities_as_visible_business_brief_items(
    tmp_path: Path,
) -> None:
    root = tmp_path / "artifact"
    write_json(
        root / "opportunity/opportunity_standard_gate.json",
        {
            "opportunityGateEntries": [
                {
                    "opportunityId": "opportunity_gate_001",
                    "formalOpportunityEligible": True,
                    "canonicalScore": 100,
                }
            ],
            "quality": {"oldCategoryOpportunityLeakageCount": 0},
        },
    )
    write_json(
        root / "opportunity/action_quality_report.json",
        {
            "summary": {"visibleActionCardCount": 3},
            "metrics": {
                "actionSpecificityRate": 1.0,
                "actionEvidenceOverlapRate": 0.0,
                "targetObjectSpecificityRate": 1.0,
                "validationMetricCoverageRate": 1.0,
            },
        },
    )
    write_json(
        root / "opportunity/business_brief.json",
        {
            "opportunityGroups": {
                "validatedOpportunities": [
                    {
                        "opportunityId": "opportunity_gate_001",
                        "businessReadiness": "formal_opportunity",
                        "visibleInBusinessBrief": True,
                        "canonicalScore": 100,
                    }
                ],
                "candidateOpportunities": [],
            },
            "actionCards": [
                action_card("a1", "link_fission"),
                action_card("a2", "title_optimizer"),
                action_card("a3", "content_script"),
            ],
        },
    )
    (root / "opportunity/business_brief.html").write_text(
        "<html><body>入户地垫正式机会</body></html>",
        encoding="utf-8",
    )

    audit = build_audit(root)

    assert audit["metrics"]["businessBriefVisibleOpportunityCount"]["actual"] == 1
    assert audit["metrics"]["businessBriefVisibleOpportunityCount"]["status"] == "passed"


def test_goal_audit_flags_missing_formal_opportunity_action_gaps_and_leakage(
    tmp_path: Path,
) -> None:
    root = tmp_path / "artifact"
    write_json(
        root / "opportunity/opportunity_standard_gate.json",
        {
            "opportunityGateEntries": [
                {
                    "opportunityId": "opportunity_gate_001",
                    "gateStatus": "data_needed",
                    "canonicalScore": 36,
                }
            ],
            "quality": {"oldCategoryOpportunityLeakageCount": 0},
        },
    )
    write_json(
        root / "opportunity/action_quality_report.json",
        {
            "summary": {"visibleActionCardCount": 3, "actionCandidateCount": 3},
            "metrics": {
                "actionSpecificityRate": 0.3333,
                "actionEvidenceOverlapRate": 0.6667,
                "targetObjectSpecificityRate": 1.0,
                "validationMetricCoverageRate": 1.0,
            },
        },
    )
    write_json(
        root / "opportunity/business_brief.json",
        {
            "opportunityGroups": [],
            "actionCards": [
                action_card("a1", "link_fission"),
                {**action_card("a2", "title_optimizer"), "actionSpecificityStatus": "needs_action_specific_proof"},
                {**action_card("a3", "content_script"), "actionRationale": ""},
            ],
        },
    )
    (root / "opportunity/business_brief.html").write_text(
        "<html><body>入户地垫里不应该出现假发和高颅顶。</body></html>",
        encoding="utf-8",
    )

    audit = build_audit(root)

    assert audit["status"] == "failed"
    assert audit["metrics"]["formalOpportunityCount"]["actual"] == 0
    assert audit["metrics"]["maxFormalOpportunityScore"]["actual"] == 0
    assert audit["metrics"]["visibleActionCardsWithSpecificCauseAnalysis"]["actual"] == 1
    assert audit["metrics"]["actionSpecificityRate"]["actual"] == 0.3333
    assert audit["metrics"]["actionEvidenceOverlapRate"]["actual"] == 0.6667
    assert audit["metrics"]["oldCategoryTermLeakageCount"]["actual"] >= 2
    assert "formalOpportunityCount below target" in audit["gaps"]
    assert "visibleActionCardsWithSpecificCauseAnalysis below target" in audit["gaps"]
    assert "oldCategoryTermLeakageCount above target" in audit["gaps"]


def test_goal_audit_writes_json_and_markdown_outputs(tmp_path: Path) -> None:
    root = tmp_path / "artifact"
    write_json(root / "opportunity/opportunity_standard_gate.json", {"opportunityGateEntries": []})
    write_json(root / "opportunity/action_quality_report.json", {"summary": {}, "metrics": {}})
    write_json(root / "opportunity/business_brief.json", {"opportunityGroups": [], "actionCards": []})

    audit = build_audit(root)
    outputs = write_audit_outputs(root, audit)

    assert outputs["json"].exists()
    assert outputs["markdown"].exists()
    assert json.loads(outputs["json"].read_text(encoding="utf-8"))["status"] == "failed"
    assert "Goal 70 Action Audit" in outputs["markdown"].read_text(encoding="utf-8")
