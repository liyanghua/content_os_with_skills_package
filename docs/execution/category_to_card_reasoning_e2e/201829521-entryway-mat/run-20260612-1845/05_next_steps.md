# 05 Next Steps

## Recommended Rerun

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

## Review Points

- `weekly_speed_goods.status` 是否从 failed 变为 success/empty success。
- `price_band_goods.status` 是否从 partial 变为 success。
- `price_band_goods.fileBreakdown` 是否覆盖所有价格带 × 关键词组合。
