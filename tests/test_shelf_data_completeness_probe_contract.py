from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py"


def load_probe_runner():
    spec = importlib.util.spec_from_file_location("probe_shelf_data_completeness", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def api_doc(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {"code": "200", "msg": "成功", "data": {"pageNum": 1, "pageSize": 2, "totalNum": len(rows), "result": rows}}


def make_collection_plan(artifact_root: Path) -> Path:
    plan = {
        "schemaVersion": "0.1.0",
        "artifactType": "shelf_collection_plan",
        "categoryProfile": {
            "categoryId": "201829521",
            "categoryName": "入户地垫",
            "industryId": "home_decor",
            "industryName": "家居饰品",
        },
        "tenantProfile": {
            "tenantId": {"value": "tenant-test", "visibility": "hidden"},
            "userId": {"value": "user-test", "visibility": "hidden"},
        },
        "sourceConfig": {
            "interfaceFamily": "dataapi_growth_v2",
            "baseUrl": {"value": "https://example.test", "visibility": "hidden"},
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
            "businessDate": "2026-05-01",
            "monthStartDate": "2026-05-01",
            "monthEndDate": "2026-05-01",
            "weekStartDate": "2026-06-01",
            "weekEndDate": "2026-06-07",
        },
    }
    path = artifact_root / "shelf/shelf_collection_plan_dataapi_v2.json"
    write_json(path, plan)
    return path


def seed_goods_raw(artifact_root: Path) -> None:
    write_json(
        artifact_root / "shelf/raw/monthly_top_goods.json",
        api_doc(
            [
                {
                    "goods_id": "goods-1",
                    "goods_name": "防滑入户地垫",
                    "goods_img": "https://example.test/goods-1.jpg",
                }
            ]
        ),
    )


def seed_own_goods_raw(artifact_root: Path) -> None:
    write_json(
        artifact_root / "shelf/raw/own_goods.json",
        api_doc(
            [
                {
                    "goods_id": "own-1",
                    "goods_name": "自有防滑入户地垫",
                    "pic": "https://example.test/own-1.jpg",
                }
            ]
        ),
    )


def test_shelf_data_completeness_probe_builds_endpoint_matrix(tmp_path: Path) -> None:
    runner = load_probe_runner()
    artifact_root = tmp_path / "task"
    collection_plan_path = make_collection_plan(artifact_root)
    seed_goods_raw(artifact_root)
    seed_own_goods_raw(artifact_root)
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
                "queryParams": dict(query_params or {}),
                "method": method,
            }
        )
        if endpoint == "/data/cust/ads_ec_goods_visual_analysis_m":
            return {}
        if endpoint == "/product_question_content2":
            raise RuntimeError("HTTP Error 403: Forbidden")
        return api_doc(
            [
                {
                    "goods_id": "goods-1",
                    "goods_name": "防滑入户地垫",
                    "sales_revenue": "1000",
                    "selling_point": "防滑吸水",
                }
            ]
        )

    probe = runner.run_probe(
        artifact_root=artifact_root,
        collection_plan_path=collection_plan_path,
        output_path=artifact_root / "shelf/probe/shelf_data_completeness_probe.json",
        post_json=fake_post,
    )

    assert probe["quality"]["probeRunnerImplemented"] is True
    assert probe["quality"]["candidateEndpointCount"] >= 20
    assert probe["quality"]["probeAttemptCoverageRate"] >= 0.8
    assert probe["quality"]["gapReasonCoverageRate"] == 1.0
    assert probe["quality"]["downstreamRoleCoverageRate"] == 1.0
    assert probe["quality"]["rawSecretLeakageCount"] == 0
    assert probe["quality"]["sampleDataSubstitutionCount"] == 0

    executions = {item["toolName"]: item for item in probe["probeExecutions"]}
    assert executions["dataapi.shelf.competition_pattern_analysis_v3"]["status"] == "available"
    assert executions["dataapi.shelf.ec_goods_visual_analysis_m"]["status"] == "empty_data"
    assert executions["dataapi.shelf.product_question_content2"]["status"] == "api_error"
    assert executions["dataapi.shelf.product_question_content2"]["warnings"]
    assert executions["dataapi.shelf.get_main_image_info"]["requestQueryParams"]["goods_id_list"] == "own-1"
    assert executions["dataapi.shelf.get_main_image_info"]["downstreamRole"] == "visual_proof"
    assert executions["dataapi.shelf.ads_ad_flow_goods_7d"]["downstreamRole"] == "traffic_validation"
    assert probe["sampleInputs"]["marketSampleGoodsIds"] == ["goods-1"]
    assert probe["sampleInputs"]["ownGoodsIds"] == ["own-1"]
    assert probe["quality"]["ownGoodsSeedResolved"] is True
    assert probe["quality"]["ownGoodsMarketGoodsMixingCount"] == 0
    assert probe["quality"]["parameterErrorMisclassifiedCount"] == 0
    assert probe["quality"]["apiErrorMisclassifiedCount"] == 0
    assert probe["quality"]["probeStatusTaxonomyCoverageRate"] == 1.0

    assert any(call["endpoint"] == "/data/competition_pattern_analysis_v3" for call in calls)
    assert any(call["endpoint"] == "/get_main_image_info" for call in calls)
    assert (artifact_root / "shelf/probe/raw/dataapi_shelf_competition_pattern_analysis_v3.json").exists()
    assert (artifact_root / "shelf/probe/shelf_data_completeness_probe.md").exists()

    rendered = json.dumps(probe, ensure_ascii=False) + (artifact_root / "shelf/probe/shelf_data_completeness_probe.md").read_text(encoding="utf-8")
    assert "Shelf Data Completeness Probe" in rendered
    assert "tenant-test" not in rendered
    assert "user-test" not in rendered
    assert "app-key-test" not in rendered
    assert "app-code-test" not in rendered
    assert "demandStrength" not in rendered


def test_probe_classifies_parameter_and_api_errors_without_calling_them_empty_data(tmp_path: Path) -> None:
    runner = load_probe_runner()
    artifact_root = tmp_path / "task"
    collection_plan_path = make_collection_plan(artifact_root)
    seed_goods_raw(artifact_root)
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
        calls.append({"endpoint": endpoint, "params": dict(params), "queryParams": dict(query_params or {})})
        if endpoint == "/data/goods/list/byUserIds":
            assert query_params and query_params["userIdList"] == "user-test"
            return {"code": "10005", "msg": "Request parameter error Required parameters:userIdList Does not exist", "data": None}
        if endpoint == "/data/goods/ads_goods_shop_goods_task_cm":
            return {"code": "10301", "msg": "SQL run failed: can not cast literal value 2026-05 to target type decimal(38, 9)", "data": None}
        if endpoint == "/data/cust/ads_ad_flow_plan_goods_promotion_7d":
            raise RuntimeError("Non-JSON response for cust/ads_ad_flow_plan_goods_promotion_7d (status=200, contentType=application/cbor): responseHead='NullPointerException'")
        return api_doc([])

    probe = runner.run_probe(
        artifact_root=artifact_root,
        collection_plan_path=collection_plan_path,
        output_path=artifact_root / "shelf/probe/shelf_data_completeness_probe.json",
        post_json=fake_post,
    )

    executions = {item["toolName"]: item for item in probe["probeExecutions"]}
    assert executions["dataapi.shelf.goods_list_by_user_ids"]["status"] == "parameter_error"
    assert executions["dataapi.shelf.goods_task_cm"]["status"] == "skipped_missing_dependency"
    assert executions["dataapi.shelf.agent_dim_goods_shop_basic_all"]["status"] == "skipped_missing_dependency"
    assert executions["dataapi.shelf.ads_ad_flow_plan_goods_promotion_7d"]["status"] == "api_error"
    assert probe["quality"]["emptyEndpointCount"] >= 1
    assert probe["quality"]["parameterErrorEndpointCount"] == 1
    assert probe["quality"]["apiErrorEndpointCount"] == 1
    assert probe["quality"]["parameterErrorMisclassifiedCount"] == 0
    assert probe["quality"]["apiErrorMisclassifiedCount"] == 0
    assert probe["quality"]["ownGoodsSeedResolved"] is False
    assert probe["quality"]["ownGoodsMarketGoodsMixingCount"] == 0
    assert not any(
        call["endpoint"] == "/agent/dim_goods_shop_basic_all"
        and call["queryParams"].get("goods_ids") == "goods-1"
        for call in calls
    )


def test_probe_uses_dim_ind_goods_as_goods_seed_for_agent_goods_core_metrics(tmp_path: Path) -> None:
    runner = load_probe_runner()
    artifact_root = tmp_path / "task"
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
                "queryParams": dict(query_params or {}),
                "method": method,
            }
        )
        if endpoint == "/data/dim_ind_goods_m":
            return api_doc(
                [
                    {
                        "goods_id": "896924077268",
                        "commodity": "入户防滑地垫",
                        "shop_name": "斯蒂曼妮旗舰店",
                    }
                ]
            )
        if endpoint in {"/agent/goods_id/ads_fact_item_summary_d", "../agent/goods_id/ads_fact_item_summary_d"}:
            assert query_params
            assert query_params["goods_id"] == "896924077268"
            assert query_params["start_time"] == "2026-06-07"
            assert query_params["end_time"] == "2026-06-07"
            return api_doc(
                [
                    {
                        "goods_id": "896924077268",
                        "pay_sales": "1000",
                        "visitors": "120",
                        "actual_conversion": "0.05",
                    }
                ]
            )
        return api_doc([])

    probe = runner.run_probe(
        artifact_root=artifact_root,
        collection_plan_path=collection_plan_path,
        output_path=artifact_root / "shelf/probe/shelf_data_completeness_probe.json",
        post_json=fake_post,
    )

    executions = {item["toolName"]: item for item in probe["probeExecutions"]}
    assert executions["dataapi.shelf.dim_ind_goods_m"]["status"] == "available"
    assert executions["dataapi.shelf.agent_goods_id_fact_item_summary_d"]["status"] == "available"
    assert executions["dataapi.shelf.agent_goods_id_fact_item_summary_d"]["downstreamRole"] == "own_operation_metrics"
    assert executions["dataapi.shelf.agent_goods_id_fact_item_summary_d"]["requestQueryParams"]["goods_id"] == "896924077268"
    assert probe["sampleInputs"]["ownGoodsIds"] == ["896924077268"]
    assert probe["sampleInputs"]["ownGoodsSeedSource"] == "dataapi.shelf.dim_ind_goods_m"
    assert probe["quality"]["ownGoodsSeedResolved"] is True
    assert any(
        call["endpoint"] in {"/agent/goods_id/ads_fact_item_summary_d", "../agent/goods_id/ads_fact_item_summary_d"}
        for call in calls
    )
