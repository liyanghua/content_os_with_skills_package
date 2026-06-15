# Result Artifacts

## 修改产物

| 路径 | 说明 |
|---|---|
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json` | DataAPI v2 计划改为上一完整周 |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_runtime.json` | legacy runtime 计划同步改为上一完整周，避免误用 |
| `tests/test_shelf_collection_runner_contract.py` | 新增入户地垫 DataAPI v2 plan 周口径合同测试 |

## Hash

| 文件 | sha256 |
|---|---|
| `shelf_collection_plan_dataapi_v2.json` | `cd1ec8cdb4d0fe07e3775566fa37e666708f17259e0db14e4d8e4b677441b85f` |
| `shelf_collection_plan_runtime.json` | `8a6d13ae7d3d1f9246a6a36683046fab1bcb7a4a671fd80fdedffeaac34fb01a` |
| `tests/test_shelf_collection_runner_contract.py` | `ea486e8e6977cfbafff43573c1608c43fb0113fec877dc0d8a039bf247d89fd8` |

## 当前计划口径

```text
weekStartDate = 2026-06-01
weekEndDate   = 2026-06-07
```

受影响 tool：

- `dataapi.growth.weekly_top_goods`
- `dataapi.growth.weekly_speed_goods`
- `dataapi.growth.industry_keywords_7d`

