from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "skills/core/shelf-market-intelligence/scripts/run_dataapi_keyword_collection.py"


def load_keyword_runner():
    spec = importlib.util.spec_from_file_location("run_dataapi_keyword_collection", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def api_doc(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {"code": "200", "msg": "成功", "data": {"result": rows}}


def make_keyword_plan(artifact_root: Path) -> Path:
    plan = {
        "schemaVersion": "0.1.0",
        "artifactType": "trigger_keyword_plan",
        "status": "draft_pending_dataapi_metrics_and_human_review",
        "category": {
            "categoryName": "入户地垫",
            "categoryId": "201829521",
            "industryId": "home_decor",
        },
        "configuredKeywords": [
            {"keyword": "入户地垫", "source": "manual_bootstrap", "reason": "类目核心词"},
            {"keyword": "防滑地垫", "source": "manual_bootstrap", "reason": "核心证明点"},
            {"keyword": "吸水地垫", "source": "manual_bootstrap", "reason": "雨雪/湿鞋场景"},
        ],
        "dataApiKeywordSources": [
            {
                "sourceId": "keyword_rank_by_category",
                "status": "planned_not_called",
                "categoryId": "201829521",
            }
        ],
        "rankedKeywords": [
            {"rank": 1, "keyword": "入户地垫", "source": "manual_bootstrap", "metrics": None},
            {"rank": 2, "keyword": "防滑地垫", "source": "manual_bootstrap", "metrics": None},
            {"rank": 3, "keyword": "吸水地垫", "source": "manual_bootstrap", "metrics": None},
        ],
        "mustCollectKeywords": ["入户地垫", "防滑地垫"],
        "suggestedExpansionKeywords": ["低门缝地垫"],
        "excludedKeywords": [{"keyword": "假发", "reason": "旧品类词"}],
        "quality": {
            "triggerKeywordPlanCoverageRate": 0.9,
            "mustCollectKeywordMetricCoverageRate": None,
            "dataApiMetricsAvailable": False,
        },
        "lineage": {"sourceMode": "manual_bootstrap_pending_dataapi", "dataApiCalled": False},
    }
    path = artifact_root / "strategy/trigger_keyword_plan.json"
    write_json(path, plan)
    return path


def make_collection_plan(artifact_root: Path) -> Path:
    plan = {
        "schemaVersion": "0.1.0",
        "artifactType": "shelf_collection_plan",
        "categoryProfile": {
            "categoryId": "201829521",
            "categoryName": "入户地垫",
            "industryId": "home_decor",
        },
        "tenantProfile": {
            "tenantId": {"value": "tenant-test", "visibility": "hidden"},
            "userId": {"value": "user-test", "visibility": "hidden"},
        },
        "sourceConfig": {
            "interfaceFamily": "dataapi_growth_v2",
            "baseUrl": {"value": "https://example.test/data", "visibility": "hidden"},
            "auth": {
                "headers": {
                    "x-ca-appCodeKey": {"value": "app-key-test", "visibility": "hidden"},
                    "x-ca-appCode": {"value": "app-code-test", "visibility": "hidden"},
                    "Content-Type": {"value": "application/json", "visibility": "safe"},
                }
            },
            "apiDocRef": "DataAPI/智能体数仓完整接口文档_整理版.md",
        },
        "dateRange": {
            "monthStartDate": "2026-05-01",
            "monthEndDate": "2026-05-01",
            "weekStartDate": "2026-06-01",
            "weekEndDate": "2026-06-07",
        },
    }
    path = artifact_root / "shelf/shelf_collection_plan_dataapi_v2.json"
    write_json(path, plan)
    return path


def test_keyword_runner_collects_fallback_keyword_sources_and_updates_trigger_plan(tmp_path: Path) -> None:
    runner = load_keyword_runner()
    artifact_root = tmp_path / "task"
    keyword_plan_path = make_keyword_plan(artifact_root)
    collection_plan_path = make_collection_plan(artifact_root)
    calls: list[dict[str, Any]] = []

    def fake_post(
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
                "method": method,
                "queryParams": dict(query_params or {}),
                "tenantId": tenant_id,
                "userId": user_id,
                "headers": dict(headers or {}),
            }
        )
        if endpoint == "ads_industry_keywords_7d":
            return api_doc([])
        if endpoint == "ind/category_keywords_detail_v2":
            assert method == "GET"
            assert query_params and query_params["category_id"] == "201829521"
            return api_doc(
                [
                    {
                        "keywords": "入户地垫",
                        "category_id": "201829521",
                        "search_popularity_start": "160000",
                        "search_popularity_end": "320000",
                        "demand_supply_ratio": "4.2",
                        "click_rate": "1.12",
                        "pay_buyers": "2200",
                        "pay_rate": "0.14",
                        "is_blue_keyword": "1",
                    },
                    {
                        "keywords": "防滑地垫",
                        "category_id": "201829521",
                        "search_popularity": "180000",
                        "demand_supply_ratio": "3.1",
                        "click_rate": "1.04",
                        "pay_buyers": "1300",
                        "pay_rate": "0.11",
                        "is_blue_keyword": "0",
                    },
                ]
            )
        if endpoint == "ads_industry_keywords_summary_m":
            assert method == "GET"
            return api_doc(
                [
                    {
                        "keywords": "吸水地垫",
                        "category_id": "201829521",
                        "search_popularity": "90000",
                        "pay_buyers_count": "880",
                        "pay_rate": "0.09",
                    }
                ]
            )
        if endpoint == "blue_keyword_7d_v2":
            assert params["tertiary_category"] == "入户地垫"
            return api_doc(
                [
                    {
                        "keywords": "低门缝地垫",
                        "search_popularity": "42000",
                        "demand_supply_ratio": "6.8",
                        "is_blue_keyword": "1",
                    }
                ]
            )
        if endpoint == "bluekeyword/trend":
            assert method == "POST"
            assert query_params and query_params["keywords"] in {"入户地垫", "防滑地垫"}
            return api_doc(
                [
                    {
                        "keywords": query_params["keywords"],
                        "search_popularity": "50000",
                        "search_popularity_tread": "50000",
                        "statist_date": "2026-06-07",
                    }
                ]
            )
        if endpoint == "blue_keyword_relation":
            assert method == "POST"
            assert query_params and query_params["tertiary_category"] == "入户地垫"
            return api_doc(
                [
                    {
                        "keyword_a": "入户地垫",
                        "keyword_b": "可裁剪地垫",
                        "keyword_b_search_popularity": "38000",
                        "relation_strength": "0.84",
                        "relation_level": "high",
                    }
                ]
            )
        raise AssertionError(endpoint)

    manifest = runner.run_keyword_collection(
        artifact_root=artifact_root,
        keyword_plan_path=keyword_plan_path,
        collection_plan_path=collection_plan_path,
        manifest_output=artifact_root / "keyword/raw_keyword_manifest.json",
        post_json=fake_post,
    )

    endpoints = {call["endpoint"] for call in calls}
    assert {
        "ads_industry_keywords_7d",
        "ind/category_keywords_detail_v2",
        "ads_industry_keywords_summary_m",
        "blue_keyword_7d_v2",
        "bluekeyword/trend",
        "blue_keyword_relation",
    }.issubset(endpoints)

    assert (artifact_root / "keyword/raw/category_keywords_detail_v2.json").exists()
    assert (artifact_root / "keyword/raw/ads_industry_keywords_summary_m.json").exists()
    assert (artifact_root / "keyword/raw/bluekeyword_trend_入户地垫.json").exists()
    assert manifest["overallStatus"] in {"complete", "partial"}
    assert manifest["quality"]["keywordRawFileCount"] >= 5
    assert manifest["quality"]["industryKeyword7dEmptyFallbackExecuted"] is True
    assert manifest["quality"]["keywordProxyBoundaryPass"] is True
    assert manifest["quality"]["rawSecretLeakageCount"] == 0

    updated_plan = json.loads(keyword_plan_path.read_text(encoding="utf-8"))
    ranked = {item["keyword"]: item for item in updated_plan["rankedKeywords"]}
    assert ranked["入户地垫"]["metrics"]["searchPopularityEnd"] == 320000.0
    assert ranked["入户地垫"]["source"].startswith("tenant_configured")
    assert ranked["防滑地垫"]["metrics"]["payBuyers"] == 1300.0
    assert "低门缝地垫" in updated_plan["suggestedExpansionKeywords"]
    assert updated_plan["quality"]["mustCollectKeywordMetricCoverageRate"] == 1.0
    assert updated_plan["quality"]["dataApiMetricsAvailable"] is True
    assert updated_plan["lineage"]["dataApiCalled"] is True

    report = (artifact_root / "strategy/trigger_keyword_ranking_report.md").read_text(encoding="utf-8")
    rendered = json.dumps({"manifest": manifest, "plan": updated_plan, "report": report}, ensure_ascii=False)
    assert "Trigger Keyword Ranking Report" in report
    assert "demandStrength" not in rendered
