from __future__ import annotations

import importlib.util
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
TITLE_BUILDER = ROOT / "skills/execution/title-optimizer/scripts/build_title_optimizer_brief.py"
TITLE_VALIDATOR = ROOT / "skills/execution/title-optimizer/scripts/validate_title_optimizer_brief.py"
EXPRESSION_BUILDER = ROOT / "skills/core/opportunity-expression/scripts/build_opportunity_expression.py"
EXPRESSION_VALIDATOR = ROOT / "skills/core/opportunity-expression/scripts/validate_opportunity_expression.py"


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_script(script: Path, *args: str, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(PYTHON), "-B", str(script), *args],
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
    )


def make_post_score_artifacts(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "opportunity/score_gate_result.json",
        {
            "taskId": "task_1",
            "rankedOpportunityCards": [
                {
                    "opportunityId": "opportunity_001",
                    "scoreBand": "high",
                    "recommendedPath": "modify_existing_product",
                    "baseScoreTrace": {"decision": "evaluate"},
                    "clientAdjustedScoreTrace": {"decision": "evaluate"},
                },
                {
                    "opportunityId": "opportunity_002",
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
        {
            "taskId": "task_1",
            "candidateOpportunityCards": [
                {
                    "opportunityId": "opportunity_001",
                    "title": "Opportunity One",
                    "oneLineOpportunity": "Opportunity One",
                    "keyTerms": ["term-a"],
                    "crossStagePatterns": ["full_chain_thread", "demand_shelf_fit"],
                    "sourceEvidenceRefs": ["ev_d1", "ev_v1", "ev_s1"],
                    "evidenceChain": {
                        "demand": {"signalIds": ["ds_001"], "evidenceIds": ["ev_d1"]},
                        "visual": {"signalIds": ["vp_001"], "evidenceIds": ["ev_v1"]},
                        "shelf": {"signalIds": ["sf_001"], "evidenceIds": ["ev_s1"]},
                    },
                    "validationNeeds": ["confirm proof asset"],
                },
                {
                    "opportunityId": "opportunity_002",
                    "title": "Opportunity Two",
                    "oneLineOpportunity": "Opportunity Two",
                    "keyTerms": ["term-b"],
                    "crossStagePatterns": ["demand_visual_alignment"],
                    "sourceEvidenceRefs": ["ev_d2", "ev_v2"],
                    "evidenceChain": {
                        "demand": {"signalIds": ["ds_002"], "evidenceIds": ["ev_d2"]},
                        "visual": {"signalIds": ["vp_002"], "evidenceIds": ["ev_v2"]},
                        "shelf": {"signalIds": ["sf_002"], "evidenceIds": ["ev_s2"]},
                    },
                    "validationNeeds": ["content smoke"],
                },
            ],
        },
    )
    write_json(
        artifact_root / "reasoning/demand_signals.json",
        {
            "demandSignals": [
                {
                    "signalId": "ds_001",
                    "desiredOutcome": "outcome one",
                    "painOrJob": "pain one",
                    "topFear": "fear one",
                    "scenario": "scene one",
                    "supportingEvidenceIds": ["ev_d1"],
                },
                {
                    "signalId": "ds_002",
                    "desiredOutcome": "outcome two",
                    "painOrJob": "pain two",
                    "topFear": "fear two",
                    "scenario": "scene two",
                    "supportingEvidenceIds": ["ev_d2"],
                },
            ]
        },
    )
    write_json(
        artifact_root / "reasoning/visual_hypotheses.json",
        {
            "visualPromises": [
                {
                    "promiseId": "vp_001",
                    "proofPattern": "before-after try-on demonstration",
                    "visualElements": ["proof one"],
                    "missingEvidence": ["missing proof one"],
                    "supportingEvidenceIds": ["ev_v1"],
                },
                {
                    "promiseId": "vp_002",
                    "proofPattern": "real-use scene demonstration",
                    "visualElements": ["proof two"],
                    "missingEvidence": [],
                    "supportingEvidenceIds": ["ev_v2"],
                },
            ]
        },
    )
    write_json(
        artifact_root / "reasoning/shelf_fit_report.json",
        {
            "shelfFitSignals": [
                {
                    "signalId": "sf_001",
                    "ownShelfFit": "medium",
                    "priceBandFit": "strong",
                    "competitorPattern": "pattern one",
                    "supportingEvidenceIds": ["ev_s1"],
                },
                {
                    "signalId": "sf_002",
                    "ownShelfFit": "weak",
                    "priceBandFit": "weak",
                    "competitorPattern": "pattern two",
                    "supportingEvidenceIds": ["ev_s2"],
                },
            ]
        },
    )
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {
            "categoryRefs": ["test_category"],
            "visualExpressionPolicy": {
                "shelfSide": {"heroImage": {"mustShow": ["shot_size_reference"]}},
                "contentSide": {
                    "script": {
                        "hookPattern": "hook_pain_resonance",
                        "languageRegister": "register_neutral_zh_cn",
                        "mustAvoid": ["claim_unverified_data"],
                    },
                    "audienceFraming": {
                        "scenePresets": ["scene_office_focus", "scene_living_room_evening"],
                        "anchorVoices": ["voice_expert_talk", "voice_peer_talk"],
                    },
                },
            },
            "clientOpportunityPolicy": {
                "tenantId": "tenant_test",
                "linkSplitMethod": {
                    "methodName": "多链接验证",
                    "dimensions": [
                        {"key": "keyword", "label": "Keyword"},
                        {"key": "price", "label": "Price"},
                    ],
                },
                "policyRules": [
                    {
                        "ruleId": "rule_link_fission",
                        "ruleType": "linkFission",
                    }
                ],
            },
            "scenarioPolicy": {
                "shelf_side": {
                    "languageRegister": "register_pro_zh_cn",
                    "hookPatterns": ["hook_stat_shock", "hook_question_trap"],
                    "mustAvoidPhrases": ["claim_unverified_data", "claim_medical_promise"],
                },
                "content_side": {
                    "languageRegister": "register_casual_zh_cn",
                    "hookPatterns": ["hook_pain_resonance", "hook_before_after"],
                    "mustAvoidPhrases": ["claim_medical_promise", "claim_permanent_effect"],
                },
            },
        },
    )
    return artifact_root


def test_blueprint_binds_signals_per_opportunity_and_validates(tmp_path: Path) -> None:
    artifact_root = make_post_score_artifacts(tmp_path)

    result = run_script(BLUEPRINT_BUILDER, "--artifact-root", str(artifact_root))
    assert result.returncode == 0, result.stdout + result.stderr
    validator = run_script(BLUEPRINT_VALIDATOR, "--artifact-root", str(artifact_root))
    assert validator.returncode == 0, validator.stdout + validator.stderr

    doc = json.loads((artifact_root / "blueprints/execution_blueprint.json").read_text(encoding="utf-8"))
    assert doc["qualityEval"]["overallPass"] is True
    by_id = {bp["opportunityId"]: bp for bp in doc["blueprints"]}
    assert by_id["opportunity_001"]["sourceTrace"]["primarySignals"] == {
        "demandSignalId": "ds_001",
        "visualPromiseId": "vp_001",
        "shelfFitSignalId": "sf_001",
    }
    assert by_id["opportunity_002"]["sourceTrace"]["primarySignals"] == {
        "demandSignalId": "ds_002",
        "visualPromiseId": "vp_002",
        "shelfFitSignalId": "sf_002",
    }
    assert by_id["opportunity_001"]["sourceTrace"]["scoreSnapshotRef"] == (
        "opportunity/score_gate_result.json#rankedOpportunityCards/0"
    )
    assert by_id["opportunity_002"]["sourceTrace"]["scoreSnapshotRef"] == (
        "opportunity/score_gate_result.json#rankedOpportunityCards/1"
    )
    assert by_id["opportunity_002"]["sourceTrace"]["signalResolution"]["demand"]["matchMode"] == "signal_id"
    scenario_by_type = {
        sc["scenarioType"]: sc
        for sc in by_id["opportunity_001"]["scenarios"]
    }
    assert scenario_by_type["shelf_side"]["renderEnums"]["languageRegister"] == "register_pro_zh_cn"
    assert scenario_by_type["content_side"]["renderEnums"]["languageRegister"] == "register_casual_zh_cn"
    assert scenario_by_type["shelf_side"]["renderEnums"]["hookPatterns"] != (
        scenario_by_type["content_side"]["renderEnums"]["hookPatterns"]
    )
    assert scenario_by_type["shelf_side"]["renderEnums"]["mustAvoidPhrases"] != (
        scenario_by_type["content_side"]["renderEnums"]["mustAvoidPhrases"]
    )
    assert by_id["opportunity_001"]["linkFissionHints"]["recommendedDimensions"] == [
        {
            "dimensionKey": "dim_keyword",
            "splitExamplesPtr": {
                "sourceField": "client_opportunity_policy.linkSplitMethod.splitPaths",
                "sourceRef": "rule_link_fission",
            },
        },
        {
            "dimensionKey": "dim_price",
            "splitExamplesPtr": {
                "sourceField": "client_opportunity_policy.linkSplitMethod.splitPaths",
                "sourceRef": "rule_link_fission",
            },
        },
    ]


def test_blueprint_missing_linked_signal_creates_gap_without_global_fallback(tmp_path: Path) -> None:
    artifact_root = make_post_score_artifacts(tmp_path)
    cards_path = artifact_root / "insight/candidate_opportunity_cards.json"
    cards = json.loads(cards_path.read_text(encoding="utf-8"))
    cards["candidateOpportunityCards"][1]["evidenceChain"]["visual"]["signalIds"] = ["vp_missing"]
    cards["candidateOpportunityCards"][1]["evidenceChain"]["visual"]["evidenceIds"] = []
    write_json(cards_path, cards)

    result = run_script(BLUEPRINT_BUILDER, "--artifact-root", str(artifact_root), "--opportunity-id", "opportunity_002")
    assert result.returncode == 0, result.stdout + result.stderr
    doc = json.loads((artifact_root / "blueprints/execution_blueprint.json").read_text(encoding="utf-8"))
    bp = doc["blueprints"][0]
    assert bp["opportunityId"] == "opportunity_002"
    assert bp["sourceTrace"]["scoreSnapshotRef"] == (
        "opportunity/score_gate_result.json#rankedOpportunityCards/1"
    )
    assert bp["sourceTrace"]["primarySignals"]["visualPromiseId"] is None
    assert bp["sourceTrace"]["signalResolution"]["visual"]["matchMode"] == "unresolved"
    assert any(g["gapType"] == "visual_signal_unresolved" for g in bp["materialGaps"])
    assert "vp_001" not in json.dumps(bp, ensure_ascii=False)


def test_blueprint_uses_null_parent_for_unresolved_shelf_gap_pointer(tmp_path: Path) -> None:
    artifact_root = make_post_score_artifacts(tmp_path)
    cards_path = artifact_root / "insight/candidate_opportunity_cards.json"
    cards = json.loads(cards_path.read_text(encoding="utf-8"))
    cards["candidateOpportunityCards"][1]["evidenceChain"]["shelf"]["signalIds"] = ["sf_missing"]
    cards["candidateOpportunityCards"][1]["evidenceChain"]["shelf"]["evidenceIds"] = []
    write_json(cards_path, cards)

    result = run_script(BLUEPRINT_BUILDER, "--artifact-root", str(artifact_root), "--opportunity-id", "opportunity_002")
    assert result.returncode == 0, result.stdout + result.stderr
    doc = json.loads((artifact_root / "blueprints/execution_blueprint.json").read_text(encoding="utf-8"))
    bp = doc["blueprints"][0]
    assert bp["newProductHypothesis"]["shelfGapPtr"] is None
    assert any(g["gapType"] == "shelf_signal_unresolved" for g in bp["materialGaps"])

    validator = run_script(BLUEPRINT_VALIDATOR, "--artifact-root", str(artifact_root))
    assert validator.returncode == 0, validator.stdout + validator.stderr


def test_action_plan_new_schema_and_title_execution_brief(tmp_path: Path) -> None:
    artifact_root = make_post_score_artifacts(tmp_path)
    assert run_script(BLUEPRINT_BUILDER, "--artifact-root", str(artifact_root)).returncode == 0

    result = run_script(ACTION_PLAN_BUILDER, "--artifact-root", str(artifact_root))
    assert result.returncode == 0, result.stdout + result.stderr
    validator = run_script(ACTION_PLAN_VALIDATOR, "--artifact-root", str(artifact_root))
    assert validator.returncode == 0, validator.stdout + validator.stderr

    plan = json.loads((artifact_root / "opportunity/opportunity_action_plan.json").read_text(encoding="utf-8"))
    assert plan["skillName"] == "opportunity-action-plan"
    assert plan["opportunityHandoffs"]
    assert "actionPlans" not in plan
    assert "executionBrief" not in json.dumps(plan, ensure_ascii=False)
    assert any(
        ho["executionSkill"] == "title-optimizer"
        for opp in plan["opportunityHandoffs"]
        for ho in opp["executionHandoffs"]
    )
    html_doc = (artifact_root / "opportunity/opportunity_action_plan.html").read_text(encoding="utf-8")
    assert '<section class="opportunity-card">' in html_doc
    assert '<table class="handoff-table">' in html_doc
    assert "<pre># Opportunity Action Plan" not in html_doc
    assert '<details class="technical-trace">' in html_doc

    visible_html = html_doc
    while '<details class="technical-trace">' in visible_html:
        before, rest = visible_html.split('<details class="technical-trace">', 1)
        _, after = rest.split("</details>", 1)
        visible_html = before + after
    assert "scoreSnapshotRef" not in visible_html
    assert "fiveDimensionTraceRef" not in visible_html
    assert "gapImpactGraph" not in visible_html
    assert "scenarioRef" not in visible_html
    assert "executionSkill" not in visible_html
    assert "materialGapRefs" not in visible_html

    md = (artifact_root / "opportunity/opportunity_action_plan.md").read_text(encoding="utf-8")
    assert "## 机会动作卡" in md
    assert "### 证据链详情" in md
    assert "scoreSnapshotRef" in md
    assert "fiveDimensionTrace" in md
    assert "gapId" in md

    brief_result = run_script(TITLE_BUILDER, "--artifact-root", str(artifact_root))
    assert brief_result.returncode == 0, brief_result.stdout + brief_result.stderr
    brief_validator = run_script(TITLE_VALIDATOR, "--artifact-root", str(artifact_root))
    assert brief_validator.returncode == 0, brief_validator.stdout + brief_validator.stderr
    brief = json.loads((artifact_root / "execution/title-optimizer_brief.json").read_text(encoding="utf-8"))
    assert brief["stats"]["ready"] >= 1
    assert all("slice" in item for item in brief["items"])
    assert {s["opportunityId"] for s in brief["opportunitySlices"]} == {
        "opportunity_001",
        "opportunity_002",
    }
    for opportunity_slice in brief["opportunitySlices"]:
        oid = opportunity_slice["opportunityId"]
        assert opportunity_slice["decisionContext"] == brief["decisionContextRoot"][oid]
        assert opportunity_slice["items"]
        assert all(item["opportunityId"] == oid for item in opportunity_slice["items"])

    expr_result = run_script(EXPRESSION_BUILDER, "--artifact-root", str(artifact_root), "--skill-id", "title-optimizer")
    assert expr_result.returncode == 0, expr_result.stdout + expr_result.stderr
    expr_validator = run_script(EXPRESSION_VALIDATOR, "--artifact-root", str(artifact_root), "--skill-id", "title-optimizer")
    assert expr_validator.returncode == 0, expr_validator.stdout + expr_validator.stderr
    expression = json.loads((artifact_root / "expression/title-optimizer_expression.json").read_text(encoding="utf-8"))
    assert {s["opportunityId"] for s in expression["opportunitySlices"]} == {
        "opportunity_001",
        "opportunity_002",
    }
    expr_md = (artifact_root / "expression/title-optimizer_expression.md").read_text(encoding="utf-8")
    assert "## 机会 opportunity_001" in expr_md
    assert "动作目标" in expr_md
    assert "阻断原因" in expr_md


def test_action_plan_validator_rejects_legacy_active_schema(tmp_path: Path) -> None:
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "opportunity/opportunity_action_plan.json",
        {
            "taskId": "task_legacy",
            "skillName": "opportunity-action-plan",
            "createdAt": "2026-01-01T00:00:00+00:00",
            "inputRefs": {},
            "selectedOpportunityIds": ["opportunity_001"],
            "actionPlans": [{"actions": [{"executionBrief": {"heroCopyDrafts": {}}}]}],
            "qualityEval": {"overallPass": True, "issues": []},
        },
    )

    validator = run_script(ACTION_PLAN_VALIDATOR, "--artifact-root", str(artifact_root))
    assert validator.returncode != 0
    assert "legacy schema" in validator.stdout
