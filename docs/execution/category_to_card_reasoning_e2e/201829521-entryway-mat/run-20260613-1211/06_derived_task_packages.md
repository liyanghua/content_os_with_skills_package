# Derived Task Packages

## 本轮新增

- `TP-E2E-2m-c：Dim Goods Seed + Agent Goods Core Metrics Probe`
  - 优先级：P0 blocking for own/product/action-phase probes。
  - 来源：新版 live probe 显示 `goods_list_by_user_ids` 已传 `userIdList` query，但仍返回缺参；用户确认 `/data/dim_ind_goods_m` 是当前租户商品列表，且 `/agent/goods_id/ads_fact_item_summary_d` 可基于 `goods_id` 获取核心指标。
  - 验收：`dim_ind_goods_m` 返回的 `goods_id` 能进入 `ownGoodsIds`，并触发 `/agent/goods_id/ads_fact_item_summary_d`；或明确接口/数据 gap。

- `TP-E2E-2m-d：Business Date Parameter Calibration`
  - 优先级：P1。
  - 来源：`category_analysis_y`、`category_growth_stats_y`、`ads_shop_analysis_m` 返回 `Required parameters:business_date Does not exist`。
  - 验收：这类接口使用 `business_date` 参数后重新探测，不再误报参数缺失。

## 可推进

- `TP-E2E-2n：Competitor Benchmark Runner`
  - 依据：竞争格局接口已有稳定可用结果。

## 暂不推进

- `TP-E2E-2o / 2p / 2q` 暂缓，直到自有商品 seed 解决。
