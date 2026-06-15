# 04 Gap To Target

## Gap 1: children_desk_mat Artifact Coverage Below P0 Target

| Field | Value |
|---|---|
| Gap id | `gap-children-artifact-coverage` |
| Target | `artifactCoverageRate>=0.9` |
| Actual | `artifactCoverageRate=0.0909` |
| Blocking for P1? | No, if WIG remains the main complete-chain acceptance fixture |
| Blocking for TP-P0-4 full pass? | Yes |

The children_desk_mat artifact root currently contains:

```text
collection/collection_plan.json
collection/data_gap_report.json
collection/raw_data_manifest.json
eval/run_eval_report.json
eval/baseline_diff.json
task_brief.json
```

It does not contain the downstream artifacts required by the P0 coverage gate, such as evidence pack, lane matrix, opportunity optimizer outputs, score gate, execution blueprint, or action plan.

## Gap 2: WIG Overall Pass Still False

| Field | Value |
|---|---|
| Gap id | `gap-wig-overall-pass-non-p0` |
| P0 gate impact | Non-blocking |
| P1 impact | Visible but not blocking |

WIG passes the TP-P0-4 thresholds, but `overallPass=false` remains due stricter global L0/L2 checks:

- `artifactCoverageRate=0.9091<1.0`, although TP-P0-4 target is `>=0.9`.
- `qualityEvalOverallPassRate=0.8333<1.0`.
- `duplicateOpportunityRate=0.6667>0.30`.
- `ownCoverageFalseOpportunityCount=1>0`.

These are already aligned with P1/P2 optimization work and should not be solved inside TP-P0-4.

## Gap 3: `reverseCoverageConsistencyPass` Lives In Diff Report

| Field | Value |
|---|---|
| Gap id | `gap-reverse-consistency-location` |
| P0 impact | Non-blocking |
| Suggested fix | Optional evaluator ergonomics cleanup |

`reverseCoverageConsistencyPass` is emitted by `baseline_diff.json`, while `run_eval_report.json` currently exposes `reverseEvidenceCoverageRate` but not a top-level consistency boolean. TP-P0-4 can still verify consistency through the diff report, which matches the roadmap wording.
