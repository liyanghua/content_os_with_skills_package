# 00 Task Brief

Task: `TP-E2E-2e：DataAPI v2 Tool Registry Runner Adapter`  
Run: `run-20260612-1831`  
Category: `入户地垫 / 201829521`  
Status: `partial_pass`

## Objective

把 DataAPI v2 采集从人工 curl 验证升级为可重复 runner：

- 支持 `shelf/shelf_collection_plan_dataapi_v2.json` 中的 `dataapi.*` tool。
- 支持 `tenantId/userId` query + `x-ca-appCodeKey/x-ca-appCode` headers。
- 支持 `baseUrl` 已包含 `/data` 时使用 `relativeEndpointWhenBaseUrlIncludesData`。
- 保持 legacy `sky_tree.*` runner 不回退。
- 未支持的 enabled DataAPI tool 记录 `unsupported_tool_gap`，不静默跳过。
- Manifest 不写入 `.env` 中的明文 secret。

## Inputs

- `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md#TP-E2E-2e`
- `DataAPI/智能体数仓完整接口文档_整理版.md`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/trigger_keyword_plan.json`
- `content-os/.env` runtime key presence

## Outputs

- `skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py`
- `tests/test_shelf_collection_runner_contract.py`
- `skills/core/shelf-market-intelligence/SKILL.md`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/data_gap_report.md`

## Acceptance Targets

| Metric | Target |
|---|---:|
| `dataApiEndpointFamilyValid` | true |
| `dataApiHeaderAuthPresent` | true |
| `rawSecretLeakageCount` | 0 |
| `catalogTraceCoverageRate` | 1.0 |
| `unsupportedConfiguredToolCount` | 0 for first-pass tools |
| legacy runner tests | pass |

## Scope Boundary

本轮只实现 DataAPI v2 runner adapter 和 manifest/gap 闭环。不扩展评论/问大家/视觉/投流等非首批 tool 的真实采集，也不进入 E2E-3 EvidencePack。
