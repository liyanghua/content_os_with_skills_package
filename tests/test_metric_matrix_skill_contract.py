from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills/core/metric-matrix/SKILL.md"
TEMPLATE_PATH = ROOT / "skills/core/metric-matrix/templates/metric_matrix.json"
BUILDER_PATH = ROOT / "skills/core/metric-matrix/scripts/build_metric_matrix.py"
VALIDATOR_PATH = ROOT / "skills/core/metric-matrix/scripts/validate_metric_matrix.py"
PYTHON = sys.executable


def load_builder():
    spec = importlib.util.spec_from_file_location("build_metric_matrix", BUILDER_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def raw_result(rows: list[dict]) -> dict:
    return {"code": "200", "msg": "success", "data": {"result": rows}}


def make_metric_artifact_root(tmp_path: Path, *, with_identity: bool = True) -> Path:
    artifact_root = tmp_path / "task"
    identity = {
        "ownBrandNames": ["天空树"],
        "ownBrandAliases": ["Sky Tree"],
        "ownShopNames": ["天空树旗舰店", "沐妍假发旗舰店"],
        "ownShopIds": ["369140217"],
        "matchPolicy": "exact_or_alias",
    }
    write_json(
        artifact_root / "strategy/resolved_parameter_pack.json",
        {"resolvedPackId": "resolved_1", "enterpriseIdentity": identity if with_identity else {}},
    )
    write_json(
        artifact_root / "collection/collection_visual_cards.json",
        {
            "taskId": "task_1",
            "cards": [
                {"id": "c1", "title": "高颅顶刘海片", "metrics": {"likedCount": 100, "collectedCount": 20, "commentCount": 5, "shareCount": 10}},
                {"id": "c2", "title": "自然无边补发片", "metrics": {"likedCount": 50, "collectedCount": 30, "commentCount": 3, "shareCount": 2}},
            ],
        },
    )
    write_json(
        artifact_root / "shelf/raw/monthly_top_goods.json",
        raw_result(
            [
                {"goods_id": "own_1", "goods_name": "天空树裸感无边", "brand_name": "天空树", "shop_name": "天空树旗舰店", "rank": "1", "sales_revenue": "1000", "unit_price": "199"},
                {"goods_id": "comp_1", "goods_name": "君知否八字刘海", "brand_name": "君知否", "shop_name": "君知否旗舰店", "rank": "2", "sales_revenue": "800", "unit_price": "99"},
                {"goods_id": "comp_2", "goods_name": "悦町轻薄补发", "brand_name": "悦町", "shop_name": "悦町旗舰店", "rank": "3", "sales_revenue": "500", "unit_price": "129"},
            ]
        ),
    )
    write_json(
        artifact_root / "shelf/raw/monthly_speed_goods.json",
        raw_result(
            [
                {"goods_id": "own_growth", "goods_name": "天空树轻薄款", "brand_name": "天空树", "shop_name": "天空树旗舰店", "rank": "5", "sales_revenue": "600", "sales_revenue_month_month": "91.7"},
                {"goods_id": "comp_growth", "goods_name": "君知否增长款", "brand_name": "君知否", "shop_name": "君知否旗舰店", "rank": "8", "sales_revenue": "400", "sales_revenue_month_month": "18.2"},
                {"goods_id": "conflict_1", "goods_name": "错误店铺归属", "brand_name": "黛萌", "shop_name": "沐妍假发旗舰店", "rank": "9", "sales_revenue": "300", "sales_revenue_month_month": "12.3"},
            ]
        ),
    )
    write_json(
        artifact_root / "shelf/raw/weekly_top_goods.json",
        raw_result(
            [
                {"goods_id": "weekly_conflict", "goods_name": "周榜冲突商品", "brand_name": "君知否", "shop_name": "沐妍假发旗舰店", "rank": "1", "sales_revenue": "900"},
            ]
        ),
    )
    write_json(artifact_root / "shelf/raw/weekly_speed_goods.json", raw_result([]))
    write_json(
        artifact_root / "shelf/raw/price_band_summary.json",
        raw_result([{"min_price": "90", "max_price": "230", "sales_revenue": "1800", "num_total": "3"}]),
    )
    write_json(
        artifact_root / "shelf/raw/own_goods.json",
        raw_result(
            [
                {"goods_id": "own_a", "name": "自有商品 A", "shop_name": "天空树旗舰店"},
                {"goods_id": "own_b", "name": "自有商品 B", "shop_name": "天空树旗舰店"},
            ]
        ),
    )
    write_json(
        artifact_root / "shelf/raw/own_goods_metrics_nd.json",
        raw_result(
            [
                {"goods_id": "own_a", "name": "自有商品 A", "statist_date": "2026-05-10", "visitors": "100", "search_visitors": "20", "goods_view_num": "150", "real_amount": "200", "real_buyers": "4", "real_qty": "5", "order_refund": "10"},
                {"goods_id": "own_a", "name": "自有商品 A", "statist_date": "2026-05-11", "visitors": "120", "search_visitors": "30", "goods_view_num": "180", "real_amount": "300", "real_buyers": "6", "real_qty": "7", "order_refund": "20"},
                {"goods_id": "own_b", "name": "自有商品 B", "statist_date": None, "visitors": "9", "real_amount": "10"},
            ]
        ),
    )
    return artifact_root


def test_skill_contract_and_template_exist() -> None:
    text = SKILL_PATH.read_text(encoding="utf-8")
    for required in ("Input Discovery", "Preflight", "Ownership Resolution", "Output Contract", "Effect Evaluation", "build_metric_matrix.py", "validate_metric_matrix.py"):
        assert required in text
    template = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
    for required in ("inputRefs", "preflight", "sourceDiscovery", "contentEngagement", "marketCompetition", "ownProductPerformance", "dataQuality", "qualityEval"):
        assert required in template


def test_builder_aggregates_three_metric_groups_and_excludes_conflicts(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_metric_artifact_root(tmp_path)

    matrix = builder.build_metric_matrix(artifact_root=artifact_root)

    content = matrix["contentEngagement"]
    assert content["summary"]["contentCount"] == 2
    assert content["summary"]["likedCount"] == 150
    assert content["summary"]["interactionCount"] == 220
    assert content["topContent"][0]["title"] == "高颅顶刘海片"

    market = matrix["marketCompetition"]
    assert market["ownMarketPerformance"]["topRevenueGoods"][0]["brandName"] == "天空树"
    assert market["trueCompetitors"]["topRevenueGoods"][0]["brandName"] == "君知否"
    assert all(item["brandName"] != "天空树" for item in market["trueCompetitors"]["topRevenueGoods"])
    assert len(market["ownershipResolution"]["ownershipConflicts"]) == 2

    own = matrix["ownProductPerformance"]
    assert own["summary"]["ownGoodsCount"] == 2
    assert own["summary"]["visitors"] == 220
    assert own["summary"]["realAmount"] == 500.0
    assert own["summary"]["realBuyers"] == 10
    assert own["summary"]["conversionRate"] == 0.045455
    assert own["dailyTrend"]["firstDate"] == "2026-05-10"
    assert own["dailyTrend"]["lastDate"] == "2026-05-11"
    assert own["dailyTrend"]["realAmountDirection"] == "growing"
    assert own["dataQuality"]["invalidRowCount"] == 1

    for rel in ("metrics/metric_matrix.json", "metrics/metric_matrix_report.md", "metrics/metric_eval.json"):
        assert (artifact_root / rel).exists()


def test_builder_marks_ownership_unknown_without_enterprise_identity(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_metric_artifact_root(tmp_path, with_identity=False)

    matrix = builder.build_metric_matrix(artifact_root=artifact_root)

    resolution = matrix["marketCompetition"]["ownershipResolution"]
    assert resolution["ownershipUnknown"] is True
    assert matrix["marketCompetition"]["trueCompetitors"]["qualityStatus"] == "needs_review"


def test_validator_accepts_conflict_exclusion_and_rejects_own_brand_as_competitor(tmp_path: Path) -> None:
    builder = load_builder()
    artifact_root = make_metric_artifact_root(tmp_path)
    builder.build_metric_matrix(artifact_root=artifact_root)

    accepted = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert accepted.returncode == 0
    assert "overallPass=True" in accepted.stdout

    matrix_path = artifact_root / "metrics/metric_matrix.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    matrix["marketCompetition"]["trueCompetitors"]["topRevenueGoods"].append(
        {"goodsId": "bad", "brandName": "天空树", "shopName": "天空树旗舰店", "goodsName": "错误归类"}
    )
    write_json(matrix_path, matrix)

    rejected = subprocess.run(
        [str(PYTHON), "-B", str(VALIDATOR_PATH), "--artifact-root", str(artifact_root)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert rejected.returncode != 0
    assert "own brand cannot appear in true competitor metrics" in rejected.stdout
