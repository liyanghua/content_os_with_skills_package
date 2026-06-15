# Evaluation Report

测试结果：

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_opportunity_standard_gate.py -q
..                                                                       [100%]
2 passed in 0.14s
```

真实产物 validator：

```text
python3 skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_standard_gate.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
ok: opportunity standard gate valid
```

指标：

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `allFiveFactorCoverageRate` | >= 0.90 | 1.0 | pass |
| `opportunityGateTraceCoverageRate` | >= 0.90 | 1.0 | pass |
| `proxyOnlyOpportunityViolationCount` | 0 | 0 | pass |
| `oldCategoryOpportunityLeakageCount` | 0 | 0 | pass |
| `opportunityCandidateCount` | diagnostic | 0 | data_needed |
| `dataNeededCount` | diagnostic | 10 | diagnostic |

结论：gate 机制通过，但真实 entryway-mat 当前没有可直接放行的机会候选；10 个场景均为 `data_needed`。
