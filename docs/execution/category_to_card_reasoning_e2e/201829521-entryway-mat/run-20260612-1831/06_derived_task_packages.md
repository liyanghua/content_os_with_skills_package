# 06 Derived Task Packages

## TP-E2E-2e-rerun：DataAPI Live Raw Rerun

优先级：P0 blocking for E2E-3  
来源：TP-E2E-2e live run blocked by Codex sandbox network restrictions

目标：

- 在可联网本机 shell 中重跑 DataAPI v2 runner。
- 生成真实 `shelf/raw/*.json`。
- 将 `configuredToolCoverageRate` 从 0.0 提升到真实 API 结果。

验收：

- `rawSecretLeakageCount = 0`
- `catalogTraceCoverageRate = 1.0`
- 每个 tool 有 `success / failed` 和真实 API response/gap。
- 如果 API 返回空，manifest 记录空结果而非样例替代。

## TP-E2E-2f：Content Raw Collection For Entryway Mat

优先级：P0 blocking for content evidence

目标：

- 对 `入户地垫 / 防滑地垫 / 吸水地垫 / 门口地垫` 执行 XHS 内容 raw 采集。
- DY 如本阶段不动，明确 `not_executed`。

验收：

- `mustCollectKeywordRawCoverageRate >= 0.8` 或真实 API gap。
- `sampleDataSubstitutionCount = 0`

## TP-E2E-2g：DataAPI Extended Tool Registry

优先级：P1

目标：

- 把评论/问大家/视觉/投流/社媒人群等接口写入 `strategy/dataapi_tool_registry.json`。
- 本轮 runner 对未实现 enabled tools 先输出 `unsupported_tool_gap`。

验收：

- `configuredToolCoverageRate` 以 enabled tools 计算。
- unknown/unsupported tools 不 silent skip。
