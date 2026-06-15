# TP-E2E-3b Task Brief

任务：Opportunity Insight Report Rendering

目标：基于 `opportunity_standard_gate`、optimizer 和 action quality 产物生成机会洞察报告，解释当前为什么不是正式机会、为什么旧 brief 只显示 36 分，以及后续补证方向。

输入：

- `opportunity/opportunity_standard_gate.json`
- `insight/opportunity_optimization_result.json`
- `opportunity/action_quality_report.json`
- `opportunity/action_candidate_matrix.json`
- `insight/insight_findings.json`
- `strategy/category_profile.json`

输出：

- `opportunity/opportunity_insight_report.json`
- `opportunity/opportunity_insight_report.md`
- `opportunity/opportunity_insight_report.html`

目标指标：

- 不出现旧品类词。
- 不展示 `正式机会 1`。
- 不展示 `变量值`。
- 必须包含 36 分低分解释、候选场景、缺口和动作验证摘要。
