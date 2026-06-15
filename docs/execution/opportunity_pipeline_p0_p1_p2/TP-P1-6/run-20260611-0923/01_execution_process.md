# TP-P1-6 Execution Process

## Approach

本轮采用 TDD：

1. 先写 `test_tp_p1_6_validated_opportunities_have_verifiable_action_candidates`。
2. 观察 RED：validated opportunity 缺少 `verifiableActionCandidates[]`。
3. 增加 L2 指标测试，观察 RED：`OpportunityQualityMetrics` 缺少 `validatedOpportunityWithCandidateRate`。
4. 实现动作意图生成和指标接线。
5. 抽样真实 WIG artifact 后发现动作类型同质化。
6. 增加 `test_tp_p1_6_action_intents_are_bucket_specific`，观察 RED。
7. 将动作映射收紧为 `demandBucket` 优先，文本命中只作为 fallback。

## Implementation Notes

- 在 `build_opportunity_vector_optimizer.py` 中新增 `ACTION_INTENT_RULES`。
- 在 vector 构建阶段为每个 vector 生成 `verifiableActionCandidates[]`。
- 在 optimization result 中把 action intents 写入：
  - `validatedOpportunities[]`
  - `candidateOpportunities[]`
  - `duplicateVariants[]`
  - `rejectedOpportunities[]`
  - 新增兼容列表 `opportunities[]`
- 新增指标：
  - `metrics.validatedOpportunityWithCandidateRate`
  - `evaluation/opportunity_quality_report.json.current.validatedOpportunityWithCandidateRate`
  - `eval/run_eval_report.json.L2.opportunityQuality.validatedOpportunityWithCandidateRate`
- 更新 optimizer validator，检查 validated vector 和 validated optimization item 均带动作意图。

## Demand Bucket Mapping

| demandBucket | actionTypes |
|---|---|
| `purchase_entry` | `link_fission`, `title_optimizer`, `content_script` |
| `price_barrier` | `title_optimizer`, `link_fission`, `detail_page_builder` |
| `naturalness_quality` | `main_image_spec`, `detail_page_builder`, `content_script` |
| `hair_problem` | `main_image_spec`, `detail_page_builder`, `link_fission` |
| `visual_proof` | `main_image_spec`, `detail_page_builder` |
| `legacy_recall_anchor` with own coverage | `modify_product`, `detail_page_builder`, `main_image_spec` |

## Boundary

P1 只输出动作意图，不输出：

- `actionEvidenceBundle`
- `targetObjects`
- `benchmarkObjects`
- `validationMetric`
- `exitCriteria`
- `readiness`

这些属于 P2 动作卡计算与评估。
