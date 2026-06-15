# Evaluation Report

## Tests

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_entryway_goal_70_action_audit.py -q
```

Result:

```text
3 passed in 0.02s
```

## Real Baseline Metrics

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

G70-0 的任务通过：审计器能够稳定识别当前链路距离目标的差距。

业务目标未通过：当前没有正式机会，且 3 张动作卡里只有 1 张具备足够动作专属原因分析。
