# TP-E2E-2g Task Brief：weekly speed endpoint 失败诊断

## 目标

定位 `dataapi.growth.weekly_speed_goods` / `/data/ads_ind_sycm_category_speed_goods_w` 在上一完整周口径下失败的问题，并让 runner 在下一次重跑时保留足够诊断信息。

## 范围

- 读取当前 `raw_shelf_manifest.json` 的真实失败记录。
- 区分 `recordCount=0` 和接口失败。
- 增强 runner 对非 JSON 响应的错误上下文。
- 不修改 endpoint，不改成 fallback endpoint，不伪造 raw。

## 输入

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json`
- `DataAPI/智能体数仓完整接口文档_整理版.md`

## 输出

- runner 非 JSON 诊断增强。
- 当前 DataAPI gap report 刷新为本轮真实重跑结果。
- 下一轮 endpoint probe 建议。

