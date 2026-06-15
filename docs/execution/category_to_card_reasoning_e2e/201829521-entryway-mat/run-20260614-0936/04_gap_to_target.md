# Gap To Target

## 阻塞项

1. Codex 沙箱网络不可用。
   - 现象：所有接口都是 `Operation not permitted`。
   - 影响：无法判断真实 DataAPI endpoint availability。

2. 外部网络执行审批失败。
   - 现象：审批层返回 `SETTLEMENT_PRICING_NOT_FOUND`。
   - 影响：本会话不能通过 escalation 完成 live probe。

3. 当前 probe artifact 被沙箱失败结果覆盖。
   - 影响：后续 E2E-3 前必须先由用户本机终端重跑 live probe。

4. `ownGoodsMarketGoodsMixingCount=1`。
   - 原因：`dim_ind_goods_m` seed 中有商品也出现在 market sample 中。
   - 影响：需要确认 `dim_ind_goods_m` 在当前租户语义下是自有商品池还是行业商品池；若是行业池，后续要拆 own/benchmark seed。

## 不影响项

- `TP-E2E-2m-c` 的代码合同仍然成立。
- secret 未泄露。
- endpoint registry 和状态分类逻辑未发现回归。

