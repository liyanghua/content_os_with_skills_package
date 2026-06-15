# 02 Result Artifacts

## Summary

本轮新增 freshness gate 代码、测试，并重新生成两个 fixture 的 `eval/run_eval_report.json`。大型 JSON 不复制进执行文档包，只记录路径、hash、生成时间和关键字段。

## Code Artifacts

| Path | Change type | Notes |
|---|---|---|
| `skills/shared/eval/metrics_schema.py` | modified | `RunEvalReport` 增加 freshness 字段 |
| `skills/shared/eval/scripts/build_run_eval_report.py` | modified | 新增 `_compute_input_freshness(root)` 和 `Freshness` verdict |
| `tests/test_run_eval_freshness_gate.py` | added | focused contract tests |

## Data / Report Artifacts

| Path | Artifact type | Generated at | Hash | Notes |
|---|---|---|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json` | eval report | `2026-06-10T17:23:00+0800` | `8be15fc6feb3c24da2d37d6779b466850c11c2633c9e097bc200b8a8da9a5904` | `inputFreshnessPass=true` |
| `projects/kids-desk-mat/opportunity_tasks/opp-20260528-001/eval/run_eval_report.json` | eval report | `2026-06-10T17:22:59+0800` | `7884a3870bc215f23b577a35a9fbf9aeeda91d37d2bc6687875f6466415b4e97` | `inputFreshnessPass=true` |

## Key Output Snapshot

记录关键 JSON 字段、指标摘要或报告链接。

```text
WIG:
  inputFreshnessPass = true
  staleArtifactCount = 0
  staleArtifacts = []
  freshnessVerdict = {"layer":"Freshness","passed":true,"redFlags":[],"warnings":[]}
  overallPass = false

children_desk_mat:
  inputFreshnessPass = true
  staleArtifactCount = 0
  staleArtifacts = []
  freshnessVerdict = {"layer":"Freshness","passed":true,"redFlags":[],"warnings":[]}
  overallPass = false
```

## Artifact Integrity Notes

- 只记录 eval JSON 路径和 sha256，不复制报告全文。
- `overallPass=false` 已保留在报告中，用于表达非本 TP 的 L0/L1/L2 旧问题。
- 代码文件 hash：
  - `skills/shared/eval/metrics_schema.py`: `24ee2e57170c9d0ca7f7aee69d3ab08304fa764339dad066ceb8685258688aa3`
  - `skills/shared/eval/scripts/build_run_eval_report.py`: `3b7bf537de296054c104eb4b4e4777b770481e147ebf92267fa6461c4ecb7f35`
  - `tests/test_run_eval_freshness_gate.py`: `4b837a8f0b51c48be62fda75899105e5271f868c199f0a4e4fb0d70bd77ddaaf`
