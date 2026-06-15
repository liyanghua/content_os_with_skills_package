# Evaluation Report

测试结果：

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_opportunity_insight_report.py -q
.                                                                        [100%]
1 passed in 0.09s
```

真实产物 validator：

```text
python3 skills/core/opportunity-reasoning-report/scripts/validate_opportunity_insight_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
ok: opportunity insight report valid
```

指标：

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `formalOpportunityCount` | diagnostic | 0 | diagnostic |
| `dataNeededOpportunityCount` | diagnostic | 10 | diagnostic |
| `lowestVisibleScore` | 36 | 36 | pass |
| `oldCategoryTermLeakageCount` | 0 | 0 | pass |
| `proxyOnlyOpportunityViolationCount` | 0 | 0 | pass |

结论：机会洞察报告可解释当前机会为空和 36 分低分原因。
