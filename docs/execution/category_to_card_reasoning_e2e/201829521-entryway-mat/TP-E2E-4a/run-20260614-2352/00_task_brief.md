# TP-E2E-4a Task Brief

Task: `TP-E2E-4a：Raw Trace Coverage Uplift`

## Goal

提升 runtime cards 的 raw/source trace 覆盖率，使 scene/opportunity/action 等只有 artifact-level `sourceRefs` 的卡片也能被计入 raw trace。

## Scope

- 修复 `card_reasoning_quality_report.rawTraceCoverageRate` 的计算口径。
- 不改变机会、动作或业务简报内容。

## Acceptance

- `rawTraceCoverageRate >= 0.90`
- runtime card validator 通过。
- 单测覆盖 sourceRef-only card 的 raw trace 计数。
