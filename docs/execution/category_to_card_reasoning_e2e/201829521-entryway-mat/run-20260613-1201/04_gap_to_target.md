# Gap To Target

## 已解决

- 参数错误、API 错误和空数据的状态边界已在合同测试中区分。
- 非 `/data` endpoint 的 URL family 已支持 `../` escape。
- 自有商品 seed 和市场样本 goodsId 已在 probe 输入中分离。

## 仍有差距

1. Live DataAPI 尚未重跑。
   - 当前通过 synthetic contract 验证逻辑正确。
   - 真实接口是否返回数据仍需 `TP-E2E-2m-b` 或 `TP-E2E-2m-live-rerun` 验证。

2. 自有商品 seed 仍依赖 `/data/goods/list/byUserIds` 或已有 own raw。
   - 如果 live 仍无法返回 own goods，则后续 own operation、视觉、评论、投流 probe 会继续 `skipped_missing_dependency`。

3. 参数形态只覆盖首批高优先级接口。
   - DataAPI 文档里更多接口仍需要后续 runner task 按实际返回校准。

## 是否阻塞后续

- 阻塞：直接基于旧 live probe 判断接口无数据。
- 不阻塞：进行下一轮 live reprobe。

