# G70-5 Task Brief

## Task

G70-5: Action-Specific Evidence Tightening

## Goal

让入户地垫 `business_brief` 中 3 张可见动作卡都具备动作专属原因、明确对象、动作证据、验证指标和退出条件，避免复用机会依据。

## Inputs

- `insight/opportunity_optimization_result.json`
- `evidence/evidence_pack.json`
- `insight/normalized_fact_matrix.json`
- `opportunity/action_candidate_matrix.json`
- `opportunity/action_quality_report.json`
- `opportunity/opportunity_insight_report.json`
- `opportunity/business_brief.json`

## Target Metrics

- `visibleActionCardsWithSpecificCauseAnalysis >= 3`
- `actionSpecificityRate >= 0.85`
- `actionEvidenceOverlapRate <= 0.10`
- `targetObjectSpecificityRate == 1.0`
- `validationMetricCoverageRate == 1.0`
- `oldCategoryTermLeakageCount == 0`

## Scope

本轮只修动作卡事实绑定和 brief 渲染，不调整机会分、机会生成、数据采集或 L2 freshness 规则。

