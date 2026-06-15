# 02 Result Artifacts

## Changed Artifacts

| Artifact | Status | Notes |
|---|---|---|
| `collection/raw_data_manifest.json` | updated | now records `blocked_invalid_endpoint_family` |
| `collection/data_gap_report.md` | updated | explains DataAPI v2 endpoint family |
| `shelf/raw_shelf_manifest.json` | updated | no longer treats legacy endpoint attempt as valid |
| `shelf/shelf_collection_plan.json` | updated | points to DataAPI v2 endpoint plan |
| `shelf/shelf_collection_plan_dataapi_v2.json` | added | corrected endpoint plan |

## Correct Shelf Endpoints

| Target | Endpoint |
|---|---|
| 月热销商品 | `/data/ads_ind_trade_category_goods_m` |
| 月增速商品 | `/data/ads_ind_sycm_speed_category_goods_m` |
| 周热销商品 | `/data/ads_ind_trade_category_goods_w` |
| 周增速商品 | `/data/ads_ind_sycm_category_speed_goods_w` |
| 价格带概览 | `/data/ads_price_range_rank_m` |
| 价格带商品 | `/data/ads_goods_price_range_rank_m_cust_price` |
| 近 7 天行业关键词 | `/data/ads_industry_keywords_7d` |
| 租户类目树 | `/data/goods/dim_ea_tb_cate` |

## Category Tree Path

```text
居家布艺 / 地垫(新) / 入户地垫
```

## Hashes

| Artifact | SHA-256 |
|---|---|
| `collection/raw_data_manifest.json` | `0d569de80cb6ec046ab0a41fb102ee806f4b9dad5c216a34df973ed8d77512d8` |
| `collection/data_gap_report.md` | `f852fe655b34b374b98e89d705ac9ad6ed70eca7ef2453122f4b79a308ed0c68` |
| `shelf/raw_shelf_manifest.json` | `12b1a11b2e115f7854784ac7e4cb0fdf804c8d31379bf3384e0681fd67268248` |
| `shelf/shelf_collection_plan.json` | `015a1b3a01719b8c2395ab39ab1f2c44ca99f84312d440880ec7ab7ccfc898d3` |
| `shelf/shelf_collection_plan_dataapi_v2.json` | `d924cac98dadb99384c5f051427755ce6a42298c5408f70922b16842c1d94f01` |
