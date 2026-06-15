# Derived Task Packages

## 本轮新增

- `TP-E2E-2m-c-live：Dim Goods Seed Live Reprobe`
  - 优先级：P0 for own/product/action-phase probes。
  - 来源：本轮 synthetic contract 已通过，但尚未执行真实 DataAPI。
  - 验收：`sampleInputs.ownGoodsSeedSource=dataapi.shelf.dim_ind_goods_m`，`dataapi.shelf.agent_goods_id_fact_item_summary_d` 返回 `available` 或明确 gap。

- `TP-E2E-2m-c-a：Agent Goods Summary Parameter Calibration`
  - 优先级：conditional。
  - 触发条件：live reprobe 中 `/agent/goods_id/ads_fact_item_summary_d` 返回 `parameter_error`。
  - 验收：校准 `goods_id/start_time/end_time` 参数位置或日期格式后，错误不再被误归因为空数据。

## 暂不新增

- 不新增机会卡或动作卡任务。本轮仍属于 raw/probe 能力恢复。

