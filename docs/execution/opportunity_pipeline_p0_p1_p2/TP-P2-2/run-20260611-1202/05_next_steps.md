# TP-P2-2 Next Steps

## Recommended Next TP

进入 `TP-P2-3：action_quality_report 产物`。

## TP-P2-3 Focus

- 从 `opportunity/action_candidate_matrix.json` 计算最终 `readiness`：
  - `action_ready`
  - `proof_ready`
  - `data_needed`
  - `blocked`
- 输出：
  - `opportunity/action_quality_report.json`
  - `opportunity/action_quality_report.md`
- 计算关键指标：
  - `actionReadyOpportunityRate`
  - `actionSpecificityRate`
  - `actionEvidenceOverlapRate`
  - `targetObjectSpecificityRate`
  - `validationMetricCoverageRate`
  - `missingDataExplicitRate`
  - `reusedRationaleRate`
  - `standaloneActionLeakageCount`

## Review Points For User

请重点审核：

- `action_candidate_matrix.json` 里的动作类型数量是否符合业务预期。
- 每张动作候选卡是否已经能区分“机会依据”和“动作专属依据”。
- 对 `opportunityEvidenceRefs` 与 `actionSpecificEvidenceRefs` 有交集的动作卡，是否需要降级为 `proof_ready/data_needed`，或补动作专属证据。
- `targetObjects` / `benchmarkObjects` 当前以事实对象和 goodsId 为主，是否需要在 P2 后续补更强的业务对象命名。
- 是否认可 TP-P2-3 才计算最终 readiness。

## Stop Condition

本轮停在 TP-P2-2，不继续执行 TP-P2-3，等待审核确认。
