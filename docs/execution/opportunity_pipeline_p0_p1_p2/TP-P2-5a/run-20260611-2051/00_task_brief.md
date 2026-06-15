# TP-P2-5a Task Brief

## Task

Direct P2 Action Rendering：把 `business_brief` 可见动作卡从 P2 `action_candidate_matrix.json` + `action_quality_report.json` 直接生成，避免继续从 canvas / action-plan legacy 动作卡补齐后再匹配。

## Scope

- 修改 `build_business_brief.py` 的动作卡生成路径。
- `business_brief.json` 增加 `sourceRefs.actionCandidateMatrixRef`。
- `business_brief_readability_report.json` 标记本轮 phase，并计算 `legacyNoActionQualityMatchCount`。
- 保留 legacy fallback：只有 P2 action candidate / quality 缺失时才回退。
- 重建 g1 的 `business_brief.json/md/html`、`business_brief_readability_report.json/md` 和 `eval/run_eval_report.json`。

## Inputs

- `opportunity/action_candidate_matrix.json`
- `opportunity/action_quality_report.json`
- `opportunity/opportunity_action_plan.json`
- `blueprints/execution_blueprint.json`
- `opportunity/reasoning_card_report.json`
- `opportunity/score_gate_result.json`
- `insight/opportunity_optimization_result.json`

## Outputs

- `opportunity/business_brief.json`
- `opportunity/business_brief.md`
- `opportunity/business_brief.html`
- `opportunity/business_brief_readability_report.json`
- `opportunity/business_brief_readability_report.md`
- `eval/run_eval_report.json`

## Target Metrics

- `legacyNoActionQualityMatchCount = 0`
- `blockedOrDataNeededInActionCardsCount = 0`
- `standaloneActionLeakageCount = 0`
- 可见动作卡均包含 `actionId`、`actionType`、`readinessSource=action_quality_report`。

## Acceptance

- HTML/MD 可见动作卡来自 validated opportunity group 的 P2 action quality。
- 未匹配 action quality 的 legacy 动作卡不得进入可见动作区。
- 业务简报 validator 通过。
- P2 / brief / L2 相关合同测试通过。
