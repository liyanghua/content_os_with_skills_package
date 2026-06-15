# TP-E2E-2m-a Task Brief：DataAPI Probe Parameter + URL Calibration

## 任务目标

实施 `TP-E2E-2m-a`：校准 DataAPI shelf completeness probe 的 URL family、参数形态、状态分类和自有商品 seed，避免把参数错误、接口异常或市场样本 goodsId 混用误判为入户地垫真实数据缺口。

## 本轮输入

- `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md#TP-E2E-2m-a`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/raw/*.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json`
- `DataAPI/智能体数仓完整接口文档_整理版.md`

## 本轮范围

- 修改 probe runner 和底层 DataAPI URL builder。
- 修改/新增合同测试。
- 更新 shelf-market-intelligence skill 说明。
- 不执行 live DataAPI 调用。
- 不生成机会卡、动作卡、评分或业务简报。

## 目标指标

| 指标 | 目标 |
|---|---:|
| `nonDataEndpointUrlCalibrationCoverageRate` | 1.0 |
| `parameterErrorMisclassifiedCount` | 0 |
| `apiErrorMisclassifiedCount` | 0 |
| `ownGoodsMarketGoodsMixingCount` | 0 |
| `probeStatusTaxonomyCoverageRate` | 1.0 |
| `rawSecretLeakageCount` | 0 |

