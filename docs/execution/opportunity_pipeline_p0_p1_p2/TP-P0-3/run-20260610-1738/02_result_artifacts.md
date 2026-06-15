# 02 Result Artifacts

## Summary

本轮新增 shared reverse coverage helper，并更新 WIG 真实链路产物。大型 JSON/HTML 不复制进执行包，只记录路径、hash、生成时间和关键字段。

## Code Artifacts

| Path | Change type | Notes |
|---|---|---|
| `skills/shared/eval/reverse_coverage.py` | added | canonical helper |
| `skills/shared/eval/metrics_schema.py` | modified | 增 reverse coverage fields |
| `skills/shared/eval/scripts/build_run_eval_report.py` | modified | eval 消费 helper 并做 consistency check |
| `skills/shared/eval/scripts/diff_against_baseline.py` | modified | diff 输出 `reverseCoverageConsistencyPass` |
| `skills/shared/contracts/opportunity_optimization_result.py` | modified | contract 补 reverse metrics |
| `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | modified | optimizer 共用 helper |
| `tests/test_reverse_coverage_helper.py` | added | helper/eval/diff contract tests |

## Data / Report Artifacts

| Path | Artifact type | Generated at | Hash | Notes |
|---|---|---|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_vector_matrix.json` | optimizer artifact | `2026-06-10T18:09:50+0800` | `307055060963f9fccccc9bdc6a6ad4a909bd2f22452da96ae103a87cd012cee2` | `reverseEvidenceCoverageRate=1.0` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_optimization_result.json` | optimizer artifact | `2026-06-10T18:09:50+0800` | `9baa095e5569b2b71bde39a72a5e947b0ca2e982d3a75cdd2a9cdd83823ced6f` | `reverseCoverageConsistencyPass=true` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evaluation/opportunity_quality_report.json` | optimizer quality report | `2026-06-10T18:09:50+0800` | `cc6aef78b9090cc1d52060788e67ef47ca4d7622021ec27d111a18a9f7d4204c` | current section 写入 reverse coverage |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json` | eval report | `2026-06-10T18:17:27+0800` | `b4a7c70c469ead8b9bf8f6eda247763b229bc13567c74588e72949f01da688e7` | freshness pass, reverse consistency pass |
| `projects/kids-desk-mat/opportunity_tasks/opp-20260528-001/eval/run_eval_report.json` | eval report | `2026-06-10T18:17:26+0800` | `764eec288a080f5cfebf44262db8bf5f9c77febcadf4add90982eda801896312` | regression sample |

## Key Output Snapshot

```text
WIG real artifact root:
  inputFreshnessPass = true
  staleArtifactCount = 0
  reverseEvidenceCoverageRate = 1.0
  reverseEvidenceAttachedRate = 1.0
  reverseEvidenceShouldHaveCount = 3
  reverseEvidenceAttachedCount = 3
  reverseEvidenceMissingCount = 0
  reverseCoverageConsistencyPass = true

children_desk_mat regression sample:
  inputFreshnessPass = true
  staleArtifactCount = 0
  reverseEvidenceCoverageRate = 0.0
  reverseEvidenceShouldHaveCount = 0
  reverseCoverageConsistencyPass = true
```

## Artifact Integrity Notes

- WIG `business_brief.json/md/html` was rebuilt only to refresh lineage after optimizer artifacts changed.
- `overallPass=false` remains in both eval reports due non-scope L0/L1/L2 issues.
- Code hashes:
  - `skills/shared/eval/reverse_coverage.py`: `0245a171d8d9d35401d897382876e9f51bdc2adeffd71c8792aa4721ca04fe01`
  - `skills/shared/eval/metrics_schema.py`: `e57b8dc914d15f198e5a20fcb0667d3abb79fd855f546303ddd12befbe944016`
  - `skills/shared/eval/scripts/build_run_eval_report.py`: `90d51ab17fe61ee396806369895d6e37535b79a2b6a4a1a0ca7db9e1eb90009e`
  - `skills/shared/eval/scripts/diff_against_baseline.py`: `ee24490ac4ffa28940066d951d2af30166d311a47e51d5d62ef725d7cc8a22bf`
  - `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py`: `fb16518a3f780ee5fe2bf36207d95d22e235afe86c3a15101fcbccf50b7fa514`
  - `tests/test_reverse_coverage_helper.py`: `f0e2247f8c22acb0bfbba37dd19b4552361ebb3851b551c0d0dfed8b778f56ac`
