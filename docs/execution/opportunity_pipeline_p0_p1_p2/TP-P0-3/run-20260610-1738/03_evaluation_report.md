# 03 Evaluation Report

## Summary

本轮评估结论：`passed`。

TP-P0-3 的目标已经达成：WIG 真实 artifact root 中，run eval、optimizer metrics、vector matrix quality 三处 `reverseEvidenceCoverageRate` 都为 `1.0`，`reverseCoverageConsistencyPass=true`。同时 WIG freshness 仍为 true。

## Metric Results

| Metric | Target | Actual | Status | Notes |
|---|---:|---:|---|---|
| WIG `reverseCoverageConsistencyPass` | `true` | `true` | pass | diff report 与 run eval 均可读 |
| WIG `reverseEvidenceCoverageRate` diff | `0` | `0` | pass | run eval = optimizer = vector matrix = `1.0` |
| WIG `inputFreshnessPass` | `true` | `true` | pass | 重跑 business brief 后恢复 |
| children `reverseCoverageConsistencyPass` | `true` | `true` | pass | partial regression sample |

## Test Results

| Command | Expected | Actual | Status |
|---|---|---|---|
| `content-os/.venv/bin/python -m py_compile ...` | pass | pass | pass |
| `content-os/.venv/bin/python -m pytest tests/test_reverse_coverage_helper.py -q` | pass | `4 passed` | pass |
| `content-os/.venv/bin/python -m pytest tests/test_reverse_coverage_helper.py tests/test_opportunity_vector_optimizer.py -q` | pass | `12 passed` | pass |
| `content-os/.venv/bin/python -m pytest tests/test_reverse_coverage_helper.py tests/test_opportunity_vector_optimizer.py tests/test_run_eval_freshness_gate.py tests/test_lineage_contract.py -q` | pass | `20 passed` | pass |
| WIG optimizer rebuild | pass | pass | pass |
| WIG run eval | freshness + reverse consistency pass | pass | pass |
| WIG baseline diff | `reverseCoverageConsistencyPass=true` | true | pass |

## Baseline Comparison

| Metric | Baseline | Current | Delta |
|---|---:|---:|---:|
| `opportunityCountDelta` | `1.0` | `1.0` | `0.0` |
| `duplicateRateDelta` | `0.6667` | `0.6667` | `0.0` |
| `validatedRateDelta` | `1.0` | `1.0` | `0.0` |
| `reverseCoverageConsistencyPass` | not available | `true` | + observability |

## Validation Notes

WIG real artifact root:

```text
Freshness passed = true
reverseEvidenceCoverageRate = 1.0
reverseEvidenceShouldHaveCount = 3
reverseEvidenceAttachedCount = 3
reverseEvidenceMissingCount = 0
reverseCoverageConsistencyPass = true
overallPass = false
```

Remaining non-scope WIG red flags:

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

children_desk_mat is a partial regression sample. It validates the evaluator does not crash and reports consistency, but it is not the business quality acceptance target.
