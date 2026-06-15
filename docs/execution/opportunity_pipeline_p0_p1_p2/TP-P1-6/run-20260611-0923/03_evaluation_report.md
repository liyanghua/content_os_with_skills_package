# TP-P1-6 Evaluation Report

## Target Metric

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `validatedOpportunityWithCandidateRate` | `1.0` | `1.0` | passed |

## WIG Current Metrics

| Metric | Value |
|---|---:|
| `validatedOpportunityCount` | `5` |
| `candidateOpportunityCount` | `1` |
| `duplicateVariantCount` | `2` |
| `validatedOpportunityWithCandidateRate` | `1.0` |
| `distinctOpportunityRate` | `1.0` |
| `qualifiedOpportunityRate` | `0.625` |
| `legacyCardDerivedCandidateRate` | `0.375` |
| `ownCoverageFalseOpportunityCount` | `1` |

## Verification Commands

```bash
content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py::test_tp_p1_6_validated_opportunities_have_verifiable_action_candidates -q
content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py::test_tp_p1_6_action_intents_are_bucket_specific -q
content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py tests/test_opportunity_l2_business_quality_eval.py tests/test_insight_findings.py tests/test_normalized_fact_matrix.py -q
content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
```

## Verification Results

- `tests/test_opportunity_vector_optimizer.py::test_tp_p1_6_validated_opportunities_have_verifiable_action_candidates`: passed.
- `tests/test_opportunity_vector_optimizer.py::test_tp_p1_6_action_intents_are_bucket_specific`: passed.
- Combined regression: `19 passed`.
- Optimizer validator: passed.
- Skill manifest check: `42 manifests validated`.
- Hermes loader: passed, `drift=0`.
- OpenClaw loader: passed, `drift=0`.

## Run Eval

`eval/run_eval_report.json` was regenerated, but `overallPass=false`.

Reasons:

- `inputFreshnessPass=false` because `business_brief.json` is stale relative to the rebuilt optimizer artifacts.
- L0 `artifactCoverageRate=0.9091` because `task_brief` is absent in this artifact root.
- L0 `qualityEvalOverallPassRate=0.8333` because current legacy `opportunity_action_plan` quality eval fails.
- L2 red flag remains: `ownCoverageFalseOpportunityCount=1`.

These gaps are outside TP-P1-6 scope and are recorded in `04_gap_to_target.md`.
