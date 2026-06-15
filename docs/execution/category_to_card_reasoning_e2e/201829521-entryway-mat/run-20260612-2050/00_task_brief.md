# TP-E2E-2f Task Brief：latest completed week 口径修正

## 目标

把入户地垫 `201829521` 的 DataAPI v2 货架采集计划从当前未完成周 `2026-06-08` 切到上一完整周 `2026-06-01~2026-06-07`，用于复核周热销、周增速和近 7 天关键词接口是否因为日期口径导致 `recordCount=0`。

## 范围

- 只调整采集计划日期口径。
- 不改 DataAPI endpoint、租户配置、请求鉴权或 raw 解析逻辑。
- 不伪造接口结果，不改旧 raw 结果为新口径结果。

## 输入

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_runtime.json`
- `DataAPI/智能体数仓完整接口文档_整理版.md`

## 输出

- DataAPI v2 plan 的 `weekStartDate/weekEndDate` 改为 `2026-06-01/2026-06-07`。
- 周热销、周增速、行业关键词 7d 三个 tool 的 `start_date/end_date` 同步改为上一完整周。
- 新增合同测试，防止再次回退到当前未完成周。

## 验收

| 指标 | 目标 |
|---|---:|
| `latestCompletedWeekPlanRate` | 1.0 |
| `weeklyToolDateRangeCoverageRate` | 1.0 |
| `liveWeeklyDataRerunStatus` | pending |

