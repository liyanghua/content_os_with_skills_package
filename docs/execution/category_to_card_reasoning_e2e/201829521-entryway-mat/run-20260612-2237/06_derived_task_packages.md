# Derived Task Packages

## 本轮新增

- `TP-E2E-2m-a`：DataAPI Probe Parameter + URL Calibration。
  - 优先级：P0 blocking。
  - 来源：真实 probe 发现 `Required parameters:userIdList Does not exist`、`SQL cast`、`application/cbor + NullPointerException` 等调用层问题，不能继续把这些结果当作业务空数据。
  - 验收：URL family、参数形态和状态分类校准；`parameter_error/api_error/empty_data` 可区分；自有商品 probe 不混用市场榜单 goodsId。

- `TP-E2E-2m-live`：执行真实 DataAPI shelf completeness probe。
  - 优先级：P0 blocking for shelf runner expansion。
  - 来源：本轮只完成 runner implementation + synthetic contract。
  - 验收：真实 `shelf_data_completeness_probe.json` 生成；失败/空数据有 gap；无 secret leak。

- `TP-E2E-2n`：Competitor Benchmark Runner。
  - 优先级：P1。
  - 来源：竞争格局/竞品接口组需要从 probe 结果中挑选可用接口正式采集。

- `TP-E2E-2o`：Own Goods Operation Runner。
  - 优先级：P1。
  - 来源：自有商品经营指标决定 reverse evidence、action target 和动作可执行性。

- `TP-E2E-2p`：Product Proof / Review Runner。
  - 优先级：P2。
  - 来源：主图/详情页/评论/问大家支撑动作卡证明任务。

- `TP-E2E-2q`：Traffic / Link Validation Runner。
  - 优先级：P2。
  - 来源：投流和链接分流验证指标需要单独采集。
