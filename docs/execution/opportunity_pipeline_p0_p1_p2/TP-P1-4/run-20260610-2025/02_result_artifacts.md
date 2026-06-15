# 02 Result Artifacts

## Code Artifacts

| Path | Change |
|---|---|
| `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py` | fact row 新增 `factPayload` |
| `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | 新增 `discover_findings(matrix)` 并写出 `insight_findings.json` |
| `skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py` | 增加 `insight_findings.json` 合同校验 |
| `skills/core/opportunity-vector-optimizer/skill_manifest.json` | 新增 `InsightFindings` output 与 `NormalizedFactMatrix` consume |
| `skills/core/opportunity-vector-optimizer/openclaw.yaml` | 由 manifest 重新生成 |
| `skills/core/opportunity-vector-optimizer/SKILL.md` | 链路说明补充 `NormalizedFactMatrix → InsightFindings` |
| `skills/shared/schemas.md` | 补充 `NormalizedFactMatrix` 与 `InsightFindings` 合同摘要 |
| `tests/test_insight_findings.py` | 新增 TP-P1-4 合同与 WIG acceptance 测试 |

## Generated Artifacts

| Path | SHA256 |
|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/insight_findings.json` | `c1a4f19ab61f368ab14c377c03ad7e48b9bd6883ec54fae6c61bb97ca9ee74e2` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/normalized_fact_matrix.json` | `de0bf40051d87621b8dc1e3cd57acf5da21b7f13bae9bcaaffceff626f256f51` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_optimization_result.json` | `cc32a667bf68ca33bcf06c5e5fd4e2fb24dd7b650d72f416a1c412a3c798d53a` |

## Insight Findings Summary

```json
{
  "createdAt": "2026-06-10T12:24:27.007444+00:00",
  "quality": {
    "inputAvailable": true,
    "findingCount": 27,
    "purchaseBarrierCount": 6,
    "keywordDemandSignalCount": 5,
    "proxyOnlyFindingCount": 9,
    "findingTypeCounts": {
      "demandConcentration": 1,
      "scenarioPreference": 1,
      "audienceProfileSignal": 1,
      "purchaseBarrier": 6,
      "negativeExpressionFinding": 6,
      "keywordTrendProxy": 5,
      "shelfCoveragePattern": 1,
      "visualProofGap": 1,
      "priceBandGap": 1,
      "competitorBenchmark": 1,
      "ownCoverageStrength": 1,
      "ownCoverageWeakness": 1,
      "reverseEvidenceFinding": 1
    }
  }
}
```

## Finding Array Counts

| Array | Count |
|---|---:|
| `demandConcentrations` | 1 |
| `scenarioPreferences` | 1 |
| `audienceProfileSignals` | 1 |
| `purchaseBarriers` | 6 |
| `negativeExpressionFindings` | 6 |
| `keywordDemandSignals` | 5 |
| `shelfGapFindings` | 3 |
| `competitiveReferenceFindings` | 1 |
| `ownCoverageFindings` | 2 |
| `reverseEvidenceFindings` | 1 |
| `dataGaps` | 0 |

## Lineage

`insight_findings.json` 的 upstream 只指向 normalized matrix：

```json
[
  {
    "path": "insight/normalized_fact_matrix.json",
    "sha256": "de0bf40051d87621b8dc1e3cd57acf5da21b7f13bae9bcaaffceff626f256f51",
    "generatedAt": "2026-06-10T12:24:13.130920+00:00",
    "artifactType": "normalized_fact_matrix"
  }
]
```

## Opportunity Optimizer Regression

本轮未改变机会分组逻辑，WIG optimizer 仍为：

```json
{
  "validated": 1,
  "duplicateVariants": 2,
  "candidate": 0,
  "visibleOpportunityCount": 1,
  "laneCandidateCount": 3,
  "proxyOnlyCandidateCount": 0,
  "validatedLaneCoverageRate": 0.3333,
  "duplicateByLaneOverlapRate": 0.6667
}
```
