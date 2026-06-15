# TP-E2E-2m Task Brief：Shelf Data Completeness Probe

## 目标

新增一个货架数据完备度探针，用小样本方式检查 DataAPI 文档里的货架相关接口对当前租户/类目是否可用。输出接口可用性、字段覆盖、空数据/失败原因、下游归属和下一阶段补齐建议。

## 范围

- 在 E2E 总流程规范中补充 `TP-E2E-2m`。
- 新增 probe runner 和 synthetic contract test。
- 更新 `shelf-market-intelligence` skill 文档和 manifest。
- 不默认执行 live DataAPI probe，不直接改机会卡、动作卡、score、brief。

## 输入

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/trigger_keyword_plan.json`
- `DataAPI/智能体数仓完整接口文档_整理版.md`
- `content-os/.env` 中的 `ZICHEN_*` runtime 配置

## 输出

- `shelf/probe/shelf_data_completeness_probe.json`
- `shelf/probe/shelf_data_completeness_probe.md`
- `shelf/probe/raw/*.json`
- `tests/test_shelf_data_completeness_probe_contract.py`
- `skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py`

## 目标指标

| 指标 | 目标 |
|---|---:|
| `probeRunnerImplemented` | true |
| `candidateEndpointCount` | >= 20 |
| `probeAttemptCoverageRate` | >= 0.80 synthetic |
| `gapReasonCoverageRate` | 1.0 |
| `downstreamRoleCoverageRate` | 1.0 |
| `rawSecretLeakageCount` | 0 |
| `sampleDataSubstitutionCount` | 0 |

## 验收边界

- probe 只产生可用性矩阵和建议阶段，不生成业务结论。
- 依赖商品 ID 的接口如果没有商品 ID，应标 `skipped_missing_dependency`。
- 失败和空数据必须有 `warnings` 或 `dataGaps`，不允许 silent skip。

