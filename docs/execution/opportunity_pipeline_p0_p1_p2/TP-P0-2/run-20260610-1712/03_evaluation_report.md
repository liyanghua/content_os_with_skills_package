# 03 Evaluation Report

## Summary

本轮评估结论：`passed`。

TP-P0-2 的目标指标已达成：WIG 与 children_desk_mat 两个 fixture 的 `inputFreshnessPass=true` 且 `staleArtifactCount=0`。`run_eval_report.overallPass=false` 仍存在，但来源是既有 L0/L1/L2 质量红灯，不是 freshness gate 失败。

## Metric Results

| Metric | Target | Actual | Status | Notes |
|---|---:|---:|---|---|
| WIG `inputFreshnessPass` | `true` | `true` | pass | freshness verdict passed |
| WIG `staleArtifactCount` | `0` | `0` | pass | no stale artifacts |
| children `inputFreshnessPass` | `true` | `true` | pass | freshness verdict passed |
| children `staleArtifactCount` | `0` | `0` | pass | no stale artifacts |

## Test Results

| Command | Expected | Actual | Status |
|---|---|---|---|
| `content-os/.venv/bin/python -m py_compile skills/shared/eval/metrics_schema.py skills/shared/eval/scripts/build_run_eval_report.py tests/test_run_eval_freshness_gate.py` | pass | pass | pass |
| `content-os/.venv/bin/python -m pytest tests/test_run_eval_freshness_gate.py -q` | pass | `5 passed` | pass |
| `content-os/.venv/bin/python -m pytest tests/test_run_eval_freshness_gate.py tests/test_lineage_contract.py -q` | pass | `8 passed` | pass |
| WIG `build_run_eval_report.py` | command exits 0 | exits 0, `overallPass=False` | freshness pass |
| children `build_run_eval_report.py` | command exits 0 | exits 0, `overallPass=False` | freshness pass |

## Baseline Comparison

| Metric | Baseline | Current | Delta |
|---|---:|---:|---:|
| `inputFreshnessPass` | not implemented | `true` | + gate available |
| `staleArtifactCount` | not implemented | `0` | + stale diagnostics available |
| `Freshness` verdict | not implemented | passed | + verdict layer available |

## Validation Notes

WIG remaining non-scope verdicts:

```text
L0 passed=false
  artifactCoverageRate=0.9<1.0
  qualityEvalOverallPassRate=0.8333<1.0
L1 passed=true
L2 passed=false
  duplicateOpportunityRate=0.6667>0.30
  ownCoverageFalseOpportunityCount=1>0
warnings:
  reverseEvidenceAttachedRate=0.0<0.50
  undifferentiatedVariantCount=2
```

children_desk_mat remaining non-scope verdicts:

```text
L0 passed=false
  artifactCoverageRate=0.1<1.0
  qualityEvalOverallPassRate=0.0<1.0
L1 passed=false
  schemaConformanceRate=0.0<1.0
L2 passed=false
  validatedOpportunityCount=0<1
warnings:
  reverseEvidenceAttachedRate=0.0<0.50
```
