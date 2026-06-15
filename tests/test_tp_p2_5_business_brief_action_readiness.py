from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
UPSTREAM = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
BUSINESS_BUILDER = ROOT / "skills/core/opportunity-reasoning-report/scripts/build_business_brief.py"


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_business_brief_consumes_action_quality_readiness_and_hides_unready_actions(tmp_path: Path) -> None:
    artifact_root = tmp_path / "g1"
    shutil.copytree(UPSTREAM, artifact_root)

    quality_path = artifact_root / "opportunity/action_quality_report.json"
    quality = json.loads(quality_path.read_text(encoding="utf-8"))
    quality["actions"].append(
        {
            "actionId": "opportunity_001::title_optimizer",
            "opportunityId": "opportunity_001",
            "actionType": "title_optimizer",
            "readiness": "data_needed",
            "hiddenReason": "missing_title_conversion_data",
            "readinessReasons": ["缺少标题点击、加购、成交同口径数据，暂不能作为可立即行动。"],
            "actionSpecificityStatus": "needs_action_specific_proof",
            "targetObjectCount": 1,
            "benchmarkObjectCount": 1,
            "actionSpecificEvidenceCount": 0,
            "opportunityEvidenceCount": 2,
            "missingProofTasks": ["补标题 AB 样本和同口径点击、加购、成交数据"],
            "dataRequirements": ["标题点击/加购/成交数据", "当前标题与竞品标题对照"],
            "analysisNeeded": ["按相同流量口径比较标题表达效果"],
            "validationMetric": {"intent": "点击率、加购率、成交率"},
            "exitCriteria": {"intent": "同流量下点击/加购无改善时停止放大"},
        }
    )
    quality["actions"].append(
        {
            "actionId": "standalone::link_fission",
            "opportunityId": "",
            "actionType": "link_fission",
            "readiness": "action_ready",
            "hiddenReason": "standalone_without_opportunity",
            "readinessReasons": ["未绑定机会，不得进入业务简报动作卡区。"],
            "dataRequirements": [],
            "analysisNeeded": [],
            "validationMetric": {"intent": "点击率"},
            "exitCriteria": {"intent": "无差异停止"},
        }
    )
    write_json(quality_path, quality)

    result = subprocess.run(
        [PYTHON, str(BUSINESS_BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    doc = json.loads((artifact_root / "opportunity/business_brief.json").read_text(encoding="utf-8"))
    html = (artifact_root / "opportunity/business_brief.html").read_text(encoding="utf-8")
    md = (artifact_root / "opportunity/business_brief.md").read_text(encoding="utf-8")
    readability = json.loads(
        (artifact_root / "opportunity/business_brief_readability_report.json").read_text(encoding="utf-8")
    )

    assert doc["sourceRefs"]["actionQualityReportRef"] == "opportunity/action_quality_report.json"
    assert all(card.get("actionReadiness") in {"action_ready", "proof_ready", "legacy_no_action_quality_match"} for card in doc["actionCards"])
    assert not any(
        card.get("opportunityId") == "opportunity_001" and card.get("title") == "动作卡：标题与首屏表达优化"
        for card in doc["actionCards"]
    )
    assert "standalone::link_fission" not in json.dumps(doc, ensure_ascii=False)

    material_text = json.dumps(doc["materialTodos"], ensure_ascii=False)
    assert "标题点击/加购/成交数据" in material_text
    assert "标题与首屏表达优化" in material_text
    assert readability["overallPass"] is True
    assert readability["blockedOrDataNeededInActionCardsCount"] == 0
    assert readability["standaloneActionLeakageCount"] == 0
    assert readability["hiddenActionCardCount"] >= 1


def test_business_brief_renders_visible_actions_directly_from_p2_action_candidates(tmp_path: Path) -> None:
    artifact_root = tmp_path / "g1"
    shutil.copytree(UPSTREAM, artifact_root)

    result = subprocess.run(
        [PYTHON, str(BUSINESS_BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    doc = json.loads((artifact_root / "opportunity/business_brief.json").read_text(encoding="utf-8"))
    readability = json.loads(
        (artifact_root / "opportunity/business_brief_readability_report.json").read_text(encoding="utf-8")
    )
    groups = doc["opportunityGroups"]["validatedOpportunities"]
    visible_action_cards = [
        card
        for group in groups
        for card in group.get("actionCards", [])
    ]

    assert doc["sourceRefs"]["actionCandidateMatrixRef"] == "opportunity/action_candidate_matrix.json"
    assert readability["phase"] == "TP-P2-5a-direct-p2-action-rendering"
    assert readability["sourceRefs"]["actionCandidateMatrixRef"] == "opportunity/action_candidate_matrix.json"
    assert visible_action_cards
    assert all(card.get("actionId") for card in visible_action_cards)
    assert all(card.get("actionType") for card in visible_action_cards)
    assert all(card.get("readinessSource") == "action_quality_report" for card in visible_action_cards)
    assert all(card.get("actionReadiness") in {"action_ready", "proof_ready"} for card in visible_action_cards)
    assert "legacy_no_action_quality_match" not in readability["actionReadinessDistribution"]
    assert readability["legacyNoActionQualityMatchCount"] == 0
