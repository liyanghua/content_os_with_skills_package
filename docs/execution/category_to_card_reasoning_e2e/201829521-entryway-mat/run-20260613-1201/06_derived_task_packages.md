# Derived Task Packages

## 本轮新增

- `TP-E2E-2m-b：DataAPI Calibrated Live Reprobe`
  - 优先级：P0 blocking。
  - 来源：本轮完成 synthetic calibration，但未执行真实 DataAPI。
  - 验收：重跑 `shelf_data_completeness_probe`，输出新版 endpoint matrix；旧的参数/URL 误判不再出现。

## 暂不新增

- 不新增正式 own goods runner，等 live reprobe 确认 own goods seed 后再推进。
- 不新增 product proof/review runner，等 action-phase endpoint 的 URL/参数状态明确后再推进。

