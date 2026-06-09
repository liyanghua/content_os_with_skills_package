# Sky Tree API Execution Patterns

Practical execution patterns discovered during real API calls. Supplements the tool contract in `sky_tree_market_tools.md`.

## Curl Call Template

```shell
curl -s -X POST \
  "https://ds-proxy.zw-ai.com/{endpoint}?tenantId={tenantId}&userId={userId}" \
  -H "Content-Type: application/json" \
  -d '{ ... tool-specific body params ... }'
```

All auth (`tenantId`, `userId`) goes in the URL query string. The JSON body contains only tool-specific parameters.

## Dependency Resolution Order

```
Phase 1 (parallel, no dependencies):
├── sky_tree.market.monthly_top_goods
├── sky_tree.market.monthly_speed_goods
├── sky_tree.market.weekly_top_goods
├── sky_tree.market.weekly_speed_goods
├── sky_tree.market.price_band_summary
├── sky_tree.market.industry_keywords_7d
└── sky_tree.self.goods_list

Phase 2 (after Phase 1):
├── sky_tree.market.price_band_goods
│     └── needs: min_price, max_price from price_band_summary results
│     └── iterates: N bands × M keywords
└── sky_tree.self.goods_metrics_nd
      └── needs: goods_id_list from own_goods_list results
```

## Endpoint-Specific Body Patterns

### Market endpoints (ind-api)

```json
// monthly_top_goods / monthly_speed_goods
{
  "cid": "50023285",
  "start_date": "2026-04-01",
  "end_date": "2026-04-01",
  "pageNum": 1,
  "pageSize": 300
}

// weekly_top_goods / weekly_speed_goods
{
  "cid": "50023285",
  "start_date": "2026-05-04",
  "end_date": "2026-05-04",
  "pageNum": 1,
  "pageSize": 300
}

// price_band_summary
{
  "cid": "50023285",
  "business_date": "2026-04-01",
  "is_top300": null,
  "keywords": ""
}

// industry_keywords_7d
{
  "category_id": "50023285",
  "start_date": "2026-05-16",
  "end_date": "2026-05-16",
  "pageNum": 1,
  "pageSize": 300
}

// price_band_goods (per band × keyword combo)
{
  "cid": "50023285",
  "business_date": "2026-04-01",
  "min_price": "90",
  "max_price": "230",
  "keywords": "头顶",
  "is_top300": null,
  "pageNum": 1,
  "pageSize": 100
}
```

### Self endpoints (self-api)

```json
// goods_list — note: c_id (not cid), needs extra required fields
{
  "pageNum": 1,
  "pageSize": 100,
  "user_id_list": "1992156223758704642",
  "start_date": "2026-05-13",
  "end_date": "2026-05-13",
  "sortColumn": "real_amount",
  "c_id": "50023285",
  "shop_id": "369140217"
}

// goods_metrics_nd
{
  "start_date": "2026-05-10",
  "end_date": "2026-05-13",
  "goods_id_list": "id1,id2,id3,..."
}
```

## Price Band Goods Iteration Logic

After `price_band_summary` returns N bands and CategoryProfile defines M keyword seeds:

```
for each band in price_band_summary.data.result:
    min_p = band.min_price
    max_p = band.max_price if band.max_price else "99999"  # ⚠️ API requires non-null
    for each keyword in CategoryProfile.keywordSeeds:
        call price_band_goods with min_price=min_p, max_price=max_p, keywords=keyword
        save to shelf/raw/price_band_goods_{min_p}_{max_p or 'inf'}_{keyword}.json
```

Total calls = N × M. Example: 6 bands × 5 keywords = 30 calls.

## Near-7-Day Keyword Collection

`sky_tree.market.industry_keywords_7d` is a Phase 1 market endpoint with no dependency on price-band or own-product results.
Save the raw response to:

```text
shelf/raw/industry_keywords_7d.json
```

The raw result should be mapped into `engagementEvidence / industry_keyword_7d` candidates with keyword, search popularity, click rate, pay buyers, pay conversion, demand-supply ratio, Tmall click share, `biz_date`, and `data_source`.
Use these candidates for `contentPotential` and `trendStrength` only; they are search and transaction proxy signals, not verified user demand.

If the target category returns zero keyword rows, keep the target raw file as-is and call configured `categoryProfile.industryKeywordFallbackCategories` in order. Save fallback responses separately, for example:

```text
shelf/raw/industry_keywords_7d__fallback_50023325.json
```

The manifest must include a second `sky_tree.market.industry_keywords_7d` execution with `categoryId` set to the fallback category and these fields:

```json
{
  "categoryId": "50023325",
  "fallbackForCategoryId": "50023285",
  "fallbackForCategoryName": "刘海片",
  "fallbackCategoryName": "其它假发",
  "fallbackReason": "刘海片近 7 天关键词为空，用上级/相邻假发类目补充搜索趋势代理。"
}
```

Fallback keyword rows are category-level search/trend proxy evidence. Do not treat them as native target-category keyword data.

## Open-Ended Price Band Handling

The highest price band from `price_band_summary` often has `max_price: null` (e.g. `[1140, null]` meaning "1140+"). The `price_band_goods` endpoint **requires** `max_price`. Pass `"99999"` as ceiling and document this in the manifest warnings.

## Response Shape

All endpoints return:

```json
{
  "code": "200",
  "msg": "成功",
  "data": {
    "pageNum": 1,
    "pageSize": 100,
    "totalNum": 300,
    "result": [ ... ]
  }
}
```

Error responses:

```json
{"code": "10005", "msg": "Request parameter error ...", "data": null}
```

Check `code == "200"` before processing `data.result`.

## Observed Data Volumes (刘海片 50023285, 2026-04)

| Tool | Records | Notes |
|------|---------|-------|
| monthly_top_goods | 300 | Full TOP300 in one page |
| price_band_summary | 6 bands | Fixed band structure |
| price_band_goods | 1485 | 30 files (6 bands × 5 keywords) |
| own_goods | 46 | All 沐妍 goods in 刘海片 |
| own_goods_metrics_nd | 140 | ~3 daily records per goods |
