from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
BUILDER = ROOT / "skills/core/opportunity-vector-optimizer/scripts/build_scene_candidate_matrix.py"
VALIDATOR = ROOT / "skills/core/opportunity-vector-optimizer/scripts/validate_scene_candidate_matrix.py"
SCENE_DIMENSIONS = {
    "audienceRole",
    "taskTrigger",
    "usageContext",
    "constraints",
    "desiredOutcome",
    "concernsProofStandard",
}


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def make_artifact_root(tmp_path: Path) -> Path:
    root = tmp_path / "entryway_scene_candidates"
    write_json(
        root / "strategy/category_profile.json",
        {
            "schemaVersion": "0.1.0",
            "category": {"categoryName": "入户地垫", "categoryId": "201829521"},
            "keywordSeeds": ["入户地垫", "玄关地垫", "防滑地垫"],
            "riskBoundaries": {"oldCategoryForbiddenTerms": ["假发", "高颅顶", "遮白发"]},
        },
    )
    write_json(
        root / "strategy/lane_taxonomy_resolved.json",
        {
            "audienceLanes": [{"laneKey": "home_entry", "label": "家用入户/玄关人群", "terms": ["入户", "玄关"]}],
            "scenarioLanes": [{"laneKey": "rain_entry", "label": "雨雪湿鞋吸水场景", "terms": ["雨天", "湿鞋"]}],
            "hairTypeLanes": [{"laneKey": "anti_slip", "label": "防滑安全问题", "terms": ["防滑", "滑倒"]}],
        },
    )
    write_json(
        root / "strategy/emergent_lane_candidates.json",
        {
            "schemaVersion": "0.1.0",
            "sourceMode": "data_driven_emergent_lane",
            "emergentLaneCandidates": [
                {
                    "laneCandidateId": "emergent_lane_001",
                    "laneType": "audienceLane",
                    "label": "新家装修/玄关软装用户",
                    "sourceMode": "data_driven_emergent_lane",
                    "needsHumanReview": True,
                    "reviewStatus": "needs_human_review",
                    "supportingPersonaRefs": ["audience_persona_entryway_home_renovation"],
                    "supportingEvidenceRefs": [],
                    "supportingFactRefs": [],
                    "supportingFindingRefs": [],
                    "proofPowerMix": {"direct": 0, "proxy": 0, "context": 1, "reverse": 0},
                    "tfIdfTerms": ["新家装修/玄关软装用户", "入户门/玄关进门场景", "防滑安全问题"],
                    "sampleStats": {"userCount": 10, "historyNoteCount": 20, "commentCount": 0, "contentCount": 3},
                    "dataBoundary": "context_only",
                },
                {
                    "laneCandidateId": "emergent_lane_002",
                    "laneType": "scenarioLane",
                    "label": "雨雪湿鞋吸水场景",
                    "sourceMode": "data_driven_emergent_lane",
                    "needsHumanReview": True,
                    "reviewStatus": "needs_human_review",
                    "supportingPersonaRefs": ["audience_persona_entryway_home_renovation"],
                    "supportingEvidenceRefs": [],
                    "supportingFactRefs": [],
                    "supportingFindingRefs": [],
                    "proofPowerMix": {"direct": 0, "proxy": 0, "context": 1, "reverse": 0},
                    "tfIdfTerms": ["雨雪湿鞋吸水场景", "吸水防湿问题"],
                    "sampleStats": {"userCount": 10, "historyNoteCount": 20, "commentCount": 0, "contentCount": 3},
                    "dataBoundary": "context_only",
                },
                {
                    "laneCandidateId": "emergent_lane_003",
                    "laneType": "problemLane",
                    "label": "色差问题/顾虑",
                    "sourceMode": "data_driven_emergent_lane",
                    "needsHumanReview": True,
                    "reviewStatus": "needs_human_review",
                    "supportingEvidenceRefs": ["ev_comment_1"],
                    "supportingFactRefs": ["fact_direct_1"],
                    "supportingFindingRefs": ["finding_barrier_1"],
                    "supportingPersonaRefs": [],
                    "proofPowerMix": {"direct": 1, "proxy": 0, "context": 1, "reverse": 0},
                    "tfIdfTerms": ["色差", "实物一致"],
                    "sampleStats": {"userCount": 10, "historyNoteCount": 20, "commentCount": 1, "contentCount": 0},
                    "dataBoundary": "direct_supported",
                },
                {
                    "laneCandidateId": "emergent_lane_004",
                    "laneType": "problemLane",
                    "label": "关键词代理：防滑地垫",
                    "sourceMode": "data_driven_emergent_lane",
                    "needsHumanReview": True,
                    "reviewStatus": "needs_human_review",
                    "supportingEvidenceRefs": ["ev_keyword_1"],
                    "supportingFactRefs": ["fact_keyword_1"],
                    "supportingFindingRefs": ["finding_keyword_1"],
                    "supportingPersonaRefs": [],
                    "proofPowerMix": {"direct": 0, "proxy": 1, "context": 0, "reverse": 0},
                    "tfIdfTerms": ["防滑地垫"],
                    "sampleStats": {"userCount": 0, "historyNoteCount": 0, "commentCount": 0, "keywordCount": 1, "productCount": 7},
                    "dataBoundary": "proxy_only",
                },
            ],
            "quality": {"oldCategoryLaneLeakageCount": 0},
        },
    )
    write_json(
        root / "insight/audience_persona_groups.json",
        {
            "schemaVersion": "0.1.0",
            "groups": [
                {
                    "groupId": "audience_persona_entryway_home_renovation",
                    "label": "新家装修/玄关软装用户",
                    "proofPower": "context",
                    "userCount": 10,
                    "historyNoteCount": 20,
                    "dominantPersonaGroup": {"label": "女 · Age 30 · 浙江 · 新家装修/玄关软装用户"},
                    "coreNeeds": ["吸水防湿问题", "防滑安全问题"],
                    "scenes": ["雨雪湿鞋吸水场景", "入户门/玄关进门场景"],
                    "purchaseBarriers": ["担心滑倒/移位", "担心色差"],
                    "supportingNoteRefs": ["history_note_1", "history_note_2"],
                }
            ],
        },
    )
    write_json(
        root / "insight/insight_findings.json",
        {
            "schemaVersion": "0.1.0",
            "demandConcentrations": [
                {
                    "findingId": "finding_demand_1",
                    "topTerms": ["入户地垫", "链接", "色差"],
                    "supportingFactRefs": ["fact_direct_1"],
                    "supportingEvidenceRefs": ["ev_comment_1"],
                    "proofPowerMix": {"direct": 1, "proxy": 0, "context": 0, "reverse": 0},
                }
            ],
            "purchaseBarriers": [
                {
                    "findingId": "finding_barrier_1",
                    "barrierTerm": "色差",
                    "supportingFactRefs": ["fact_direct_1"],
                    "supportingEvidenceRefs": ["ev_comment_1"],
                    "proofPowerMix": {"direct": 1, "proxy": 0, "context": 0, "reverse": 0},
                }
            ],
            "keywordDemandSignals": [
                {
                    "findingId": "finding_keyword_1",
                    "keyword": "防滑地垫",
                    "supportingFactRefs": ["fact_keyword_1"],
                    "supportingEvidenceRefs": ["ev_keyword_1"],
                    "proofPowerMix": {"direct": 0, "proxy": 1, "context": 0, "reverse": 0},
                }
            ],
        },
    )
    write_json(root / "insight/normalized_fact_matrix.json", {"schemaVersion": "0.1.0", "factRows": []})
    return root


def test_scene_candidate_assembler_outputs_six_dimension_scenes_only(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    matrix = load_json(artifact_root / "strategy/scene_candidate_matrix.json")
    report = (artifact_root / "strategy/scene_candidate_review_report.md").read_text(encoding="utf-8")
    payload = json.dumps(matrix, ensure_ascii=False)

    assert matrix["schemaVersion"] == "0.1.0"
    assert matrix["artifactType"] == "scene_candidate_matrix"
    assert matrix["quality"]["sceneCandidateCount"] >= 1
    assert matrix["quality"]["sixDimensionCompletenessRate"] >= 0.8
    assert matrix["quality"]["sceneDimensionTraceCoverageRate"] >= 0.9
    assert matrix["quality"]["singleLaneAsCompleteSceneViolationCount"] == 0
    assert matrix["quality"]["opportunityGateLeakageCount"] == 0
    assert matrix["quality"]["oldCategorySceneLeakageCount"] == 0
    assert "demandStrength" not in payload
    for forbidden in ["假发", "高颅顶", "遮白发"]:
        assert forbidden not in payload

    candidates = matrix["sceneCandidates"]
    assert candidates
    for candidate in candidates:
        assert candidate["sourceMode"] == "assembled_from_emergent_lanes"
        assert candidate["reviewStatus"] == "needs_human_review"
        assert set(candidate["sceneDimensions"]) == SCENE_DIMENSIONS
        assert candidate["sceneCompleteness"]["dimensionCount"] == 6
        assert candidate["sceneCompleteness"]["completeDimensionCount"] >= 5
        assert candidate["sceneStatus"] in {"scene_supported", "scene_partial", "scene_hypothesis"}
        assert candidate["opportunityGateStatus"] == "not_evaluated_in_this_task"
        assert candidate["sourceLaneCandidateRefs"]
        assert len(candidate["sourceLaneCandidateRefs"]) >= 2
        for dim_name, dim in candidate["sceneDimensions"].items():
            assert "value" in dim, dim_name
            assert "status" in dim, dim_name
            assert "traceRefs" in dim, dim_name
            if dim["status"] == "supported":
                assert dim["traceRefs"], dim_name
        assert candidate["evidenceBoundary"]["personaContextOnly"] is True
        assert candidate["evidenceBoundary"]["keywordProxyOnly"] is True
        assert candidate["evidenceBoundary"]["directDemandIsRequiredForOpportunity"] is True

    assert "Scene Candidate Review Report" in report
    assert "六维场景" in report

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr
