# TP-E2E-2k Task Brief：DataAPI Keyword Intelligence Runner

## 目标

补齐 DataAPI 关键词采集 runner，让 `入户地垫 / 201829521` 不再只依赖空的 `industry_keywords_7d`。本轮要把类目搜索词明细、月度关键词、蓝海词、趋势和关联图谱接入同一套 keyword manifest，并回写 `trigger_keyword_plan.json` 的真实排序和指标。

## 范围

- 新增 `TP-E2E-2k` 规范任务说明。
- 新增本轮执行文档包。
- 新增 keyword runner 脚本和合同测试。
- 更新 `shelf-market-intelligence` skill 文档/manifest。
- 不做 live DataAPI 采集结果验收；真实接口运行由后续人工或经授权网络执行。

## 输入

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/trigger_keyword_plan.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json`
- `DataAPI/智能体数仓完整接口文档_整理版.md`
- `content-os/.env` 中的 `ZICHEN_*` runtime 配置

## 输出

- `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md` 中的 `TP-E2E-2k`
- `skills/core/shelf-market-intelligence/scripts/run_dataapi_keyword_collection.py`
- `tests/test_dataapi_keyword_runner_contract.py`
- `keyword/raw_keyword_manifest.json` runtime output
- `keyword/raw/*.json` runtime output
- `strategy/trigger_keyword_ranking_report.md` runtime output
- 回写后的 `strategy/trigger_keyword_plan.json` runtime output

## 目标指标

| 指标 | 目标 |
|---|---:|
| `keywordRunnerImplemented` | true |
| `keywordToolCatalogCoverageRate` | >= 0.80 |
| `keywordRawFileCount` | > 0 或真实 API gap |
| `configuredKeywordMetricFetchCoverageRate` | >= 0.80 或真实 API gap |
| `mustCollectKeywordMetricCoverageRate` | >= 0.80 或真实 API gap |
| `keywordRankingTraceCoverageRate` | 1.0 |
| `keywordProxyBoundaryPass` | true |
| `rawSecretLeakageCount` | 0 |
| `sampleDataSubstitutionCount` | 0 |

## 验收边界

- `industry_keywords_7d` 为空不能终止关键词链路。
- 租户配置词和 `mustCollectKeywords` 必须保留，接口无指标时写 gap。
- 关键词指标只作为 proxy/context，不写入或派生 `demandStrength`。
- runner 不能写明文 appCode、appCodeKey、tenantId、userId 到业务可见报告。

