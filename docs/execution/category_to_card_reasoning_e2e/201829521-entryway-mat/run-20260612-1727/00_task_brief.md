# 00 Task Brief

Task: `E2E-2 auth contract correction`  
Run: `run-20260612-1727`  
Category: `入户地垫 / 201829521`  
Status: `blocked`

## Objective

补充 DataAPI v2 调用的认证契约：该租户接口不仅需要 query 参数 `tenantId / userId`，还需要 header `x-ca-appCodeKey / x-ca-appCode`。

本轮只更新计划、manifest 和 gap；不把用户提供的明文 header 值写入仓库，不执行真实网络采集。

## Inputs

- 用户提供的可用 curl 形态，作为接口契约参考。
- `DataAPI/智能体数仓完整接口文档_整理版.md`
- `shelf/shelf_collection_plan_dataapi_v2.json`
- `content-os/.env` key presence check

## Outputs

- `shelf/shelf_collection_plan_dataapi_v2.json`
- `shelf/shelf_collection_plan.json`
- `strategy/category_runtime_config_check.json`
- `collection/raw_data_manifest.json`
- `shelf/raw_shelf_manifest.json`
- `collection/data_gap_report.md`

## Acceptance

- Artifacts include required header env keys.
- Artifacts do not include raw header secret values.
- E2E-2 remains blocked until runtime auth keys and DataAPI v2 runner adapter are ready.
