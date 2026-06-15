# 04 Gap To Target

## Summary

TP-P1-5 本轮目标已达成，但存在三个非阻塞缺口，需要在后续 TP 或派生任务中处理。

## Gaps

| Gap | Expected | Actual | Cause | Blocking |
|---|---|---|---|---|
| `qualifiedOpportunityRate` 严格 L2 口径未完全对齐 | `score >= 70` + validated + grounded | 当前用 optimizer readiness 代理 | lane-first candidates 尚未接入 score-gate 70 分口径 | false |
| run eval freshness | `inputFreshnessPass=true` | `false`，stale 10 | business brief 未重跑，仍引用旧 optimizer hashes | false |
| L2 overall pass | true | false | `ownCoverageFalseOpportunityCount=1>0`，且 L0 artifact coverage 仍未全满 | false |
| 需求分类仍偏规则 | TF-IDF / channelStats / 人群分布参与排序 | 当前为轻量 term bucket | TP-P1-5 只做 discovery 必需分桶 | false |

## Root Cause

- P1 discovery 先于 score-gate 迁移落地，因此 lane-first opportunity 尚无完整 score-gate 70 分判定。
- business brief 属表达层，本轮不重跑，避免将 P1 实现扩大到 P3/P2。
- 自有覆盖反向证据本轮只暴露和计数，不改变机会评分或动作边界。

## Impact

- 不阻塞进入 `TP-P1-6`，因为 TP-P1-6 依赖的是 validated opportunity 和 identityKey。
- 不建议在本轮 promote golden baseline。
- 后续如果要用 business brief 做人工验收，需要在 `TP-P1-6` 或 P2 接完后重跑 brief。

## Mitigation

- 在 `TP-P1-6` 输出 `verifiableActionCandidates[]` 时保留 `opportunityIdentityKey`。
- 在 score-gate 迁移任务中明确 lane-first candidates 的 70 分口径。
- 在 P2/P3 前重跑 business brief，消除 freshness stale。
