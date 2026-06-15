# TP-E2E-2m-a Task Brief：DataAPI Probe Parameter + URL Calibration

## 任务目标

把 `TP-E2E-2m-live` 暴露出的 DataAPI probe 缺口拆成独立任务：校准 URL 拼接、参数命名/位置/格式、错误分类和自有商品 seed，避免把 runner 调用错误误判成“入户地垫无数据”。

## 背景输入

- `shelf/probe/shelf_data_completeness_probe.json` 中多条 own goods / product proof / review endpoint 返回 `application/cbor + NullPointerException`。
- raw 文件显示部分接口并非空数据，而是参数错误：
  - `/data/goods/list/byUserIds` 缺 `userIdList`。
  - `/data/goods/ads_fact_item_summary_d` 缺 `userIdList` 或存在文档/实际参数冲突。
  - `/data/goods/ads_goods_shop_goods_task_cm` 对 `biz_month_list=2026-05` 发生 SQL cast。
- `ZICHEN_BASE_URL` 以 `/5/data/` 结尾，非 `/data` endpoint 需要单独 URL family 处理。

## 本轮范围

本 run 只登记任务包和验收口径，不实施代码。

后续执行 run 才修改：

- `skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py`
- `skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py`
- `skills/core/shelf-market-intelligence/SKILL.md`
- `tests/test_shelf_data_completeness_probe_contract.py`
- `tests/test_shelf_collection_runner_contract.py`

## 目标指标

| 指标 | 目标 |
|---|---:|
| `nonDataEndpointUrlCalibrationCoverageRate` | 1.0 |
| `parameterErrorMisclassifiedCount` | 0 |
| `apiErrorMisclassifiedCount` | 0 |
| `ownGoodsMarketGoodsMixingCount` | 0 |
| `probeStatusTaxonomyCoverageRate` | 1.0 |
| `rawSecretLeakageCount` | 0 |

## 验收命令

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_data_completeness_probe_contract.py \
  tests/test_shelf_collection_runner_contract.py \
  -q

python3 skills/adapters/validate_skill_manifests.py
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check
```

Live probe 需要人工批准后执行。

