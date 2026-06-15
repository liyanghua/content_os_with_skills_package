# P1 Summary After TP-P1-6

## Executive Summary

P1 阶段已经把机会卡生成逻辑收束成一个阶段：

```text
EvidencePack 2.0
→ normalized_fact_matrix
→ insight_findings
→ lane-first opportunity discovery
→ opportunityIdentityKey
→ verifiableActionCandidates
```

本轮完成 `TP-P1-6` 后，每个 validated opportunity 都带出 P2 可消费的动作意图，指标 `validatedOpportunityWithCandidateRate=1.0`。

## Current Opportunity Set

| Opportunity | Demand bucket | Score | Action intents | Readiness seeds |
|---|---|---:|---|---|
| `lane_opportunity_purchase_entry` | `purchase_entry` | `0.3628` | `link_fission`, `title_optimizer`, `content_script` | `needs_proof`, `needs_proof`, `needs_data` |
| `lane_opportunity_price_barrier` | `price_barrier` | `0.3628` | `title_optimizer`, `link_fission`, `detail_page_builder` | `needs_proof`, `needs_proof`, `needs_data` |
| `lane_opportunity_naturalness_quality` | `naturalness_quality` | `0.3628` | `main_image_spec`, `detail_page_builder`, `content_script` | `needs_data`, `needs_data`, `needs_data` |
| `lane_opportunity_hair_problem` | `hair_problem` | `0.3628` | `main_image_spec`, `detail_page_builder`, `link_fission` | `needs_data`, `needs_data`, `needs_proof` |
| `opportunity_001` | `legacy_recall_anchor` | `0.4978` | `modify_product`, `detail_page_builder`, `main_image_spec` | `needs_proof`, `needs_proof`, `needs_proof` |

Candidate needing proof:

- `lane_opportunity_visual_proof`

Duplicate variants:

- `opportunity_002`
- `opportunity_003`

## Metrics

| Metric | Value | Meaning |
|---|---:|---|
| `validatedOpportunityCount` | `5` | 当前 optimizer 产出的正式机会数 |
| `candidateOpportunityCount` | `1` | 待补证候选数 |
| `duplicateVariantCount` | `2` | 被合并变体数 |
| `validDistinctOpportunityCount` | `5` | 按 identity key 计算的有效独立机会数 |
| `distinctOpportunityRate` | `1.0` | identity 去重后的机会多样性 |
| `qualifiedOpportunityRate` | `0.625` | 当前 optimizer readiness 代理口径 |
| `validatedOpportunityWithCandidateRate` | `1.0` | validated opportunity 带动作意图覆盖率 |
| `legacyCardDerivedCandidateRate` | `0.375` | 仍由旧机会卡召回锚点派生的比例 |
| `proxyOnlyCandidateCount` | `1` | 只有代理证据、不能成为正式机会的候选数 |
| `ownCoverageFalseOpportunityCount` | `1` | 自有已覆盖仍进入机会的风险数 |

## What Improved

1. 机会不再只是旧 `candidateOpportunityCards` 的后处理；已有 5 个 lane-first demand bucket 候选。
2. `opportunityIdentityKey` 已进入 candidate、vector、optimization result。
3. 重复机会不再平铺，旧 `opportunity_002 / opportunity_003` 已作为 duplicate variants。
4. 每个 validated opportunity 都内生了动作意图。
5. 动作意图已经按需求分桶差异化，不再所有机会复用同一套动作。

## Main Gaps To Target

1. Lane 归因仍偏宽：多个机会共享同一组人群和场景 lane，说明品类背景和本机会独占证据还需要进一步分离。
2. `opportunity_001` 仍是 legacy recall anchor，并且带有自有已覆盖反向证据；后续需要降级策略或 score-gate 对齐。
3. 当前 `qualifiedOpportunityRate=0.625` 仍是 optimizer readiness 代理口径，不是严格 `score >= 70` 的 score-gate 口径。
4. `business_brief.json` 已 stale，不能用当前 brief 判断 P1 输出质量。
5. P1 只生成 action intent，动作对象、证据包、readiness 和业务简报动作卡需要 P2。

## Reports

- TP-P1-6 execution package: `docs/execution/opportunity_pipeline_p0_p1_p2/TP-P1-6/run-20260611-0923/`
- P1 visual opportunity list: `docs/execution/opportunity_pipeline_p0_p1_p2/P1_opportunity_cards_visual.html`
- WIG optimizer result: `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_optimization_result.json`
- WIG run eval report: `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json`

## Decision Point

P1 主线可以视为阶段完成，但建议人工审批后再进入 P2。

审批重点：

- 是否接受当前 5 个 validated opportunities 作为 P2 输入。
- 是否先处理 lane specificity 和 legacy anchor downgrade。
- 是否允许 P2 以当前 `verifiableActionCandidates[]` 为输入开始动作卡独立评估。
