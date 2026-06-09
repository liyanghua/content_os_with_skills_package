# Shelf Visual Report

## Task Summary

- taskId: `shelf_liuhaipian_202604`
- category: `刘海片` / `50023285`
- interfaceCount: 8
- rawFileCount: 37
- cardCount: 146
- evidenceCandidateCount: 69

## Outputs

- `shelf/shelf_visual_cards.json`
- `shelf/shelf_visual_dashboard.html`

## Interface Groups

### 月热销商品

- interfaceName: `sky_tree.market.monthly_top_goods`
- endpoint: `/ind-api/data/ads_ind_trade_category_goods_m`
- rawFileCount: 1
- recordCount: 300
- cardCount: 20
- warnings: 0

  - `shelf/raw/monthly_top_goods.json`

### 月增速商品

- interfaceName: `sky_tree.market.monthly_speed_goods`
- endpoint: `/ind-api/data/ads_ind_sycm_speed_category_goods_m`
- rawFileCount: 1
- recordCount: 300
- cardCount: 20
- warnings: 0

  - `shelf/raw/monthly_speed_goods.json`

### 周热销商品

- interfaceName: `sky_tree.market.weekly_top_goods`
- endpoint: `/ind-api/data/ads_ind_trade_category_goods_w`
- rawFileCount: 1
- recordCount: 300
- cardCount: 20
- warnings: 0

  - `shelf/raw/weekly_top_goods.json`

### 周增速商品

- interfaceName: `sky_tree.market.weekly_speed_goods`
- endpoint: `/ind-api/data/ads_ind_category_speed_goods_w`
- rawFileCount: 1
- recordCount: 300
- cardCount: 20
- warnings: 0

  - `shelf/raw/weekly_speed_goods.json`

### 价格带概览

- interfaceName: `sky_tree.market.price_band_summary`
- endpoint: `/ind-api/data/ads_price_range_rank_m`
- rawFileCount: 1
- recordCount: 6
- cardCount: 6
- warnings: 0

  - `shelf/raw/price_band_summary.json`

### 价格带商品

- interfaceName: `sky_tree.market.price_band_goods`
- endpoint: `/ind-api/data/ads_goods_price_range_rank_m_cust_price`
- rawFileCount: 30
- recordCount: 1485
- cardCount: 20
- warnings: 0

  - `shelf/raw/price_band_goods_0_35_头顶.json`
  - `shelf/raw/price_band_goods_0_35_白发.json`
  - `shelf/raw/price_band_goods_0_35_真发.json`
  - `shelf/raw/price_band_goods_0_35_自然.json`
  - `shelf/raw/price_band_goods_0_35_轻薄.json`
  - `shelf/raw/price_band_goods_1140_inf_头顶.json`
  - `shelf/raw/price_band_goods_1140_inf_白发.json`
  - `shelf/raw/price_band_goods_1140_inf_真发.json`
  - ... plus 22 files

### 自有商品列表

- interfaceName: `sky_tree.self.goods_list`
- endpoint: `/self-api/data/goods/get_goods`
- rawFileCount: 1
- recordCount: 46
- cardCount: 20
- warnings: 0

  - `shelf/raw/own_goods.json`

### 自有商品多日指标

- interfaceName: `sky_tree.self.goods_metrics_nd`
- endpoint: `/self-api/data/goods/ads_fact_item_summary_nd`
- rawFileCount: 1
- recordCount: 140
- cardCount: 20
- warnings: 0

  - `shelf/raw/own_goods_metrics_nd.json`

## Guardrail

This report is a raw shelf result preview only. It does not include business judgment, recommendations, or normalized EvidencePack output.
