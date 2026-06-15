# 02 Result Artifacts

## Summary

本轮将 WIG optimizer 输出从 3 个旧机会卡候选升级为 8 个机会向量：

- 5 个 `lane_space_discovery`
- 3 个 `lane_enriched_from_candidate_cards`
- 5 个 validated opportunities
- 1 个 candidate needs proof
- 2 个 duplicate variants

## Code Artifacts

| Path | Change type | Notes |
|---|---|---|
| `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | modify | lane-first candidate generation、需求分桶、identityKey、identity-aware grouping |
| `skills/shared/eval/metrics_schema.py` | modify | 增加 TP-P1-5 L2 指标字段 |
| `skills/shared/eval/scripts/build_run_eval_report.py` | modify | 读取 optimizer 的 lane-first / identity metrics |
| `tests/test_opportunity_vector_optimizer.py` | modify | 新增 TP-P1-5 合同测试，迁移旧口径断言 |
| `tests/test_opportunity_l2_business_quality_eval.py` | add | L2 eval 指标读取测试 |

## Data / Report Artifacts

| Path | Artifact type | Hash | Notes |
|---|---|---:|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/lane_opportunity_candidates.json` | JSON | `47521f3ba64509cc410bbcaa9379ce7e00edf5922e616e8ee7686ab6c13a60b0` | 新增 `demandClassification` 和 lane-first candidates |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_vector_matrix.json` | JSON | `40fe2cbd0fd5c3037a1520161db4b268c8b622785a68352511030e7180cce784` | 向量新增 identity fields |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_optimization_result.json` | JSON | `68f78a1460c4de7646bae6dc3d204290b82875a00ea72865c34ea8627f2e08f7` | 输出 5 个 validated opportunities |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evaluation/opportunity_quality_report.json` | JSON | `63aea4312572679ba606259b7ba52e36e83f0323bd71b8c4dd275b9ef0da8ecb` | current 增加 TP-P1-5 指标 |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json` | JSON | `5a756cc0305edb726b14f6d7f6b2df49e253392bd7a0391b5fdec11265c785aa` | L2 已读取 TP-P1-5 指标 |

## Key Output Snapshot

```text
opportunityCount=8
laneCandidateCount=8
validatedOpportunityCount=5
candidateOpportunityCount=1
duplicateVariantCount=2
validDistinctOpportunityCount=5
distinctOpportunityRate=1.0
qualifiedOpportunityRate=0.625
legacyCardDerivedCandidateRate=0.375
laneSpaceDiscoveryCandidateCount=5
proxyOnlyCandidateCount=1
validatedLaneCoverageRate=0.625
```

Validated opportunities:

```text
lane_opportunity_purchase_entry
lane_opportunity_price_barrier
lane_opportunity_naturalness_quality
lane_opportunity_hair_problem
opportunity_001
```

Candidate needs proof:

```text
lane_opportunity_visual_proof
```

Duplicate variants:

```text
opportunity_002
opportunity_003
```

## Artifact Integrity Notes

大型 JSON/HTML 不复制进执行包，只记录路径、hash 和关键指标摘要。
