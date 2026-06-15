from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
BUILDER = ROOT / "skills/core/opportunity-reasoning-canvas/scripts/build_runtime_card_artifacts.py"
VALIDATOR = ROOT / "skills/core/opportunity-reasoning-canvas/scripts/validate_runtime_card_artifacts.py"


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def make_artifact_root(tmp_path: Path) -> Path:
    root = tmp_path / "entryway_runtime_cards"
    write_json(root / "strategy/category_profile.json", {"category": {"categoryName": "入户地垫", "categoryId": "201829521"}, "riskBoundaries": {"oldCategoryForbiddenTerms": ["假发", "高颅顶", "遮白发"]}})
    write_json(
        root / "evidence/evidence_pack.json",
        {"evidenceBlocks": [{"evidenceId": "ev_1", "proofPower": "direct", "signalRole": "demand_direct", "sourceRef": {"rawPath": "collection/a.jsonl"}}]},
    )
    write_json(
        root / "insight/normalized_fact_matrix.json",
        {"factRows": [{"factId": "fact_1", "evidenceId": "ev_1", "proofPower": "direct", "signalRole": "demand_direct", "sourceRef": {"rawPath": "collection/a.jsonl"}}]},
    )
    write_json(
        root / "insight/insight_findings.json",
        {"demandConcentrations": [{"findingId": "finding_1", "supportingEvidenceRefs": ["ev_1"], "supportingFactRefs": ["fact_1"], "proofPowerMix": {"direct": 1}}]},
    )
    write_json(
        root / "opportunity/opportunity_standard_gate.json",
        {
            "opportunityGateEntries": [
                {
                    "gateEntryId": "gate_1",
                    "sceneCandidateId": "scene_1",
                    "sceneTitle": "新家装修用户 × 雨雪湿鞋吸水场景",
                    "gateStatus": "data_needed",
                    "gateFactors": {
                        "verifiedDemand": {"status": "pass", "evidenceRefs": ["ev_1"], "factRefs": ["fact_1"], "proofPower": "direct"},
                        "trendGrowthSignal": {"status": "pass", "evidenceRefs": ["ev_2"], "factRefs": ["fact_2"], "proofPower": "proxy"},
                        "supplyCarryGap": {"status": "partial", "evidenceRefs": ["ev_3"], "factRefs": ["fact_3"], "proofPower": "proxy"},
                        "ownFeasibility": {"status": "partial", "factRefs": ["goods_1"], "proofPower": "diagnostic"},
                        "verifiableAction": {"status": "pass", "traceRefs": [{"type": "action", "ref": "act_1", "source": "opportunity/action_quality_report.json"}], "proofPower": "diagnostic"},
                    },
                }
            ],
            "quality": {"proxyOnlyOpportunityViolationCount": 0},
        },
    )
    write_json(
        root / "opportunity/action_candidate_matrix.json",
        {"actions": [{"actionId": "act_1", "actionType": "link_fission", "opportunityId": "gate_1", "actionEvidenceBundle": {"opportunityEvidenceRefs": ["ev_1"], "actionSpecificEvidenceRefs": ["ev_2"], "targetObjectRefs": ["goods_1"]}}]},
    )
    write_json(
        root / "opportunity/action_quality_report.json",
        {"actions": [{"actionId": "act_1", "actionType": "link_fission", "readiness": "action_ready", "actionSpecificityStatus": "action_specific"}], "metrics": {"actionEvidenceOverlapRate": 0.0}},
    )
    return root


def test_runtime_card_artifacts_build_graph_mapping_and_quality(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    cards = load_json(artifact_root / "reasoning/business_object_cards.json")
    graph = load_json(artifact_root / "reasoning/reasoning_card_graph.json")
    mapping = load_json(artifact_root / "reasoning/card_source_mapping.json")
    quality = load_json(artifact_root / "reasoning/card_reasoning_quality_report.json")
    md = (artifact_root / "reasoning/card_reasoning_quality_report.md").read_text(encoding="utf-8")

    assert cards["artifactType"] == "business_object_cards"
    assert graph["artifactType"] == "reasoning_card_graph"
    assert mapping["artifactType"] == "card_source_mapping"
    assert quality["metrics"]["cardTraceCoverageRate"] >= 0.95
    assert quality["metrics"]["proxyMisuseViolationCount"] == 0
    assert quality["metrics"]["forbiddenEdgeCount"] == 0
    assert quality["metrics"]["knowhowAsEvidenceViolationCount"] == 0
    assert any(card["cardType"] == "opportunity" for card in cards["cards"])
    assert any(card["cardType"] == "action" for card in cards["cards"])
    assert graph["edges"]
    assert mapping["mappings"]
    assert "Card Reasoning Quality Report" in md

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr


def test_runtime_card_raw_trace_counts_card_source_refs(tmp_path: Path) -> None:
    module_name = "build_runtime_card_artifacts_for_source_ref_test"
    spec = __import__("importlib.util").util.spec_from_file_location(module_name, BUILDER)
    module = __import__("importlib.util").util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)

    artifact_root = tmp_path / "runtime_trace"
    cards = [
        {
            "cardId": "scene::1",
            "evidenceRefs": [],
            "factRefs": [],
            "sourceRefs": [f"content_os://{artifact_root.as_posix()}/opportunity/opportunity_standard_gate.json#gate_1"],
            "ruleRefs": ["rule:scene_six_dimensions"],
        },
        {
            "cardId": "demand::1",
            "evidenceRefs": ["ev_1"],
            "factRefs": [],
            "sourceRefs": [],
            "ruleRefs": ["rule:direct_demand_required"],
        },
    ]
    mapping = [
        {
            "cardId": "demand::1",
            "refType": "evidence",
            "ref": "ev_1",
            "sourceRef": f"content_os://{artifact_root.as_posix()}/collection/a.jsonl",
        }
    ]

    report = module.quality(cards, [], mapping, {"quality": {"proxyOnlyOpportunityViolationCount": 0}}, [], {"metrics": {}})

    assert report["rawTraceCoverageRate"] == 1.0
