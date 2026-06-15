# 01 Execution Process

## Summary

This run refreshed the two configured P0 evaluation reports, generated baseline diffs, and promoted the WIG golden baseline because it met the P0 thresholds.

The children_desk_mat artifact root was evaluated but not promoted. Its current artifact root contains only collection and eval files, so `artifactCoverageRate=0.0909`, below the roadmap threshold of `>= 0.9`.

## Commands

Refresh WIG run evaluation:

```bash
content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation \
  --fixture-id wig
```

Refresh children_desk_mat run evaluation:

```bash
content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/kids-desk-mat/opportunity_tasks/opp-20260528-001 \
  --fixture-id children_desk_mat
```

Generate WIG baseline diff:

```bash
content-os/.venv/bin/python skills/shared/eval/scripts/diff_against_baseline.py \
  --current-report projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json \
  --baseline-dir skills/shared/eval/golden_baselines/wig \
  --out projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/baseline_diff.json
```

Generate children_desk_mat baseline diff:

```bash
content-os/.venv/bin/python skills/shared/eval/scripts/diff_against_baseline.py \
  --current-report projects/kids-desk-mat/opportunity_tasks/opp-20260528-001/eval/run_eval_report.json \
  --baseline-dir skills/shared/eval/golden_baselines/children_desk_mat \
  --out projects/kids-desk-mat/opportunity_tasks/opp-20260528-001/eval/baseline_diff.json
```

Promote WIG baseline:

```bash
content-os/.venv/bin/python skills/shared/eval/scripts/promote_baseline.py \
  --report projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json \
  --reason "P0 freshness landed" \
  --reviewer Codex
```

## Decisions

WIG was promoted because it met the P0 acceptance gate:

- `artifactCoverageRate=0.9091`, above the `>=0.9` target.
- `inputFreshnessPass=true`.
- `reverseCoverageConsistencyPass=true` in baseline diff.
- No baseline regressions were reported.

children_desk_mat was not promoted in this run:

- It has `inputFreshnessPass=true`.
- It has `reverseCoverageConsistencyPass=true` in baseline diff.
- It fails `artifactCoverageRate>=0.9` with `artifactCoverageRate=0.0909`.
- The artifact root currently contains only collection and eval files, so promoting it would turn an incomplete chain into a new accepted baseline.

## Files Changed By This Run

- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json`
- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/baseline_diff.json`
- `projects/kids-desk-mat/opportunity_tasks/opp-20260528-001/eval/run_eval_report.json`
- `projects/kids-desk-mat/opportunity_tasks/opp-20260528-001/eval/baseline_diff.json`
- `skills/shared/eval/golden_baselines/wig/L0_metrics.json`
- `skills/shared/eval/golden_baselines/wig/L1_metrics.json`
- `skills/shared/eval/golden_baselines/wig/L2_metrics.json`
- `skills/shared/eval/golden_baselines/wig/artifacts_digest.json`
- `skills/shared/eval/golden_baselines/wig/metadata.json`

## Notes

`promote_baseline.py` is an explicit copy-and-audit tool. It does not decide whether a baseline is good. The acceptance decision is made in this execution package.
