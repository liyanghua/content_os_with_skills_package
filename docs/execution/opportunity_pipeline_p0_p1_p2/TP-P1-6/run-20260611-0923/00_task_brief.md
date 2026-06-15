# TP-P1-6 Task Brief

## Task

`TP-P1-6：verifiableActionCandidates 内生`

## Goal

让 `opportunity-vector-optimizer` 在每个 validated opportunity 中输出 `verifiableActionCandidates[]`，作为 P2 动作卡计算的输入。

本轮只生成动作意图，不生成完整动作卡。

## Scope

- 输入：`TP-P1-5` 产物，尤其是 `insight/opportunity_vector_matrix.json` 和 `insight/opportunity_optimization_result.json`。
- 输出：每个 validated opportunity 至少有 1 个 `verifiableActionCandidates[]`。
- 指标：`validatedOpportunityWithCandidateRate = 1.0`。
- 边界：不得输出 P2 字段，如 `actionEvidenceBundle`、`targetObjects`、`benchmarkObjects`、`readiness`。

## Required Fields

每个 action intent 至少包含：

- `actionIntentId`
- `actionType`
- `reasonFromOpportunity`
- `targetObjectHint`
- `targetObjectIntent`
- `requiredEvidenceRoles`
- `expectedBusinessEffect`
- `validationMetricIntent`
- `exitCriteriaIntent`
- `readinessSeed`

## Acceptance

- `.opportunities[] | select(.status=="validated")` 全部带 `verifiableActionCandidates[]`。
- `metrics.validatedOpportunityWithCandidateRate == 1.0`。
- 动作意图按 `demandBucket` 差异化，不再所有机会输出相同动作组合。
- optimizer validator 通过。
