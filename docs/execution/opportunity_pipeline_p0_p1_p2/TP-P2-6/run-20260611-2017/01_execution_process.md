# Execution Process

1. Added failing tests for `actionExecutability` availability and missing-artifact behavior.
2. Added `ActionExecutabilityMetrics` to `skills/shared/eval/metrics_schema.py`.
3. Added `_collect_action_executability(root)` to `build_run_eval_report.py`.
4. Wired `actionExecutability` into `collect_l2()` and L2 verdict warnings/red flags.
5. Rebuilt g1 `eval/run_eval_report.json`.

Key implementation files:

- `skills/shared/eval/metrics_schema.py`
- `skills/shared/eval/scripts/build_run_eval_report.py`
- `tests/test_opportunity_l2_business_quality_eval.py`

