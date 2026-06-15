# TP-P2-4 Task Brief

## Task

`TP-P2-4：blueprint 与 action-plan 改造`

## Goal

让 `opportunity-execution-blueprint` 和 `opportunity-action-plan` 消费 P2 动作产物：

- `execution_blueprint.json` 的 scenario 优先从 `opportunity/action_candidate_matrix.json` 生成。
- 每个 action-driven scenario 必须能追到 `actionId`。
- `opportunity_action_plan.json` 的 `executionHandoffs[]` 必须引用 `actionId`。
- `opportunity-action-plan` 只做 thin handoff，不重新计算 readiness。

## Inputs

- `opportunity/action_candidate_matrix.json`
- `opportunity/action_quality_report.json`
- `opportunity/score_gate_result.json`
- `blueprints/execution_blueprint.json`
- `strategy/resolved_parameter_pack.json`

## Outputs

- `blueprints/execution_blueprint.json`
- `opportunity/opportunity_action_plan.json`
- `opportunity/opportunity_action_plan.md`
- `opportunity/opportunity_action_plan.html`

## Target Metrics

| Metric | Target |
|---|---:|
| `blueprintFromCandidateMatrixRate` | `1.0` |
| `actionPlanRecomputeReadinessCount` | `0` |

## Scope Boundary

- 不改机会发现。
- 不改动作质量 readiness 计算。
- 不改评分、gate、ranking。
- 保留旧 blueprint/action-plan 输入路径作为 fallback。
