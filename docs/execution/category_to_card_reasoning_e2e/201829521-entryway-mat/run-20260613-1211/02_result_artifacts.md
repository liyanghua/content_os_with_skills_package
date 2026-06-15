# Result Artifacts

## 已生成

| Artifact | Status |
|---|---|
| `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md` | 已新增 `TP-E2E-2m-b` 任务定义 |
| `docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/run-20260613-1211/00_task_brief.md` | 已生成 |
| `docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/run-20260613-1211/01_execution_process.md` | 已生成 |
| `docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/run-20260613-1211/02_result_artifacts.md` | 已生成 |

## 已更新业务产物

用户手动执行 live probe 后，以下产物已更新：

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.md
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/raw/*.json
```

## 关键结果产物

| Artifact | Result |
|---|---|
| `shelf/probe/shelf_data_completeness_probe.json` | 新版 live probe；`failed=0`，新增 `parameter_error/api_error/skipped_missing_dependency` 分类 |
| `shelf/probe/shelf_data_completeness_probe.md` | 新版可读 matrix |
| `shelf/probe/raw/dataapi_shelf_goods_list_by_user_ids.json` | 仍返回 `Required parameters:userIdList Does not exist` |

旧版 probe 已被新版覆盖；旧基线摘要已记录在本执行包中。
