from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from argparse import Namespace
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "skills/core/evidence-pack/scripts/build_evidence_pack.py"
PYTHON = sys.executable


def load_builder():
    spec = importlib.util.spec_from_file_location("build_evidence_pack", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normalize(candidate: dict, index: int = 0) -> dict:
    builder = load_builder()
    return builder.normalize_candidate(
        candidate,
        index=index,
        source_name="test-source",
        category={"categoryId": "50023285", "categoryName": "刘海片"},
    )


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_speed_goods_are_shelf_and_trend_evidence() -> None:
    block = normalize(
        {
            "evidenceType": "shelfEvidence",
            "subType": "monthly_speed_goods",
            "sourceRef": {"rawPath": "shelf/raw/monthly_speed_goods.json"},
            "facts": {"salesRevenueMoM": "91.7867", "goodsName": "自然刘海片"},
        }
    )

    assert block["usableFor"] == ["shelfFit", "trendStrength"]


def test_weekly_speed_goods_are_trend_even_without_mom_fields() -> None:
    block = normalize(
        {
            "evidenceType": "shelfEvidence",
            "subType": "weekly_speed_goods",
            "sourceRef": {"rawPath": "shelf/raw/weekly_speed_goods.json"},
            "facts": {"rank": 3, "lastWeekRank": 18, "goodsName": "轻薄刘海片"},
        }
    )

    assert block["usableFor"] == ["shelfFit", "trendStrength"]


def test_keyword_price_proxy_is_content_and_trend_but_not_demand() -> None:
    block = normalize(
        {
            "evidenceType": "engagementEvidence",
            "subType": "keyword_price_demand_proxy",
            "sourceRef": {"rawPath": "shelf/raw/price_band_goods.json"},
            "facts": {"keyword": "空气刘海", "salesRevenue": "12000"},
        }
    )

    assert block["usableFor"] == ["contentPotential", "trendStrength"]
    assert "demandStrength" not in block["usableFor"]


def test_non_comment_evidence_does_not_become_demand() -> None:
    candidates = [
        {"evidenceType": "contentEvidence", "facts": {"title": "爆款空气感"}},
        {"evidenceType": "engagementEvidence", "facts": {"likedCount": 1000}},
        {"evidenceType": "shelfEvidence", "facts": {"salesRevenue": "12000"}},
        {"evidenceType": "productEvidence", "facts": {"goodsName": "自然刘海片"}},
    ]

    for index, candidate in enumerate(candidates):
        block = normalize(candidate, index=index)
        assert "demandStrength" not in block["usableFor"]


def test_risk_evidence_only_supports_risk_gate() -> None:
    block = normalize(
        {
            "evidenceType": "riskEvidence",
            "subType": "promise_gap",
            "facts": {"risk": "夸大承诺"},
        }
    )

    assert block["usableFor"] == ["riskGate"]


def test_own_competitor_proof_gap_maps_to_reverse_evidence() -> None:
    block = normalize(
        {
            "evidenceType": "gapEvidence",
            "subType": "own_competitor_proof_gap",
            "sourceRef": {
                "rawPath": "shelf/own_competitor_proof_matrix.json",
                "aggregateKey": "proofKey:slip_proof",
                "categoryId": "201829521",
            },
            "facts": {
                "categoryId": "201829521",
                "gapType": "own_competitor_proof_gap",
                "proofKey": "slip_proof",
                "proofLabel": "防滑证明",
                "evidenceRole": "proofStandardGap",
                "ownGoodsIds": ["own_1"],
                "competitorGoodsIds": ["comp_1", "comp_2"],
                "gapReason": "竞品高频表达防滑，当前自有商品文本未覆盖该证明。",
            },
        }
    )

    assert block["entityType"] == "gap"
    assert block["factType"] == "diagnosticGap"
    assert block["signalRole"] == "reverseEvidence"
    assert block["proofPower"] == "reverse"
    assert block["joinKeys"]["categoryId"] == "201829521"
    assert block["joinKeys"]["gapType"] == "own_competitor_proof_gap"
    assert block["joinKeys"]["proofKey"] == "slip_proof"
    assert block["lineage"]["sourcePath"] == "shelf/own_competitor_proof_matrix.json"
    assert "demandStrength" not in block["usableFor"]


def test_evidence_pack_v2_semantic_fields_classify_direct_proxy_and_reverse() -> None:
    direct_block = normalize(
        {
            "evidenceType": "commentEvidence",
            "subType": "platform_comment",
            "sourceRef": {"platform": "xhs", "contentId": "note_1", "commentId": "comment_1"},
            "facts": {
                "contentId": "note_1",
                "commentId": "comment_1",
                "content": "这个刘海片有链接吗，想买自然一点的。",
            },
        }
    )
    proxy_block = normalize(
        {
            "evidenceType": "engagementEvidence",
            "subType": "industry_keyword_7d",
            "sourceRef": {"rawPath": "shelf/raw/industry_keywords_7d.json"},
            "facts": {"keyword": "高颅顶", "categoryId": "50023285"},
        },
        index=1,
    )
    reverse_block = normalize(
        {
            "evidenceType": "enterpriseEvidence",
            "subType": "own_product_performance",
            "sourceRef": {"rawPath": "shelf/raw/own_goods_metrics.json"},
            "facts": {"goodsId": "own_1", "visitors": "11", "payPercent": "0.0909"},
        },
        index=2,
    )

    assert direct_block["entityType"] == "comment"
    assert direct_block["factType"] == "text"
    assert direct_block["signalRole"] == "verifiedDemand"
    assert direct_block["proofPower"] == "direct"
    assert direct_block["joinKeys"]["contentId"] == "note_1"
    assert direct_block["joinKeys"]["commentId"] == "comment_1"

    assert proxy_block["entityType"] == "keyword"
    assert proxy_block["factType"] == "metric"
    assert proxy_block["signalRole"] == "trendProxy"
    assert proxy_block["proofPower"] == "proxy"
    assert proxy_block["joinKeys"]["keyword"] == "高颅顶"
    assert proxy_block["signalRole"] != "verifiedDemand"
    assert "demandStrength" not in proxy_block["usableFor"]

    assert reverse_block["entityType"] == "metric"
    assert reverse_block["factType"] == "metric"
    assert reverse_block["signalRole"] == "reverseEvidence"
    assert reverse_block["proofPower"] == "reverse"
    assert reverse_block["joinKeys"]["goodsId"] == "own_1"

    for block in (direct_block, proxy_block, reverse_block):
        assert block["lineage"]["sourceArtifact"] == "test-source"
        assert block["lineage"]["sourcePath"] is not None
        assert block["lineage"]["recordHash"]
        assert block["lineage"]["mapperName"] == "evidence-pack.normalize_candidate.v2"
        assert block["lineage"]["createdAt"]
        assert block["quality"]["confidence"]
        assert isinstance(block["quality"]["limitations"], list)
        assert block["visibilityPolicy"]["evidenceExplorer"] is True
        assert block["visibilityPolicy"]["technicalTrace"] is True


def test_social_persona_segment_is_context_and_never_verified_demand() -> None:
    block = normalize(
        {
            "evidenceType": "socialPersonaEvidence",
            "subType": "social_persona_segment",
            "sourceRef": {
                "rawPath": "insight/social_persona_segments.json",
                "segmentId": "persona_commute",
                "platform": "xhs",
            },
            "facts": {
                "segmentId": "persona_commute",
                "laneKey": "audience:hair_volume_anxiety",
                "coreNeeds": ["发量焦虑", "自然无痕"],
                "scenes": ["通勤快速出门"],
                "sourcePlatform": "xhs",
            },
        }
    )

    assert block["entityType"] == "userPersona"
    assert block["factType"] == "aggregate"
    assert block["signalRole"] == "audienceLaneSupport"
    assert block["proofPower"] == "context"
    assert block["joinKeys"]["segmentId"] == "persona_commute"
    assert block["joinKeys"]["laneKey"] == "audience:hair_volume_anxiety"
    assert block["joinKeys"]["channel"] == "xhs"
    assert block["signalRole"] != "verifiedDemand"
    assert "demandStrength" not in block["usableFor"]


def test_build_pack_ingests_social_persona_segments_as_aggregate_evidence(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"taskId": "task_persona", "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"}},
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
                    "facts": {"contentId": "note_1", "commentId": "c_1", "content": "怕假发感，想要自然一点"},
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
                    "scenes": ["通勤快速出门", "职场近景不穿帮"],
                    "purchaseBarriers": ["怕假发感", "怕厚重"],
                    "keywords": ["高颅顶", "刘海片"],
                    "dimensionDistributions": {"gender": {"女": 0.95}},
                    "quality": {
                        "sampleUserCount": 18,
                        "sampledHistoryNoteCount": 240,
                        "filteredMerchantCount": 3,
                    },
                    "confidence": "medium",
                }
            ],
            "quality": {
                "sampleUserCount": 18,
                "sampledHistoryNoteCount": 240,
                "filteredMerchantCount": 3,
            },
        },
    )

    pack, quality = builder.build_pack(
        Namespace(
            content_candidates=artifact_root / "category/content_evidence_candidates.json",
            shelf_candidates=None,
            category_content_manifest=artifact_root / "category/category_content_manifest.json",
            shelf_manifest=None,
            persona_segments=artifact_root / "insight/social_persona_segments.json",
            output_dir=artifact_root / "evidence",
            task_id="",
            evidence_pack_id="",
        )
    )

    persona_blocks = [block for block in pack["evidenceBlocks"] if block["type"] == "socialPersonaEvidence"]
    assert len(persona_blocks) == 3
    assert {block["signalRole"] for block in persona_blocks} == {
        "audienceLaneSupport",
        "scenarioPreference",
        "contentExpressionPreference",
    }
    assert all(block["entityType"] == "userPersona" for block in persona_blocks)
    assert all(block["factType"] == "aggregate" for block in persona_blocks)
    assert all(block["proofPower"] == "context" for block in persona_blocks)
    assert all(block["joinKeys"]["segmentId"] == "persona_commute_hair_volume" for block in persona_blocks)
    assert all(block["joinKeys"]["channel"] == "xhs" for block in persona_blocks)
    assert all("demandStrength" not in block["usableFor"] for block in persona_blocks)
    assert "demandStrength" not in json.dumps(persona_blocks, ensure_ascii=False)
    assert pack["quality"]["personaIngest"]["segmentCount"] == 1
    assert pack["quality"]["personaIngest"]["evidenceBlockCount"] == 3
    assert quality["sourceSummary"]["personaEvidenceBlockCount"] == 3


def test_artifact_root_prefers_clean_social_persona_segments(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "entryway_task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"taskId": "task_persona", "categoryProfile": {"categoryId": "201829521", "categoryName": "入户地垫"}},
    )
    write_json(
        artifact_root / "category/content_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "201829521", "categoryName": "入户地垫"},
            "evidenceCandidates": [],
        },
    )
    write_json(
        artifact_root / "insight/social_persona_segments.json",
        {
            "schemaVersion": "0.1.0",
            "sourcePlatform": "xhs",
            "segments": [
                {
                    "personaId": "persona_dirty",
                    "name": "旧画像",
                    "coreNeeds": ["发量焦虑"],
                    "scenes": ["旅行拍照"],
                    "purchaseBarriers": ["怕厚重"],
                    "keywords": ["高颅顶"],
                }
            ],
        },
    )
    write_json(
        artifact_root / "insight/social_persona_segments_clean.json",
        {
            "schemaVersion": "0.1.0",
            "sourcePlatform": "xhs",
            "segments": [
                {
                    "personaId": "persona_entryway_clean",
                    "name": "玄关清洁用户",
                    "coreNeeds": ["防滑安全问题"],
                    "scenes": ["入户门/玄关进门场景"],
                    "purchaseBarriers": ["担心滑倒/移位"],
                    "keywords": ["入户地垫"],
                }
            ],
        },
    )

    args = builder.resolve_artifact_args(
        Namespace(
            artifact_root=artifact_root,
            content_candidates=None,
            shelf_candidates=None,
            category_content_manifest=None,
            shelf_manifest=None,
            persona_segments=None,
            output_dir=None,
            task_id="",
            evidence_pack_id="",
        ),
        type("Parser", (), {"error": staticmethod(lambda message: (_ for _ in ()).throw(AssertionError(message)))})(),
    )
    pack, quality = builder.build_pack(args)

    persona_blocks = [block for block in pack["evidenceBlocks"] if block["type"] == "socialPersonaEvidence"]
    rendered = json.dumps(persona_blocks, ensure_ascii=False)
    assert args.persona_segments == artifact_root / "insight/social_persona_segments_clean.json"
    assert persona_blocks
    assert "persona_entryway_clean" in rendered
    assert "social_persona_segments_clean.json" in rendered
    assert "发量" not in rendered
    assert "高颅顶" not in rendered
    assert "怕厚重" not in rendered
    assert pack["quality"]["personaIngest"]["sourceRef"] == "insight/social_persona_segments_clean.json"
    assert quality["sourceSummary"]["personaEvidenceBlockCount"] == 3


def test_build_pack_quality_reports_full_semantic_field_coverage(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"}},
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
                    "facts": {"contentId": "note_1", "commentId": "c_1", "content": "有自然一点的吗"},
                    "confidence": "high",
                }
            ],
        },
    )
    write_json(
        artifact_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "evidenceCandidates": [
                {
                    "candidateId": "keyword_001",
                    "evidenceType": "engagementEvidence",
                    "subType": "keyword_price_demand_proxy",
                    "sourceRef": {"rawPath": "shelf/raw/price_band_goods.json", "aggregateKey": "keyword:高颅顶"},
                    "facts": {"keyword": "高颅顶", "salesRevenue": "12000"},
                },
                {
                    "candidateId": "own_metric_001",
                    "evidenceType": "enterpriseEvidence",
                    "subType": "own_product_performance",
                    "sourceRef": {"rawPath": "shelf/raw/own_metrics.json", "recordIndex": 0},
                    "facts": {"goodsId": "own_1", "visitors": "11", "payPercent": "0.0909"},
                },
            ],
        },
    )

    pack, quality = builder.build_pack(
        Namespace(
            content_candidates=artifact_root / "category/content_evidence_candidates.json",
            shelf_candidates=artifact_root / "shelf/shelf_evidence_candidates.json",
            category_content_manifest=artifact_root / "category/category_content_manifest.json",
            shelf_manifest=None,
            output_dir=artifact_root / "evidence",
            task_id="",
            evidence_pack_id="",
        )
    )

    semantic_quality = pack["quality"]["semanticCoverage"]
    assert semantic_quality["totalEvidenceCount"] == 3
    assert semantic_quality["classifiedEvidenceCount"] == 3
    assert semantic_quality["unclassifiedEvidenceCount"] == 0
    assert semantic_quality["fieldCoverageRate"] == 1.0
    assert (
        semantic_quality["proxyOnlyFactCount"]
        + semantic_quality["directDemandFactCount"]
        + semantic_quality["reverseFactCount"]
        == semantic_quality["totalEvidenceCount"]
    )
    assert semantic_quality == quality["semanticCoverage"]


def test_own_product_evidence_preserves_pic_from_raw_goods(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"}},
    )
    write_json(
        artifact_root / "shelf/raw/own_goods.json",
        {
            "code": "200",
            "data": {
                "result": [
                    {
                        "goods_id": "own_1",
                        "name": "自有刘海片",
                        "pic": "https://example.com/own-pic.jpg",
                    }
                ]
            },
        },
    )
    write_json(
        artifact_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "evidenceCandidates": [
                {
                    "candidateId": "enterprise_own_product_001",
                    "evidenceType": "enterpriseEvidence",
                    "subType": "own_product",
                    "sourceRef": {
                        "rawPath": "shelf/raw/own_goods.json",
                        "recordIndex": 0,
                    },
                    "facts": {
                        "goodsId": "own_1",
                        "goodsName": "自有刘海片",
                    },
                }
            ],
        },
    )

    pack, _quality = builder.build_pack(
        Namespace(
            content_candidates=None,
            shelf_candidates=artifact_root / "shelf/shelf_evidence_candidates.json",
            category_content_manifest=artifact_root / "category/category_content_manifest.json",
            shelf_manifest=None,
            output_dir=artifact_root / "evidence",
            task_id="",
            evidence_pack_id="",
        )
    )

    own_block = pack["evidenceBlocks"][0]
    assert own_block["facts"]["pic"] == "https://example.com/own-pic.jpg"


def test_raw_shelf_manifest_price_band_goods_are_promoted_to_evidence(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"}},
    )
    write_json(
        artifact_root / "shelf/raw/price_band_goods_0_35_自然.json",
        {
            "code": "200",
            "data": {
                "result": [
                    {
                        "num_total": "2705",
                        "category_name": "刘海片",
                        "keywords": "女\n自然\n头顶",
                        "pay_buyers": "2500 ~ 5000",
                        "business_date": "2026-04-01",
                        "last_month_rank": "3",
                        "sales_revenue": "70439.11",
                        "rank": "2",
                        "sales_ratio": "0.0033",
                        "visual_analysis": "模特佩戴和产品特写展示自然发质。",
                        "goods_name": "刘海假发全真发千禧古早斜刘海自然前额假刘海无痕轻薄头顶假发片",
                        "goods_url": "https://detail.tmall.com/item.htm?id=817287997586",
                        "goods_id": "817287997586",
                        "brand_name": "LSN/洛丝娜",
                        "unit_price": "26.04",
                        "shop_name": "lsn洛丝娜旗舰店",
                        "sales_revenue_month_month": "0.5708",
                        "visitors": "7.5万 ~ 10万",
                        "max_price": "35",
                        "min_price": "0",
                        "sales_revenue_yearonyear": "-0.549",
                        "selling_point": "全真发丝、古早斜刘海、无痕、轻薄、自然。",
                        "goods_img": "https://img.alicdn.com/bao/uploaded/example.jpg",
                        "cid": "50023285",
                    }
                ]
            },
        },
    )
    write_json(
        artifact_root / "shelf/raw_shelf_manifest.json",
        {
            "taskId": "shelf_task_test",
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "toolExecutions": [
                {
                    "toolName": "sky_tree.market.price_band_goods",
                    "endpoint": "/ind-api/data/ads_goods_price_range_rank_m_cust_price",
                    "rawResponsePath": "shelf/raw/price_band_goods_*.json",
                    "status": "success",
                    "recordCount": 1,
                    "fileBreakdown": [
                        {"file": "price_band_goods_0_35_自然.json", "recordCount": 1, "status": "success"}
                    ],
                }
            ],
        },
    )
    write_json(
        artifact_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "evidenceCandidates": [],
        },
    )

    pack, quality = builder.build_pack(
        Namespace(
            content_candidates=None,
            shelf_candidates=artifact_root / "shelf/shelf_evidence_candidates.json",
            category_content_manifest=artifact_root / "category/category_content_manifest.json",
            shelf_manifest=artifact_root / "shelf/raw_shelf_manifest.json",
            output_dir=artifact_root / "evidence",
            task_id="",
            evidence_pack_id="",
        )
    )

    blocks = pack["evidenceBlocks"]
    assert len(blocks) == 1
    block = blocks[0]
    assert block["type"] == "shelfEvidence"
    assert block["subType"] == "price_band_goods"
    assert block["source"] == "shelf-market-intelligence"
    assert block["usableFor"] == ["shelfFit", "trendStrength"]
    assert block["sourceRef"]["toolName"] == "sky_tree.market.price_band_goods"
    assert block["sourceRef"]["recordIndex"] == 0

    facts = block["facts"]
    assert facts["goodsId"] == "817287997586"
    assert facts["goodsName"].startswith("刘海假发全真发")
    assert facts["pic"] == "https://img.alicdn.com/bao/uploaded/example.jpg"
    assert facts["goodsUrl"] == "https://detail.tmall.com/item.htm?id=817287997586"
    assert facts["sourceKeyword"] == "自然"
    assert facts["goodsKeywords"] == "女 / 自然 / 头顶"
    assert facts["priceBand"] == "0-35"
    assert facts["minPrice"] == "0"
    assert facts["maxPrice"] == "35"
    assert facts["salesRevenue"] == "70439.11"
    assert facts["salesRevenueMoM"] == "0.5708"
    assert facts["salesRevenueYoY"] == "-0.549"
    assert facts["payBuyers"] == "2500 ~ 5000"
    assert facts["visitors"] == "7.5万 ~ 10万"
    assert facts["visualAnalysis"] == "模特佩戴和产品特写展示自然发质。"
    assert quality["sourceSummary"]["rawSupplementCount"] == 1
    assert quality["sourceSummary"]["candidateCoverageGaps"][0]["toolName"] == "sky_tree.market.price_band_goods"
    assert quality["sourceSummary"]["candidateCoverageGaps"][0]["missingCandidateCount"] == 1
    assert any("ads_industry_keywords_7d" in str(gap) for gap in quality["knownGaps"])


def test_raw_shelf_manifest_industry_keywords_7d_are_promoted_to_evidence(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"}},
    )
    write_json(
        artifact_root / "shelf/raw/industry_keywords_7d.json",
        {
            "code": "200",
            "data": {
                "result": [
                    {
                        "search_popularity_range": "5000 ~ 10000",
                        "category_name": "刘海片",
                        "keywords": "头顶",
                        "pay_buyers_start": "750.00",
                        "pay_rate_range": "20% ~ 25%",
                        "click_rate": "0.0085",
                        "pay_buyers_end": "1000.00",
                        "search_popularity_mom": "-0.0500",
                        "demand_supply_ratio_yoy": "-0.2800",
                        "search_popularity_start": "5000",
                        "pay_buyers_yoy": "-0.3500",
                        "pay_rate_mom": "-0.0500",
                        "pay_rate_start": "0.2000",
                        "category_id": "50023285",
                        "pay_buyers_mom": "-0.1500",
                        "pay_rate_yoy": "0.0500",
                        "tmall_click_share": "0.4271",
                        "tmall_click_share_yoy": "0.5213",
                        "pay_rate_end": "0.2500",
                        "biz_date": "2026-05-16",
                        "search_popularity_yoy": "-0.3000",
                        "click_rate_mom": "0.0000",
                        "demand_supply_ratio_mom": "-0.0270",
                        "demand_supply_ratio": "0.3600",
                        "data_source": "sycm",
                        "tmall_click_share_mom": "-0.0891",
                        "search_popularity_end": "10000",
                        "click_rate_yoy": "-0.0556",
                        "pay_buyers_range": "750 ~ 1000",
                    }
                ]
            },
        },
    )
    write_json(
        artifact_root / "shelf/raw_shelf_manifest.json",
        {
            "taskId": "shelf_task_test",
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "toolExecutions": [
                {
                    "toolName": "sky_tree.market.industry_keywords_7d",
                    "endpoint": "/ind-api/data/ads_industry_keywords_7d",
                    "rawResponsePath": "shelf/raw/industry_keywords_7d.json",
                    "status": "success",
                    "recordCount": 1,
                }
            ],
        },
    )
    write_json(
        artifact_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "evidenceCandidates": [],
        },
    )

    pack, quality = builder.build_pack(
        Namespace(
            content_candidates=None,
            shelf_candidates=artifact_root / "shelf/shelf_evidence_candidates.json",
            category_content_manifest=artifact_root / "category/category_content_manifest.json",
            shelf_manifest=artifact_root / "shelf/raw_shelf_manifest.json",
            output_dir=artifact_root / "evidence",
            task_id="",
            evidence_pack_id="",
        )
    )

    block = pack["evidenceBlocks"][0]
    assert block["type"] == "engagementEvidence"
    assert block["subType"] == "industry_keyword_7d"
    assert block["usableFor"] == ["contentPotential", "trendStrength"]
    assert "demandStrength" not in block["usableFor"]

    facts = block["facts"]
    assert facts["keyword"] == "头顶"
    assert facts["searchPopularityRange"] == "5000 ~ 10000"
    assert facts["searchPopularityMoM"] == "-0.0500"
    assert facts["payBuyersRange"] == "750 ~ 1000"
    assert facts["payBuyersMoM"] == "-0.1500"
    assert facts["payRateRange"] == "20% ~ 25%"
    assert facts["demandSupplyRatio"] == "0.3600"
    assert facts["demandSupplyRatioMoM"] == "-0.0270"
    assert facts["tmallClickShare"] == "0.4271"
    assert quality["sourceSummary"]["rawSupplementCount"] == 1
    assert quality["sourceSummary"]["candidateCoverageGaps"][0]["toolName"] == "sky_tree.market.industry_keywords_7d"
    assert not any("ads_industry_keywords_7d" in str(gap) for gap in quality["knownGaps"])


def test_dim_ind_goods_probe_is_promoted_to_own_coverage_evidence(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"categoryProfile": {"categoryId": "201829521", "categoryName": "入户地垫"}},
    )
    write_json(
        artifact_root / "shelf/raw_shelf_manifest.json",
        {
            "taskId": "entryway_shelf_task",
            "categoryProfile": {"categoryId": "201829521", "categoryName": "入户地垫"},
            "toolExecutions": [],
        },
    )
    write_json(
        artifact_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "201829521", "categoryName": "入户地垫"},
            "evidenceCandidates": [],
        },
    )
    write_json(
        artifact_root / "shelf/probe/shelf_data_completeness_probe.json",
        {
            "sampleInputs": {
                "ownGoodsIds": ["896924077268"],
                "ownGoodsSeedSource": "dataapi.shelf.dim_ind_goods_m",
            },
            "probeExecutions": [
                {
                    "toolName": "dataapi.shelf.dim_ind_goods_m",
                    "endpoint": "dim_ind_goods_m",
                    "docEndpoint": "/data/dim_ind_goods_m",
                    "status": "available",
                    "recordCount": 1,
                    "rawResponsePath": "shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json",
                }
            ],
        },
    )
    write_json(
        artifact_root / "shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json",
        {
            "code": "200",
            "data": {
                "result": [
                    {
                        "goods_id": "896924077268",
                        "commodity": "入户门地垫进门地毯高级门口垫子",
                        "goods_url": "https://detail.tmall.com/item.htm?id=896924077268",
                        "shop_name": "斯蒂曼妮旗舰店",
                        "brand_name": "斯蒂曼妮",
                        "main_image_url": "https://img.alicdn.com/own.jpg",
                        "selling_point": "高级感入户仪式感、轻奢玄关美学、耐脏且易打理。",
                        "cid": "201829521",
                    }
                ]
            },
        },
    )

    pack, quality = builder.build_pack(
        Namespace(
            content_candidates=None,
            shelf_candidates=artifact_root / "shelf/shelf_evidence_candidates.json",
            category_content_manifest=artifact_root / "category/category_content_manifest.json",
            shelf_manifest=artifact_root / "shelf/raw_shelf_manifest.json",
            persona_segments=None,
            output_dir=artifact_root / "evidence",
            task_id="",
            evidence_pack_id="",
        )
    )

    own_blocks = [
        block for block in pack["evidenceBlocks"]
        if block["type"] == "enterpriseEvidence" and block["subType"] == "own_product"
    ]
    assert len(own_blocks) == 1
    block = own_blocks[0]
    assert block["source"] == "shelf-market-intelligence"
    assert block["signalRole"] == "ownCoverage"
    assert block["proofPower"] == "context"
    assert block["joinKeys"]["goodsId"] == "896924077268"
    assert block["sourceRef"]["toolName"] == "dataapi.shelf.dim_ind_goods_m"
    assert block["sourceRef"]["rawPath"] == "shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json"
    assert block["facts"]["goodsId"] == "896924077268"
    assert block["facts"]["goodsName"] == "入户门地垫进门地毯高级门口垫子"
    assert block["facts"]["goodsUrl"] == "https://detail.tmall.com/item.htm?id=896924077268"
    assert block["facts"]["shopName"] == "斯蒂曼妮旗舰店"
    assert block["facts"]["brandName"] == "斯蒂曼妮"
    assert block["facts"]["pic"] == "https://img.alicdn.com/own.jpg"
    assert block["facts"]["sellingPoint"].startswith("高级感入户仪式感")
    assert quality["sourceSummary"]["ownGoodsSupplementCount"] == 1


def test_dataapi_top300_manifest_is_promoted_to_monthly_top_goods_evidence(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"categoryProfile": {"categoryId": "201829521", "categoryName": "入户地垫"}},
    )
    write_json(
        artifact_root / "shelf/raw/monthly_top_goods.json",
        {
            "code": "200",
            "data": {
                "result": [
                    {
                        "goods_id": "709649855332",
                        "commodity": "入户门地垫可裁剪防滑吸水门垫",
                        "main_image_url": "https://img.alicdn.com/top300.jpg",
                        "shop_name": "竞品旗舰店",
                        "brand_name": "竞品品牌",
                        "selling_point": "可裁剪、防滑、吸水。",
                        "rank": "2",
                        "cid": "201829521",
                    }
                ]
            },
        },
    )
    write_json(
        artifact_root / "shelf/raw_shelf_manifest.json",
        {
            "taskId": "entryway_shelf_task",
            "categoryProfile": {"categoryId": "201829521", "categoryName": "入户地垫"},
            "toolExecutions": [
                {
                    "toolName": "dataapi.growth.monthly_top_goods",
                    "legacyToolName": "sky_tree.market.monthly_top_goods",
                    "endpoint": "ads_rpt_category_top300_analysis",
                    "docEndpoint": "/data/ads_rpt_category_top300_analysis",
                    "rawResponsePath": "shelf/raw/monthly_top_goods.json",
                    "status": "success",
                    "recordCount": 1,
                }
            ],
        },
    )
    write_json(
        artifact_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "201829521", "categoryName": "入户地垫"},
            "evidenceCandidates": [],
        },
    )

    pack, quality = builder.build_pack(
        Namespace(
            content_candidates=None,
            shelf_candidates=artifact_root / "shelf/shelf_evidence_candidates.json",
            category_content_manifest=artifact_root / "category/category_content_manifest.json",
            shelf_manifest=artifact_root / "shelf/raw_shelf_manifest.json",
            persona_segments=None,
            output_dir=artifact_root / "evidence",
            task_id="",
            evidence_pack_id="",
        )
    )

    block = pack["evidenceBlocks"][0]
    assert block["type"] == "shelfEvidence"
    assert block["subType"] == "monthly_top_goods"
    assert block["signalRole"] == "shelfCoverage"
    assert block["sourceRef"]["toolName"] == "dataapi.growth.monthly_top_goods"
    assert block["facts"]["goodsId"] == "709649855332"
    assert block["facts"]["goodsName"] == "入户门地垫可裁剪防滑吸水门垫"
    assert block["facts"]["pic"] == "https://img.alicdn.com/top300.jpg"
    assert quality["sourceSummary"]["candidateCoverageGaps"][0]["toolName"] == "dataapi.growth.monthly_top_goods"


def test_raw_shelf_manifest_industry_keyword_fallback_preserves_category_scope(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"}},
    )
    write_json(
        artifact_root / "shelf/raw/industry_keywords_7d.json",
        {"code": "200", "data": {"result": []}},
    )
    write_json(
        artifact_root / "shelf/raw/industry_keywords_7d__fallback_50023325.json",
        {
            "code": "200",
            "data": {
                "result": [
                    {
                        "keywords": "头模",
                        "category_id": "50023325",
                        "category_name": "其它假发",
                        "biz_date": "2026-05-16",
                        "search_popularity_range": "5000 ~ 10000",
                        "pay_buyers_range": "750 ~ 1000",
                    }
                ]
            },
        },
    )
    write_json(
        artifact_root / "shelf/raw_shelf_manifest.json",
        {
            "taskId": "shelf_task_test",
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "toolExecutions": [
                {
                    "toolName": "sky_tree.market.industry_keywords_7d",
                    "endpoint": "/ind-api/data/ads_industry_keywords_7d",
                    "categoryId": "50023285",
                    "rawResponsePath": "shelf/raw/industry_keywords_7d.json",
                    "status": "success",
                    "recordCount": 0,
                },
                {
                    "toolName": "sky_tree.market.industry_keywords_7d",
                    "endpoint": "/ind-api/data/ads_industry_keywords_7d",
                    "categoryId": "50023325",
                    "fallbackForCategoryId": "50023285",
                    "fallbackForCategoryName": "刘海片",
                    "fallbackCategoryName": "其它假发",
                    "fallbackReason": "刘海片近 7 天关键词为空，用上级/相邻假发类目补充搜索趋势代理。",
                    "rawResponsePath": "shelf/raw/industry_keywords_7d__fallback_50023325.json",
                    "requestParams": {
                        "category_id": "50023325",
                        "start_date": "2026-05-16",
                        "end_date": "2026-05-16",
                    },
                    "status": "success",
                    "recordCount": 1,
                },
            ],
        },
    )
    write_json(
        artifact_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "evidenceCandidates": [],
        },
    )

    pack, quality = builder.build_pack(
        Namespace(
            content_candidates=None,
            shelf_candidates=artifact_root / "shelf/shelf_evidence_candidates.json",
            category_content_manifest=artifact_root / "category/category_content_manifest.json",
            shelf_manifest=artifact_root / "shelf/raw_shelf_manifest.json",
            output_dir=artifact_root / "evidence",
            task_id="",
            evidence_pack_id="",
        )
    )

    block = pack["evidenceBlocks"][0]
    assert block["subType"] == "industry_keyword_7d"
    assert block["facts"]["keyword"] == "头模"
    assert block["facts"]["categoryId"] == "50023325"
    assert block["facts"]["targetCategoryId"] == "50023285"
    assert block["facts"]["targetCategoryName"] == "刘海片"
    assert block["facts"]["fallbackCategoryId"] == "50023325"
    assert block["facts"]["fallbackCategoryName"] == "其它假发"
    assert block["sourceRef"]["categoryId"] == "50023325"
    assert block["sourceRef"]["targetCategoryId"] == "50023285"
    assert block["sourceRef"]["fallbackCategoryId"] == "50023325"
    assert block["sourceRef"]["fallbackReason"] == "刘海片近 7 天关键词为空，用上级/相邻假发类目补充搜索趋势代理。"
    assert block["sourceRef"]["supplementReason"] == "candidateCoverageGap"
    assert any("上级/相邻类目" in item or "fallback category" in item for item in block["limitations"])
    assert quality["sourceSummary"]["rawSupplementCount"] == 1


def test_shelf_candidate_quality_gaps_are_promoted_to_known_gaps(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"}},
    )
    write_json(
        artifact_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "quality": {
                "dataGaps": [
                    {
                        "gapType": "target_category_keyword_empty",
                        "source": "sky_tree.market.industry_keywords_7d",
                        "endpoint": "/ind-api/data/ads_industry_keywords_7d",
                        "categoryId": "50023285",
                        "categoryName": "刘海片",
                        "message": "目标类目近 7 天关键词接口返回 0 条；如有上级/相邻类目 fallback，仅可作为搜索趋势代理。",
                    }
                ]
            },
            "evidenceCandidates": [
                {
                    "candidateId": "shelf_keyword_price_proxy_001",
                    "evidenceType": "engagementEvidence",
                    "subType": "keyword_price_demand_proxy",
                    "sourceRef": {"rawPath": "shelf/raw/price_band_goods_0_35_自然.json", "aggregateKey": "keyword:自然"},
                    "facts": {"keyword": "自然", "goodsCount": 10, "aggregateRevenue": 12000},
                }
            ],
        },
    )

    pack, quality = builder.build_pack(
        Namespace(
            content_candidates=None,
            shelf_candidates=artifact_root / "shelf/shelf_evidence_candidates.json",
            category_content_manifest=artifact_root / "category/category_content_manifest.json",
            shelf_manifest=None,
            output_dir=artifact_root / "evidence",
            task_id="",
            evidence_pack_id="",
        )
    )

    assert pack["quality"]["knownGaps"][0]["gapType"] == "target_category_keyword_empty"
    assert "目标类目近 7 天关键词接口返回 0 条" in pack["quality"]["knownGaps"][0]["message"]
    assert quality["knownGaps"] == pack["quality"]["knownGaps"]


def test_industry_keywords_7d_candidate_path_does_not_trigger_raw_supplement(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"}},
    )
    write_json(
        artifact_root / "shelf/raw/industry_keywords_7d.json",
        {
            "code": "200",
            "data": {
                "result": [
                    {
                        "keywords": "头顶",
                        "category_id": "50023285",
                        "category_name": "刘海片",
                        "biz_date": "2026-05-16",
                        "search_popularity_range": "5000 ~ 10000",
                        "search_popularity_mom": "-0.0500",
                        "search_popularity_yoy": "-0.3000",
                        "pay_buyers_range": "750 ~ 1000",
                        "pay_buyers_mom": "-0.1500",
                        "pay_buyers_yoy": "-0.3500",
                        "pay_rate_range": "20% ~ 25%",
                        "demand_supply_ratio": "0.3600",
                        "demand_supply_ratio_mom": "-0.0270",
                        "tmall_click_share": "0.4271",
                    }
                ]
            },
        },
    )
    write_json(
        artifact_root / "shelf/raw_shelf_manifest.json",
        {
            "taskId": "shelf_task_test",
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "toolExecutions": [
                {
                    "toolName": "sky_tree.market.industry_keywords_7d",
                    "endpoint": "/ind-api/data/ads_industry_keywords_7d",
                    "rawResponsePath": "shelf/raw/industry_keywords_7d.json",
                    "status": "success",
                    "recordCount": 1,
                }
            ],
        },
    )
    write_json(
        artifact_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "evidenceCandidates": [
                {
                    "candidateId": "shelf_industry_keyword_7d_001",
                    "evidenceType": "engagementEvidence",
                    "subType": "industry_keyword_7d",
                    "sourceRef": {
                        "toolName": "sky_tree.market.industry_keywords_7d",
                        "endpoint": "/ind-api/data/ads_industry_keywords_7d",
                        "rawPath": "shelf/raw/industry_keywords_7d.json",
                        "recordIndex": 0,
                        "categoryId": "50023285",
                    },
                    "facts": {
                        "keyword": "头顶",
                        "categoryId": "50023285",
                        "categoryName": "刘海片",
                        "bizDate": "2026-05-16",
                        "searchPopularityRange": "5000 ~ 10000",
                        "searchPopularityMoM": "-0.0500",
                        "searchPopularityYoY": "-0.3000",
                        "payBuyersRange": "750 ~ 1000",
                        "payBuyersMoM": "-0.1500",
                        "payBuyersYoY": "-0.3500",
                        "payRateRange": "20% ~ 25%",
                        "demandSupplyRatio": "0.3600",
                        "demandSupplyRatioMoM": "-0.0270",
                        "tmallClickShare": "0.4271",
                    },
                    "confidence": "medium",
                    "limitations": ["Keyword metrics are search and transaction proxies, not verified user demand."],
                }
            ],
        },
    )

    pack, quality = builder.build_pack(
        Namespace(
            content_candidates=None,
            shelf_candidates=artifact_root / "shelf/shelf_evidence_candidates.json",
            category_content_manifest=artifact_root / "category/category_content_manifest.json",
            shelf_manifest=artifact_root / "shelf/raw_shelf_manifest.json",
            output_dir=artifact_root / "evidence",
            task_id="",
            evidence_pack_id="",
        )
    )

    block = pack["evidenceBlocks"][0]
    assert block["type"] == "engagementEvidence"
    assert block["subType"] == "industry_keyword_7d"
    assert block["usableFor"] == ["contentPotential", "trendStrength"]
    assert "demandStrength" not in block["usableFor"]
    assert block["facts"]["keyword"] == "头顶"
    assert pack["quality"]["rawSupplementCount"] == 0
    assert quality["sourceSummary"]["rawSupplementCount"] == 0
    assert quality["sourceSummary"]["candidateCoverageGaps"] == []


def test_full_shelf_candidates_do_not_trigger_raw_supplement(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {"categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"}},
    )
    write_json(
        artifact_root / "shelf/raw/price_band_goods_0_35_自然.json",
        {
            "code": "200",
            "data": {
                "result": [
                    {
                        "goods_id": "817287997586",
                        "goods_name": "价格带商品",
                        "goods_img": "https://img.alicdn.com/bao/uploaded/example.jpg",
                        "min_price": "0",
                        "max_price": "35",
                        "sales_revenue": "70439.11",
                        "sales_revenue_month_month": "0.5708",
                        "keywords": "女\n自然",
                        "cid": "50023285",
                    }
                ]
            },
        },
    )
    write_json(
        artifact_root / "shelf/raw_shelf_manifest.json",
        {
            "taskId": "shelf_task_test",
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "toolExecutions": [
                {
                    "toolName": "sky_tree.market.price_band_goods",
                    "endpoint": "/ind-api/data/ads_goods_price_range_rank_m_cust_price",
                    "rawResponsePath": "shelf/raw/price_band_goods_*.json",
                    "status": "success",
                    "recordCount": 1,
                    "fileBreakdown": [
                        {"file": "price_band_goods_0_35_自然.json", "recordCount": 1, "status": "success"}
                    ],
                }
            ],
        },
    )
    write_json(
        artifact_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "quality": {
                "candidateCoverage": {
                    "sky_tree.market.price_band_goods": {
                        "rawRecordCount": 1,
                        "candidateCount": 1,
                        "missingCandidateCount": 0,
                    }
                }
            },
            "evidenceCandidates": [
                {
                    "candidateId": "shelf_price_band_goods_001",
                    "evidenceType": "shelfEvidence",
                    "subType": "price_band_goods",
                    "sourceRef": {
                        "toolName": "sky_tree.market.price_band_goods",
                        "rawPath": "shelf/raw/price_band_goods_0_35_自然.json",
                        "recordIndex": 0,
                    },
                    "facts": {
                        "goodsId": "817287997586",
                        "goodsName": "价格带商品",
                        "pic": "https://img.alicdn.com/bao/uploaded/example.jpg",
                        "sourceKeyword": "自然",
                        "priceBand": "0-35",
                        "salesRevenue": "70439.11",
                        "salesRevenueMoM": "0.5708",
                    },
                }
            ],
        },
    )

    pack, quality = builder.build_pack(
        Namespace(
            content_candidates=None,
            shelf_candidates=artifact_root / "shelf/shelf_evidence_candidates.json",
            category_content_manifest=artifact_root / "category/category_content_manifest.json",
            shelf_manifest=artifact_root / "shelf/raw_shelf_manifest.json",
            output_dir=artifact_root / "evidence",
            task_id="",
            evidence_pack_id="",
        )
    )

    assert len(pack["evidenceBlocks"]) == 1
    assert pack["quality"]["rawSupplementCount"] == 0
    assert quality["sourceSummary"]["rawSupplementCount"] == 0
    assert quality["sourceSummary"]["candidateCoverageGaps"] == []


def test_cli_artifact_root_infers_standard_inputs(tmp_path: Path) -> None:
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "category/category_content_manifest.json",
        {
            "taskId": "task_test",
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
        },
    )
    write_json(
        artifact_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "evidenceCandidates": [
                {
                    "candidateId": "shelf_monthly_speed_goods_001",
                    "evidenceType": "shelfEvidence",
                    "subType": "monthly_speed_goods",
                    "sourceRef": {
                        "toolName": "sky_tree.market.monthly_speed_goods",
                        "rawPath": "shelf/raw/monthly_speed_goods.json",
                        "recordIndex": 0,
                    },
                    "facts": {"goodsId": "g1", "goodsName": "月增商品", "salesRevenueMoM": "0.5"},
                }
            ],
        },
    )

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    pack = json.loads((artifact_root / "evidence/evidence_pack.json").read_text(encoding="utf-8"))
    quality = json.loads((artifact_root / "evidence/evidence_quality_report.json").read_text(encoding="utf-8"))

    assert pack["taskId"] == "task_test"
    assert pack["evidenceBlocks"][0]["subType"] == "monthly_speed_goods"
    assert pack["quality"]["rawSupplementCount"] == 0
    assert quality["sourceSummary"]["candidateCoverageGaps"] == []


def test_cli_artifact_root_can_use_cwd_category_and_shelf_inputs(tmp_path: Path) -> None:
    repo_root = tmp_path / "repo"
    artifact_root = repo_root / "projects/demo/task"
    write_json(
        repo_root / "category/category_content_manifest.json",
        {
            "taskId": "task_from_cwd_inputs",
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
        },
    )
    write_json(
        repo_root / "shelf/shelf_evidence_candidates.json",
        {
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "evidenceCandidates": [
                {
                    "candidateId": "shelf_weekly_speed_goods_001",
                    "evidenceType": "shelfEvidence",
                    "subType": "weekly_speed_goods",
                    "sourceRef": {
                        "toolName": "sky_tree.market.weekly_speed_goods",
                        "rawPath": "shelf/raw/weekly_speed_goods.json",
                        "recordIndex": 0,
                    },
                    "facts": {"goodsId": "g2", "goodsName": "周增商品", "rank": "3"},
                }
            ],
        },
    )

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=repo_root,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    pack = json.loads((artifact_root / "evidence/evidence_pack.json").read_text(encoding="utf-8"))

    assert pack["taskId"] == "task_from_cwd_inputs"
    assert pack["evidenceBlocks"][0]["subType"] == "weekly_speed_goods"
