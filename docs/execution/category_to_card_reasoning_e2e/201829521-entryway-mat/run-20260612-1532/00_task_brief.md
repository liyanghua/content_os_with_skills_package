# 00 Task Brief

Task: `E2E-2`  
Run: `run-20260612-1532`  
Category: `入户地垫 / 201829521`  
Industry: `家居饰品 / home_decor`  
Status: `blocked`

## Objective

按 `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md` 的 E2E-2 定义，采集或上传真实 raw，并记录接口状态、分页、失败和缺口。

本轮目标不是生成机会卡，而是验收 raw 输入是否足以进入后续 `EvidencePack -> Findings -> Opportunity -> Action -> Brief`。

## Scope

In scope:

- 复核 E2E-1 生成的类目配置、关键词计划和 shelf collection plan。
- 使用 shelf runner 执行 DataAPI/Sky Tree shelf raw 采集。
- 落盘 `shelf/raw_shelf_manifest.json`。
- 落盘 `collection/raw_data_manifest.json`。
- 落盘 `collection/data_gap_report.md`。
- 记录 API 失败原因、内容 raw 缺口和是否使用样例数据。
- 生成本轮执行文档包。

Out of scope:

- 修改采集实现。
- 绕过当前环境网络限制。
- 编造或用样例数据替代真实 raw。
- 生成 EvidencePack、机会卡、动作卡或 business brief。
- 启用自有商品/自有指标采集；自有商品和店铺边界尚未人工确认。

## Inputs

- `strategy/category_profile.json`
- `strategy/trigger_keyword_plan.json`
- `shelf/shelf_collection_plan.json`
- `shelf/shelf_collection_plan_runtime.json`
- `skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py`

`shelf_collection_plan_runtime.json` 含租户级运行配置，本执行文档不展开具体值。

## Outputs

Artifact root:

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Expected outputs:

```text
collection/raw_data_manifest.json
collection/data_gap_report.md
shelf/raw_shelf_manifest.json
shelf/raw/*.json
```

Actual outputs:

```text
collection/raw_data_manifest.json
collection/data_gap_report.md
shelf/raw_shelf_manifest.json
```

`shelf/raw/*.json` 未生成，因为 DataAPI 网络请求在当前环境被阻断。

## Target Metrics

| Metric | Target |
|---|---:|
| `rawManifestPresent` | `true` |
| `shelfManifestPresent` | `true` or gap |
| `mustCollectKeywordRawCoverageRate` | `>= 0.80` or gap |
| `apiFailureReasonRecordedRate` | `1.0` |
| `sampleDataSubstitutionCount` | `0` |

## Acceptance

本轮不能作为 `passed`，因为没有真实 raw rows。  
本轮可作为 `blocked` 验收：manifest、失败原因和 gap 均已落盘，且没有使用样例数据。
