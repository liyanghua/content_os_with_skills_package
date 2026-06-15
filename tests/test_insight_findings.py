from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
OPTIMIZER = ROOT / "skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py"
UPSTREAM = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_minimal_optimizer_inputs(artifact_root: Path) -> None:
    write_json(
        artifact_root / "strategy/category_profile.json",
        {
            "categoryId": "50023285",
            "categoryName": "刘海片",
            "opportunityLaneTaxonomy": {
                "audienceLanes": [{"laneKey": "hair_volume", "label": "发量焦虑用户", "terms": ["发量焦虑", "高颅顶"]}],
                "scenarioLanes": [{"laneKey": "commute", "label": "通勤快速出门", "terms": ["通勤快速出门"]}],
                "hairTypeLanes": [{"laneKey": "hair_parting", "label": "发缝/头顶问题", "terms": ["发缝", "高颅顶"]}],
                "craftLanes": [{"laneKey": "thin_base", "label": "轻薄无边", "terms": ["轻薄", "无边"]}],
                "styleLanes": [{"laneKey": "natural", "label": "自然无感", "terms": ["自然", "假发感"]}],
            },
        },
    )
    write_json(artifact_root / "strategy/resolved_parameter_pack.json", {"taskId": artifact_root.name})
    write_json(artifact_root / "insight/candidate_opportunity_cards.json", {"candidateOpportunityCards": []})
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "taskId": artifact_root.name,
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "evidenceBlocks": [
                {
                    "evidenceId": "ev_comment_1",
                    "type": "commentEvidence",
                    "subType": "platform_comment",
                    "claim": "发量焦虑用户通勤快速出门想要高颅顶，但怕假发感、厚重、不自然。",
                    "facts": {"content": "发量焦虑 通勤快速出门 高颅顶 发缝 轻薄 无边 怕假发感 厚重 不自然"},
                },
                {
                    "evidenceId": "ev_keyword_1",
                    "type": "engagementEvidence",
                    "subType": "industry_keyword_7d",
                    "claim": "高颅顶关键词增长。",
                    "facts": {"keyword": "高颅顶"},
                },
            ],
        },
    )


def write_normalized_matrix(artifact_root: Path) -> None:
    rows = [
        {
            "factId": "fact_comment_1",
            "evidenceId": "ev_comment_1",
            "entityType": "comment",
            "signalRole": "verifiedDemand",
            "proofPower": "direct",
            "textTerms": "发量焦虑 通勤快速出门 高颅顶 发缝 轻薄无边 怕假发感 厚重 不自然",
            "metricValues": {"likeCount": 8},
            "joinKeys": {"contentId": "note_1", "commentId": "c_1", "channel": "xhs"},
            "candidateLaneTags": ["发量焦虑", "通勤快速出门", "高颅顶", "轻薄无边"],
            "factPayload": {"content": "怕假发感，厚重，不自然"},
            "confidence": "high",
        },
        {
            "factId": "fact_keyword_1",
            "evidenceId": "ev_keyword_1",
            "entityType": "keyword",
            "signalRole": "trendProxy",
            "proofPower": "proxy",
            "textTerms": "高颅顶",
            "metricValues": {"searchPopularity": 9000, "goodsCount": 12},
            "joinKeys": {"keyword": "高颅顶", "channel": "xhs"},
            "candidateLaneTags": ["高颅顶"],
            "factPayload": {"keyword": "高颅顶"},
            "confidence": "medium",
        },
        {
            "factId": "fact_keyword_2",
            "evidenceId": "ev_keyword_2",
            "entityType": "keyword",
            "signalRole": "trendProxy",
            "proofPower": "proxy",
            "textTerms": "遮白发",
            "metricValues": {"searchPopularity": 6000, "goodsCount": 8},
            "joinKeys": {"keyword": "遮白发", "channel": "xhs"},
            "candidateLaneTags": ["遮白发"],
            "factPayload": {"keyword": "遮白发"},
            "confidence": "medium",
        },
        {
            "factId": "fact_persona_1",
            "evidenceId": "ev_persona_1",
            "entityType": "userPersona",
            "signalRole": "audienceLaneSupport",
            "proofPower": "context",
            "textTerms": "发量焦虑 / 自然无痕 / 通勤快速出门 / 怕假发感",
            "metricValues": {"sampleUserCount": 20, "sampledHistoryNoteCount": 180, "genderRatio": "女95% / 男5%"},
            "joinKeys": {"segmentId": "persona_1", "laneKey": "persona:audience", "channel": "xhs"},
            "candidateLaneTags": ["发量焦虑", "自然无痕", "通勤快速出门", "怕假发感"],
            "factPayload": {
                "audienceProfileDistribution": {"gender": {"女": 0.95, "男": 0.05}, "ageTags": {"25-34": 0.55}},
                "coreNeeds": ["发量焦虑", "自然无痕"],
                "scenes": ["通勤快速出门"],
                "purchaseBarriers": ["怕假发感"],
            },
            "confidence": "medium",
        },
    ]
    write_json(
        artifact_root / "insight/normalized_fact_matrix.json",
        {
            "schemaVersion": "0.1.0",
            "taskId": artifact_root.name,
            "inputRefs": {"evidencePackRef": "evidence/evidence_pack.json"},
            "factRows": rows,
            "factGroups": {
                "demandFacts": ["fact_comment_1"],
                "audienceFacts": ["fact_persona_1"],
                "scenarioFacts": ["fact_persona_1"],
                "keywordProxyFacts": ["fact_keyword_1", "fact_keyword_2"],
                "shelfFacts": [],
                "competitorFacts": [],
                "ownCoverageFacts": [],
                "reverseEvidenceFacts": [],
                "dataGapFacts": [],
            },
            "quality": {"factRowCount": len(rows), "missingJoinKeyCount": 0},
        },
    )


def write_noisy_demand_matrix(artifact_root: Path) -> None:
    rows = [
        {
            "factId": "fact_noisy_1",
            "evidenceId": "ev_noisy_1",
            "entityType": "comment",
            "signalRole": "verifiedDemand",
            "proofPower": "direct",
            "textTerms": "流泪 流泪 黑脸 捂脸 黄脸祈祷 怕假发感 厚重 不自然 购买入口",
            "metricValues": {"likeCount": 40, "subCommentCount": 8},
            "joinKeys": {"contentId": "note_1", "commentId": "c_1", "channel": "dy"},
            "candidateLaneTags": [],
            "factPayload": {"content": "流泪流泪黑脸捂脸，怕假发感，太厚重，不自然，购买入口在哪里"},
            "confidence": "high",
        },
        {
            "factId": "fact_noisy_2",
            "evidenceId": "ev_noisy_2",
            "entityType": "comment",
            "signalRole": "verifiedDemand",
            "proofPower": "direct",
            "textTerms": "流泪 泪奔 笑哭 可怜 色差 色号 轻薄 高颅顶",
            "metricValues": {"likeCount": 25, "subCommentCount": 3},
            "joinKeys": {"contentId": "note_2", "commentId": "c_2", "channel": "dy"},
            "candidateLaneTags": [],
            "factPayload": {"content": "泪奔笑哭可怜，色差太大，想要色号清楚、轻薄、高颅顶"},
            "confidence": "high",
        },
        {
            "factId": "fact_keyword_noise",
            "evidenceId": "ev_keyword_noise",
            "entityType": "keyword",
            "signalRole": "trendProxy",
            "proofPower": "proxy",
            "textTerms": "高颅顶",
            "metricValues": {"searchPopularity": 5000},
            "joinKeys": {"keyword": "高颅顶"},
            "candidateLaneTags": ["高颅顶"],
            "factPayload": {"keyword": "高颅顶"},
            "confidence": "medium",
        },
    ]
    write_json(
        artifact_root / "insight/normalized_fact_matrix.json",
        {
            "schemaVersion": "0.1.0",
            "taskId": artifact_root.name,
            "inputRefs": {"evidencePackRef": "evidence/evidence_pack.json"},
            "factRows": rows,
            "factGroups": {
                "demandFacts": ["fact_noisy_1", "fact_noisy_2"],
                "audienceFacts": [],
                "scenarioFacts": [],
                "keywordProxyFacts": ["fact_keyword_noise"],
                "shelfFacts": [],
                "competitorFacts": [],
                "ownCoverageFacts": [],
                "reverseEvidenceFacts": [],
                "dataGapFacts": [],
            },
            "quality": {"factRowCount": len(rows), "missingJoinKeyCount": 0},
        },
    )


def write_entryway_shelf_matrix(artifact_root: Path) -> None:
    write_json(
        artifact_root / "strategy/category_profile.json",
        {
            "category": {
                "categoryId": "201829521",
                "categoryName": "入户地垫",
                "industryId": "home_decor",
                "industryName": "家居饰品",
            },
            "keywordSeeds": ["入户地垫", "防滑地垫", "吸水地垫", "刮泥地垫", "可裁剪地垫"],
            "proofStandards": [
                {"proofKey": "anti_slip", "label": "防滑", "requiredEvidence": ["底部结构", "防滑反馈"]},
                {"proofKey": "water_absorption", "label": "吸水", "requiredEvidence": ["吸水演示", "湿鞋场景"]},
                {"proofKey": "mud_scraping", "label": "刮泥/除尘", "requiredEvidence": ["表面纹理", "泥沙场景"]},
                {"proofKey": "door_clearance", "label": "门缝高度", "requiredEvidence": ["厚度参数", "不卡门演示"]},
                {"proofKey": "easy_clean", "label": "易清洁", "requiredEvidence": ["冲洗/擦洗演示"]},
            ],
        },
    )
    write_json(artifact_root / "strategy/resolved_parameter_pack.json", {"taskId": artifact_root.name})
    write_json(artifact_root / "insight/candidate_opportunity_cards.json", {"candidateOpportunityCards": []})
    write_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "taskId": artifact_root.name,
            "evidenceBlocks": [
                {
                    "evidenceId": "ev_shelf_1",
                    "type": "shelfEvidence",
                    "subType": "monthly_top_goods",
                    "claim": "入户地垫货架集中在防滑、吸水、刮泥、可裁剪。",
                    "facts": {"title": "入户防滑吸水刮泥可裁剪地垫"},
                }
            ],
        },
    )
    rows = [
        {
            "factId": "fact_shelf_1",
            "evidenceId": "ev_shelf_1",
            "entityType": "goods",
            "signalRole": "shelfProxy",
            "proofPower": "proxy",
            "textTerms": "入户地垫 防滑 吸水 刮泥 除尘 门缝 可裁剪 易清洁",
            "metricValues": {"salesRevenue": 10000, "unitPrice": 39.9},
            "joinKeys": {"goodsId": "g_1", "keyword": "入户地垫"},
            "candidateLaneTags": ["防滑", "吸水", "刮泥", "门缝", "易清洁"],
            "factPayload": {"title": "入户防滑吸水刮泥可裁剪地垫"},
            "confidence": "medium",
        },
        {
            "factId": "fact_keyword_1",
            "evidenceId": "ev_keyword_1",
            "entityType": "keyword",
            "signalRole": "trendProxy",
            "proofPower": "proxy",
            "textTerms": "防滑地垫",
            "metricValues": {"aggregateRevenue": 30000, "goodsCount": 12},
            "joinKeys": {"keyword": "防滑地垫"},
            "candidateLaneTags": ["防滑"],
            "factPayload": {"keyword": "防滑地垫"},
            "confidence": "medium",
        },
    ]
    write_json(
        artifact_root / "insight/normalized_fact_matrix.json",
        {
            "schemaVersion": "0.1.0",
            "taskId": artifact_root.name,
            "inputRefs": {"evidencePackRef": "evidence/evidence_pack.json"},
            "factRows": rows,
            "factGroups": {
                "demandFacts": [],
                "audienceFacts": [],
                "scenarioFacts": [],
                "keywordProxyFacts": ["fact_keyword_1"],
                "shelfFacts": ["fact_shelf_1"],
                "competitorFacts": [],
                "ownCoverageFacts": [],
                "reverseEvidenceFacts": [],
                "dataGapFacts": [],
            },
            "quality": {"factRowCount": len(rows), "directDemandFactCount": 0, "proxyOnlyFactCount": len(rows)},
        },
    )


def test_optimizer_writes_machine_readable_insight_findings_from_normalized_matrix(tmp_path: Path) -> None:
    artifact_root = tmp_path / "synthetic_insight_findings"
    write_minimal_optimizer_inputs(artifact_root)
    write_normalized_matrix(artifact_root)

    result = subprocess.run(
        [PYTHON, str(OPTIMIZER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    findings_path = artifact_root / "insight/insight_findings.json"
    assert findings_path.exists()
    findings = load_json(findings_path)

    expected_arrays = [
        "demandConcentrations",
        "scenarioPreferences",
        "audienceProfileSignals",
        "purchaseBarriers",
        "negativeExpressionFindings",
        "keywordDemandSignals",
        "shelfGapFindings",
        "competitiveReferenceFindings",
        "ownCoverageFindings",
        "reverseEvidenceFindings",
        "dataGaps",
    ]
    for key in expected_arrays:
        assert isinstance(findings.get(key), list), key

    all_findings = [item for key in expected_arrays for item in findings[key]]
    required_fields = {
        "findingId",
        "findingType",
        "summary",
        "supportingFactRefs",
        "supportingEvidenceRefs",
        "proofPowerMix",
        "sampleStats",
        "metricStats",
        "proxyOnly",
        "confidence",
        "missingProofTasks",
        "reverseEvidenceRefs",
    }
    assert all_findings
    assert all(required_fields <= set(item) for item in all_findings)

    keyword_finding = findings["keywordDemandSignals"][0]
    assert keyword_finding["findingType"] == "keywordTrendProxy"
    assert keyword_finding["proxyOnly"] is True
    assert keyword_finding["proofPowerMix"]["proxy"] > 0
    assert "fact_keyword_1" in keyword_finding["supportingFactRefs"]
    demand_fact_refs = {
        fact_ref
        for item in findings["demandConcentrations"]
        for fact_ref in item["supportingFactRefs"]
    }
    assert "fact_keyword_1" not in demand_fact_refs

    barrier_summaries = " / ".join(item["summary"] for item in findings["purchaseBarriers"])
    assert "怕假发感" in barrier_summaries
    assert "厚重" in barrier_summaries
    assert findings["audienceProfileSignals"]
    assert findings["audienceProfileSignals"][0]["sampleStats"]["sampleUserCount"] == 20
    assert "opportunityScore" not in json.dumps(findings, ensure_ascii=False)
    assert "actionCards" not in json.dumps(findings, ensure_ascii=False)


def test_entryway_visual_proof_findings_use_category_proof_standards(tmp_path: Path) -> None:
    artifact_root = tmp_path / "entryway_visual_proof"
    write_entryway_shelf_matrix(artifact_root)

    result = subprocess.run(
        [PYTHON, str(OPTIMIZER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    findings = load_json(artifact_root / "insight/insight_findings.json")
    rendered = json.dumps(findings, ensure_ascii=False)
    for expected in ("防滑", "吸水", "刮泥", "门缝", "易清洁"):
        assert expected in rendered
    for forbidden in ("刘海", "假发", "高颅顶", "遮白发", "发缝", "网底", "真人试戴"):
        assert forbidden not in rendered

    visual = next(item for item in findings["shelfGapFindings"] if item["findingType"] == "visualProofGap")
    assert {"防滑", "吸水", "刮泥/除尘", "门缝高度", "易清洁"} <= set(visual["requiredProofSlots"])


def test_demand_concentration_filters_emotion_tokens_and_prioritizes_business_terms(tmp_path: Path) -> None:
    artifact_root = tmp_path / "synthetic_noisy_demand_terms"
    write_minimal_optimizer_inputs(artifact_root)
    write_noisy_demand_matrix(artifact_root)

    result = subprocess.run(
        [PYTHON, str(OPTIMIZER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    findings = load_json(artifact_root / "insight/insight_findings.json")
    demand = findings["demandConcentrations"][0]
    summary = demand["summary"]

    noise_terms = {"流泪", "黑脸", "捂脸", "泪奔", "黄脸祈祷", "可怜", "笑哭"}
    assert noise_terms.isdisjoint(set(demand["businessDemandTerms"]))
    assert noise_terms.isdisjoint(set(demand["topTerms"]))
    assert not any(term in summary for term in noise_terms)

    business_terms = set(demand["businessDemandTerms"])
    assert len(business_terms) >= 3
    assert {"怕假发感", "厚重", "不自然", "购买入口"} & business_terms
    assert set(demand["filteredNoiseTerms"]) >= {"流泪", "黑脸", "捂脸"}
    assert demand["termEvidenceStats"]
    first_stat = demand["termEvidenceStats"][0]
    assert {"term", "hitFactCount", "hitEvidenceCount", "likeCount", "score"} <= set(first_stat)


def test_wig_insight_findings_acceptance_counts(tmp_path: Path) -> None:
    artifact_root = tmp_path / "g1"
    shutil.copytree(UPSTREAM, artifact_root)

    result = subprocess.run(
        [PYTHON, str(OPTIMIZER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    findings = load_json(artifact_root / "insight/insight_findings.json")
    assert len(findings["purchaseBarriers"]) >= 1
    assert len(findings["keywordDemandSignals"]) >= 3
    demand = findings["demandConcentrations"][0]
    noise_terms = {"流泪", "黑脸", "捂脸", "泪奔", "黄脸祈祷", "可怜", "笑哭"}
    assert not any(term in demand["summary"] for term in noise_terms)
    assert len(demand["businessDemandTerms"]) >= 3
    assert set(demand["filteredNoiseTerms"]) & noise_terms
    assert demand["termEvidenceStats"]
