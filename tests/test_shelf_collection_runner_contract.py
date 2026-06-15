from __future__ import annotations

import importlib.util
import json
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py"


def load_runner():
    spec = importlib.util.spec_from_file_location("run_shelf_collection", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def api_doc(rows: list[dict[str, Any]], *, page_num: int = 1, page_size: int = 100, total_num: int | None = None) -> dict[str, Any]:
    return {
        "code": "200",
        "msg": "成功",
        "data": {
            "pageNum": page_num,
            "pageSize": page_size,
            "totalNum": len(rows) if total_num is None else total_num,
            "result": rows,
        },
    }


def make_collection_plan(artifact_root: Path) -> Path:
    plan = {
        "taskId": "shelf_runner_test",
        "skillName": "shelf-market-intelligence",
        "createdAt": "2026-06-08T00:00:00+08:00",
        "tenantProfile": {
            "tenantId": "tenant-test",
            "userId": "user-test",
            "enterpriseName": "测试企业",
        },
        "categoryProfile": {
            "categoryId": "50023285",
            "categoryName": "刘海片",
            "keywordSeeds": ["头顶", "轻薄"],
            "ownShopIds": ["shop-test"],
        },
        "dateRange": {
            "businessDate": "2026-04-01",
            "monthStartDate": "2026-04-01",
            "monthEndDate": "2026-04-01",
            "weekStartDate": "2026-05-04",
            "weekEndDate": "2026-05-04",
            "ownMetricsStartDate": "2026-05-10",
            "ownMetricsEndDate": "2026-05-13",
        },
        "toolCalls": [
            {
                "toolName": "sky_tree.market.monthly_top_goods",
                "enabled": True,
                "params": {
                    "cid": "50023285",
                    "start_date": "2026-04-01",
                    "end_date": "2026-04-01",
                    "pageNum": 1,
                    "pageSize": 2,
                },
                "outputPath": "shelf/raw/monthly_top_goods.json",
            },
            {
                "toolName": "sky_tree.market.price_band_summary",
                "enabled": True,
                "params": {
                    "cid": "50023285",
                    "business_date": "2026-04-01",
                    "is_top300": None,
                    "keywords": "",
                },
                "outputPath": "shelf/raw/price_band_summary.json",
            },
            {
                "toolName": "sky_tree.market.industry_keywords_7d",
                "enabled": True,
                "params": {
                    "category_id": "50023285",
                    "start_date": "2026-05-16",
                    "end_date": "2026-05-16",
                    "pageNum": 1,
                    "pageSize": 300,
                },
                "outputPath": "shelf/raw/industry_keywords_7d.json",
            },
            {
                "toolName": "sky_tree.market.price_band_goods",
                "enabled": True,
                "params": {
                    "cid": "50023285",
                    "business_date": "2026-04-01",
                    "min_price": "__FROM_PRICE_BAND_SUMMARY__",
                    "max_price": "__FROM_PRICE_BAND_SUMMARY__",
                    "keywords": "__KEYWORD_ITERATION__",
                    "is_top300": None,
                    "pageNum": 1,
                    "pageSize": 100,
                },
                "outputPath": "shelf/raw/price_band_goods_*.json",
            },
            {
                "toolName": "sky_tree.self.goods_list",
                "enabled": True,
                "params": {
                    "shop_id": "shop-test",
                    "cid": "50023285",
                },
                "outputPath": "shelf/raw/own_goods.json",
            },
            {
                "toolName": "sky_tree.self.goods_metrics_nd",
                "enabled": True,
                "params": {
                    "start_date": "2026-05-10",
                    "end_date": "2026-05-13",
                    "goods_id_list": "__FROM_OWN_GOODS_LIST__",
                },
                "outputPath": "shelf/raw/own_goods_metrics_nd.json",
            },
        ],
    }
    path = artifact_root / "shelf/shelf_collection_plan.json"
    write_json(path, plan)
    return path


def test_runner_executes_shelf_plan_with_pagination_and_dependent_tools(tmp_path: Path) -> None:
    runner = load_runner()
    artifact_root = tmp_path / "task"
    plan_path = make_collection_plan(artifact_root)
    calls: list[tuple[str, dict[str, Any], str, str]] = []

    def fake_post(endpoint: str, params: dict[str, Any], *, tenant_id: str, user_id: str, base_url: str, timeout_sec: int) -> dict[str, Any]:
        calls.append((endpoint, dict(params), tenant_id, user_id))
        if endpoint == "/ind-api/data/ads_ind_trade_category_goods_m":
            page_num = int(params["pageNum"])
            if page_num == 1:
                return api_doc(
                    [
                        {"goods_id": "m1", "goods_name": "月榜1", "cid": "50023285"},
                        {"goods_id": "m2", "goods_name": "月榜2", "cid": "50023285"},
                    ],
                    page_num=1,
                    page_size=2,
                    total_num=3,
                )
            return api_doc([{"goods_id": "m3", "goods_name": "月榜3", "cid": "50023285"}], page_num=2, page_size=2, total_num=3)
        if endpoint == "/ind-api/data/ads_price_range_rank_m":
            return api_doc(
                [
                    {"cid": "50023285", "min_price": "0", "max_price": "35", "business_date": "2026-04-01"},
                    {"cid": "50023285", "min_price": "35", "max_price": None, "business_date": "2026-04-01"},
                ]
            )
        if endpoint == "/ind-api/data/ads_industry_keywords_7d":
            return api_doc(
                [
                    {
                        "keywords": "头顶",
                        "category_id": "50023285",
                        "search_popularity_range": "5000 ~ 10000",
                        "biz_date": "2026-05-16",
                    }
                ],
                page_size=300,
            )
        if endpoint == "/ind-api/data/ads_goods_price_range_rank_m_cust_price":
            return api_doc(
                [
                    {
                        "goods_id": f"pb_{params['min_price']}_{params['max_price']}_{params['keywords']}",
                        "goods_name": f"价格带{params['keywords']}",
                        "min_price": params["min_price"],
                        "max_price": params["max_price"],
                        "keywords": params["keywords"],
                    }
                ]
            )
        if endpoint == "/self-api/data/goods/get_goods":
            assert params["c_id"] == "50023285"
            assert params["user_id_list"] == "user-test"
            assert params["sortColumn"] == "real_amount"
            return api_doc(
                [
                    {"goods_id": "own1", "name": "自有1", "pic": "https://example.com/own1.jpg"},
                    {"goods_id": "own2", "name": "自有2", "pic": "https://example.com/own2.jpg"},
                ]
            )
        if endpoint == "/self-api/data/goods/ads_fact_item_summary_nd":
            assert params["goods_id_list"] == "own1,own2"
            return api_doc(
                [
                    {"goods_id": "own1", "statist_date": "2026-05-10", "real_amount": "100"},
                    {"goods_id": "own2", "statist_date": "2026-05-10", "real_amount": "200"},
                ]
            )
        raise AssertionError(endpoint)

    manifest = runner.run_collection(
        artifact_root=artifact_root,
        collection_plan_path=plan_path,
        manifest_output=artifact_root / "shelf/raw_shelf_manifest.json",
        post_json=fake_post,
    )

    monthly_raw = json.loads((artifact_root / "shelf/raw/monthly_top_goods.json").read_text(encoding="utf-8"))
    keyword_raw = json.loads((artifact_root / "shelf/raw/industry_keywords_7d.json").read_text(encoding="utf-8"))
    price_band_files = sorted((artifact_root / "shelf/raw").glob("price_band_goods_*.json"))

    assert [row["goods_id"] for row in monthly_raw["data"]["result"]] == ["m1", "m2", "m3"]
    assert keyword_raw["data"]["result"][0]["keywords"] == "头顶"
    assert len(price_band_files) == 4
    assert any(path.name == "price_band_goods_35_inf_头顶.json" for path in price_band_files)
    assert manifest["overallStatus"] == "complete"
    assert manifest["gapsSummary"] == "All 6 tools executed successfully. 6/6 success."
    assert manifest.get("dataGaps", []) == []

    executions = {item["toolName"]: item for item in manifest["toolExecutions"]}
    assert executions["sky_tree.market.monthly_top_goods"]["recordCount"] == 3
    assert executions["sky_tree.market.industry_keywords_7d"]["status"] == "success"
    assert executions["sky_tree.market.industry_keywords_7d"]["recordCount"] == 1
    assert executions["sky_tree.market.price_band_goods"]["recordCount"] == 4
    assert len(executions["sky_tree.market.price_band_goods"]["fileBreakdown"]) == 4
    assert executions["sky_tree.self.goods_metrics_nd"]["requestParams"]["goods_id_list"] == "own1,own2"
    assert any(call[0] == "/ind-api/data/ads_ind_trade_category_goods_m" and call[1].get("pageNum") == 2 for call in calls)


def test_runner_records_failed_tool_execution_without_fabricating_raw(tmp_path: Path) -> None:
    runner = load_runner()
    artifact_root = tmp_path / "task"
    plan_path = make_collection_plan(artifact_root)

    def fake_post(endpoint: str, params: dict[str, Any], *, tenant_id: str, user_id: str, base_url: str, timeout_sec: int) -> dict[str, Any]:
        if endpoint == "/ind-api/data/ads_price_range_rank_m":
            raise RuntimeError("接口超时")
        return api_doc([])

    manifest = runner.run_collection(
        artifact_root=artifact_root,
        collection_plan_path=plan_path,
        manifest_output=artifact_root / "shelf/raw_shelf_manifest.json",
        post_json=fake_post,
    )
    executions = {item["toolName"]: item for item in manifest["toolExecutions"]}

    assert manifest["overallStatus"] == "partial"
    assert executions["sky_tree.market.price_band_summary"]["status"] == "failed"
    assert executions["sky_tree.market.price_band_summary"]["recordCount"] == 0
    assert executions["sky_tree.market.price_band_summary"]["warnings"] == ["接口超时"]
    assert not (artifact_root / "shelf/raw/price_band_summary.json").exists()
    assert any(
        gap["source"] == "sky_tree.market.price_band_summary"
        and gap["gapType"] == "tool_execution_failed"
        for gap in manifest["dataGaps"]
    )


def test_runner_collects_industry_keyword_fallback_when_target_category_is_empty(tmp_path: Path) -> None:
    runner = load_runner()
    artifact_root = tmp_path / "task"
    plan_path = make_collection_plan(artifact_root)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan["categoryProfile"]["industryKeywordFallbackCategories"] = [
        {
            "categoryId": "50023325",
            "categoryName": "其它假发",
            "reason": "刘海片近 7 天关键词为空，用上级/相邻假发类目补充搜索趋势代理。",
        }
    ]
    write_json(plan_path, plan)
    calls: list[dict[str, Any]] = []

    def fake_post(endpoint: str, params: dict[str, Any], *, tenant_id: str, user_id: str, base_url: str, timeout_sec: int) -> dict[str, Any]:
        calls.append({"endpoint": endpoint, "params": dict(params)})
        if endpoint == "/ind-api/data/ads_industry_keywords_7d":
            if params["category_id"] == "50023285":
                return api_doc([], page_size=300)
            if params["category_id"] == "50023325":
                return api_doc(
                    [
                        {
                            "keywords": "头模",
                            "category_id": "50023325",
                            "category_name": "其它假发",
                            "biz_date": "2026-05-16",
                            "search_popularity_range": "5000 ~ 10000",
                        }
                    ],
                    page_size=300,
                )
        return api_doc([])

    manifest = runner.run_collection(
        artifact_root=artifact_root,
        collection_plan_path=plan_path,
        manifest_output=artifact_root / "shelf/raw_shelf_manifest.json",
        post_json=fake_post,
    )

    keyword_raw = json.loads((artifact_root / "shelf/raw/industry_keywords_7d.json").read_text(encoding="utf-8"))
    fallback_raw = json.loads((artifact_root / "shelf/raw/industry_keywords_7d__fallback_50023325.json").read_text(encoding="utf-8"))
    keyword_executions = [
        item for item in manifest["toolExecutions"]
        if item["toolName"] == "sky_tree.market.industry_keywords_7d"
    ]

    assert manifest["overallStatus"] == "complete"
    assert len(keyword_executions) == 2
    assert keyword_raw["data"]["result"] == []
    assert fallback_raw["data"]["result"][0]["keywords"] == "头模"
    assert keyword_executions[0]["categoryId"] == "50023285"
    assert keyword_executions[0]["recordCount"] == 0
    assert keyword_executions[1]["categoryId"] == "50023325"
    assert keyword_executions[1]["recordCount"] == 1
    assert keyword_executions[1]["rawResponsePath"] == "shelf/raw/industry_keywords_7d__fallback_50023325.json"
    assert keyword_executions[1]["fallbackForCategoryId"] == "50023285"
    assert keyword_executions[1]["fallbackCategoryName"] == "其它假发"
    assert keyword_executions[1]["requestParams"]["category_id"] == "50023325"
    assert any(
        call["endpoint"] == "/ind-api/data/ads_industry_keywords_7d"
        and call["params"]["category_id"] == "50023325"
        for call in calls
    )


def make_dataapi_plan(artifact_root: Path) -> Path:
    plan = {
        "taskId": "dataapi_runner_test",
        "skillName": "shelf-market-intelligence",
        "schemaVersion": "0.1.0",
        "tenantProfile": {
            "tenantId": {
                "envKey": "ZICHEN_TENANT_ID",
                "present": True,
                "visibility": "hidden",
                "materializeAtRuntime": True,
            },
            "userId": {
                "envKey": "ZICHEN_USER_ID",
                "present": True,
                "visibility": "hidden",
                "materializeAtRuntime": True,
            },
        },
        "sourceConfig": {
            "interfaceFamily": "dataapi_growth_v2",
            "baseUrl": {
                "envKey": "ZICHEN_BASE_URL",
                "present": True,
                "visibility": "hidden",
                "materializeAtRuntime": True,
            },
            "auth": {
                "headers": {
                    "x-ca-appCodeKey": {
                        "envKey": "ZICHEN_APP_CODE_KEY",
                        "present": True,
                        "visibility": "hidden",
                    },
                    "x-ca-appCode": {
                        "envKey": "ZICHEN_APP_CODE",
                        "present": True,
                        "visibility": "hidden",
                    },
                    "Content-Type": {"value": "application/json", "visibility": "safe"},
                }
            },
            "apiDocRef": "DataAPI/智能体数仓完整接口文档_整理版.md",
        },
        "categoryProfile": {
            "categoryId": "201829521",
            "categoryName": "入户地垫",
        },
        "dateRange": {
            "businessDate": "2026-05-01",
            "monthStartDate": "2026-05-01",
            "monthEndDate": "2026-05-01",
            "weekStartDate": "2026-06-08",
            "weekEndDate": "2026-06-08",
        },
        "toolCalls": [
            {
                "toolName": "dataapi.growth.monthly_top_goods",
                "legacyToolName": "sky_tree.market.monthly_top_goods",
                "enabled": True,
                "method": "POST",
                "docEndpoint": "/data/ads_rpt_category_top300_analysis",
                "relativeEndpointWhenBaseUrlIncludesData": "ads_rpt_category_top300_analysis",
                "params": {
                    "cid": "201829521",
                    "start_date": "2026-05-01",
                    "end_date": "2026-05-01",
                    "pageNum": 1,
                    "pageSize": 2,
                },
                "outputPath": "shelf/raw/monthly_top_goods.json",
            },
            {
                "toolName": "dataapi.growth.price_band_summary",
                "legacyToolName": "sky_tree.market.price_band_summary",
                "enabled": True,
                "method": "POST",
                "docEndpoint": "/data/ads_price_range_rank_m",
                "relativeEndpointWhenBaseUrlIncludesData": "ads_price_range_rank_m",
                "params": {
                    "cid": "201829521",
                    "business_date": "2026-05-01",
                    "keywords": "",
                },
                "outputPath": "shelf/raw/price_band_summary.json",
            },
            {
                "toolName": "dataapi.growth.price_band_goods",
                "legacyToolName": "sky_tree.market.price_band_goods",
                "enabled": True,
                "method": "POST",
                "docEndpoint": "/data/ads_goods_price_range_rank_m_cust_price",
                "relativeEndpointWhenBaseUrlIncludesData": "ads_goods_price_range_rank_m_cust_price",
                "params": {
                    "cid": "201829521",
                    "business_date": "2026-05-01",
                    "min_price": "__FROM_PRICE_BAND_SUMMARY__",
                    "max_price": "__FROM_PRICE_BAND_SUMMARY__",
                },
                "outputPath": "shelf/raw/price_band_goods_*.json",
                "dependsOn": ["dataapi.growth.price_band_summary"],
            },
        ],
    }
    write_json(
        artifact_root / "strategy/trigger_keyword_plan.json",
        {
            "configuredKeywords": [
                {"keyword": "入户地垫"},
                {"keyword": "防滑地垫"},
            ],
            "rankedKeywords": [
                {"keyword": "吸水地垫"},
            ],
        },
    )
    path = artifact_root / "shelf/shelf_collection_plan_dataapi_v2.json"
    write_json(path, plan)
    return path


def test_dataapi_runner_uses_registry_endpoints_auth_headers_and_redacts_secrets(tmp_path: Path, monkeypatch: Any) -> None:
    runner = load_runner()
    artifact_root = tmp_path / "task"
    plan_path = make_dataapi_plan(artifact_root)
    monkeypatch.setenv("ZICHEN_TENANT_ID", "tenant-secret")
    monkeypatch.setenv("ZICHEN_USER_ID", "user-secret")
    monkeypatch.setenv("ZICHEN_BASE_URL", "https://example.test/openApi/api/1958050182385065986/5/data")
    monkeypatch.setenv("ZICHEN_APP_CODE_KEY", "code-key-secret")
    monkeypatch.setenv("ZICHEN_APP_CODE", "code-secret")
    calls: list[dict[str, Any]] = []

    def fake_request(
        endpoint: str,
        params: dict[str, Any],
        *,
        tenant_id: str,
        user_id: str,
        base_url: str,
        timeout_sec: int,
        method: str = "POST",
        headers: dict[str, str] | None = None,
        query_params: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        calls.append(
            {
                "endpoint": endpoint,
                "params": dict(params),
                "tenant_id": tenant_id,
                "user_id": user_id,
                "base_url": base_url,
                "method": method,
                "headers": dict(headers or {}),
                "query_params": dict(query_params or {}),
            }
        )
        if endpoint == "ads_rpt_category_top300_analysis":
            return api_doc(
                [
                    {"goods_id": "m1", "goods_name": "入户垫1", "cid": "201829521"},
                    {"goods_id": "m2", "goods_name": "入户垫2", "cid": "201829521"},
                ]
            )
        if endpoint == "ads_price_range_rank_m":
            return api_doc(
                [
                    {"min_price": "0", "max_price": "40", "cid": "201829521"},
                ]
            )
        if endpoint == "ads_goods_price_range_rank_m_cust_price":
            return api_doc(
                [
                    {
                        "goods_id": f"pb_{params['keywords']}",
                        "keywords": params["keywords"],
                        "min_price": params["min_price"],
                        "max_price": params["max_price"],
                    }
                ]
            )
        raise AssertionError(endpoint)

    manifest = runner.run_collection(
        artifact_root=artifact_root,
        collection_plan_path=plan_path,
        manifest_output=artifact_root / "shelf/raw_shelf_manifest.json",
        post_json=fake_request,
    )

    assert manifest["source"]["provider"] == "dataapi_growth_v2"
    assert manifest["source"]["tenantId"] == {"envKey": "ZICHEN_TENANT_ID", "present": True, "visibility": "hidden"}
    assert manifest["source"]["userId"] == {"envKey": "ZICHEN_USER_ID", "present": True, "visibility": "hidden"}
    assert manifest["quality"]["dataApiEndpointFamilyValid"] is True
    assert manifest["quality"]["dataApiHeaderAuthPresent"] is True
    assert manifest["quality"]["rawSecretLeakageCount"] == 0
    assert manifest["quality"]["configuredToolCoverageRate"] == 1.0
    assert manifest["quality"]["unsupportedConfiguredToolCount"] == 0
    assert manifest["quality"]["catalogTraceCoverageRate"] == 1.0
    assert manifest["overallStatus"] == "complete"
    assert manifest.get("dataGaps", []) == []
    assert calls[0]["endpoint"] == "ads_rpt_category_top300_analysis"
    assert calls[0]["query_params"] == {"tenantId": "tenant-secret", "userId": "user-secret"}
    assert calls[0]["headers"]["x-ca-appCodeKey"] == "code-key-secret"
    assert calls[0]["headers"]["x-ca-appCode"] == "code-secret"
    assert calls[0]["base_url"].endswith("/data")
    assert all(call["endpoint"].startswith("/ind-api") is False for call in calls)
    price_band_files = sorted((artifact_root / "shelf/raw").glob("price_band_goods_*.json"))
    assert [path.name for path in price_band_files] == [
        "price_band_goods_0_40_入户地垫.json",
        "price_band_goods_0_40_防滑地垫.json",
    ]
    rendered = json.dumps(manifest, ensure_ascii=False)
    assert "tenant-secret" not in rendered
    assert "user-secret" not in rendered
    assert "code-key-secret" not in rendered
    assert "code-secret" not in rendered


def test_dataapi_runner_records_unsupported_enabled_tool_gap(tmp_path: Path, monkeypatch: Any) -> None:
    runner = load_runner()
    artifact_root = tmp_path / "task"
    plan_path = make_dataapi_plan(artifact_root)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan["toolCalls"] = [
        {
            "toolName": "dataapi.comments.question_content",
            "enabled": True,
            "method": "POST",
            "docEndpoint": "/product_question_content2",
            "relativeEndpointWhenBaseUrlIncludesData": "../product_question_content2",
            "params": {"goods_id_list": "g1"},
            "outputPath": "shelf/raw/question_content.json",
        }
    ]
    write_json(plan_path, plan)
    monkeypatch.setenv("ZICHEN_TENANT_ID", "tenant-secret")
    monkeypatch.setenv("ZICHEN_USER_ID", "user-secret")
    monkeypatch.setenv("ZICHEN_BASE_URL", "https://example.test/openApi/api/1958050182385065986/5")
    monkeypatch.setenv("ZICHEN_APP_CODE_KEY", "code-key-secret")
    monkeypatch.setenv("ZICHEN_APP_CODE", "code-secret")

    manifest = runner.run_collection(
        artifact_root=artifact_root,
        collection_plan_path=plan_path,
        manifest_output=artifact_root / "shelf/raw_shelf_manifest.json",
        post_json=lambda *args, **kwargs: api_doc([]),
    )

    assert manifest["overallStatus"] == "partial"
    assert manifest["quality"]["unsupportedConfiguredToolCount"] == 1
    assert manifest["quality"]["configuredToolCoverageRate"] == 0.0
    assert manifest["toolExecutions"][0]["status"] == "unsupported_tool_gap"
    assert manifest["dataGaps"][0]["gapType"] == "unsupported_tool_gap"
    assert manifest["dataGaps"][0]["source"] == "dataapi.comments.question_content"
    assert not (artifact_root / "shelf/raw/question_content.json").exists()


def test_dataapi_price_band_goods_preserves_partial_raw_when_later_iteration_fails(tmp_path: Path, monkeypatch: Any) -> None:
    runner = load_runner()
    artifact_root = tmp_path / "task"
    plan_path = make_dataapi_plan(artifact_root)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan["toolCalls"] = [
        item for item in plan["toolCalls"]
        if item["toolName"] in {"dataapi.growth.price_band_summary", "dataapi.growth.price_band_goods"}
    ]
    write_json(plan_path, plan)
    monkeypatch.setenv("ZICHEN_TENANT_ID", "tenant-secret")
    monkeypatch.setenv("ZICHEN_USER_ID", "user-secret")
    monkeypatch.setenv("ZICHEN_BASE_URL", "https://example.test/openApi/api/1958050182385065986/5/data")
    monkeypatch.setenv("ZICHEN_APP_CODE_KEY", "code-key-secret")
    monkeypatch.setenv("ZICHEN_APP_CODE", "code-secret")

    def fake_request(endpoint: str, params: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        if endpoint == "ads_price_range_rank_m":
            return api_doc([{"min_price": "0", "max_price": "40", "cid": "201829521"}])
        if endpoint == "ads_goods_price_range_rank_m_cust_price":
            if params["keywords"] == "防滑地垫":
                raise RuntimeError("HTTP Error 502: Bad Gateway")
            return api_doc([{"goods_id": "pb1", "keywords": params["keywords"]}])
        raise AssertionError(endpoint)

    manifest = runner.run_collection(
        artifact_root=artifact_root,
        collection_plan_path=plan_path,
        manifest_output=artifact_root / "shelf/raw_shelf_manifest.json",
        post_json=fake_request,
    )

    executions = {item["toolName"]: item for item in manifest["toolExecutions"]}
    price_band_goods = executions["dataapi.growth.price_band_goods"]
    assert manifest["overallStatus"] == "partial"
    assert price_band_goods["status"] == "partial"
    assert price_band_goods["recordCount"] == 1
    assert price_band_goods["fileBreakdown"] == [
        {"file": "price_band_goods_0_40_入户地垫.json", "recordCount": 1, "status": "success"},
        {
            "file": "price_band_goods_0_40_防滑地垫.json",
            "recordCount": 0,
            "status": "failed",
            "warning": "HTTP Error 502: Bad Gateway",
        },
    ]
    assert (artifact_root / "shelf/raw/price_band_goods_0_40_入户地垫.json").exists()
    assert not (artifact_root / "shelf/raw/price_band_goods_0_40_防滑地垫.json").exists()
    assert any(gap["gapType"] == "tool_execution_partial" for gap in manifest["dataGaps"])


def test_decode_response_payload_accepts_gb18030_json() -> None:
    runner = load_runner()
    payload = '{"code":"200","msg":"成功","data":{"result":[]}}'.encode("gb18030")
    assert json.loads(runner.decode_response_payload(payload))["msg"] == "成功"


def test_default_post_json_reports_non_json_response_context(monkeypatch: Any) -> None:
    runner = load_runner()

    class FakeHeaders(dict):
        def get_content_charset(self) -> None:
            return None

    class FakeResponse:
        status = 200
        reason = "OK"
        headers = FakeHeaders({"Content-Type": "text/html"})

        def __enter__(self) -> "FakeResponse":
            return self

        def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
            return None

        def read(self) -> bytes:
            return b"<html>gateway error</html>"

    monkeypatch.setattr(urllib.request, "urlopen", lambda request, timeout: FakeResponse())

    try:
        runner.default_post_json(
            "ads_ind_sycm_category_speed_goods_w",
            {"cid": "201829521"},
            tenant_id="tenant",
            user_id="user",
            base_url="https://example.test/data",
            timeout_sec=1,
            headers={"Content-Type": "application/json"},
            query_params={"tenantId": "tenant", "userId": "user"},
        )
    except RuntimeError as exc:
        message = str(exc)
    else:
        raise AssertionError("expected RuntimeError")

    assert "Non-JSON response for ads_ind_sycm_category_speed_goods_w" in message
    assert "status=200" in message
    assert "contentType=text/html" in message
    assert "gateway error" in message


def test_default_post_json_resolves_non_data_endpoint_when_base_url_includes_data(monkeypatch: Any) -> None:
    runner = load_runner()
    requested_urls: list[str] = []

    class FakeHeaders(dict):
        def get_content_charset(self) -> str:
            return "utf-8"

    class FakeResponse:
        status = 200
        reason = "OK"
        headers = FakeHeaders({"Content-Type": "application/json"})

        def __enter__(self) -> "FakeResponse":
            return self

        def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
            return None

        def read(self) -> bytes:
            return b'{"code":"200","msg":"success","data":{"result":[]}}'

    def fake_urlopen(request: urllib.request.Request, timeout: int) -> FakeResponse:
        requested_urls.append(request.full_url)
        return FakeResponse()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    runner.default_post_json(
        "../agent/dim_goods_shop_basic_all",
        {},
        tenant_id="tenant",
        user_id="user",
        base_url="https://example.test/openApi/api/1958050182385065986/5/data",
        timeout_sec=1,
        headers={"Content-Type": "application/json"},
        query_params={"tenantId": "tenant", "userId": "user", "goods_ids": "g1"},
    )
    runner.default_post_json(
        "goods/ads_fact_item_summary_d",
        {"goods_id_list": "g1"},
        tenant_id="tenant",
        user_id="user",
        base_url="https://example.test/openApi/api/1958050182385065986/5/data",
        timeout_sec=1,
        headers={"Content-Type": "application/json"},
        query_params={"tenantId": "tenant", "userId": "user"},
    )

    assert requested_urls[0].startswith("https://example.test/openApi/api/1958050182385065986/5/agent/dim_goods_shop_basic_all?")
    assert "/5/data/agent/" not in requested_urls[0]
    assert requested_urls[1].startswith("https://example.test/openApi/api/1958050182385065986/5/data/goods/ads_fact_item_summary_d?")


def test_entryway_mat_dataapi_plan_uses_latest_completed_week() -> None:
    plan_path = ROOT / "projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))

    assert plan["dateRange"]["weekStartDate"] == "2026-06-01"
    assert plan["dateRange"]["weekEndDate"] == "2026-06-07"

    weekly_tools = {
        item["toolName"]: item
        for item in plan["toolCalls"]
        if item["toolName"]
        in {
            "dataapi.growth.weekly_top_goods",
            "dataapi.growth.weekly_speed_goods",
            "dataapi.growth.industry_keywords_7d",
        }
    }
    assert weekly_tools["dataapi.growth.weekly_top_goods"]["params"]["start_date"] == "2026-06-01"
    assert weekly_tools["dataapi.growth.weekly_top_goods"]["params"]["end_date"] == "2026-06-07"
    assert weekly_tools["dataapi.growth.weekly_speed_goods"]["params"]["start_date"] == "2026-06-01"
    assert weekly_tools["dataapi.growth.weekly_speed_goods"]["params"]["end_date"] == "2026-06-07"
    assert weekly_tools["dataapi.growth.industry_keywords_7d"]["params"]["start_date"] == "2026-06-01"
    assert weekly_tools["dataapi.growth.industry_keywords_7d"]["params"]["end_date"] == "2026-06-07"


def test_entryway_mat_dataapi_plan_uses_top300_competitor_table() -> None:
    plan_path = ROOT / "projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))

    monthly_top = next(
        item for item in plan["toolCalls"]
        if item["toolName"] == "dataapi.growth.monthly_top_goods"
    )

    assert monthly_top["docEndpoint"] == "/data/ads_rpt_category_top300_analysis"
    assert monthly_top["relativeEndpointWhenBaseUrlIncludesData"] == "ads_rpt_category_top300_analysis"
    assert monthly_top["params"]["statist_date"] == plan["dateRange"]["monthStartDate"]
    assert "start_date" not in monthly_top["params"]
    assert "end_date" not in monthly_top["params"]


def test_skill_template_and_manifest_expose_full_collection_runner() -> None:
    plan = json.loads((ROOT / "skills/core/shelf-market-intelligence/templates/shelf_collection_plan.json").read_text(encoding="utf-8"))
    raw_manifest = json.loads((ROOT / "skills/core/shelf-market-intelligence/templates/raw_shelf_manifest.json").read_text(encoding="utf-8"))
    skill_manifest = json.loads((ROOT / "skills/core/shelf-market-intelligence/skill_manifest.json").read_text(encoding="utf-8"))
    openclaw = (ROOT / "skills/core/shelf-market-intelligence/openclaw.yaml").read_text(encoding="utf-8")

    tool_names = [item["toolName"] for item in plan["toolCalls"]]
    assert tool_names == [
        "sky_tree.market.monthly_top_goods",
        "sky_tree.market.monthly_speed_goods",
        "sky_tree.market.weekly_top_goods",
        "sky_tree.market.weekly_speed_goods",
        "sky_tree.market.price_band_summary",
        "sky_tree.market.industry_keywords_7d",
        "sky_tree.market.price_band_goods",
        "sky_tree.self.goods_list",
        "sky_tree.self.goods_metrics_nd",
    ]
    assert raw_manifest["overallStatus"] == "pending"
    assert any(item["toolName"] == "sky_tree.market.industry_keywords_7d" for item in raw_manifest["toolExecutions"])
    fallbacks = plan["categoryProfile"]["industryKeywordFallbackCategories"]
    assert fallbacks == [
        {
            "categoryId": "50023325",
            "categoryName": "其它假发",
            "reason": "刘海片近 7 天关键词为空，用上级/相邻假发类目补充搜索趋势代理。",
        }
    ]
    scripts = {item["name"]: item for item in skill_manifest["scripts"]}
    assert scripts["run-collection"]["entry"] == "scripts/run_shelf_collection.py"
    assert scripts["build-candidates"]["entry"] == "scripts/build_shelf_evidence_candidates.py"
    assert scripts["run-keyword-intelligence"]["entry"] == "scripts/run_dataapi_keyword_collection.py"
    assert scripts["probe-shelf-completeness"]["entry"] == "scripts/probe_shelf_data_completeness.py"
    assert "entry: scripts/run_shelf_collection.py" in openclaw
