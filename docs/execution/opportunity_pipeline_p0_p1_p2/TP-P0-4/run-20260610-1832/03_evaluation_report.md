# 03 Evaluation Report

## Summary

本轮评估结论：`partial_pass`。

WIG 主链路满足 TP-P0-4 的 P0 门槛，并已更新 golden baseline。children_desk_mat 仍是 partial regression sample，当前 artifact root 不具备完整机会链路产物，因此未达到 `artifactCoverageRate>=0.9`，本轮不 promote。

## Metric Results

| Fixture | Metric | Target | Actual | Status |
|---|---|---:|---:|---|
| WIG | `L0.artifactCoverageRate` | `>=0.9` | `0.9091` | pass |
| WIG | `inputFreshnessPass` | `true` | `true` | pass |
| WIG | `staleArtifactCount` | `0` | `0` | pass |
| WIG | `reverseCoverageConsistencyPass` | `true` | `true` | pass |
| WIG | baseline regressions | `0` | `0` | pass |
| children_desk_mat | `L0.artifactCoverageRate` | `>=0.9` | `0.0909` | fail |
| children_desk_mat | `inputFreshnessPass` | `true` | `true` | pass |
| children_desk_mat | `staleArtifactCount` | `0` | `0` | pass |
| children_desk_mat | `reverseCoverageConsistencyPass` | `true` | `true` | pass |
| children_desk_mat | baseline regressions | `0` | `0` | pass |

## Baseline Comparison

WIG baseline diff:

```text
passed=true
reverseCoverageConsistencyPass=true
regressions=[]
warnings=[]
opportunityCountDelta: unchanged, baseline=1.0, current=1.0
duplicateRateDelta: unchanged, baseline=0.6667, current=0.6667
validatedRateDelta: unchanged, baseline=1.0, current=1.0
```

children_desk_mat baseline diff:

```text
passed=true
reverseCoverageConsistencyPass=true
regressions=[]
warnings=[]
opportunityCountDelta: unchanged, baseline=0.0, current=0.0
duplicateRateDelta: unchanged, baseline=0.0, current=0.0
validatedRateDelta: unchanged, baseline=0.0, current=0.0
```

## Non-Scope Red Flags Still Visible

WIG `overallPass=false` remains because the global report still enforces stricter non-P0 gates:

```text
L0:
  artifactCoverageRate=0.9091<1.0
  qualityEvalOverallPassRate=0.8333<1.0
L2:
  duplicateOpportunityRate=0.6667>0.30
  ownCoverageFalseOpportunityCount=1>0
warning:
  undifferentiatedVariantCount=2
```

children_desk_mat `overallPass=false` remains because the artifact root is incomplete:

```text
L0:
  artifactCoverageRate=0.0909<1.0
  qualityEvalOverallPassRate=0.0<1.0
L1:
  schemaConformanceRate=0.0<1.0
L2:
  validatedOpportunityCount=0<1
warning:
  reverseEvidenceCoverageRate=0.0<0.50
```

## Test Results

| Command | Expected | Actual | Status |
|---|---|---|---|
| WIG run eval | report written | `overallPass=False`, P0 gates pass | pass |
| children_desk_mat run eval | report written | `overallPass=False`, freshness and reverse consistency pass, coverage fails | partial |
| WIG baseline diff | no regression | `passed=true` | pass |
| children_desk_mat baseline diff | no regression | `passed=true` | pass |
| WIG baseline promote | explicit metadata update | wrote `skills/shared/eval/golden_baselines/wig` | pass |

## Status

`partial_pass`

WIG is accepted for P0. children_desk_mat is not accepted as a full P0 chain sample until it has enough downstream artifacts or the roadmap explicitly reclassifies it as a partial collection-only regression sample with a separate coverage threshold.
