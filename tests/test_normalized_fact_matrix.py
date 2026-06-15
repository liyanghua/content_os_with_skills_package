from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py"
EVIDENCE_BUILDER = ROOT / "skills/core/evidence-pack/scripts/build_evidence_pack.py"
PYTHON = sys.executable


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def synthetic_evidence_pack() -> dict:
    return {
        "evidencePackId": "pack_test",
        "taskId": "task_test",
        "skillName": "evidence-pack",
        "createdAt": "2026-06-10T00:00:00+00:00",
        "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
        "evidenceBlocks": [
            {
                "evidenceId": "ev_comment",
                "type": "commentEvidence",
                "subType": "platform_comment",
                "entityType": "comment",
                "factType": "text",
                "signalRole": "verifiedDemand",
                "proofPower": "direct",
                "facts": {
                    "contentId": "note_1",
                    "commentId": "comment_1",
                    "content": "怕假发感，想要轻薄自然一点的刘海片",
                    "ipLocation": "浙江",
                },
                "metrics": {"likeCount": 9},
                "joinKeys": {
                    "contentId": "note_1",
                    "commentId": "comment_1",
                    "categoryId": "50023285",
                    "channel": "xhs",
                },
                "sourceRef": {"rawPath": "collection/comments.jsonl", "recordIndex": 0},
                "quality": {"confidence": "high", "limitations": []},
            },
            {
                "evidenceId": "ev_keyword",
                "type": "engagementEvidence",
                "subType": "industry_keyword_7d",
                "entityType": "keyword",
                "factType": "metric",
                "signalRole": "trendProxy",
                "proofPower": "proxy",
                "facts": {
                    "keyword": "高颅顶",
                    "categoryId": "50023285",
                    "searchPopularityRange": "5000 ~ 10000",
                },
                "metrics": {"searchPopularityStart": 5000},
                "joinKeys": {"keyword": "高颅顶", "categoryId": "50023285"},
                "sourceRef": {"rawPath": "shelf/raw/industry_keyword_7d.json", "recordIndex": 0},
                "quality": {"confidence": "medium", "limitations": ["proxy only"]},
            },
            {
                "evidenceId": "ev_own_metric",
                "type": "enterpriseEvidence",
                "subType": "own_product_performance",
                "entityType": "metric",
                "factType": "metric",
                "signalRole": "reverseEvidence",
                "proofPower": "reverse",
                "facts": {"goodsId": "own_1", "payPercent": "0.0909", "visitors": "11"},
                "metrics": {"visitors": "11"},
                "joinKeys": {"goodsId": "own_1", "categoryId": "50023285", "dateRange": "2026-05-13"},
                "sourceRef": {"rawPath": "shelf/raw/own_metrics.json", "recordIndex": 0},
                "quality": {"confidence": "high", "limitations": []},
            },
            {
                "evidenceId": "ev_persona",
                "type": "socialPersonaEvidence",
                "subType": "social_persona_segment",
                "entityType": "userPersona",
                "factType": "aggregate",
                "signalRole": "audienceLaneSupport",
                "proofPower": "context",
                "facts": {
                    "segmentId": "persona_1",
                    "laneKey": "audience:hair_volume_anxiety",
                    "coreNeeds": ["发量焦虑", "自然无痕"],
                    "scenes": ["通勤快速出门"],
                },
                "metrics": {"sampleUserCount": 12},
                "joinKeys": {"segmentId": "persona_1", "laneKey": "audience:hair_volume_anxiety", "channel": "xhs"},
                "sourceRef": {"rawPath": "insight/social_persona_segments.json", "segmentId": "persona_1"},
                "quality": {"confidence": "medium", "limitations": []},
            },
        ],
    }


def test_normalized_fact_matrix_groups_facts_without_reclassifying_truth(tmp_path: Path) -> None:
    artifact_root = tmp_path / "task"
    write_json(artifact_root / "evidence/evidence_pack.json", synthetic_evidence_pack())

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    matrix = json.loads((artifact_root / "insight/normalized_fact_matrix.json").read_text(encoding="utf-8"))

    assert matrix["schemaVersion"] == "0.1.0"
    assert matrix["inputRefs"]["evidencePackRef"] == "evidence/evidence_pack.json"
    assert len(matrix["factRows"]) == 4
    assert matrix["quality"]["factRowCount"] == 4
    assert matrix["quality"]["missingJoinKeyCount"] == 0
    assert matrix["quality"]["directDemandFactCount"] == 1
    assert matrix["quality"]["reverseEvidenceCount"] == 1
    assert matrix["quality"]["personaFactCount"] == 1
    assert matrix["quality"]["keywordProxyFactCount"] == 1

    groups = matrix["factGroups"]
    assert groups["demandFacts"] == ["fact_00001"]
    assert groups["keywordProxyFacts"] == ["fact_00002"]
    assert groups["reverseEvidenceFacts"] == ["fact_00003"]
    assert groups["audienceFacts"] == ["fact_00004"]
    assert groups["scenarioFacts"] == ["fact_00004"]
    assert groups["keywordProxyFacts"][0] not in groups["demandFacts"]

    comment_row = matrix["factRows"][0]
    assert comment_row["evidenceId"] == "ev_comment"
    assert comment_row["signalRole"] == "verifiedDemand"
    assert comment_row["proofPower"] == "direct"
    assert "轻薄自然一点的刘海片" in comment_row["textTerms"]
    assert comment_row["entityKey"] == "comment:comment_1"

    keyword_row = matrix["factRows"][1]
    assert keyword_row["signalRole"] == "trendProxy"
    assert keyword_row["proofPower"] == "proxy"
    assert keyword_row["entityKey"] == "keyword:高颅顶"
    assert keyword_row["candidateLaneTags"] == ["高颅顶"]

    assert matrix["entityIndex"]["keyword:高颅顶"] == ["fact_00002"]
    assert "高颅顶" in matrix["laneTermIndex"]
    assert matrix["proofPowerSummary"]["direct"] == 1
    assert matrix["proofPowerSummary"]["proxy"] == 1
    assert matrix["proofPowerSummary"]["reverse"] == 1
    assert matrix["proofPowerSummary"]["context"] == 1
    assert matrix["lineage"]["upstream"][0]["path"] == "evidence/evidence_pack.json"


def test_normalized_fact_matrix_groups_persona_ingested_by_evidence_pack(tmp_path: Path) -> None:
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"taskId": "task_persona_matrix", "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"}},
    )
    write_json(
        artifact_root / "category/content_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "evidenceCandidates": [
                {
                    "candidateId": "comment_001",
                    "evidenceType": "commentEvidence",
                    "subType": "platform_comment",
                    "sourceRef": {"platform": "xhs", "contentId": "note_1", "commentId": "c_1"},
                    "facts": {"contentId": "note_1", "commentId": "c_1", "content": "通勤想要高颅顶但怕假发感"},
                }
            ],
        },
    )
    write_json(
        artifact_root / "insight/social_persona_segments.json",
        {
            "schemaVersion": "0.1.0",
            "sourcePlatform": "xhs",
            "segments": [
                {
                    "personaId": "persona_commute_hair_volume",
                    "name": "发量焦虑通勤用户",
                    "coreNeeds": ["发量焦虑", "自然无痕"],
                    "scenes": ["通勤快速出门"],
                    "purchaseBarriers": ["怕假发感"],
                    "keywords": ["高颅顶"],
                    "quality": {"sampleUserCount": 18, "sampledHistoryNoteCount": 240},
                }
            ],
            "quality": {"sampleUserCount": 18, "sampledHistoryNoteCount": 240},
        },
    )

    pack_result = subprocess.run(
        [PYTHON, str(EVIDENCE_BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    assert pack_result.returncode == 0, pack_result.stderr + pack_result.stdout

    matrix_result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    assert matrix_result.returncode == 0, matrix_result.stderr + matrix_result.stdout
    matrix = json.loads((artifact_root / "insight/normalized_fact_matrix.json").read_text(encoding="utf-8"))

    assert matrix["quality"]["personaFactCount"] == 3
    assert len(matrix["factGroups"]["audienceFacts"]) >= 1
    assert len(matrix["factGroups"]["scenarioFacts"]) >= 1
    assert "userPersona:persona_commute_hair_volume" in matrix["entityIndex"]
    assert "通勤快速出门" in matrix["laneTermIndex"]
    assert "demandStrength" not in json.dumps(
        [row for row in matrix["factRows"] if row["entityType"] == "userPersona"],
        ensure_ascii=False,
    )


def test_normalized_fact_matrix_excludes_own_goods_from_competitor_facts(tmp_path: Path) -> None:
    artifact_root = tmp_path / "task"
    pack = synthetic_evidence_pack()
    pack["evidenceBlocks"] = [
        {
            "evidenceId": "ev_shelf_own",
            "type": "shelfEvidence",
            "subType": "monthly_top_goods",
            "entityType": "product",
            "factType": "metric",
            "signalRole": "shelfCoverage",
            "proofPower": "proxy",
            "facts": {"goodsId": "own_1", "goodsName": "自有商品也在市场榜单"},
            "metrics": {"salesRevenue": "1000"},
            "joinKeys": {"goodsId": "own_1", "categoryId": "50023285"},
            "sourceRef": {"rawPath": "shelf/raw/monthly_top_goods.json", "recordIndex": 0},
            "quality": {"confidence": "medium", "limitations": []},
        },
        {
            "evidenceId": "ev_own_product",
            "type": "enterpriseEvidence",
            "subType": "own_product",
            "entityType": "product",
            "factType": "aggregate",
            "signalRole": "ownCoverage",
            "proofPower": "context",
            "facts": {"goodsId": "own_1", "goodsName": "自有商品"},
            "metrics": {},
            "joinKeys": {"goodsId": "own_1", "categoryId": "50023285"},
            "sourceRef": {"rawPath": "shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json", "recordIndex": 0},
            "quality": {"confidence": "high", "limitations": []},
        },
        {
            "evidenceId": "ev_shelf_competitor",
            "type": "shelfEvidence",
            "subType": "monthly_top_goods",
            "entityType": "product",
            "factType": "metric",
            "signalRole": "shelfCoverage",
            "proofPower": "proxy",
            "facts": {"goodsId": "comp_1", "goodsName": "竞品商品"},
            "metrics": {"salesRevenue": "2000"},
            "joinKeys": {"goodsId": "comp_1", "categoryId": "50023285"},
            "sourceRef": {"rawPath": "shelf/raw/monthly_top_goods.json", "recordIndex": 1},
            "quality": {"confidence": "medium", "limitations": []},
        },
    ]
    write_json(artifact_root / "evidence/evidence_pack.json", pack)

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    matrix = json.loads((artifact_root / "insight/normalized_fact_matrix.json").read_text(encoding="utf-8"))
    rows_by_fact = {row["factId"]: row for row in matrix["factRows"]}

    competitor_goods_ids = {
        rows_by_fact[fact_id]["joinKeys"].get("goodsId")
        for fact_id in matrix["factGroups"]["competitorFacts"]
    }
    own_goods_ids = {
        rows_by_fact[fact_id]["joinKeys"].get("goodsId")
        for fact_id in matrix["factGroups"]["ownCoverageFacts"]
    }

    assert own_goods_ids == {"own_1"}
    assert "own_1" not in competitor_goods_ids
    assert "comp_1" in competitor_goods_ids
    assert matrix["quality"]["ownGoodsExcludedFromCompetitorCount"] == 1


def test_normalized_fact_matrix_groups_own_competitor_proof_gap_as_reverse_fact(tmp_path: Path) -> None:
    artifact_root = tmp_path / "task"
    pack = synthetic_evidence_pack()
    pack["categoryProfile"] = {"categoryId": "201829521", "categoryName": "入户地垫"}
    pack["evidenceBlocks"] = [
        {
            "evidenceId": "ev_proof_gap",
            "type": "gapEvidence",
            "subType": "own_competitor_proof_gap",
            "entityType": "gap",
            "factType": "diagnosticGap",
            "signalRole": "reverseEvidence",
            "proofPower": "reverse",
            "facts": {
                "categoryId": "201829521",
                "gapType": "own_competitor_proof_gap",
                "proofKey": "slip_proof",
                "proofLabel": "防滑证明",
                "gapReason": "竞品高频表达防滑，当前自有商品文本未覆盖该证明。",
                "ownGoodsIds": ["own_1"],
                "competitorGoodsIds": ["comp_1", "comp_2"],
            },
            "metrics": {"competitorCoverageCount": 2, "ownCoverageCount": 0},
            "joinKeys": {
                "gapType": "own_competitor_proof_gap",
                "proofKey": "slip_proof",
                "categoryId": "201829521",
            },
            "sourceRef": {"rawPath": "shelf/own_competitor_proof_matrix.json", "aggregateKey": "proofKey:slip_proof"},
            "quality": {"confidence": "high", "limitations": []},
        }
    ]
    write_json(artifact_root / "evidence/evidence_pack.json", pack)

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    matrix = json.loads((artifact_root / "insight/normalized_fact_matrix.json").read_text(encoding="utf-8"))
    assert matrix["quality"]["reverseEvidenceCount"] == 1
    assert matrix["factGroups"]["reverseEvidenceFacts"] == ["fact_00001"]
    row = matrix["factRows"][0]
    assert row["entityKey"] == "gap:own_competitor_proof_gap"
    assert "防滑证明" in row["textTerms"]
    assert row["metricValues"]["competitorCoverageCount"] == 2


def test_normalized_fact_matrix_reports_missing_join_keys(tmp_path: Path) -> None:
    artifact_root = tmp_path / "task"
    pack = synthetic_evidence_pack()
    pack["evidenceBlocks"][0]["joinKeys"] = {}
    write_json(artifact_root / "evidence/evidence_pack.json", pack)

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    matrix = json.loads((artifact_root / "insight/normalized_fact_matrix.json").read_text(encoding="utf-8"))
    assert matrix["quality"]["missingJoinKeyCount"] == 1
    assert matrix["quality"]["missingJoinKeyEvidenceIds"] == ["ev_comment"]


def test_normalized_fact_matrix_cli_fails_when_evidence_pack_missing(tmp_path: Path) -> None:
    artifact_root = tmp_path / "task"

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode != 0
    assert "evidence_pack.json not found" in result.stderr
