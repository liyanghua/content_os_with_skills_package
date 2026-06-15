from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
BUILDER = ROOT / "skills/core/opportunity-vector-optimizer/scripts/build_emergent_lane_candidates.py"
VALIDATOR = ROOT / "skills/core/opportunity-vector-optimizer/scripts/validate_emergent_lane_candidates.py"


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def make_artifact_root(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "entryway_emergent_lanes"
    write_json(
        artifact_root / "strategy/category_profile.json",
        {
            "schemaVersion": "0.1.0",
            "category": {"categoryName": "入户地垫", "categoryId": "201829521"},
            "keywordSeeds": ["入户地垫", "玄关地垫", "防滑地垫"],
            "riskBoundaries": {"oldCategoryForbiddenTerms": ["假发", "高颅顶", "遮白发"]},
        },
    )
    write_json(
        artifact_root / "strategy/trigger_keyword_plan.json",
        {"rankedKeywords": [{"keyword": "入户地垫"}, {"keyword": "防滑地垫"}]},
    )
    write_json(
        artifact_root / "strategy/lane_taxonomy_resolved.json",
        {
            "audienceLanes": [{"laneKey": "home_entry", "label": "家用入户/玄关人群", "terms": ["入户", "玄关"]}],
            "scenarioLanes": [{"laneKey": "entry_scene", "label": "入户门/玄关进门场景", "terms": ["进门", "门口"]}],
            "hairTypeLanes": [{"laneKey": "anti_slip", "label": "防滑安全问题", "terms": ["防滑"]}],
        },
    )
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "evidenceBlocks": [
                {
                    "evidenceId": "ev_comment_1",
                    "type": "commentEvidence",
                    "signalRole": "verifiedDemand",
                    "proofPower": "direct",
                    "facts": {"content": "雨天湿鞋进门，门口地垫一定要吸水防滑，不然老人容易滑倒。"},
                    "joinKeys": {"contentId": "note_1", "commentId": "c_1"},
                },
                {
                    "evidenceId": "ev_keyword_1",
                    "type": "engagementEvidence",
                    "signalRole": "trendProxy",
                    "proofPower": "proxy",
                    "facts": {"keyword": "防滑地垫"},
                    "joinKeys": {"keyword": "防滑地垫"},
                },
            ]
        },
    )
    write_json(
        artifact_root / "insight/normalized_fact_matrix.json",
        {
            "schemaVersion": "0.1.0",
            "factRows": [
                {
                    "factId": "fact_direct_1",
                    "evidenceId": "ev_comment_1",
                    "signalRole": "verifiedDemand",
                    "proofPower": "direct",
                    "textTerms": "雨天 湿鞋 进门 门口 地垫 吸水 防滑 老人 滑倒",
                    "metricValues": {"commentCount": 1},
                    "joinKeys": {"contentId": "note_1", "commentId": "c_1", "channel": "xhs"},
                },
                {
                    "factId": "fact_keyword_1",
                    "evidenceId": "ev_keyword_1",
                    "signalRole": "trendProxy",
                    "proofPower": "proxy",
                    "textTerms": "防滑地垫",
                    "metricValues": {"searchPopularity": 1000},
                    "joinKeys": {"keyword": "防滑地垫"},
                },
            ],
            "factGroups": {
                "demandFacts": ["fact_direct_1"],
                "keywordProxyFacts": ["fact_keyword_1"],
                "shelfFacts": [],
                "reverseEvidenceFacts": [],
            },
            "quality": {"directDemandFactCount": 1, "proxyOnlyFactCount": 1},
        },
    )
    write_json(
        artifact_root / "insight/insight_findings.json",
        {
            "schemaVersion": "0.1.0",
            "demandConcentrations": [
                {
                    "findingId": "finding_demand_1",
                    "findingType": "demandConcentration",
                    "summary": "用户原话集中在雨天湿鞋进门防滑吸水。",
                    "supportingFactRefs": ["fact_direct_1"],
                    "supportingEvidenceRefs": ["ev_comment_1"],
                    "proofPowerMix": {"direct": 1, "proxy": 0, "context": 0, "reverse": 0},
                    "topTerms": ["雨天", "湿鞋", "进门", "防滑", "吸水"],
                }
            ],
            "scenarioPreferences": [],
            "audienceProfileSignals": [],
            "purchaseBarriers": [
                {
                    "findingId": "finding_barrier_1",
                    "findingType": "purchaseBarrier",
                    "summary": "购买顾虑集中在滑倒。",
                    "supportingFactRefs": ["fact_direct_1"],
                    "supportingEvidenceRefs": ["ev_comment_1"],
                    "proofPowerMix": {"direct": 1, "proxy": 0, "context": 0, "reverse": 0},
                    "barrierTerm": "滑倒",
                }
            ],
            "negativeExpressionFindings": [],
            "keywordDemandSignals": [
                {
                    "findingId": "finding_keyword_1",
                    "findingType": "keywordTrendProxy",
                    "summary": "关键词代理信号：防滑地垫。",
                    "supportingFactRefs": ["fact_keyword_1"],
                    "supportingEvidenceRefs": ["ev_keyword_1"],
                    "proofPowerMix": {"direct": 0, "proxy": 1, "context": 0, "reverse": 0},
                    "proxyOnly": True,
                    "keyword": "防滑地垫",
                }
            ],
            "shelfGapFindings": [],
            "competitiveReferenceFindings": [],
            "ownCoverageFindings": [],
            "reverseEvidenceFindings": [],
            "dataGaps": [],
        },
    )
    write_json(
        artifact_root / "insight/social_persona_segments_clean.json",
        {
            "schemaVersion": "0.1.0",
            "sourcePlatform": "xhs",
            "segments": [
                {
                    "segmentId": "persona_clean_1",
                    "coreNeeds": ["防滑安全问题", "吸水防湿问题"],
                    "scenes": ["雨雪湿鞋吸水场景"],
                    "purchaseBarriers": ["担心滑倒/移位"],
                    "supportingNoteRefs": ["history_note_1"],
                }
            ],
            "quality": {"oldCategoryPersonaLeakageCount": 0, "personaDemandStrengthLeakageCount": 0},
        },
    )
    write_json(
        artifact_root / "insight/social_persona_relevance_report.json",
        {
            "schemaVersion": "0.1.0",
            "status": "passed",
            "metrics": {"oldCategoryPersonaLeakageCount": 0, "personaDemandStrengthLeakageCount": 0},
            "rules": {"oldCategoryTermsUsed": ["假发", "高颅顶", "遮白发"]},
        },
    )
    write_json(
        artifact_root / "insight/audience_persona_groups.json",
        {
            "schemaVersion": "0.1.0",
            "sourcePlatform": "xhs",
            "groups": [
                {
                    "groupId": "audience_persona_entryway_wet_area",
                    "label": "浴室/湿区防滑吸水用户",
                    "proofPower": "context",
                    "userCount": 12,
                    "historyNoteCount": 30,
                    "interactionTotal": 500,
                    "dominantPersonaGroup": {"label": "女 · Age 33 · 浙江 · 浴室/湿区防滑吸水用户"},
                    "coreNeeds": ["防滑安全问题", "吸水防湿问题"],
                    "scenes": ["雨雪湿鞋吸水场景"],
                    "purchaseBarriers": ["担心滑倒/移位"],
                    "supportingNoteRefs": ["history_note_1"],
                }
            ],
            "quality": {"audiencePersonaGroupCount": 1, "personaGroupDemandStrengthLeakageCount": 0},
        },
    )
    return artifact_root


def run_builder(artifact_root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [PYTHON, str(BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_emergent_lane_candidates_are_traceable_and_review_only(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)

    result = run_builder(artifact_root)

    assert result.returncode == 0, result.stdout + result.stderr
    doc = load_json(artifact_root / "strategy/emergent_lane_candidates.json")
    review = (artifact_root / "strategy/emergent_lane_review_report.md").read_text(encoding="utf-8")
    merge = load_json(artifact_root / "strategy/lane_taxonomy_merge_suggestions.json")
    gap_report = (artifact_root / "strategy/lane_taxonomy_gap_report.md").read_text(encoding="utf-8")
    payload = json.dumps(doc, ensure_ascii=False)

    assert doc["schemaVersion"] == "0.1.0"
    assert doc["quality"]["emergentLaneCandidateCount"] >= 2
    assert doc["quality"]["emergentLaneTraceCoverageRate"] >= 0.9
    assert doc["quality"]["candidateEvidenceGroundingRate"] >= 0.9
    assert doc["quality"]["candidateWithoutEvidenceCount"] == 0
    assert doc["quality"]["oldCategoryLaneLeakageCount"] == 0
    assert doc["quality"]["emergentLaneHumanReviewRequiredRate"] == 1.0
    assert doc["quality"]["proxyOnlyEmergentLaneCount"] >= 1
    assert "demandStrength" not in payload
    for forbidden in ["假发", "高颅顶", "遮白发"]:
        assert forbidden not in payload

    candidates = doc["emergentLaneCandidates"]
    assert any(candidate["laneType"] == "scenarioLane" for candidate in candidates)
    assert any(candidate["laneType"] == "audienceLane" for candidate in candidates)
    assert any(candidate["laneType"] == "problemLane" for candidate in candidates)
    for candidate in candidates:
        assert candidate["sourceMode"] == "data_driven_emergent_lane"
        assert candidate["needsHumanReview"] is True
        assert candidate["reviewStatus"] == "needs_human_review"
        assert candidate["relationToExistingLane"] in {"new", "merge", "rename", "reject"}
        assert candidate["supportingEvidenceRefs"] or candidate["supportingFactRefs"] or candidate["supportingFindingRefs"] or candidate["supportingPersonaRefs"]
        assert set(candidate["proofPowerMix"]) == {"direct", "proxy", "context", "reverse"}
        if candidate["proofPowerMix"]["direct"] == 0:
            assert candidate["dataBoundary"] != "direct_supported"

    assert merge["mergeSuggestions"]
    assert "Emergent Lane Review Report" in review
    assert "Lane Taxonomy Gap Report" in gap_report

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr
