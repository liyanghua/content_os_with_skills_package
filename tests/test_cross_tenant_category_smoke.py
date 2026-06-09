from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable

CLIENT_POLICY_BUILDER = ROOT / "skills/strategy/client-opportunity-policy/scripts/build_client_opportunity_policy.py"
RESOLVER = ROOT / "skills/strategy/parameter-pack-management/scripts/build_resolved_parameter_pack.py"
BLUEPRINT_BUILDER = ROOT / "skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py"
BLUEPRINT_VALIDATOR = ROOT / "skills/reasoning/opportunity-execution-blueprint/scripts/validate_execution_blueprint.py"
ACTION_PLAN_BUILDER = ROOT / "skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py"
ACTION_PLAN_VALIDATOR = ROOT / "skills/core/opportunity-action-plan/scripts/validate_opportunity_action_plan.py"
TITLE_BUILDER = ROOT / "skills/execution/title-optimizer/scripts/build_title_optimizer_brief.py"
TITLE_VALIDATOR = ROOT / "skills/execution/title-optimizer/scripts/validate_title_optimizer_brief.py"
REASONING_REPORT_BUILDER = ROOT / "skills/core/opportunity-reasoning-report/scripts/build_opportunity_reasoning_report.py"
REASONING_REPORT_VALIDATOR = ROOT / "skills/core/opportunity-reasoning-report/scripts/validate_opportunity_reasoning_report.py"


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_script(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(PYTHON), "-B", str(script), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def write_desk_mat_post_score_artifacts(artifact_root: Path) -> None:
    write_json(
        artifact_root / "opportunity/score_gate_result.json",
        {
            "taskId": "desk_mat_smoke",
            "rankedOpportunityCards": [
                {
                    "opportunityId": "opportunity_desk_001",
                    "scoreBand": "high",
                    "recommendedPath": "modify_existing_product",
                    "baseScoreTrace": {"decision": "evaluate"},
                    "clientAdjustedScoreTrace": {"decision": "evaluate"},
                }
            ],
        },
    )
    write_json(
        artifact_root / "insight/candidate_opportunity_cards.json",
        {
            "taskId": "desk_mat_smoke",
            "candidateOpportunityCards": [
                {
                    "opportunityId": "opportunity_desk_001",
                    "title": "wipe-clean desk mat proof opportunity",
                    "oneLineOpportunity": "wipe-clean desk mat proof opportunity",
                    "keyTerms": ["desk mat", "wipe clean", "homework"],
                    "crossStagePatterns": [
                        "full_chain_thread",
                        "demand_shelf_fit",
                        "demand_visual_alignment",
                    ],
                    "sourceEvidenceRefs": ["ev_desk_d1", "ev_desk_v1", "ev_desk_s1"],
                    "evidenceChain": {
                        "demand": {"signalIds": ["ds_desk_001"], "evidenceIds": ["ev_desk_d1"]},
                        "visual": {"signalIds": ["vp_desk_001"], "evidenceIds": ["ev_desk_v1"]},
                        "shelf": {"signalIds": ["sf_desk_001"], "evidenceIds": ["ev_desk_s1"]},
                    },
                    "validationNeeds": ["confirm wipe-test proof asset"],
                }
            ],
        },
    )
    write_json(
        artifact_root / "reasoning/demand_signals.json",
        {
            "demandSignals": [
                {
                    "signalId": "ds_desk_001",
                    "desiredOutcome": "keep the study desk clean during homework",
                    "painOrJob": "parents need a surface that wipes clean quickly",
                    "topFear": "surface stains or glare make the mat hard to trust",
                    "scenario": "homework scene",
                    "supportingEvidenceIds": ["ev_desk_d1"],
                }
            ]
        },
    )
    write_json(
        artifact_root / "reasoning/visual_hypotheses.json",
        {
            "visualPromises": [
                {
                    "promiseId": "vp_desk_001",
                    "proofPattern": "real-use scene demonstration",
                    "visualElements": ["wipe test", "size reference", "matte surface"],
                    "missingEvidence": [],
                    "supportingEvidenceIds": ["ev_desk_v1"],
                }
            ]
        },
    )
    write_json(
        artifact_root / "reasoning/shelf_fit_report.json",
        {
            "shelfFitSignals": [
                {
                    "signalId": "sf_desk_001",
                    "ownShelfFit": "medium",
                    "priceBandFit": "strong",
                    "competitorPattern": "proof-led main image with size reference",
                    "supportingEvidenceIds": ["ev_desk_s1"],
                }
            ]
        },
    )


def test_non_wig_non_sky_tree_chain_runs_by_config_only(tmp_path: Path) -> None:
    artifact_root = tmp_path / "desk_mat_task"

    client_policy = run_script(
        CLIENT_POLICY_BUILDER,
        "--tenant-manifest",
        str(ROOT / "tenants/alpha_home/tenant_manifest.json"),
        "--artifact-root",
        str(artifact_root),
        "--rule-dict",
        str(ROOT / "skills/onboarding/templates/policy_rule_dictionary.template.json"),
    )
    assert client_policy.returncode == 0, client_policy.stdout + client_policy.stderr

    resolved = run_script(
        RESOLVER,
        "--industry-pack",
        str(ROOT / "skills/strategy/parameter-pack-management/templates/industry_default_parameter_pack.json"),
        "--category-pack",
        str(ROOT / "categories/desk_mat/category_best_parameter_pack.json"),
        "--category-profile",
        str(ROOT / "categories/desk_mat/category_profile.json"),
        "--category-visual-policy",
        str(ROOT / "categories/desk_mat/visual_expression_policy.override.json"),
        "--enterprise-profile",
        str(ROOT / "tenants/alpha_home/overrides/enterprise_profile.json"),
        "--output-dir",
        str(artifact_root / "strategy"),
        "--task-id",
        "desk_mat_smoke",
    )
    assert resolved.returncode == 0, resolved.stdout + resolved.stderr

    pack = json.loads((artifact_root / "strategy/resolved_parameter_pack.json").read_text(encoding="utf-8"))
    assert pack["categoryPackRef"] == "category_desk_mat_pack_v1"
    assert pack["clientOpportunityPolicy"]["enterpriseId"] == "alpha_home"
    assert pack["enterpriseIdentity"]["ownBrandNames"] == ["Alpha Home"]
    assert pack["visualExpressionPolicySourceMap"]["shelfSide.heroImage.mustShow"] == "category"
    assert pack["visualExpressionPolicySourceMap"]["contentSide.script.languageRegister"] == "tenant"

    write_desk_mat_post_score_artifacts(artifact_root)

    for script in (
        BLUEPRINT_BUILDER,
        BLUEPRINT_VALIDATOR,
        ACTION_PLAN_BUILDER,
        ACTION_PLAN_VALIDATOR,
        TITLE_BUILDER,
        TITLE_VALIDATOR,
        REASONING_REPORT_BUILDER,
        REASONING_REPORT_VALIDATOR,
    ):
        result = run_script(script, "--artifact-root", str(artifact_root))
        assert result.returncode == 0, f"{script.name}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"

    blueprint = json.loads((artifact_root / "blueprints/execution_blueprint.json").read_text(encoding="utf-8"))
    bp = blueprint["blueprints"][0]
    assert bp["sourceTrace"]["primarySignals"] == {
        "demandSignalId": "ds_desk_001",
        "visualPromiseId": "vp_desk_001",
        "shelfFitSignalId": "sf_desk_001",
    }
    assert bp["sourceTrace"]["scoreSnapshotRef"] == (
        "opportunity/score_gate_result.json#rankedOpportunityCards/0"
    )
    assert bp["sourceTrace"]["signalResolution"]["demand"]["matchMode"] == "signal_id"
    assert [item["dimensionKey"] for item in bp["linkFissionHints"]["recommendedDimensions"]] == [
        "dim_keyword",
        "dim_price",
        "dim_image",
        "dim_audience",
        "dim_scene",
        "dim_selling_point",
    ]

    action_plan = json.loads((artifact_root / "opportunity/opportunity_action_plan.json").read_text(encoding="utf-8"))
    assert action_plan["handoffTallies"]["ready"] >= 1
    assert action_plan["handoffTallies"]["blocked"] == 0
    assert "actionPlans" not in action_plan

    brief = json.loads((artifact_root / "execution/title-optimizer_brief.json").read_text(encoding="utf-8"))
    reasoning_report = json.loads((artifact_root / "opportunity/reasoning_card_report.json").read_text(encoding="utf-8"))
    assert [chain["opportunityId"] for chain in reasoning_report["opportunityChains"]] == [
        "opportunity_desk_001"
    ]
    semantic_payload = {
        "clientOpportunityPolicy": pack["clientOpportunityPolicy"],
        "enterpriseIdentity": pack["enterpriseIdentity"],
        "opportunityThemeTaxonomy": pack["opportunityThemeTaxonomy"],
        "blueprint": bp,
        "opportunityHandoffs": action_plan["opportunityHandoffs"],
        "briefItems": brief["items"],
        "reasoningReport": reasoning_report["opportunityChains"],
    }
    combined = json.dumps(semantic_payload, ensure_ascii=False)
    for forbidden in ("sky_tree", "天空树", "\"wig\"", "假发"):
        assert forbidden not in combined
