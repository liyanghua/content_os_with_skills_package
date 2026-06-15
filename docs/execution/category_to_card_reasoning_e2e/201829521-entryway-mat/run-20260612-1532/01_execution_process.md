# 01 Execution Process

## 1. 复核范围

先检查了 E2E-2 在总流程文档中的定义，确认本轮应产出：

- `collection/raw_data_manifest.json`
- `collection/data_gap_report.md`
- `shelf/raw_shelf_manifest.json`
- `shelf/raw/*.json`

同时确认验收指标包括：

- `rawManifestPresent`
- `shelfManifestPresent`
- `mustCollectKeywordRawCoverageRate`
- `apiFailureReasonRecordedRate`
- `sampleDataSubstitutionCount`

## 2. 复核现有 shelf runner

复核 `skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py` 后，确认它是当前标准执行入口：

- 从 `toolCalls` 读取待执行工具。
- 使用 `tenantProfile` 和 `source.baseUrl` 执行 POST 请求。
- 将每个工具的 raw response 写入 `shelf/raw/*.json`。
- 将每个工具的状态、参数、分页、失败原因写入 `shelf/raw_shelf_manifest.json`。

本轮继续使用该 runner，不写临时 ad hoc API 脚本。

## 3. 生成 runtime plan

沿用本轮已生成的：

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_runtime.json
```

该文件把 `.env` 中的租户级运行配置物化到采集计划里，因此执行文档和最终回复不展开其内容。

## 4. 执行 shelf raw 采集

执行命令：

```bash
python3 skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_runtime.json \
  --manifest-output projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json \
  --timeout-sec 20
```

结果：

- `shelf/raw_shelf_manifest.json` 已生成。
- `overallStatus = partial`。
- 7 个 shelf/DataAPI 工具均失败。
- 主要失败原因是当前 sandbox 环境阻断网络请求。
- `price_band_goods` 额外失败，因为它依赖 `price_band_summary` 的成功结果。

随后按执行环境规则尝试申请网络提权重跑同一 runner，但提权请求被运行环境拒绝。因此本轮没有绕过网络限制继续采集。

## 5. 补齐 collection manifest

新增：

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json
```

该 manifest 记录：

- XHS 内容 raw 未执行。
- DY 内容 raw 未执行。
- shelf manifest 存在但没有成功 raw rows。
- 没有使用样例数据。
- 当前不建议进入 E2E-3。

## 6. 补齐 data gap report

新增：

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/data_gap_report.md
```

该报告将缺口拆成三类：

- 内容 raw 未采集。
- shelf/DataAPI 网络被阻断。
- 自有商品边界未审核，因此 own goods/own metrics 未启用。

## 7. 静态验证

执行了 JSON 解析和指标检查：

```bash
python3 -m json.tool projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json
python3 -m json.tool projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json
rg -n "rawManifestPresent|shelfManifestPresent|mustCollectKeywordRawCoverageRate|apiFailureReasonRecordedRate|sampleDataSubstitutionCount|readyForE2E3" \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json
shasum -a 256 \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/data_gap_report.md \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json
```

验证结果：

- 两个 JSON 均可解析。
- 核心指标均可读取。
- 关键产物 hash 已记录。
