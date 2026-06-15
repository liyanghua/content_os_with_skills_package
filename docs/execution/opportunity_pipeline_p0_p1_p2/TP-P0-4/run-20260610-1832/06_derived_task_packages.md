# 06 Derived Task Packages

## TP-P0-4a: children_desk_mat Fixture Classification Or Full Chain Completion

| Field | Value |
|---|---|
| Priority | P0 optional, blocking only if children_desk_mat must be a full-chain fixture |
| Source | TP-P0-4 evaluation |
| Problem | children_desk_mat is currently a partial collection/eval sample but roadmap TP-P0-4 applies full-chain `artifactCoverageRate>=0.9` to both fixtures |
| Acceptance | Either complete downstream artifacts and reach `artifactCoverageRate>=0.9`, or update roadmap/eval policy to classify it as a collection-only regression sample |

## TP-P0-4b: Expose Reverse Consistency In Run Eval Report

| Field | Value |
|---|---|
| Priority | P1 cleanup |
| Source | TP-P0-4 evaluation ergonomics |
| Problem | `reverseCoverageConsistencyPass` is visible in `baseline_diff.json`, but not top-level in `run_eval_report.json` |
| Acceptance | `run_eval_report.json` includes a top-level or L2 diagnostics field that links to the diff consistency result when baseline comparison has been run |

## TP-P1-prep-1: WIG Task Brief Artifact Decision

| Field | Value |
|---|---|
| Priority | P1 optional |
| Source | WIG L0 artifact coverage |
| Problem | WIG misses `task_brief`, keeping `artifactCoverageRate` below `1.0` though above the TP-P0-4 threshold |
| Acceptance | Either generate a valid `task_brief` for WIG or explicitly document why WIG complete-chain threshold remains `>=0.9` instead of `1.0` |
