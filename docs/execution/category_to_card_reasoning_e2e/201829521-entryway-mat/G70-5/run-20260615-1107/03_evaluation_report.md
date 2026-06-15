# G70-5 Evaluation Report

## Tests

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_action_evaluation_skill_contract.py \
  tests/test_e2e_business_brief_direct_renderer.py \
  tests/test_entryway_goal_70_action_audit.py \
  tests/test_tp_p2_5_business_brief_action_readiness.py \
  -q
```

Result: `14 passed`.

## Validators And Builders

```bash
python3 skills/reasoning/action-evaluation/scripts/build_action_evaluation.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/reasoning/action-evaluation/scripts/validate_action_evaluation.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_opportunity_insight_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/validate_opportunity_insight_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/validate_e2e_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/shared/eval/scripts/build_goal_70_action_audit.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --fixture-id entryway_mat_201829521
```

Results:

- action evaluation validator: pass
- opportunity insight validator: pass
- e2e business brief validator: pass
- goal audit: `passed`
- L2 run eval: `overallPass=false`

## Goal Audit Metrics

| Metric | Actual | Target | Status |
| --- | ---: | --- | --- |
| `formalOpportunityCount` | 10 | `>= 1` | passed |
| `maxFormalOpportunityScore` | 100.0 | `> 70` | passed |
| `businessBriefVisibleOpportunityCount` | 10 | `>= 1` | passed |
| `visibleActionCardCount` | 3 | `>= 3` | passed |
| `visibleActionCardsWithSpecificCauseAnalysis` | 3 | `>= 3` | passed |
| `actionSpecificityRate` | 1.0 | `>= 0.85` | passed |
| `actionEvidenceOverlapRate` | 0.0 | `<= 0.10` | passed |
| `targetObjectSpecificityRate` | 1.0 | `== 1.0` | passed |
| `validationMetricCoverageRate` | 1.0 | `== 1.0` | passed |
| `oldCategoryOpportunityLeakageCount` | 0 | `== 0` | passed |
| `oldCategoryTermLeakageCount` | 0 | `== 0` | passed |

## Action Quality Metrics

- `actionReadyOpportunityRate=1.0`
- `actionSpecificityRate=1.0`
- `actionEvidenceOverlapRate=0.0`
- `targetObjectSpecificityRate=1.0`
- `validationMetricCoverageRate=1.0`
- `standaloneActionLeakageCount=0`

