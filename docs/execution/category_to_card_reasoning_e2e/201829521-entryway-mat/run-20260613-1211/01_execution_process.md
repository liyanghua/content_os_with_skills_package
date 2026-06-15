# Execution Process

## 已完成

1. 在 E2E 总流程规范中补充 `TP-E2E-2m-b：DataAPI Calibrated Live Reprobe`。
2. 创建本轮执行包。
3. 读取旧版 live probe 基线摘要：

```text
createdAt=2026-06-12T15:03:09.075157+00:00
overallStatus=partial
availableEndpointCount=7
emptyEndpointCount=17
failedEndpointCount=9
skippedMissingDependencyCount=0
rawSecretLeakageCount=0
```

4. 识别旧版关键问题：
   - `goods_list_by_user_ids` 传 `user_id_list` body，被旧报告归为 `empty_data`。
   - `agent_dim_goods_shop_basic_all`、`mature_plan_agg_nd`、`get_main_image_info` 等非 `/data` endpoint 旧报告没有 `resolvedUrlFamily`。
   - own goods operation 使用 market sample goods ids。

## Live 命令执行

尝试执行：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

初次在 Codex 环境执行时，命令未真正执行。当前运行环境的提权审批层返回 `Settlement blocked / SETTLEMENT_PRICING_NOT_FOUND`，不是 DataAPI 认证或接口失败。

用户随后在本机终端手动执行完成，并生成最新版：

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json
createdAt=2026-06-13T04:22:46.767813+00:00
```

## 新版结果摘要

```text
overallStatus=partial
availableEndpointCount=7
emptyEndpointCount=3
parameterErrorEndpointCount=4
apiErrorEndpointCount=1
failedEndpointCount=0
skippedMissingDependencyCount=18
ownGoodsSeedResolved=false
ownGoodsMarketGoodsMixingCount=0
rawSecretLeakageCount=0
```

## 关键变化

- `failedEndpointCount` 从旧版 9 降到 0。
- `emptyEndpointCount` 从旧版 17 降到 3，旧的“空数据”被拆分成更明确的 `parameter_error / api_error / skipped_missing_dependency`。
- `rawSecretLeakageCount=0`，未泄露 runtime secret。
- `ownGoodsSeedResolved=false`，自有商品 seed 仍未拿到。
- 因缺 `ownGoodsIds`，18 个自有商品/视觉/评论/问大家/投流依赖接口被正确标记为 `skipped_missing_dependency`，没有继续混用市场榜单 goodsId。

## 关键问题

- `dataapi.shelf.goods_list_by_user_ids` 已在 report 中显示传了 `userIdList` query，但接口仍返回 `Required parameters:userIdList Does not exist`，说明该接口真实参数位置/编码可能与文档不一致，或当前 endpoint/base family 仍需要变体校准。
- `category_analysis_y`、`category_growth_stats_y`、`ads_shop_analysis_m` 返回 `Required parameters:business_date Does not exist`，说明这些接口需要 `business_date` 而不是当前 probe 使用的 `start_date/end_date/statist_date`。
- `ads_ad_flow_plan_goods_promotion_7d` 仍返回 CBOR/NullPointer，已正确归类为 `api_error`。
