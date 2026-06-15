# Gap To Target

## 已达成目标

- 已完成 live probe。
- 已生成新版 endpoint matrix。
- 已验证 `TP-E2E-2m-a` 在真实 DataAPI 上的改善：`failed=0`、误分类计数为 0、secret 未泄露。

## 未达成目标

- `ownGoodsSeedResolved=false`。
- `goods_list_by_user_ids` 仍返回 `Required parameters:userIdList Does not exist`。
- 18 个依赖自有商品 ID 的接口无法继续探测，只能 `skipped_missing_dependency`。
- 3 个趋势/店铺类接口存在 `business_date` 参数缺失问题。
- 1 个投流接口仍为 `api_error`。

## 原因分类

这轮不再是运行环境阻塞。当前缺口属于 DataAPI 参数形态/endpoint 变体校准问题。

## 对后续的影响

仍不能继续判断：

- 自有商品 seed 是否能从 `goods_list_by_user_ids` 获取。
- action-phase proof endpoints 是否可进入正式 runner。

可以继续判断：

- 竞争格局/竞品 benchmark 接口可作为下一阶段正式 runner 的候选。
- 当前 probe 分类机制可信，可用于拆后续任务。

## 不应做的事

- 不应在 `ownGoodsSeedResolved=false` 时推进 Own Goods Operation Runner。
- 不应把 `skipped_missing_dependency` 当作接口不可用结论。
- 不应把 market sample goods ids 重新用于 own operation / review / visual proof。
