# 00 Task Brief

## Task

`TP-P0-4`: P0 overall regression.

## Roadmap Reference

`docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P0-4`

## Goal

Run the P0 regression gates on both configured artifact roots:

- WIG: `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation`
- children_desk_mat: `projects/kids-desk-mat/opportunity_tasks/opp-20260528-001`

Compare each current report against its golden baseline, then promote only the baseline that satisfies the P0 gate.

## Inputs

- TP-P0-1 lineage outputs.
- TP-P0-2 freshness gate outputs.
- TP-P0-3 canonical reverse coverage outputs.
- Existing golden baselines under `skills/shared/eval/golden_baselines/`.

## Expected Outputs

- Refreshed `eval/run_eval_report.json` for both artifact roots.
- Refreshed `eval/baseline_diff.json` for both artifact roots.
- Updated WIG golden baseline metadata and metrics if P0 thresholds pass.
- Execution package under `docs/execution/opportunity_pipeline_p0_p1_p2/TP-P0-4/run-20260610-1832/`.

## Target Metrics

| Fixture | Metric | Target |
|---|---|---|
| WIG | `L0.artifactCoverageRate` | `>= 0.9` |
| WIG | `inputFreshnessPass` | `true` |
| WIG | `reverseCoverageConsistencyPass` | `true` |
| children_desk_mat | `L0.artifactCoverageRate` | `>= 0.9` |
| children_desk_mat | `inputFreshnessPass` | `true` |
| children_desk_mat | `reverseCoverageConsistencyPass` | `true` |

## Scope

This run only validates and promotes P0 baseline state. It does not modify evaluator code or fill missing business artifacts.

## Status Decision Rule

- `passed`: both WIG and children_desk_mat meet all P0 gates and required baselines are promoted.
- `partial_pass`: WIG main chain meets P0 gates, but children_desk_mat remains a partial regression sample or another non-blocking fixture gap exists.
- `blocked`: WIG P0 gate fails or baseline comparison cannot run.
