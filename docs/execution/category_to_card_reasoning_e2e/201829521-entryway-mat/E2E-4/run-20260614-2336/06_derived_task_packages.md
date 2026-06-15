# Derived Task Packages

## TP-E2E-4a：Raw Trace Coverage Uplift

优先级：P2

来源：E2E-4 quality report 中 `rawTraceCoverageRate = 0.8113`，未达目标 0.90。

目标：

- 为 scene/opportunity/action 派生卡补 upstream raw refs。
- 将 action target object refs 回连到 `normalized_fact_matrix`、`evidence_pack` 和 raw shelf/content 行。

验收：

- `rawTraceCoverageRate >= 0.90`
- `unsupportedClaimCount = 0`
- `proxyMisuseViolationCount = 0`
