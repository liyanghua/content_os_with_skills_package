# TP-E2E-2m-c-live Task Brief：Dim Goods Seed Live Reprobe

## 目标

使用真实 DataAPI runtime 重跑 shelf completeness probe，验证 `TP-E2E-2m-c` 的两段链路：

```text
/data/dim_ind_goods_m -> goods_id seed
/agent/goods_id/ads_fact_item_summary_d -> 商品核心经营指标
```

本轮只做 live probe 验收，不生成机会卡、动作卡或评分。

## 输入

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json`
- `skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py`
- `content-os/.env` runtime secrets

## 目标指标

| 指标 | 目标 |
|---|---:|
| `ownGoodsSeedSource` | `dataapi.shelf.dim_ind_goods_m` |
| `dataapi.shelf.dim_ind_goods_m.status` | `available` |
| `dataapi.shelf.agent_goods_id_fact_item_summary_d.status` | `available` or explicit real DataAPI gap |
| `rawSecretLeakageCount` | 0 |

