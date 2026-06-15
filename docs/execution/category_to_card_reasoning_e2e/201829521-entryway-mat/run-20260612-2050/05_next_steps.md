# Next Steps

## 建议重跑

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

## 重跑后重点审核

```text
weekly_top_goods.requestParams.start_date/end_date
weekly_top_goods.recordCount
weekly_speed_goods.status
weekly_speed_goods.recordCount
industry_keywords_7d.recordCount
```

## 审核结论分支

- 如果周热销/周增速有数据：进入 E2E-3 前刷新 gap report。
- 如果仍为 0 但 `code=200`：记录为类目/日期真实空结果，并补一个 DataAPI 周分区口径验证任务。
- 如果失败：按错误码继续定位 runner 或接口参数。

