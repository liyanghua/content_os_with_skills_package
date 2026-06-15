# Evaluation Report

## 测试

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_collection_runner_contract.py::test_entryway_mat_dataapi_plan_uses_latest_completed_week -q
```

结果：

```text
1 passed
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_collection_runner_contract.py -q
```

结果：

```text
9 passed
```

JSON 校验：

```bash
content-os/.venv/bin/python -m json.tool \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json

content-os/.venv/bin/python -m json.tool \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_runtime.json
```

结果：通过。

## 指标

| 指标 | 目标 | 实际 | 状态 |
|---|---:|---:|---|
| `latestCompletedWeekPlanRate` | 1.0 | 1.0 | pass |
| `weeklyToolDateRangeCoverageRate` | 1.0 | 1.0 | pass |
| `liveWeeklyDataRerunStatus` | success | not_run | pending |

