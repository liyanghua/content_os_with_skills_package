# Derived Task Packages

## 本轮新增

- `TP-E2E-2k-live`：执行真实 DataAPI keyword collection，并用真实 manifest/ranking report 验收关键词指标覆盖率。
  - 优先级：P0 blocking for data-driven keyword ranking。
  - 来源：本轮只完成 runner implementation + synthetic contract。
  - 验收：`keyword/raw_keyword_manifest.json` 存在；`mustCollectKeywordMetricCoverageRate >= 0.80` 或 gap 完整；无 secret leak；无 `demandStrength`。

- `TP-E2E-3a-keyword-lane-seed`：消费 keyword relation / blue keyword / monthly keyword 结果，生成 emergent lane seed。
  - 优先级：P1。
  - 来源：DataAPI 关键词接口不仅用于内容采集，也可给数据驱动 lane 发现提供候选。
  - 验收：仅生成候选 lane，不直接进入 validated opportunity；需要 evidence/findings 二次确认。
