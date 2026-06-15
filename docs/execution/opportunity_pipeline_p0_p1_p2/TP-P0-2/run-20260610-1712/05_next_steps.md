# 05 Next Steps

## Recommended Next Step

```text
manual_review
```

## Next Actions

| Action | Owner | Blocking | Notes |
|---|---|---|---|
| Review TP-P0-2 run package | User | yes | 用户审核通过后再进入 TP-P0-3 |
| Continue to TP-P0-3 reverseEvidenceCoverageRate canonical helper | Codex | no after review | 按 roadmap 顺序继续 |
| Keep WIG/children eval reports as current P0 diagnostics | Codex | no | TP-P0-4 再考虑 baseline promote |

## Dependency Decision

TP-P0-2 目标已达成，可以在用户审核后进入 TP-P0-3。

## Follow-up Verification

后续 TP-P0-3/TP-P0-4 仍需复查：

```bash
content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation \
  --fixture-id wig

content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/kids-desk-mat/opportunity_tasks/opp-20260528-001 \
  --fixture-id children_desk_mat
```

重点观察：

- `inputFreshnessPass` 是否持续为 `true`
- `reverseCoverageConsistencyPass` 是否在 TP-P0-3 后补齐
- P0 整体回归是否满足 TP-P0-4 阈值
