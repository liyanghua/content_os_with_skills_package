# TP-P2-4 Execution Process

## TDD

新增 RED 测试：

- `tests/test_tp_p2_4_action_blueprint_plan.py::test_tp_p2_4_blueprint_prefers_action_candidate_matrix`
- `tests/test_tp_p2_4_action_blueprint_plan.py::test_tp_p2_4_action_plan_handoffs_reference_actions_without_recomputing_readiness`

RED 结果：

```text
2 failed
- blueprint validator: blueprints[] must be a non-empty list
- action-plan inputRefs missing actionCandidateMatrixRef
```

## Implementation

### execution-blueprint

修改：

- `skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py`
- `skills/reasoning/opportunity-execution-blueprint/scripts/validate_execution_blueprint.py`

关键变化：

- 增加 action-driven blueprint 路径。
- 当存在 `opportunity/action_candidate_matrix.json` 时，优先按 `actions[]` 分组生成 blueprint。
- 一个 action candidate 对应一个 scenario。
- scenario 新增：
  - `scenarioSource=action_candidate_matrix`
  - `sourceActionId`
  - `actionType`
  - `actionReadiness`
  - `sourceAction.actionCandidatePtr`
  - `sourceAction.actionQualityPtr`
- 保留旧 candidate card blueprint 作为 fallback。
- validator 允许 `sourceTrace.blueprintSource=action_candidate_matrix`，不再要求这类 blueprint 必须存在旧 candidate card 绑定。

### opportunity-action-plan

修改：

- `skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py`
- `skills/core/opportunity-action-plan/scripts/validate_opportunity_action_plan.py`

关键变化：

- action-driven scenario 不再经过旧 routing table 扩散成多张 handoff。
- 每个 action-driven scenario 只生成一个 execution handoff。
- handoff 新增：
  - `actionId`
  - `actionType`
  - `actionReadiness`
  - `inputs.actionCandidatePtr`
  - `inputs.actionQualityPtr`
- `actionReadiness` 直接读取 `action_quality_report.json`。
- `status` 只做 handoff 派发映射：
  - `action_ready/proof_ready -> ready`
  - `data_needed/blocked -> blocked`
- `qualityEval.metrics.actionPlanRecomputeReadinessCount=0`。

## Commands

```bash
content-os/.venv/bin/python -m pytest tests/test_tp_p2_4_action_blueprint_plan.py -q

content-os/.venv/bin/python -m pytest \
  tests/test_opportunity_action_plan_contract.py \
  tests/test_action_plan_quality_eval_validator.py \
  tests/test_action_evaluation_skill_contract.py -q

content-os/.venv/bin/python skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/reasoning/opportunity-execution-blueprint/scripts/validate_execution_blueprint.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/core/opportunity-action-plan/scripts/validate_opportunity_action_plan.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```
