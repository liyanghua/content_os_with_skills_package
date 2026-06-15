# 02 Result Artifacts

## Generated Evaluation Artifacts

| Artifact | SHA-256 | Notes |
|---|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json` | `2a71601d2ca01b034b642b810202a8ec2c2af71f19f0cde895a77f669e74805d` | refreshed WIG run eval |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/baseline_diff.json` | `e48377adcb871ba40e2f9cde56bdbaba44a90ade899562a0d9a2274ca76d5176` | WIG diff against golden baseline |
| `projects/kids-desk-mat/opportunity_tasks/opp-20260528-001/eval/run_eval_report.json` | `3a0b29a8bc9622585e4296ee3d91e7d264e4014d25faadc1496bbbaef24dea18` | refreshed children_desk_mat run eval |
| `projects/kids-desk-mat/opportunity_tasks/opp-20260528-001/eval/baseline_diff.json` | `e039cec303a6d5ad3fb3d446ec79b6bb05c3ceb977628d528cbb92c8b104d89b` | children_desk_mat diff against existing partial baseline |

## Promoted Golden Baseline Artifacts

Only WIG was promoted in this run.

| Artifact | SHA-256 | Notes |
|---|---|---|
| `skills/shared/eval/golden_baselines/wig/metadata.json` | `fc0a5b55b41bb6ec2f273e72581a9a1b553e67044f6e16f10b1b77fbd846047b` | promoted at `2026-06-10T10:32:31+00:00`, reviewer `Codex` |
| `skills/shared/eval/golden_baselines/wig/L0_metrics.json` | `ea469e5a93db11ccd8287b57b95733afd12db4d14d39fe9e9f4e329f88c06903` | `artifactCoverageRate=0.9091` |
| `skills/shared/eval/golden_baselines/wig/L1_metrics.json` | `18ece76fe28b5514af1527f1dad375b74c354d57cd3706fb1e30cc5a9fb359aa` | schema layer baseline |
| `skills/shared/eval/golden_baselines/wig/L2_metrics.json` | `5e3e861cb51bc39870fc9ee86280ec247df5b91b89ea9eb6eb750c0da2ffcfba` | business quality layer baseline |

## Baseline Metadata

WIG:

```text
promotedAt: 2026-06-10T10:32:31+00:00
reviewer: Codex
reason: P0 freshness landed
sourceReport: projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json
```

children_desk_mat baseline metadata was intentionally unchanged:

```text
promotedAt: 2026-06-09T05:13:25+00:00
reviewer: agent
reason: initial measurable baseline from partial children desk mat artifactRoot; incomplete pipeline retained as current state
```
