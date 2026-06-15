# Next Steps

## 推荐下一步

执行 live reprobe，建议拆成：

```text
TP-E2E-2m-b：DataAPI Calibrated Live Reprobe
```

目标：

- 用本轮校准后的 runner 重跑 `shelf_data_completeness_probe`。
- 对比旧 probe 中这些问题是否改善：
  - `agent_dim_goods_shop_basic_all`
  - `mature_plan_agg_nd`
  - `goods_fact_item_summary_d`
  - `goods_task_cm/cw`
  - visual/review/question endpoints
- 确认 `parameter_error/api_error/empty_data/skipped_missing_dependency` 的分布是否可信。

建议命令：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

## 进入后续任务的条件

- 如果 live reprobe 能解析出 own goods seed：进入 `TP-E2E-2o：Own Goods Operation Runner`。
- 如果 competitor endpoints 稳定可用：进入 `TP-E2E-2n：Competitor Benchmark Runner`。
- 如果 action-phase proof endpoints 仍 `api_error`：先形成接口方确认清单，不直接进入动作卡 proof runner。

