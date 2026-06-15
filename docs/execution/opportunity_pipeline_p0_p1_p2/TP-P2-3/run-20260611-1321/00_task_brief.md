# TP-P2-3 Task Brief

## Task

`TP-P2-3：action_quality_report 产物`

## Goal

基于 `opportunity/action_candidate_matrix.json` 生成动作质量报告：

- `opportunity/action_quality_report.json`
- `opportunity/action_quality_report.md`

本轮将 TP-P2-2 的 action candidate 转成最终动作 readiness，并计算动作可执行性核心指标。

## Roadmap Reference

`docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P2-3`

## Input

- `opportunity/action_candidate_matrix.json`

## Outputs

- `opportunity/action_quality_report.json`
- `opportunity/action_quality_report.md`
- 更新 `opportunity/action_evaluation_status.json`

## Readiness Values

```text
action_ready | proof_ready | data_needed | blocked
```

## Required Metrics

| Metric | Target |
|---|---:|
| `actionReadyOpportunityRate` | `>= 0.70` |
| `actionSpecificityRate` | `>= 0.70` |
| `standaloneActionLeakageCount` | `= 0` |
| `reusedRationaleRate` | `<= 0.30` |

## Added Diagnostic

本轮同步纳入 TP-P2-2 审核后新增的 TODO：

```text
actionEvidenceOverlapRate =
count(actions where opportunityEvidenceRefs ∩ actionSpecificEvidenceRefs != empty)
/
visibleActionCardCount
```

该指标用于判断“动作专属依据”是否只是复用了“机会依据”。

## Scope Boundary

- 只消费 `ActionCandidateMatrix`。
- 不重新发现机会。
- 不修改机会分数、score gate 或 action-plan 状态。
- 不改 business brief 渲染；TP-P2-5 才接入业务简报。
