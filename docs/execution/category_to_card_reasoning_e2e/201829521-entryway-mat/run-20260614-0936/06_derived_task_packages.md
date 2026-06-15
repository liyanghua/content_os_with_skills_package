# Derived Task Packages

## 本轮新增

- `TP-E2E-2m-c-live-manual`
  - 优先级：P0 blocking。
  - 来源：Codex 当前会话无法外网执行 DataAPI live probe。
  - 验收：用户本机终端重跑 probe，生成真实 `shelf_data_completeness_probe.json/md`。

- `TP-E2E-2m-c-boundary`
  - 优先级：P0 before action-phase own goods probes。
  - 来源：当前 `ownGoodsMarketGoodsMixingCount=1`，说明 `dim_ind_goods_m` seed 与 market sample 有重叠。
  - 验收：确认 `dim_ind_goods_m` 是自有商品池、租户商品池还是行业商品池，并在后续 runner 中分别建 `ownGoodsIds` 和 `benchmarkGoodsIds`。

## 条件触发

- `TP-E2E-2m-c-a：Agent Goods Summary Parameter Calibration`
  - 触发条件：用户本机 live probe 中 `/agent/goods_id/ads_fact_item_summary_d` 返回 `parameter_error`。

