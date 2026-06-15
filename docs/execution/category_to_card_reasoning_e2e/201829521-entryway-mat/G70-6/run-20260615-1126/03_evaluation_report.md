# G70-6 Evaluation Report

## Tests

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_opportunity_l2_business_quality_eval.py \
  tests/test_run_eval_freshness_gate.py \
  tests/test_action_evaluation_skill_contract.py \
  tests/test_e2e_business_brief_direct_renderer.py \
  tests/test_entryway_goal_70_action_audit.py \
  -q
```

Result: `25 passed`.

## Builders And Validators

```bash
python3 skills/core/social-persona-segments/scripts/build_xhs_persona_relevance_cleanup.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/social-persona-segments/scripts/build_audience_persona_groups.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/build_emergent_lane_candidates.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/build_scene_candidate_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/reasoning/action-evaluation/scripts/build_action_evaluation.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_opportunity_insight_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/shared/eval/scripts/build_goal_70_action_audit.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --fixture-id entryway_mat_201829521
```

## L2 Report Metrics

- `overallPass=true`
- `inputFreshnessPass=true`
- `staleArtifactCount=0`
- `L0.passed=true`
- `L1.passed=true`
- `L2.passed=true`
- `L2.briefQuality.actionCardCount=3`
- `L2.briefQuality.allActionsHaveStatus=1.0`
- `L2.briefQuality.allActionsHaveExecBoundary=1.0`
- `L2.briefQuality.allActionsHaveDataRequirements=1.0`
- `L2.actionExecutability.actionSpecificityRate=1.0`
- `L2.actionExecutability.actionEvidenceOverlapRate=0.0`

## Goal Audit Metrics

- `status=passed`
- `formalOpportunityCount=2`
- `maxFormalOpportunityScore=100.0`
- `businessBriefVisibleOpportunityCount=2`
- `visibleActionCardCount=3`
- `visibleActionCardsWithSpecificCauseAnalysis=3`
- `oldCategoryTermLeakageCount=0`

