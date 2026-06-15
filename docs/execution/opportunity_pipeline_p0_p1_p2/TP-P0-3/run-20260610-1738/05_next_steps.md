# 05 Next Steps

## Recommended Next Step

```text
manual_review
```

## Next Actions

| Action | Owner | Blocking | Notes |
|---|---|---|---|
| Review TP-P0-3 run package | User | yes | 用户审核通过后再进入 TP-P0-4 |
| Decide whether to run TP-P0-4 | User/Codex | after review | TP-P0-4 是 P0 整体回归和 baseline 口径 |
| Keep reverse coverage helper as canonical source | Codex | no | 后续 optimizer/eval 不再各算一次 |

## Dependency Decision

TP-P0-3 已达成，可以在用户审核后进入 TP-P0-4。

## Follow-up Verification

TP-P0-4 前建议复查：

```bash
content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation \
  --fixture-id wig

content-os/.venv/bin/python skills/shared/eval/scripts/diff_against_baseline.py \
  --current-report projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json \
  --baseline-dir skills/shared/eval/golden_baselines/wig
```

重点观察：

- `inputFreshnessPass`
- `reverseCoverageConsistencyPass`
- `reverseEvidenceCoverageRate`
- P0 overall 是否需要 promote baseline 或记录非阻塞差距
