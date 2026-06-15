# TP-E2E-3a-4 Task Brief

任务：Opportunity Standard Gate

目标：把 `strategy/scene_candidate_matrix.json` 中的六维场景按机会五要素进行标准门判断，避免把场景、画像、关键词或趋势代理直接升级为正式机会。

输入：

- `strategy/scene_candidate_matrix.json`
- `strategy/emergent_lane_candidates.json`
- `insight/insight_findings.json`
- `insight/normalized_fact_matrix.json`
- `insight/opportunity_optimization_result.json`
- `opportunity/action_candidate_matrix.json`
- `opportunity/action_quality_report.json`
- `strategy/category_profile.json`

输出：

- `opportunity/opportunity_standard_gate.json`
- `opportunity/opportunity_standard_gate_report.md`

目标指标：

- `allFiveFactorCoverageRate >= 0.90`
- `opportunityGateTraceCoverageRate >= 0.90`
- `proxyOnlyOpportunityViolationCount = 0`
- `oldCategoryOpportunityLeakageCount = 0`

边界：

- 本任务不改 score、action readiness 或 business brief。
- 本任务不把 `data_needed` 包装成正式机会。
- persona/keyword/trend/proxy 只能作为 context/proxy，不证明需求成立。
