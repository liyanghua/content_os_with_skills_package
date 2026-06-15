# Evaluation Report

## 状态

`partial_pass`

## 初始阻塞

live probe 需要联网调用 DataAPI。当前 Codex 执行环境的提权审批层拒绝执行，返回：

```text
Settlement blocked
SETTLEMENT_PRICING_NOT_FOUND
```

这表示命令没有到达 DataAPI，不代表：

- DataAPI 鉴权失败。
- DataAPI endpoint 不可用。
- `.env` 配置错误。
- runner 运行失败。

用户随后在本机终端手动执行成功，本报告继续基于最新版 artifact 验收。

## 旧基线

| Metric | Old value |
|---|---:|
| `availableEndpointCount` | 7 |
| `emptyEndpointCount` | 17 |
| `failedEndpointCount` | 9 |
| `skippedMissingDependencyCount` | 0 |
| `rawSecretLeakageCount` | 0 |

## 本轮指标

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `liveProbeCompleted` | true | true | pass |
| `rawSecretLeakageCount` | 0 | 0 | pass |
| `probeStatusTaxonomyCoverageRate` | 1.0 | 1.0 | pass |
| `parameterErrorMisclassifiedCount` | 0 | 0 | pass |
| `apiErrorMisclassifiedCount` | 0 | 0 | pass |
| `ownGoodsMarketGoodsMixingCount` | 0 | 0 | pass |
| `ownGoodsSeedResolved` | true or explicit gap | false | gap_recorded |

## Old vs New

| Metric | Old | New | Interpretation |
|---|---:|---:|---|
| `availableEndpointCount` | 7 | 7 | 可用接口数量不变 |
| `emptyEndpointCount` | 17 | 3 | 大量旧空数据被重新分类 |
| `failedEndpointCount` | 9 | 0 | 非结构化 failed 消除 |
| `parameterErrorEndpointCount` | n/a | 4 | 参数形态问题显性化 |
| `apiErrorEndpointCount` | n/a | 1 | 服务端/非 JSON 问题显性化 |
| `skippedMissingDependencyCount` | 0 | 18 | 自有商品 seed 缺失后，依赖接口正确跳过 |

## 新版结论

- `TP-E2E-2m-a` 的校准目标基本达成：分类更可信，secret 未泄露，未再混用市场 goodsId。
- 当前最大缺口是 `ownGoodsSeedResolved=false`。没有自有商品 seed 前，不应进入 Own Goods Operation Runner。
- 可先进入 competitor benchmark runner，因为竞争格局相关接口已有 4 个可用。

## 后续验收字段

后续继续重点看：

```bash
jq '.quality' projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json

jq '.sampleInputs' projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json

jq '[.probeExecutions[] | select(.toolName | test("goods_list_by_user_ids|agent_dim_goods_shop_basic_all|mature_plan_agg_nd|goods_fact_item_summary_d|goods_task_cm|goods_task_cw|get_main_image_info|product_comment_content2|ads_ad_flow_plan_goods_promotion_7d")) | {toolName,status,recordCount,warnings,endpoint,resolvedUrlFamily,requestQueryParams,requestBodyParams}]' \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json
```
