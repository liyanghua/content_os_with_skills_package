# TP-P2-6 Task Brief

- taskId: `TP-P2-6`
- runId: `run-20260611-2017`
- scope: eval 接入 `actionExecutability`
- target: L2 schema 增加 `actionExecutability` 子层，直接消费 `opportunity/action_quality_report.json` 的 P2 指标；缺产物时返回 `available=false`，不伪装成 0。
- inputs: `opportunity/action_quality_report.json`
- outputs: `eval/run_eval_report.json`
- acceptance metrics: `actionExecutability.available = true` on g1; key fields present: `actionReadyOpportunityRate`, `actionSpecificityRate`, `targetObjectSpecificityRate`, `validationMetricCoverageRate`, `missingDataExplicitRate`, `reusedRationaleRate`, `standaloneActionLeakageCount`.

