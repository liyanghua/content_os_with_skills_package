# TP-P2-5 Task Brief

- taskId: `TP-P2-5`
- runId: `run-20260611-2017`
- scope: brief 渲染对齐，业务简报消费 `opportunity/action_quality_report.json`
- target: 动作卡区只渲染 `action_ready / proof_ready`；`data_needed / blocked` 进入待补材料或基础诊断；未绑定机会的动作不得进入动作卡区。
- inputs: `opportunity/action_quality_report.json`, `opportunity/opportunity_action_plan.json`, `blueprints/execution_blueprint.json`, `insight/opportunity_optimization_result.json`
- outputs: `opportunity/business_brief.json`, `opportunity/business_brief.md`, `opportunity/business_brief.html`, `opportunity/business_brief_readability_report.json`, `opportunity/business_brief_readability_report.md`
- acceptance metrics: `blockedOrDataNeededInActionCardsCount = 0`, `standaloneActionLeakageCount = 0`, brief validator pass.

