# Evaluation Report

测试结果：

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_runtime_card_artifacts.py -q
.                                                                        [100%]
1 passed in 0.08s
```

真实产物 validator：

```text
python3 skills/core/opportunity-reasoning-canvas/scripts/validate_runtime_card_artifacts.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
ok: runtime card artifacts valid
```

指标：

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `cardTraceCoverageRate` | >= 0.95 | 1.0 | pass |
| `rawTraceCoverageRate` | >= 0.90 | 0.8113 | partial |
| `wikiRuleCoverageRate` | >= 0.90 | 1.0 | pass |
| `unsupportedClaimCount` | 0 | 0 | pass |
| `proxyMisuseViolationCount` | 0 | 0 | pass |
| `forbiddenEdgeCount` | 0 | 0 | pass |
| `knowhowAsEvidenceViolationCount` | 0 | 0 | pass |
| `categoryRuleLeakageCount` | 0 | 0 | pass |

结论：E2E-4 结构可用，但 raw trace 覆盖未达 0.90，状态为 `partial_pass`。
