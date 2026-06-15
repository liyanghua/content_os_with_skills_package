# TP-E2E-2m-b Task Brief：DataAPI Calibrated Live Reprobe

## 任务目标

用 `TP-E2E-2m-a` 校准后的 DataAPI probe runner 重跑真实 shelf completeness probe，验证旧版 `empty_data / failed` 是否被更准确地拆分为 `available / empty_data / parameter_error / api_error / skipped_missing_dependency`。

## 本轮输入

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json`
- `skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py`
- `content-os/.env` runtime secrets
- 旧版 probe summary：`available=7 / empty_data=17 / failed=9 / skipped=0`

## 本轮范围

- 执行 live DataAPI probe。
- 分析新版 endpoint matrix。
- 记录 old vs new 的状态变化和关键 endpoint 变化。
- 不修改机会卡、动作卡、评分或业务简报。

## 目标指标

| 指标 | 目标 |
|---|---:|
| `liveProbeCompleted` | true |
| `rawSecretLeakageCount` | 0 |
| `probeStatusTaxonomyCoverageRate` | 1.0 |
| `parameterErrorMisclassifiedCount` | 0 |
| `apiErrorMisclassifiedCount` | 0 |
| `ownGoodsMarketGoodsMixingCount` | 0 |

