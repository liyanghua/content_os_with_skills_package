# G70-1 Task Brief

## Task

Canonical Opportunity Score Contract.

## Goal

统一标准机会门、机会洞察报告、业务简报和机会分数列表的分数/状态口径，避免把 `fiveFactorPassScore` 诊断分误当成正式业务机会分。

## Scope

本轮只修 score/status 合约：

- 标准门新增 canonical 字段。
- 洞察报告继承 canonical 字段。
- business brief 和 score list 改用 canonical score。
- 不补供给证明，不让 `data_needed` 机会强行过 70。

## Inputs

- `opportunity/opportunity_standard_gate.json`
- `opportunity/opportunity_insight_report.json`
- `opportunity/business_brief.json`
- `opportunity/opportunity_score_list.json`

## Outputs

- `diagnosticFiveFactorScore`
- `canonicalScore`
- `canonicalScoreBand`
- `formalOpportunityEligible`
- `blockingFactors`
- `scoreContributors`

## Acceptance

- `data_needed` 机会即使 `diagnosticFiveFactorScore=90`，也必须 `canonicalScore < 70`。
- business brief candidate score 使用 canonical score，不使用 `fiveFactorPassScore * 100`。
- `opportunity_score_list.json` 由 canonical opportunity groups 生成。
- 当前真实入户地垫结果应表现为：`diagnostic=90`、`canonical=69`、`formalOpportunityEligible=false`、阻断因子为 `supplyCarryGap`。
