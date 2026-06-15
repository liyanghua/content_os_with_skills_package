# Gap To Target

## 已解决

- 不再把 `/data/goods/list/byUserIds` 作为唯一 goods seed 阻塞点。
- `dim_ind_goods_m` 返回商品 ID 时，商品级核心指标 endpoint 可以被 probe。
- seed 来源进入 `sampleInputs.ownGoodsSeedSource`。

## 未完成

1. 未执行真实 live reprobe。
   - 原因：当前环境网络访问可能受限，且 runtime secret 不应写入文档包。
   - 影响：还不能断言 `/agent/goods_id/ads_fact_item_summary_d` 在真实入户地垫数据上 `available`。

2. `dim_ind_goods_m` 的自有/竞品边界仍需业务确认。
   - 用户确认它是当前租户下商品列表，本轮按 seed 使用。
   - 若后续发现它包含行业/竞品池，需要在 CategoryProfile/own goods boundary 中加过滤规则。

3. 未跑全量 shelf runner 与 adapters 校验。
   - 原因：本轮范围先聚焦 probe 合同。
   - 影响：进入下一轮前建议跑完整回归。

