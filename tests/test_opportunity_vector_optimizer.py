from __future__ import annotations

import json
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
UPSTREAM = ROOT / "projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation"
OPTIMIZER = ROOT / "skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py"
VALIDATOR = ROOT / "skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py"
BUSINESS_BUILDER = ROOT / "skills/core/opportunity-reasoning-report/scripts/build_business_brief.py"


def run_optimizer(tmp_path: Path) -> Path:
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
    return artifact_root


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_optimizer_module():
    spec = importlib.util.spec_from_file_location("build_opportunity_vector_optimizer", OPTIMIZER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_lane_taxonomy_resolver_uses_nested_non_wig_category_profile_without_old_terms(tmp_path: Path) -> None:
    optimizer = load_optimizer_module()
    category_profile = {
        "category": {
            "categoryId": "201829521",
            "categoryName": "入户地垫",
            "industryId": "home_decor",
            "industryName": "家居饰品",
        },
        "keywordSeeds": ["入户地垫", "门口地垫", "玄关地垫", "防滑地垫", "吸水地垫", "刮泥地垫", "可裁剪地垫"],
        "proofStandards": [
            {"proofKey": "anti_slip", "label": "防滑", "requiredEvidence": ["材质/底部结构"]},
            {"proofKey": "water_absorption", "label": "吸水", "requiredEvidence": ["吸水演示素材"]},
            {"proofKey": "mud_scraping", "label": "刮泥/除尘", "requiredEvidence": ["表面纹理"]},
            {"proofKey": "door_clearance", "label": "门缝高度", "requiredEvidence": ["厚度参数"]},
        ],
    }

    taxonomy, fallback = optimizer.resolve_lane_taxonomy(category_profile, {}, tmp_path)

    rendered = json.dumps(taxonomy, ensure_ascii=False)
    assert taxonomy["categoryProfile"]["categoryId"] == "201829521"
    assert taxonomy["categoryProfile"]["categoryName"] == "入户地垫"
    for expected in ("防滑", "吸水", "刮泥", "门缝", "玄关", "可裁剪"):
        assert expected in rendered
    for forbidden in ("刘海", "假发", "高颅顶", "遮白发", "发缝"):
        assert forbidden not in rendered
    assert "categoryBootstrap" in fallback


def test_optimizer_generates_all_assessment_artifacts(tmp_path: Path) -> None:
    artifact_root = run_optimizer(tmp_path)

    expected = [
        "strategy/lane_taxonomy_resolved.json",
        "insight/lane_evidence_matrix.json",
        "insight/lane_opportunity_candidates.json",
        "insight/opportunity_vector_matrix.json",
        "insight/opportunity_optimization_result.json",
        "evaluation/opportunity_quality_report.json",
        "evaluation/opportunity_quality_report.html",
    ]
    for rel in expected:
        assert (artifact_root / rel).exists(), rel

    validator = subprocess.run(
        [PYTHON, str(VALIDATOR), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert validator.returncode == 0, validator.stdout + validator.stderr


def test_lane_evidence_matrix_tags_multisource_lanes_and_preserves_proxy_boundary(tmp_path: Path) -> None:
    artifact_root = run_optimizer(tmp_path)
    taxonomy = load(artifact_root / "strategy/lane_taxonomy_resolved.json")
    matrix = load(artifact_root / "insight/lane_evidence_matrix.json")

    for group in ("audienceLanes", "craftLanes", "styleLanes", "scenarioLanes", "hairTypeLanes"):
        assert taxonomy[group], f"{group} must not be empty"
        first = taxonomy[group][0]
        assert first["laneKey"]
        assert first["label"]
        assert first["terms"]

    tagged = matrix["taggedEvidence"]
    assert matrix["quality"]["laneCoverageRate"] > 0
    assert any(item["evidenceType"] == "commentEvidence" and item["laneTags"] for item in tagged)
    assert any(item["evidenceType"] == "shelfEvidence" and item["laneTags"] for item in tagged)
    proxy_items = [item for item in tagged if item.get("subType") == "keyword_price_demand_proxy"]
    assert proxy_items
    assert all("demandStrength" not in item.get("usableFor", []) for item in proxy_items)
    assert all(any(tag["signalRole"] == "proxySignal" for tag in item["laneTags"]) for item in proxy_items)
    for row in matrix["laneStats"]:
        for field in ("userEvidenceCount", "shelfEvidenceCount", "ownEvidenceCount", "proxyEvidenceCount", "proxyOnly"):
            assert field in row, f"{row['laneKey']} missing typed stat {field}"
    quality = matrix["quality"]
    for field in ("userEvidenceLaneCount", "shelfEvidenceLaneCount", "ownEvidenceLaneCount", "proxyEvidenceLaneCount"):
        assert field in quality


def test_lane_opportunity_candidates_are_generated_from_standard_lane_space(tmp_path: Path) -> None:
    artifact_root = run_optimizer(tmp_path)
    candidates_doc = load(artifact_root / "insight/lane_opportunity_candidates.json")
    vector_matrix = load(artifact_root / "insight/opportunity_vector_matrix.json")
    quality = load(artifact_root / "evaluation/opportunity_quality_report.json")

    candidates = candidates_doc["laneOpportunityCandidates"]
    assert candidates
    assert candidates_doc["quality"]["laneCandidateCount"] == len(candidates)
    assert candidates_doc["quality"]["legacyCandidateCardInput"] is True
    assert candidates_doc["inputRefs"]["candidateOpportunityCardsRef"] == "insight/candidate_opportunity_cards.json"
    assert any(candidate["sourceMode"] == "lane_enriched_from_candidate_cards" for candidate in candidates)

    for candidate in candidates:
        assert candidate["laneCandidateId"]
        assert candidate["businessReadinessSeed"] in {"validated", "candidate_needs_proof"}
        assert candidate["demandCluster"]
        assert candidate["painJob"]
        assert candidate["matchedLanes"]
        assert "audienceLanes" in candidate["matchedLanes"]
        assert "scenarioLanes" in candidate["matchedLanes"]
        assert "missingLanes" in candidate
        roles = candidate["evidenceRoles"]
        for field in ("userEvidenceCount", "shelfEvidenceCount", "ownEvidenceCount", "proxyEvidenceCount", "proxyOnly"):
            assert field in roles
        if roles["proxyOnly"]:
            assert candidate["businessReadinessSeed"] == "candidate_needs_proof"

    assert any(
        lane.get("laneKey") == "purchase_entry_scene"
        for candidate in candidates
        for lane in candidate["matchedLanes"].get("scenarioLanes", [])
    )
    vectors = vector_matrix["opportunityVectors"]
    assert all(vector.get("sourceMode") != "legacy_candidate_card_only" for vector in vectors)
    for vector in vectors:
        lane_summary = vector.get("laneSummary")
        assert isinstance(lane_summary, dict)
        assert lane_summary.get("matchedLanes")
        assert vector["dimensions"]["scenarioPersona"]["value"] != vector["dimensions"]["demandCluster"]["value"]
        assert vector["dimensions"]["painJob"]["value"] != vector["dimensions"]["demandCluster"]["value"]

    current = quality["current"]
    for field in ("laneCandidateCount", "proxyOnlyCandidateCount", "validatedLaneCoverageRate", "duplicateByLaneOverlapRate"):
        assert field in current


def test_tp_p1_5_lane_first_discovery_adds_demand_buckets_and_identity_keys(tmp_path: Path) -> None:
    artifact_root = run_optimizer(tmp_path)
    candidates_doc = load(artifact_root / "insight/lane_opportunity_candidates.json")
    vector_matrix = load(artifact_root / "insight/opportunity_vector_matrix.json")
    optimization = load(artifact_root / "insight/opportunity_optimization_result.json")
    quality = load(artifact_root / "evaluation/opportunity_quality_report.json")

    candidates = candidates_doc["laneOpportunityCandidates"]
    assert any(candidate["sourceMode"] == "lane_space_discovery" for candidate in candidates)
    assert candidates_doc["quality"]["legacyCardDerivedCandidateRate"] <= 0.50

    demand_classification = candidates_doc["demandClassification"]
    bucket_ids = {bucket["bucketId"] for bucket in demand_classification["buckets"]}
    assert {"purchase_entry", "price_barrier", "naturalness_quality", "hair_problem"} <= bucket_ids
    assert demand_classification["termToBucket"]["链接"] == "purchase_entry"
    assert demand_classification["termToBucket"]["贵"] == "price_barrier"

    for candidate in candidates:
        assert candidate["demandBucket"]
        assert candidate["demandClusterId"]
        assert candidate["opportunityIdentityKey"]
        assert candidate["identityComponents"]

    vectors = vector_matrix["opportunityVectors"]
    assert all(vector.get("opportunityIdentityKey") for vector in vectors)
    assert all(vector.get("identityComponents") for vector in vectors)
    assert len({vector["opportunityIdentityKey"] for vector in vectors}) >= 2

    metrics = optimization["metrics"]
    assert metrics["validDistinctOpportunityCount"] >= 2
    assert metrics["distinctOpportunityRate"] >= 0.70
    assert metrics["legacyCardDerivedCandidateRate"] <= 0.50
    assert metrics["qualifiedOpportunityRate"] >= 0.30
    assert quality["current"]["validDistinctOpportunityCount"] == metrics["validDistinctOpportunityCount"]
    assert quality["current"]["distinctOpportunityRate"] == metrics["distinctOpportunityRate"]


def test_tp_p1_6_validated_opportunities_have_verifiable_action_candidates(tmp_path: Path) -> None:
    artifact_root = run_optimizer(tmp_path)
    vector_matrix = load(artifact_root / "insight/opportunity_vector_matrix.json")
    optimization = load(artifact_root / "insight/opportunity_optimization_result.json")
    quality = load(artifact_root / "evaluation/opportunity_quality_report.json")

    validated = optimization["validatedOpportunities"]
    assert validated
    forbidden_p2_fields = {
        "actionEvidenceBundle",
        "targetObjects",
        "benchmarkObjects",
        "validationMetric",
        "exitCriteria",
        "readiness",
    }
    for item in validated:
        candidates = item.get("verifiableActionCandidates")
        assert isinstance(candidates, list) and candidates, item["opportunityId"]
        action_types = {candidate["actionType"] for candidate in candidates}
        assert action_types <= {
            "title_optimizer",
            "main_image_spec",
            "detail_page_builder",
            "content_script",
            "link_fission",
            "new_product_validation",
            "modify_product",
        }
        assert any(candidate["reasonFromOpportunity"] for candidate in candidates)
        assert any(candidate["targetObjectHint"] for candidate in candidates)
        assert any(candidate["validationMetricIntent"] for candidate in candidates)
        for candidate in candidates:
            assert candidate["actionIntentId"].startswith(f"{item['opportunityId']}::")
            assert candidate["readinessSeed"] in {
                "likely_ready",
                "needs_proof",
                "needs_data",
                "blocked_by_missing_object",
                "blocked_by_low_score",
            }
            assert candidate["requiredEvidenceRoles"]
            assert candidate["expectedBusinessEffect"]
            assert candidate["exitCriteriaIntent"]
            assert not (forbidden_p2_fields & set(candidate))

    vector_candidates = {
        vector["opportunityId"]: vector.get("verifiableActionCandidates")
        for vector in vector_matrix["opportunityVectors"]
        if vector.get("businessReadinessSeed") == "validated"
    }
    assert all(isinstance(value, list) and value for value in vector_candidates.values())

    assert optimization["metrics"]["validatedOpportunityWithCandidateRate"] == 1.0
    assert quality["current"]["validatedOpportunityWithCandidateRate"] == 1.0
    assert all(
        item["status"] != "validated" or item.get("verifiableActionCandidates")
        for item in optimization["opportunities"]
    )


def test_tp_p1_6_action_intents_are_bucket_specific(tmp_path: Path) -> None:
    artifact_root = run_optimizer(tmp_path)
    optimization = load(artifact_root / "insight/opportunity_optimization_result.json")

    actions_by_bucket = {
        item["demandBucket"]: [candidate["actionType"] for candidate in item["verifiableActionCandidates"]]
        for item in optimization["validatedOpportunities"]
    }

    assert actions_by_bucket["purchase_entry"] == ["link_fission", "title_optimizer", "content_script"]
    assert actions_by_bucket["price_barrier"][0] == "title_optimizer"
    assert "main_image_spec" in actions_by_bucket["naturalness_quality"]
    assert "detail_page_builder" in actions_by_bucket["hair_problem"]
    assert "modify_product" in actions_by_bucket["legacy_recall_anchor"]
    assert len({tuple(value) for value in actions_by_bucket.values()}) >= 4


def write_minimal_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_entryway_optimizer_inputs(artifact_root: Path) -> None:
    write_minimal_json(
        artifact_root / "strategy/category_profile.json",
        {
            "category": {
                "categoryId": "201829521",
                "categoryName": "入户地垫",
                "industryId": "home_decor",
                "industryName": "家居饰品",
            },
            "keywordSeeds": ["入户地垫", "门口地垫", "防滑地垫", "吸水地垫", "刮泥地垫", "可裁剪地垫"],
            "proofStandards": [
                {"proofKey": "anti_slip", "label": "防滑", "requiredEvidence": ["底部结构", "防滑反馈"]},
                {"proofKey": "water_absorption", "label": "吸水", "requiredEvidence": ["吸水演示", "湿鞋场景"]},
                {"proofKey": "mud_scraping", "label": "刮泥/除尘", "requiredEvidence": ["表面纹理", "泥沙场景"]},
                {"proofKey": "door_clearance", "label": "门缝高度", "requiredEvidence": ["厚度参数", "不卡门演示"]},
                {"proofKey": "easy_clean", "label": "易清洁", "requiredEvidence": ["冲洗/擦洗演示"]},
            ],
        },
    )
    write_minimal_json(artifact_root / "strategy/resolved_parameter_pack.json", {"taskId": artifact_root.name})
    write_minimal_json(
        artifact_root / "insight/candidate_opportunity_cards.json",
        {
            "qualityEval": {"overallPass": False},
            "candidateOpportunityCards": [
                {
                    "opportunityId": "legacy_bad_001",
                    "title": "待验证：假发发缝遮白发占位候选",
                    "thesis": {
                        "validatedDemand": "遮白发和修饰发缝",
                        "supplyGap": "缺少发缝/网底证明",
                        "proofGap": "缺少发量证据",
                    },
                }
            ],
        },
    )
    write_minimal_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "taskId": artifact_root.name,
            "evidenceBlocks": [
                {
                    "evidenceId": "ev_shelf_1",
                    "type": "shelfEvidence",
                    "subType": "monthly_top_goods",
                    "claim": "入户地垫货架集中在防滑、吸水、刮泥、门缝高度和可裁剪。",
                    "facts": {"title": "入户门口防滑吸水刮泥可裁剪地垫", "salesRevenue": 10000},
                },
                {
                    "evidenceId": "ev_keyword_1",
                    "type": "engagementEvidence",
                    "subType": "industry_keyword_7d",
                    "usableFor": ["trendStrength"],
                    "claim": "防滑地垫关键词代理信号。",
                    "facts": {"keyword": "防滑地垫", "aggregateRevenue": 30000},
                },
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
            "textTerms": "入户地垫 门口 玄关 防滑 吸水 刮泥 除尘 门缝 厚度 可裁剪 易清洁",
            "metricValues": {"salesRevenue": 10000, "unitPrice": 39.9},
            "joinKeys": {"goodsId": "g_1", "keyword": "入户地垫"},
            "candidateLaneTags": ["防滑", "吸水", "刮泥", "门缝", "易清洁"],
            "factPayload": {"title": "入户门口防滑吸水刮泥可裁剪地垫"},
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
    write_minimal_json(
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
                "competitorFacts": ["fact_shelf_1"],
                "ownCoverageFacts": [],
                "reverseEvidenceFacts": [],
                "dataGapFacts": [],
            },
            "quality": {"factRowCount": len(rows), "directDemandFactCount": 0, "proxyOnlyFactCount": len(rows)},
        },
    )


def write_social_persona_segments(artifact_root: Path) -> None:
    write_minimal_json(
        artifact_root / "insight/social_persona_segments.json",
        {
            "schemaVersion": "0.1.0",
            "taskId": artifact_root.name,
            "sourcePlatform": "xhs",
            "segments": [
                {
                    "personaId": "persona_commute_hair_volume",
                    "name": "发量焦虑通勤用户",
                    "coreNeeds": ["发量焦虑", "自然无痕"],
                    "scenes": ["通勤快速出门", "职场近景不穿帮"],
                    "purchaseBarriers": ["怕假发感"],
                    "keywords": ["高颅顶"],
                    "evidenceRoles": ["audienceLaneSupport", "scenarioPreference"],
                    "quality": {
                        "sampleUserCount": 18,
                        "sampledHistoryNoteCount": 240,
                        "filteredMerchantCount": 3,
                        "dataGaps": [],
                    },
                    "confidence": "medium",
                }
            ],
            "quality": {
                "sampleUserCount": 18,
                "sampledHistoryNoteCount": 240,
                "filteredMerchantCount": 3,
                "dataGaps": [],
            },
        },
    )


def test_lane_discovery_can_create_candidates_without_existing_opportunity_cards(tmp_path: Path) -> None:
    artifact_root = tmp_path / "synthetic_lane_discovery"
    write_minimal_json(
        artifact_root / "strategy/category_profile.json",
        {
            "categoryId": "50023285",
            "categoryName": "刘海片",
            "opportunityLaneTaxonomy": {
                "audienceLanes": [
                    {"laneKey": "white_hair_users", "label": "遮白发人群", "terms": ["遮白发", "白发"]},
                    {"laneKey": "style_tryout_users", "label": "年轻风格尝鲜人群", "terms": ["旅行拍照", "空气刘海", "上镜"]},
                ],
                "scenarioLanes": [
                    {"laneKey": "commute_fast_out", "label": "通勤快速出门", "terms": ["通勤快速出门", "快速出门"]},
                    {"laneKey": "travel_photo", "label": "旅行拍照", "terms": ["旅行拍照", "上镜"]},
                    {"laneKey": "wedding_proxy_scene", "label": "婚礼约会", "terms": ["婚礼约会"]},
                ],
                "hairTypeLanes": [
                    {"laneKey": "white_hair_issue", "label": "白发问题", "terms": ["遮白发", "白发"]},
                    {"laneKey": "hair_volume_issue", "label": "发量焦虑", "terms": ["发量焦虑", "防脱"]},
                ],
                "craftLanes": [
                    {"laneKey": "thin_invisible_base", "label": "轻薄无边", "terms": ["轻薄无边", "不厚重"]},
                ],
                "styleLanes": [
                    {"laneKey": "natural_style", "label": "自然无感", "terms": ["自然无感", "假发感"]},
                    {"laneKey": "air_bangs", "label": "空气刘海", "terms": ["空气刘海"]},
                ],
            },
        },
    )
    write_minimal_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {"taskId": "synthetic_lane_discovery"},
    )
    write_minimal_json(
        artifact_root / "insight/candidate_opportunity_cards.json",
        {"taskId": "synthetic_lane_discovery", "candidateOpportunityCards": []},
    )
    write_minimal_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "taskId": "synthetic_lane_discovery",
            "evidenceBlocks": [
                {
                    "evidenceId": "cmt_commute_001",
                    "type": "commentEvidence",
                    "subType": "comment",
                    "usableFor": ["demandStrength"],
                    "claim": "通勤快速出门想遮白发，但怕刘海片太厚重，希望轻薄无边、自然无感。",
                    "facts": {"content": "通勤快速出门 遮白发 不厚重 轻薄无边 自然无感"},
                },
                {
                    "evidenceId": "cmt_travel_001",
                    "type": "commentEvidence",
                    "subType": "comment",
                    "usableFor": ["demandStrength"],
                    "claim": "旅行拍照想换空气刘海，上镜但担心假发感。",
                    "facts": {"content": "旅行拍照 空气刘海 上镜 假发感"},
                },
                {
                    "evidenceId": "kw_wedding_001",
                    "type": "engagementEvidence",
                    "subType": "industry_keyword_7d",
                    "usableFor": ["contentPotential", "trendStrength"],
                    "claim": "婚礼约会 空气刘海 搜索代理信号增长。",
                    "facts": {"keyword": "婚礼约会 空气刘海", "searchMom": "增长"},
                },
                {
                    "evidenceId": "shelf_001",
                    "type": "shelfEvidence",
                    "subType": "price_band_goods",
                    "usableFor": ["shelfFit"],
                    "claim": "竞品覆盖轻薄无边、自然无感，但价格带和证明素材仍有差异。",
                    "facts": {"title": "轻薄无边自然无感刘海片", "priceBand": "35-90元"},
                },
                {
                    "evidenceId": "own_001",
                    "type": "enterpriseEvidence",
                    "subType": "own_product",
                    "usableFor": ["ownProductFit"],
                    "claim": "自有商品已覆盖遮白发、空气刘海、轻薄无边。",
                    "facts": {"title": "自有遮白发空气刘海", "price": "39.9"},
                },
            ],
        },
    )

    result = subprocess.run(
        [PYTHON, str(OPTIMIZER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    candidates_doc = load(artifact_root / "insight/lane_opportunity_candidates.json")
    matrix = load(artifact_root / "insight/opportunity_vector_matrix.json")
    optimization = load(artifact_root / "insight/opportunity_optimization_result.json")

    candidates = candidates_doc["laneOpportunityCandidates"]
    scenario_labels = {
        lane["label"]
        for candidate in candidates
        for lane in candidate["matchedLanes"].get("scenarioLanes", [])
    }
    assert {"通勤快速出门", "旅行拍照"} <= scenario_labels
    assert any(candidate["sourceMode"] == "lane_space_discovery" for candidate in candidates)
    proxy_only = [
        candidate for candidate in candidates
        if any(lane.get("label") == "婚礼约会" for lane in candidate["matchedLanes"].get("scenarioLanes", []))
    ]
    assert proxy_only
    assert all(candidate["businessReadinessSeed"] == "candidate_needs_proof" for candidate in proxy_only)
    assert all(candidate["evidenceRoles"]["proxyOnly"] for candidate in proxy_only)
    assert matrix["opportunityVectors"]
    assert optimization["validatedOpportunities"]


def test_entryway_optimizer_uses_category_demand_buckets_and_ignores_failed_legacy_cards(tmp_path: Path) -> None:
    artifact_root = tmp_path / "entryway_optimizer"
    write_entryway_optimizer_inputs(artifact_root)

    result = subprocess.run(
        [PYTHON, str(OPTIMIZER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    candidates_doc = load(artifact_root / "insight/lane_opportunity_candidates.json")
    optimization = load(artifact_root / "insight/opportunity_optimization_result.json")
    rendered = json.dumps({"candidates": candidates_doc, "optimization": optimization}, ensure_ascii=False)

    for expected in ("防滑", "吸水", "刮泥", "门缝", "易清洁"):
        assert expected in rendered
    for forbidden in ("刘海", "假发", "高颅顶", "遮白发", "发缝", "网底", "真人试戴", "发量"):
        assert forbidden not in rendered

    bucket_ids = {item["bucketId"] for item in candidates_doc["demandClassification"]["buckets"]}
    assert {"anti_slip_safety", "water_absorption", "mud_scraping_clean", "door_clearance_size", "easy_clean"} & bucket_ids
    assert candidates_doc["inputRefs"]["candidateOpportunityCardsRef"] == ""
    assert candidates_doc["quality"]["legacyCandidateCardInput"] is False
    assert candidates_doc["quality"]["legacyCandidateCardsIgnoredReason"] == "qualityEval.overallPass=false"
    assert all(candidate["sourceMode"] == "lane_space_discovery" for candidate in candidates_doc["laneOpportunityCandidates"])


def test_optimizer_uses_evidence_pack_persona_blocks_for_audience_lanes(tmp_path: Path) -> None:
    artifact_root = tmp_path / "synthetic_persona_optimizer"
    write_minimal_json(
        artifact_root / "strategy/category_profile.json",
        {
            "categoryId": "50023285",
            "categoryName": "刘海片",
            "opportunityLaneTaxonomy": {
                "audienceLanes": [
                    {"laneKey": "hair_volume_anxiety", "label": "发量焦虑用户", "terms": ["发量焦虑", "高颅顶"]},
                ],
                "scenarioLanes": [
                    {"laneKey": "daily_commute_scene", "label": "通勤快速出门", "terms": ["通勤快速出门", "职场"]},
                ],
                "hairTypeLanes": [
                    {"laneKey": "hair_parting_gap", "label": "发缝/头顶问题", "terms": ["发量焦虑", "高颅顶"]},
                ],
                "craftLanes": [
                    {"laneKey": "thin_invisible_base", "label": "轻薄无边", "terms": ["轻薄", "无边"]},
                ],
                "styleLanes": [
                    {"laneKey": "natural_style", "label": "自然无痕", "terms": ["自然无痕", "自然"]},
                ],
            },
        },
    )
    write_minimal_json(artifact_root / "strategy/resolved_parameter_pack.json", {"taskId": "synthetic_persona_optimizer"})
    write_minimal_json(artifact_root / "insight/candidate_opportunity_cards.json", {"taskId": "synthetic_persona_optimizer", "candidateOpportunityCards": []})
    write_minimal_json(
        artifact_root / "evidence/evidence_pack.json",
        {
            "taskId": "synthetic_persona_optimizer",
            "evidenceBlocks": [
                {
                    "evidenceId": "cmt_001",
                    "type": "commentEvidence",
                    "subType": "comment",
                    "usableFor": ["demandStrength"],
                    "claim": "想要轻薄无边的刘海片，但担心假发感。",
                    "facts": {"content": "轻薄无边 自然 担心假发感"},
                },
                {
                    "evidenceId": "persona_audience_001",
                    "type": "socialPersonaEvidence",
                    "subType": "social_persona_segment",
                    "entityType": "userPersona",
                    "factType": "aggregate",
                    "signalRole": "audienceLaneSupport",
                    "proofPower": "context",
                    "claim": "XHS 作者历史笔记聚合显示发量焦虑和高颅顶诉求。",
                    "facts": {
                        "segmentId": "persona_commute_hair_volume",
                        "name": "发量焦虑通勤用户",
                        "coreNeeds": ["发量焦虑", "自然无痕"],
                        "scenes": ["通勤快速出门", "职场近景不穿帮"],
                        "purchaseBarriers": ["怕假发感"],
                        "keywords": ["高颅顶"],
                        "sourcePlatform": "xhs",
                    },
                    "joinKeys": {
                        "segmentId": "persona_commute_hair_volume",
                        "laneKey": "persona:audience",
                        "channel": "xhs",
                    },
                    "sourceRef": {"segmentId": "persona_commute_hair_volume", "semanticRole": "audienceLaneSupport"},
                    "quality": {"confidence": "medium", "limitations": ["context only"]},
                },
                {
                    "evidenceId": "persona_scenario_001",
                    "type": "socialPersonaEvidence",
                    "subType": "social_persona_segment",
                    "entityType": "userPersona",
                    "factType": "aggregate",
                    "signalRole": "scenarioPreference",
                    "proofPower": "context",
                    "claim": "XHS 作者历史笔记聚合显示通勤快速出门和职场近景场景。",
                    "facts": {
                        "segmentId": "persona_commute_hair_volume",
                        "name": "发量焦虑通勤用户",
                        "scenes": ["通勤快速出门", "职场近景不穿帮"],
                        "sourcePlatform": "xhs",
                    },
                    "joinKeys": {
                        "segmentId": "persona_commute_hair_volume",
                        "laneKey": "persona:scenario",
                        "channel": "xhs",
                    },
                    "sourceRef": {"segmentId": "persona_commute_hair_volume", "semanticRole": "scenarioPreference"},
                    "quality": {"confidence": "medium", "limitations": ["context only"]},
                },
                {
                    "evidenceId": "persona_expression_001",
                    "type": "socialPersonaEvidence",
                    "subType": "social_persona_segment",
                    "entityType": "userPersona",
                    "factType": "aggregate",
                    "signalRole": "contentExpressionPreference",
                    "proofPower": "context",
                    "claim": "XHS 作者历史笔记聚合显示自然无痕和高颅顶表达偏好。",
                    "facts": {
                        "segmentId": "persona_commute_hair_volume",
                        "name": "发量焦虑通勤用户",
                        "keywords": ["高颅顶", "自然无痕"],
                        "contentExpressionPreference": ["自然无痕", "高颅顶"],
                        "sourcePlatform": "xhs",
                    },
                    "joinKeys": {
                        "segmentId": "persona_commute_hair_volume",
                        "laneKey": "persona:expression",
                        "channel": "xhs",
                    },
                    "sourceRef": {"segmentId": "persona_commute_hair_volume", "semanticRole": "contentExpressionPreference"},
                    "quality": {"confidence": "medium", "limitations": ["context only"]},
                }
            ],
        },
    )

    result = subprocess.run(
        [PYTHON, str(OPTIMIZER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    matrix = load(artifact_root / "insight/lane_evidence_matrix.json")
    assert matrix["quality"]["socialPersonaSegmentCount"] == 1
    assert matrix["quality"]["personaEvidenceBlockCount"] == 3
    assert matrix["quality"]["personaBackedAudienceLaneCount"] >= 1
    assert matrix["quality"]["personaBackedScenarioLaneCount"] >= 1
    assert "发量焦虑" in json.dumps(matrix, ensure_ascii=False)
    assert "通勤快速出门" in json.dumps(matrix, ensure_ascii=False)
    assert "demandStrength" not in json.dumps(matrix.get("personaEvidence", {}), ensure_ascii=False)
    assert "audienceLaneSupport" in json.dumps(matrix.get("personaEvidence", {}), ensure_ascii=False)


def test_opportunity_vector_matrix_has_dimension_contract_and_reverse_evidence(tmp_path: Path) -> None:
    artifact_root = run_optimizer(tmp_path)
    matrix = load(artifact_root / "insight/opportunity_vector_matrix.json")

    vectors = matrix["opportunityVectors"]
    assert len(vectors) >= 8
    assert any(vector["sourceMode"] == "lane_space_discovery" for vector in vectors)
    assert any(vector["sourceMode"] == "lane_enriched_from_candidate_cards" for vector in vectors)
    required_dimensions = {
        "demandCluster",
        "scenarioPersona",
        "painJob",
        "trendSignal",
        "keywordDemand",
        "visualPromise",
        "shelfCoverage",
        "competitionGap",
        "ownCoverage",
        "verifiableAction",
        "reverseEvidence",
    }
    for vector in vectors:
        assert vector["opportunityIdentityKey"]
        assert vector["identityComponents"]
        assert set(vector["dimensions"]) >= required_dimensions
        for dim in required_dimensions:
            payload = vector["dimensions"][dim]
            for key in ("value", "score", "confidence", "supportingEvidenceRefs", "counterEvidenceRefs", "missingProof", "businessReason"):
                assert key in payload, f"{vector['opportunityId']} {dim} missing {key}"

    primary = next(v for v in vectors if v["opportunityId"] == "opportunity_001")
    reverse = primary["dimensions"]["reverseEvidence"]
    assert reverse["score"] > 0
    assert any("自有已覆盖" in item for item in reverse["value"])
    assert any("高颅顶" in item or "遮白发" in item for item in reverse["value"])
    assert primary["dimensions"]["keywordDemand"]["signalRole"] == "proxySignal"


def test_optimizer_groups_validated_candidate_duplicate_and_rejected_opportunities(tmp_path: Path) -> None:
    artifact_root = run_optimizer(tmp_path)
    result = load(artifact_root / "insight/opportunity_optimization_result.json")
    quality = load(artifact_root / "evaluation/opportunity_quality_report.json")

    validated_ids = {item["opportunityId"] for item in result["validatedOpportunities"]}
    assert {
        "lane_opportunity_purchase_entry",
        "lane_opportunity_price_barrier",
        "lane_opportunity_naturalness_quality",
        "lane_opportunity_hair_problem",
        "opportunity_001",
    } <= validated_ids
    duplicate_ids = {item["opportunityId"] for item in result["duplicateVariants"]}
    assert {"opportunity_002", "opportunity_003"} <= duplicate_ids
    assert {item["opportunityId"] for item in result["candidateOpportunities"]} == {"lane_opportunity_visual_proof"}
    assert result["metrics"]["validDistinctOpportunityCount"] >= 2
    assert result["metrics"]["distinctOpportunityRate"] >= 0.70
    assert result["metrics"]["legacyCardDerivedCandidateRate"] <= 0.50
    assert result["metrics"]["qualifiedOpportunityRate"] >= 0.30
    assert result["metrics"]["duplicateOpportunityRate"] > 0
    assert result["metrics"]["ownCoverageFalseOpportunityCount"] >= 1
    for item in result["duplicateVariants"]:
        assert item["mergedIntoOpportunityId"] == "opportunity_001"
        assert item["opportunityIdentityKey"]
        assert item["missingProofTasks"]
        assert "重复" in item["reason"] or "重叠" in item["reason"]

    assert quality["baseline"]["opportunityCount"] == result["metrics"]["opportunityCount"]
    assert quality["current"]["visibleOpportunityCount"] == result["metrics"]["visibleOpportunityCount"]
    assert quality["current"]["validDistinctOpportunityCount"] == result["metrics"]["validDistinctOpportunityCount"]
    assert quality["improvements"]["duplicateOpportunityRateDelta"] < 0
    assert "自有已覆盖" in json.dumps(quality, ensure_ascii=False)


def test_business_brief_consumes_optimizer_groups_when_available(tmp_path: Path) -> None:
    artifact_root = run_optimizer(tmp_path)
    result = subprocess.run(
        [PYTHON, str(BUSINESS_BUILDER), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    brief = load(artifact_root / "opportunity/business_brief.json")
    html = (artifact_root / "opportunity/business_brief.html").read_text(encoding="utf-8")

    assert brief["sourceRefs"]["opportunityOptimizationResultRef"] == "insight/opportunity_optimization_result.json"
    groups = brief["opportunityGroups"]
    assert [item["opportunityId"] for item in groups["validatedOpportunities"]] == ["opportunity_001"]
    assert {item["opportunityId"] for item in groups["duplicateVariants"]} >= {"opportunity_002", "opportunity_003"}
    conclusion = groups["validatedOpportunities"][0]["conclusion"]
    assert conclusion["laneSummary"]
    for label in ("人群", "场景", "问题", "工艺", "风格"):
        assert label in html
    assert "通勤快速出门" not in html
    assert "职场" not in html
    assert "旅行拍照" not in html
    assert "婚礼约会" not in html
    for item in groups["duplicateVariants"]:
        assert item["overlapLanes"]
        assert item["missingIndependentLanes"]
    assert "overlapLanes" in json.dumps(groups["duplicateVariants"], ensure_ascii=False)
    assert "missingIndependentLanes" in json.dumps(groups["duplicateVariants"], ensure_ascii=False)
    assert "被合并变体" not in html
    assert "opportunity_002" not in html
    assert "opportunity_003" not in html
    assert "轻薄自然购买入口候选" not in html
    assert "真人近景证明候选" not in html
