from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "skills/core/shelf-market-intelligence/scripts/build_shelf_evidence_candidates.py"
PYTHON = sys.executable


def load_builder():
    spec = importlib.util.spec_from_file_location("build_shelf_evidence_candidates", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def raw_doc(rows: list[dict]) -> dict:
    return {"code": "200", "data": {"result": rows}}


def make_artifact_root(tmp_path: Path) -> Path:
    artifact_root = tmp_path / "task"
    manifest = {
        "taskId": "shelf_task_test",
        "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
        "toolExecutions": [
            {
                "toolName": "sky_tree.market.monthly_top_goods",
                "endpoint": "/ind-api/data/ads_ind_trade_category_goods_m",
                "rawResponsePath": "shelf/raw/monthly_top_goods.json",
                "status": "success",
                "recordCount": 2,
            },
            {
                "toolName": "sky_tree.market.monthly_speed_goods",
                "endpoint": "/ind-api/data/ads_ind_sycm_speed_category_goods_m",
                "rawResponsePath": "shelf/raw/monthly_speed_goods.json",
                "status": "success",
                "recordCount": 1,
            },
            {
                "toolName": "sky_tree.market.weekly_top_goods",
                "endpoint": "/ind-api/data/ads_ind_trade_category_goods_w",
                "rawResponsePath": "shelf/raw/weekly_top_goods.json",
                "status": "success",
                "recordCount": 1,
            },
            {
                "toolName": "sky_tree.market.weekly_speed_goods",
                "endpoint": "/ind-api/data/ads_ind_category_speed_goods_w",
                "rawResponsePath": "shelf/raw/weekly_speed_goods.json",
                "status": "success",
                "recordCount": 1,
            },
            {
                "toolName": "sky_tree.market.price_band_summary",
                "endpoint": "/ind-api/data/ads_price_range_rank_m",
                "rawResponsePath": "shelf/raw/price_band_summary.json",
                "status": "success",
                "recordCount": 2,
            },
            {
                "toolName": "sky_tree.market.price_band_goods",
                "endpoint": "/ind-api/data/ads_goods_price_range_rank_m_cust_price",
                "rawResponsePath": "shelf/raw/price_band_goods_*.json",
                "status": "success",
                "recordCount": 3,
                "fileBreakdown": [
                    {"file": "price_band_goods_0_35_自然.json", "recordCount": 2, "status": "success"},
                    {"file": "price_band_goods_35_90_轻薄.json", "recordCount": 1, "status": "success"},
                ],
            },
            {
                "toolName": "sky_tree.market.industry_keywords_7d",
                "endpoint": "/ind-api/data/ads_industry_keywords_7d",
                "rawResponsePath": "shelf/raw/industry_keywords_7d.json",
                "status": "success",
                "recordCount": 2,
            },
            {
                "toolName": "sky_tree.self.goods_list",
                "endpoint": "/self-api/data/goods/get_goods",
                "rawResponsePath": "shelf/raw/own_goods.json",
                "status": "success",
                "recordCount": 2,
            },
            {
                "toolName": "sky_tree.self.goods_metrics_nd",
                "endpoint": "/self-api/data/goods/ads_fact_item_summary_nd",
                "rawResponsePath": "shelf/raw/own_goods_metrics_nd.json",
                "status": "success",
                "recordCount": 3,
            },
        ],
    }
    write_json(artifact_root / "shelf/raw_shelf_manifest.json", manifest)
    write_json(
        artifact_root / "shelf/raw/monthly_top_goods.json",
        raw_doc(
            [
                {"goods_id": "m1", "goods_name": "月榜商品1", "sales_revenue": "1000", "rank": "1", "goods_img": "https://example.com/m1.jpg", "cid": "50023285"},
                {"goods_id": "m2", "goods_name": "月榜商品2", "sales_revenue": "900", "rank": "2", "goods_img": "https://example.com/m2.jpg", "cid": "50023285"},
            ]
        ),
    )
    write_json(
        artifact_root / "shelf/raw/monthly_speed_goods.json",
        raw_doc([{"goods_id": "ms1", "goods_name": "月增商品", "sales_revenue_month_month": "0.5", "rank": "1", "cid": "50023285"}]),
    )
    write_json(
        artifact_root / "shelf/raw/weekly_top_goods.json",
        raw_doc([{"goods_id": "w1", "goods_name": "周榜商品", "rank": "1", "last_week_rank": "3", "cid": "50023285"}]),
    )
    write_json(
        artifact_root / "shelf/raw/weekly_speed_goods.json",
        raw_doc([{"goods_id": "ws1", "goods_name": "周增商品", "rank": "5", "last_week_rank": "50", "cid": "50023285"}]),
    )
    write_json(
        artifact_root / "shelf/raw/price_band_summary.json",
        raw_doc(
            [
                {"category_name": "刘海片", "min_price": "0", "max_price": "35", "sales_revenue": "101", "business_date": "2026-04-01", "cid": "50023285"},
                {"category_name": "刘海片", "min_price": "35", "max_price": "90", "sales_revenue": "202", "business_date": "2026-04-01", "cid": "50023285"},
            ]
        ),
    )
    write_json(
        artifact_root / "shelf/raw/price_band_goods_0_35_自然.json",
        raw_doc(
            [
                {"goods_id": "pb1", "goods_name": "价格带商品1", "goods_img": "https://example.com/pb1.jpg", "min_price": "0", "max_price": "35", "sales_revenue": "300", "sales_revenue_month_month": "0.2", "keywords": "女\n自然", "cid": "50023285"},
                {"goods_id": "pb2", "goods_name": "价格带商品2", "goods_img": "https://example.com/pb2.jpg", "min_price": "0", "max_price": "35", "sales_revenue": "200", "keywords": "女\n头顶", "cid": "50023285"},
            ]
        ),
    )
    write_json(
        artifact_root / "shelf/raw/price_band_goods_35_90_轻薄.json",
        raw_doc([{"goods_id": "pb3", "goods_name": "价格带商品3", "min_price": "35", "max_price": "90", "sales_revenue": "400", "keywords": "女\n轻薄", "cid": "50023285"}]),
    )
    write_json(
        artifact_root / "shelf/raw/own_goods.json",
        raw_doc(
            [
                {"goods_id": "own1", "name": "自有商品1", "pic": "https://example.com/own1.jpg", "shop_id": "shop1", "cid": "50023285"},
                {"goods_id": "own2", "name": "自有商品2", "pic": "https://example.com/own2.jpg", "shop_id": "shop1", "cid": "50023285"},
            ]
        ),
    )
    write_json(
        artifact_root / "shelf/raw/industry_keywords_7d.json",
        raw_doc(
            [
                {
                    "keywords": "头顶",
                    "category_id": "50023285",
                    "category_name": "刘海片",
                    "biz_date": "2026-05-16",
                    "search_popularity_range": "5000 ~ 10000",
                    "search_popularity_start": "5000",
                    "search_popularity_end": "10000",
                    "search_popularity_mom": "-0.0500",
                    "search_popularity_yoy": "-0.3000",
                    "click_rate": "0.0085",
                    "click_rate_mom": "0.0000",
                    "click_rate_yoy": "-0.0556",
                    "pay_buyers_range": "750 ~ 1000",
                    "pay_buyers_start": "750.00",
                    "pay_buyers_end": "1000.00",
                    "pay_buyers_mom": "-0.1500",
                    "pay_buyers_yoy": "-0.3500",
                    "pay_rate_range": "20% ~ 25%",
                    "pay_rate_start": "0.2000",
                    "pay_rate_end": "0.2500",
                    "pay_rate_mom": "-0.0500",
                    "pay_rate_yoy": "0.0500",
                    "demand_supply_ratio": "0.3600",
                    "demand_supply_ratio_mom": "-0.0270",
                    "demand_supply_ratio_yoy": "-0.2800",
                    "tmall_click_share": "0.4271",
                    "tmall_click_share_mom": "-0.0891",
                    "tmall_click_share_yoy": "0.5213",
                    "data_source": "sycm",
                },
                {
                    "keywords": "白发",
                    "category_id": "50023285",
                    "category_name": "刘海片",
                    "biz_date": "2026-05-16",
                    "search_popularity_range": "1000 ~ 2500",
                    "pay_buyers_range": "100 ~ 250",
                    "demand_supply_ratio": "0.4200",
                    "tmall_click_share": "0.3000",
                },
            ]
        ),
    )
    write_json(
        artifact_root / "shelf/raw/own_goods_metrics_nd.json",
        raw_doc(
            [
                {"goods_id": "own1", "name": "自有商品1", "statist_date": "2026-05-10", "visitors": "10", "real_amount": "100", "real_qty": "1", "pic": "https://example.com/own1.jpg"},
                {"goods_id": "own1", "name": "自有商品1", "statist_date": "2026-05-11", "visitors": "20", "real_amount": "200", "real_qty": "2", "pic": "https://example.com/own1.jpg"},
                {"goods_id": "own2", "name": "自有商品2", "statist_date": "2026-05-10", "visitors": "5", "real_amount": "50", "real_qty": "1", "pic": "https://example.com/own2.jpg"},
            ]
        ),
    )
    return artifact_root


def test_builds_full_shelf_evidence_candidates_from_raw_manifest(tmp_path: Path) -> None:
    artifact_root = make_artifact_root(tmp_path)

    result = subprocess.run(
        [PYTHON, str(SCRIPT_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    doc = json.loads((artifact_root / "shelf/shelf_evidence_candidates.json").read_text(encoding="utf-8"))
    candidates = doc["evidenceCandidates"]
    counts = Counter(item["subType"] for item in candidates)

    assert len(candidates) == 19
    assert counts == {
        "monthly_top_goods": 2,
        "monthly_speed_goods": 1,
        "weekly_top_goods": 1,
        "weekly_speed_goods": 1,
        "price_band_summary": 2,
        "price_band_goods": 3,
        "keyword_price_demand_proxy": 2,
        "industry_keyword_7d": 2,
        "own_product": 2,
        "own_product_performance": 3,
    }
    assert doc["quality"]["coverageMode"] == "full_raw_manifest"
    assert doc["quality"]["candidateCoverage"]["sky_tree.market.price_band_goods"]["rawRecordCount"] == 3
    assert doc["quality"]["candidateCoverage"]["sky_tree.market.price_band_goods"]["candidateCount"] == 3
    assert not any(gap["source"] == "sky_tree.market.industry_keywords_7d" for gap in doc["quality"]["dataGaps"])

    price_band_candidate = next(item for item in candidates if item["subType"] == "price_band_goods")
    assert price_band_candidate["facts"]["pic"] == "https://example.com/pb1.jpg"
    assert price_band_candidate["facts"]["sourceKeyword"] == "自然"
    assert price_band_candidate["facts"]["priceBand"] == "0-35"
    assert price_band_candidate["sourceRef"]["toolName"] == "sky_tree.market.price_band_goods"

    own_perf = [item for item in candidates if item["subType"] == "own_product_performance"]
    assert {item["facts"]["goodsId"] for item in own_perf} == {"own1", "own2"}
    assert {item["facts"]["statistDate"] for item in own_perf} == {"2026-05-10", "2026-05-11"}

    keyword_candidate = next(item for item in candidates if item["subType"] == "industry_keyword_7d" and item["facts"]["keyword"] == "头顶")
    assert keyword_candidate["evidenceType"] == "engagementEvidence"
    assert keyword_candidate["sourceRef"]["toolName"] == "sky_tree.market.industry_keywords_7d"
    assert keyword_candidate["facts"]["searchPopularityRange"] == "5000 ~ 10000"
    assert keyword_candidate["facts"]["searchPopularityStart"] == "5000"
    assert keyword_candidate["facts"]["searchPopularityEnd"] == "10000"
    assert keyword_candidate["facts"]["clickRate"] == "0.0085"
    assert keyword_candidate["facts"]["clickRateMoM"] == "0.0000"
    assert keyword_candidate["facts"]["payBuyersStart"] == "750.00"
    assert keyword_candidate["facts"]["payBuyersEnd"] == "1000.00"
    assert keyword_candidate["facts"]["payRateStart"] == "0.2000"
    assert keyword_candidate["facts"]["payRateEnd"] == "0.2500"
    assert keyword_candidate["facts"]["payRateMoM"] == "-0.0500"
    assert keyword_candidate["facts"]["payRateYoY"] == "0.0500"
    assert keyword_candidate["facts"]["tmallClickShareMoM"] == "-0.0891"
    assert keyword_candidate["facts"]["tmallClickShareYoY"] == "0.5213"
    assert keyword_candidate["facts"]["dataSource"] == "sycm"


def test_builds_own_competitor_proof_matrix_and_gap_candidates_for_entryway_mat(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "entryway_task"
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
                    "rawResponsePath": "shelf/raw/monthly_top_goods.json",
                    "status": "success",
                    "recordCount": 3,
                },
                {
                    "toolName": "dataapi.shelf.dim_ind_goods_m",
                    "legacyToolName": "sky_tree.self.goods_list",
                    "endpoint": "dim_ind_goods_m",
                    "rawResponsePath": "shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json",
                    "status": "success",
                    "recordCount": 1,
                },
            ],
        },
    )
    write_json(
        artifact_root / "shelf/raw/monthly_top_goods.json",
        raw_doc(
            [
                {
                    "goods_id": "own_1",
                    "goods_name": "入户门地垫高级玄关垫可定制",
                    "selling_point": "高级感入户仪式感、轻奢玄关美学、定制化尺寸适配。",
                    "rank": "1",
                    "cid": "201829521",
                },
                {
                    "goods_id": "comp_1",
                    "goods_name": "入户地垫防滑吸水刮泥门口垫",
                    "selling_point": "强吸水、刮泥防滑，可冲洗易清洁。",
                    "rank": "2",
                    "cid": "201829521",
                },
                {
                    "goods_id": "comp_2",
                    "goods_name": "门口地垫吸水防滑不卡门",
                    "selling_point": "低厚度不卡门，雨天吸水防滑。",
                    "rank": "3",
                    "cid": "201829521",
                },
            ]
        ),
    )
    write_json(
        artifact_root / "shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json",
        raw_doc(
            [
                {
                    "goods_id": "own_1",
                    "goods_name": "入户门地垫高级玄关垫可定制",
                    "selling_point": "高级感入户仪式感、轻奢玄关美学、定制化尺寸适配。",
                    "cid": "201829521",
                }
            ]
        ),
    )

    doc = builder.build_candidates(
        artifact_root=artifact_root,
        manifest_path=artifact_root / "shelf/raw_shelf_manifest.json",
        write_side_artifacts=True,
    )

    matrix_path = artifact_root / "shelf/own_competitor_proof_matrix.json"
    assert matrix_path.exists()
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    assert matrix["quality"]["ownGoodsCount"] == 1
    assert matrix["quality"]["competitorBenchmarkCount"] == 2
    assert matrix["quality"]["proofGapCount"] >= 2

    gap_by_key = {item["proofKey"]: item for item in matrix["proofGaps"]}
    assert "slip_proof" in gap_by_key
    assert "water_absorb" in gap_by_key
    assert gap_by_key["slip_proof"]["competitorGoodsIds"] == ["comp_1", "comp_2"]
    assert gap_by_key["slip_proof"]["ownGoodsIds"] == ["own_1"]

    gap_candidates = [item for item in doc["evidenceCandidates"] if item["subType"] == "own_competitor_proof_gap"]
    assert gap_candidates
    slip_gap = next(item for item in gap_candidates if item["facts"]["proofKey"] == "slip_proof")
    assert slip_gap["evidenceType"] == "gapEvidence"
    assert slip_gap["facts"]["gapType"] == "own_competitor_proof_gap"
    assert slip_gap["facts"]["evidenceRole"] == "proofStandardGap"
    assert slip_gap["facts"]["proofLabel"] == "防滑证明"
    assert slip_gap["facts"]["competitorGoodsIds"] == ["comp_1", "comp_2"]
    assert slip_gap["sourceRef"]["rawPath"] == "shelf/own_competitor_proof_matrix.json"
    assert "不能直接证明用户需求" in " ".join(slip_gap["limitations"])


def test_proof_matrix_uses_probe_dim_ind_goods_m_when_manifest_lacks_own_goods(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "entryway_task"
    write_json(
        artifact_root / "shelf/raw_shelf_manifest.json",
        {
            "taskId": "entryway_shelf_task_probe_own",
            "categoryProfile": {"categoryId": "201829521", "categoryName": "入户地垫"},
            "toolExecutions": [
                {
                    "toolName": "dataapi.growth.monthly_top_goods",
                    "legacyToolName": "sky_tree.market.monthly_top_goods",
                    "endpoint": "ads_rpt_category_top300_analysis",
                    "rawResponsePath": "shelf/raw/monthly_top_goods.json",
                    "status": "success",
                    "recordCount": 2,
                }
            ],
        },
    )
    write_json(
        artifact_root / "shelf/raw/monthly_top_goods.json",
        raw_doc(
            [
                {
                    "goods_id": "own_1",
                    "goods_name": "入户门地垫高级玄关垫可定制",
                    "selling_point": "高级感入户仪式感、轻奢玄关美学、定制化尺寸适配。",
                    "rank": "1",
                    "cid": "201829521",
                },
                {
                    "goods_id": "comp_1",
                    "goods_name": "入户地垫防滑吸水刮泥门口垫",
                    "selling_point": "强吸水、刮泥防滑，可冲洗易清洁。",
                    "rank": "2",
                    "cid": "201829521",
                },
            ]
        ),
    )
    write_json(
        artifact_root / "shelf/probe/shelf_data_completeness_probe.json",
        {
            "probeExecutions": [
                {
                    "toolName": "dataapi.shelf.dim_ind_goods_m",
                    "endpoint": "dim_ind_goods_m",
                    "rawResponsePath": "shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json",
                    "status": "available",
                    "recordCount": 1,
                }
            ]
        },
    )
    write_json(
        artifact_root / "shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json",
        raw_doc(
            [
                {
                    "goods_id": "own_1",
                    "goods_name": "入户门地垫高级玄关垫可定制",
                    "selling_point": "高级感入户仪式感、轻奢玄关美学、定制化尺寸适配。",
                    "cid": "201829521",
                }
            ]
        ),
    )

    builder.build_candidates(
        artifact_root=artifact_root,
        manifest_path=artifact_root / "shelf/raw_shelf_manifest.json",
        write_side_artifacts=True,
    )

    matrix = json.loads((artifact_root / "shelf/own_competitor_proof_matrix.json").read_text(encoding="utf-8"))
    assert matrix["quality"]["ownGoodsCount"] == 1
    assert matrix["quality"]["competitorBenchmarkCount"] == 1
    assert matrix["ownGoods"][0]["goodsId"] == "own_1"
    assert [item["goodsId"] for item in matrix["competitorBenchmarks"]] == ["comp_1"]


def test_shelf_templates_include_industry_keyword_7d_collection_contract() -> None:
    collection_plan = json.loads((ROOT / "skills/core/shelf-market-intelligence/templates/shelf_collection_plan.json").read_text(encoding="utf-8"))
    raw_manifest = json.loads((ROOT / "skills/core/shelf-market-intelligence/templates/raw_shelf_manifest.json").read_text(encoding="utf-8"))
    tool_doc = (ROOT / "skills/core/shelf-market-intelligence/references/sky_tree_market_tools.md").read_text(encoding="utf-8")
    execution_doc = (ROOT / "skills/core/shelf-market-intelligence/references/execution_patterns.md").read_text(encoding="utf-8")

    tool_call = next(item for item in collection_plan["toolCalls"] if item["toolName"] == "sky_tree.market.industry_keywords_7d")
    assert collection_plan["categoryProfile"]["industryKeywordFallbackCategories"] == [
        {
            "categoryId": "50023325",
            "categoryName": "其它假发",
            "reason": "刘海片近 7 天关键词为空，用上级/相邻假发类目补充搜索趋势代理。",
        }
    ]
    assert tool_call["enabled"] is True
    assert tool_call["params"] == {
        "category_id": "50023285",
        "start_date": "2026-05-16",
        "end_date": "2026-05-16",
        "pageNum": 1,
        "pageSize": 300,
    }
    assert tool_call["outputPath"] == "shelf/raw/industry_keywords_7d.json"

    manifest_execution = next(item for item in raw_manifest["toolExecutions"] if item["toolName"] == "sky_tree.market.industry_keywords_7d")
    assert manifest_execution["endpoint"] == "/ind-api/data/ads_industry_keywords_7d"
    assert manifest_execution["requestParams"]["category_id"] == "50023285"
    assert manifest_execution["rawResponsePath"] == "shelf/raw/industry_keywords_7d.json"

    assert "sky_tree.market.industry_keywords_7d" in tool_doc
    assert "/ind-api/data/ads_industry_keywords_7d" in tool_doc
    assert "search_popularity_range" in tool_doc
    assert "pay_buyers_range" in tool_doc
    assert "demand_supply_ratio" in tool_doc
    assert "tmall_click_share" in tool_doc
    assert "sky_tree.market.industry_keywords_7d" in execution_doc


def test_real_g1_raw_manifest_generates_full_candidate_counts() -> None:
    builder = load_builder()
    artifact_root = ROOT
    manifest = json.loads((ROOT / "shelf/raw_shelf_manifest.json").read_text(encoding="utf-8"))
    doc = builder.build_candidates(
        artifact_root=artifact_root,
        manifest_path=ROOT / "shelf/raw_shelf_manifest.json",
    )
    counts = Counter(item["subType"] for item in doc["evidenceCandidates"])

    expected_by_subtype = {
        "sky_tree.market.monthly_top_goods": "monthly_top_goods",
        "sky_tree.market.monthly_speed_goods": "monthly_speed_goods",
        "sky_tree.market.weekly_top_goods": "weekly_top_goods",
        "sky_tree.market.weekly_speed_goods": "weekly_speed_goods",
        "sky_tree.market.price_band_summary": "price_band_summary",
        "sky_tree.market.price_band_goods": "price_band_goods",
        "sky_tree.self.goods_list": "own_product",
        "sky_tree.self.goods_metrics_nd": "own_product_performance",
    }
    for execution in manifest["toolExecutions"]:
        sub_type = expected_by_subtype.get(execution["toolName"])
        if not sub_type:
            continue
        assert counts[sub_type] == execution["recordCount"]
        assert doc["quality"]["candidateCoverage"][execution["toolName"]]["candidateCount"] == execution["recordCount"]

    keyword_executions = [
        item
        for item in manifest["toolExecutions"]
        if item["toolName"] == "sky_tree.market.industry_keywords_7d"
    ]
    assert counts["industry_keyword_7d"] == sum(item["recordCount"] for item in keyword_executions)
    if counts["industry_keyword_7d"] == 0:
        assert any(gap["source"] == "sky_tree.market.industry_keywords_7d" for gap in doc["quality"]["dataGaps"])


def test_pending_industry_keywords_7d_placeholder_still_reports_data_gap(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "shelf/raw_shelf_manifest.json",
        {
            "taskId": "shelf_task_pending_keyword",
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "toolExecutions": [
                {
                    "toolName": "sky_tree.market.industry_keywords_7d",
                    "endpoint": "/ind-api/data/ads_industry_keywords_7d",
                    "rawResponsePath": "shelf/raw/industry_keywords_7d.json",
                    "status": "pending",
                    "recordCount": 0,
                    "warnings": ["真实接口响应尚未采集，当前 raw 文件为待采集占位。"],
                }
            ],
        },
    )
    write_json(
        artifact_root / "shelf/raw/industry_keywords_7d.json",
        {
            "code": "200",
            "msg": "pending_collection_placeholder",
            "data": {"pageNum": 1, "pageSize": 300, "totalNum": 0, "result": []},
        },
    )

    doc = builder.build_candidates(
        artifact_root=artifact_root,
        manifest_path=artifact_root / "shelf/raw_shelf_manifest.json",
    )
    counts = Counter(item["subType"] for item in doc["evidenceCandidates"])

    assert counts["industry_keyword_7d"] == 0
    assert doc["quality"]["candidateCoverage"]["sky_tree.market.industry_keywords_7d"]["status"] == "mapped"
    assert any(
        gap["source"] == "sky_tree.market.industry_keywords_7d"
        and gap["gapType"] == "raw_source_pending_collection"
        for gap in doc["quality"]["dataGaps"]
    )


def test_industry_keyword_fallback_candidates_keep_target_and_fallback_category_refs(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = tmp_path / "task"
    write_json(
        artifact_root / "shelf/raw_shelf_manifest.json",
        {
            "taskId": "shelf_task_keyword_fallback",
            "categoryProfile": {"categoryId": "50023285", "categoryName": "刘海片"},
            "toolExecutions": [
                {
                    "toolName": "sky_tree.market.industry_keywords_7d",
                    "endpoint": "/ind-api/data/ads_industry_keywords_7d",
                    "categoryId": "50023285",
                    "rawResponsePath": "shelf/raw/industry_keywords_7d.json",
                    "requestParams": {
                        "category_id": "50023285",
                        "start_date": "2026-05-16",
                        "end_date": "2026-05-16",
                    },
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
        artifact_root / "shelf/raw/industry_keywords_7d.json",
        raw_doc([]),
    )
    write_json(
        artifact_root / "shelf/raw/industry_keywords_7d__fallback_50023325.json",
        raw_doc(
            [
                {
                    "keywords": "头模",
                    "category_id": "50023325",
                    "category_name": "其它假发",
                    "biz_date": "2026-05-16",
                    "search_popularity_range": "5000 ~ 10000",
                    "pay_buyers_range": "750 ~ 1000",
                }
            ]
        ),
    )

    doc = builder.build_candidates(
        artifact_root=artifact_root,
        manifest_path=artifact_root / "shelf/raw_shelf_manifest.json",
    )
    keyword_candidates = [item for item in doc["evidenceCandidates"] if item["subType"] == "industry_keyword_7d"]

    assert len(keyword_candidates) == 1
    candidate = keyword_candidates[0]
    assert candidate["facts"]["keyword"] == "头模"
    assert candidate["facts"]["categoryId"] == "50023325"
    assert candidate["facts"]["targetCategoryId"] == "50023285"
    assert candidate["facts"]["fallbackCategoryId"] == "50023325"
    assert candidate["facts"]["fallbackCategoryName"] == "其它假发"
    assert candidate["sourceRef"]["categoryId"] == "50023325"
    assert candidate["sourceRef"]["targetCategoryId"] == "50023285"
    assert candidate["sourceRef"]["fallbackCategoryId"] == "50023325"
    assert candidate["sourceRef"]["fallbackReason"] == "刘海片近 7 天关键词为空，用上级/相邻假发类目补充搜索趋势代理。"
    assert "fallback category" in " ".join(candidate["limitations"])
    assert any(
        gap["source"] == "sky_tree.market.industry_keywords_7d"
        and gap["gapType"] == "target_category_keyword_empty"
        and gap["fallbackCategoryId"] == "50023325"
        for gap in doc["quality"]["dataGaps"]
    )
