# 04 Gap To Target

## Summary

TP-P0-1 主目标已达成；剩余差距不阻塞 lineage 写入，但会影响后续整体绿灯。

## Gaps

| Gap | Expected | Actual | Cause | Blocking |
|---|---|---|---|---|
| L2 overall pass | later P0 target | `overallPass=false` | TP-P0-2 freshness gate 和 TP-P0-3 reverse helper 尚未实现，且已有 L2 诊断问题 | no for TP-P0-1, yes before P0 complete |
| broad business brief regression | all selected regressions pass | 1 failure | g1 action plan 真实重跑后视觉缺口 count 从 2 变 3，测试写死 `缺视觉证据 ×2` | no for TP-P0-1 |
| artifact churn | minimal generated changes | 多个 g1 JSON/HTML/MD 被重建 | 验证 lineage 必须重跑 7 个 builder | no |

## Root Cause

- TP-P0-1 只新增 lineage 写入，不计算 freshness，也不统一 reverse coverage。
- 当前 business brief regression 的失败点来自 fixture 中 `opportunity_action_plan.json` 的 material gap 数量变化，非 lineage 字段本身。

## Impact

- 可以进入人工审核。
- 若审核接受 `partial_pass`，可以进入 TP-P0-2。
- 若要求全回归绿灯，需要先处理派生任务 `TP-P0-1a`。

## Mitigation

- 在 TP-P0-2 中实现 freshness gate 后，L2 可区分 stale/lineage/freshness 问题。
- 将 blockedTodos 文案漂移拆出派生任务，不扩大 TP-P0-1 范围。
