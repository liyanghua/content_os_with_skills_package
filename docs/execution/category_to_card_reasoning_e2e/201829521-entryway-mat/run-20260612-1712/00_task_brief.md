# 00 Task Brief

Task: `E2E-2 correction`  
Run: `run-20260612-1712`  
Category: `入户地垫 / 201829521`  
Status: `blocked`

## Objective

纠正上一轮 E2E-2 对货架 raw 采集失败原因的判断：失败不是单纯网络问题，而是使用了错误的货架接口族。

本轮不执行真实网络采集，只修正 raw manifest、gap report 和 shelf endpoint plan，让下一轮采集能按 DataAPI/category-tree 和 DataAPI 文档走正确接口。

## Scope

In scope:

- 用 `DataAPI/category-tree.json` 验证当前租户下的类目路径。
- 用 `DataAPI/智能体数仓完整接口文档_整理版.md` 对齐经营增长体系2.0 `/data/...` 端点。
- 新增 `shelf/shelf_collection_plan_dataapi_v2.json`。
- 更新 `collection/raw_data_manifest.json`。
- 更新 `shelf/raw_shelf_manifest.json`。
- 更新 `collection/data_gap_report.md`。
- 更新 `shelf/shelf_collection_plan.json`，标记旧 Sky Tree endpoint family 不适用于本次 E2E。

Out of scope:

- 实现 DataAPI v2 runner adapter。
- 调用真实网络接口。
- 生成 `shelf/raw/*.json`。
- 生成 EvidencePack、机会卡或动作卡。

## Inputs

- `DataAPI/category-tree.json`
- `DataAPI/智能体数仓完整接口文档_整理版.md`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json`

## Outputs

- `shelf/shelf_collection_plan_dataapi_v2.json`
- `shelf/raw_shelf_manifest.json`
- `collection/raw_data_manifest.json`
- `collection/data_gap_report.md`

## Target Metrics

| Metric | Target |
|---|---:|
| `categoryTreeCategoryValidated` | `true` |
| `shelfEndpointFamilyValid` | `false` until runner adapter exists |
| `sampleDataSubstitutionCount` | `0` |
| `readyForE2E3` | `false` |

## Acceptance

This run is `blocked` by design. It passes the correction objective if the bad endpoint family is no longer represented as a valid shelf collection attempt.
