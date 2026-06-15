# Evaluation Report

## Test Commands

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_opportunity_standard_gate.py \
  tests/test_opportunity_insight_report.py \
  tests/test_e2e_business_brief_direct_renderer.py \
  tests/test_entryway_goal_70_action_audit.py \
  -q
```

Result:

```text
8 passed in 0.31s
```

## Validators

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_standard_gate.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/validate_opportunity_insight_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/validate_e2e_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Result:

```text
ok: opportunity standard gate valid
ok: opportunity insight report valid
ok: e2e business brief valid
```

## Goal Audit

| Metric | Target | Actual | Status |
| --- | --- | ---: | --- |
| `formalOpportunityCount` | `>= 1` | `0` | failed |
| `maxFormalOpportunityScore` | `> 70` | `0` | failed |
| `businessBriefVisibleOpportunityCount` | `>= 1` | `0` | failed |
| `visibleActionCardCount` | `>= 3` | `3` | passed |
| `visibleActionCardsWithSpecificCauseAnalysis` | `>= 3` | `1` | failed |
| `actionSpecificityRate` | `>= 0.85` | `0.3333` | failed |
| `actionEvidenceOverlapRate` | `<= 0.10` | `0.6667` | failed |
| `targetObjectSpecificityRate` | `== 1.0` | `1.0` | passed |
| `validationMetricCoverageRate` | `== 1.0` | `1.0` | passed |
| `oldCategoryOpportunityLeakageCount` | `== 0` | `0` | passed |
| `oldCategoryTermLeakageCount` | `== 0` | `0` | passed |

## Interpretation

G70-1 通过：score/status 口径已统一，`data_needed` 不再被 `fiveFactorPassScore` 高分误展示。

G70 总目标仍未通过：正式机会仍为 0，动作专属依据仍不足。
