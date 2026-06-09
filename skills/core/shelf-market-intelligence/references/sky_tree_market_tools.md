# Sky Tree Market Tools

Source specification:

```text
/Users/yichen/Desktop/OntologyBrain/content_os/content-os/docs/clients_policy/天空树-市场洞察接口.md
```

## Identity Parameters

These values identify the enterprise data scope.

```text
tenantId: enterprise tenant id (query param)
userId: fixed user id for the tenant (query param)
```

They are treated as tool configuration, not as user-facing analysis variables.
They are placed as URL query parameters, NOT in the JSON request body.

```text
Base URL: https://ds-proxy.zw-ai.com
Auth pattern: POST {base_url}/{endpoint}?tenantId={tenantId}&userId={userId}
Content-Type: application/json
Body: tool-specific params only
```

## Dynamic Parameters

```text
cid / categoryId
category_id
start_date
end_date
business_date
pageNum
pageSize
keywords
min_price
max_price
is_top300
goods_id_list
```

## Tool Catalog

| Tool | Endpoint | Purpose | Core params (body) | Auth params (query) | Raw output |
| --- | --- | --- | --- | --- | --- |
| `sky_tree.market.monthly_top_goods` | `/ind-api/data/ads_ind_trade_category_goods_m` | Monthly category top goods by transaction volume/revenue | `cid`, `start_date`, `end_date`, `pageNum`, `pageSize` | `tenantId`, `userId` | `shelf/raw/monthly_top_goods.json` |
| `sky_tree.market.monthly_speed_goods` | `/ind-api/data/ads_ind_sycm_speed_category_goods_m` | Monthly category fast-growing goods | `cid`, `start_date`, `end_date`, `pageNum`, `pageSize` | `tenantId`, `userId` | `shelf/raw/monthly_speed_goods.json` |
| `sky_tree.market.weekly_top_goods` | `/ind-api/data/ads_ind_trade_category_goods_w` | Weekly category top goods | `cid`, `start_date`, `end_date`, `pageNum`, `pageSize` | `tenantId`, `userId` | `shelf/raw/weekly_top_goods.json` |
| `sky_tree.market.weekly_speed_goods` | `/ind-api/data/ads_ind_category_speed_goods_w` | Weekly category fast-growing goods | `cid`, `start_date`, `end_date`, `pageNum`, `pageSize` | `tenantId`, `userId` | `shelf/raw/weekly_speed_goods.json` |
| `sky_tree.market.price_band_summary` | `/ind-api/data/ads_price_range_rank_m` | Monthly price band revenue distribution | `cid`, `business_date`, `is_top300`, `keywords` | `tenantId`, `userId` | `shelf/raw/price_band_summary.json` |
| `sky_tree.market.price_band_goods` | `/ind-api/data/ads_goods_price_range_rank_m_cust_price` | Goods under a price band and optional keyword | `cid`, `business_date`, `min_price`, `max_price`, `keywords`, `is_top300`, `pageNum`, `pageSize` | `tenantId`, `userId` | `shelf/raw/price_band_goods_*.json` |
| `sky_tree.market.industry_keywords_7d` | `/ind-api/data/ads_industry_keywords_7d` | Near-7-day category keyword search and transaction proxy signals | `category_id`, `start_date`, `end_date`, `pageNum`, `pageSize` | `tenantId`, `userId` | `shelf/raw/industry_keywords_7d.json` |
| `sky_tree.self.goods_list` | `/self-api/data/goods/get_goods` | Own goods list for tenant shops/categories | `c_id`, `shop_id`, `sortColumn`, `user_id_list`, `start_date`, `end_date`, `pageNum`, `pageSize` | `tenantId`, `userId` | `shelf/raw/own_goods.json` |
| `sky_tree.self.goods_metrics_nd` | `/self-api/data/goods/ads_fact_item_summary_nd` | Own goods recent n-day metrics | `start_date`, `end_date`, `goods_id_list` | `tenantId`, `userId` | `shelf/raw/own_goods_metrics_nd.json` |

## Common Raw Record Fields

Competitor goods:

```text
goods_id
goods_name
goods_img
goods_url
shop_name
shop_url
brand_name
category_name
cid
rank
last_month_rank / last_week_rank
unit_price
sales_revenue
num_total
sales_ratio
gmsi
speed_type
goods_keywords
selling_point
first_sale_date
num_payers_interval / pay_buyers
num_visitors_interval / visitors
```

Price bands:

```text
cid
category_name
business_date
min_price
max_price
sales_revenue
```

Near-7-day industry keywords:

```text
keywords
category_id
category_name
biz_date
data_source
search_popularity_range
search_popularity_start
search_popularity_end
search_popularity_mom
search_popularity_yoy
click_rate
click_rate_mom
click_rate_yoy
pay_buyers_range
pay_buyers_start
pay_buyers_end
pay_buyers_mom
pay_buyers_yoy
pay_rate_range
pay_rate_start
pay_rate_end
pay_rate_mom
pay_rate_yoy
demand_supply_ratio
demand_supply_ratio_mom
demand_supply_ratio_yoy
tmall_click_share
tmall_click_share_mom
tmall_click_share_yoy
```

Own goods:

```text
goods_id / i_id
name
pic
shop_id
shop_name
cid / c_id
three_level
new_old_flag
product_level_2
created
pull_off_time
diagnosis_grade
diagnosis_content
```

Own goods metrics:

```text
goods_id
statist_date
visitors
search_visitors
goods_view_num
real_amount
real_qty
real_buyers
real_perprice
pay_percent
actual_conversion
uv_value
real_uv_value
refund_amount
refund_percent
avg_stay_time
search_click_rate
```

## Tool Output Manifest Rules

Every tool execution must record:

```text
toolName
endpoint
tenantId
userId
categoryId
requestParams
period
rawResponsePath
recordCount
status
warnings
```

## Guardrails

- Preserve raw API response separately from derived snapshots.
- Do not infer final user demand from shelf data alone.
- Treat `industry_keywords_7d` as search/transaction proxy evidence for trend and content potential; do not use it as verified demand evidence.
- Do not generate opportunity cards or scores.
- Mark missing endpoint response, empty result, parameter mismatch, and partial pagination as data gaps.
- Treat `tenantId` and `userId` as execution config; do not hardcode a single tenant into the skill contract.

## Known API Pitfalls

### 1. `max_price` is REQUIRED on `ads_goods_price_range_rank_m_cust_price`

The `price_band_summary` endpoint may return open-ended bands with `max_price: null` (e.g. the highest band "1140+"). However, the `price_band_goods` endpoint **rejects null `max_price`** with error code `10005`:

```json
{"code":"10005","msg":"Request parameter error Required parameters:max_price Does not exist","data":null}
```

**Workaround**: Use a high ceiling value like `"99999"` for the highest open-ended band. Mark this in the manifest warnings.

### 2. `get_goods` uses `c_id` not `cid`

The own goods list endpoint uses `c_id` as the category filter parameter (note the underscore prefix), unlike the market endpoints which use `cid`. The body also requires:
- `sortColumn` (e.g. `"real_amount"` for revenue-ordered results)
- `user_id_list` (same as `userId` but in the body)
- `start_date` / `end_date` (even though this is a goods list, not a metrics query)

### 3. Auth: `tenantId` and `userId` are URL query parameters

All endpoints use:
```
POST https://ds-proxy.zw-ai.com/<endpoint>?tenantId=<T>&userId=<U>
Content-Type: application/json
Body: { ... tool-specific params ... }
```

Do NOT put `tenantId`/`userId` in the JSON body. They belong in the query string.

### 4. Pagination: `totalNum` can exceed `pageSize`

Example: `totalNum: 264` returned with `pageSize: 100`. For comprehensive data, implement multi-page fetching by incrementing `pageNum` until all records are retrieved. The current practice is `pageSize: 100-300` for first-page snapshots.

### 5. Keyword fields are multi-tag (newline-separated)

The `keywords` field in goods records contains newline-separated tags (e.g. `"头顶\n白发\n女"`). When aggregating by keyword, decide on a strategy:
- Use the **last tag** as primary keyword (what was implemented in 2026-05)
- Or match ALL tags against seed keywords for broader attribution
- Document the chosen strategy in evidence candidate `limitations`
