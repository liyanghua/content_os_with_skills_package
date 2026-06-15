# Trigger Keyword Ranking Report

- 类目：入户地垫 / 201829521
- 生成时间：2026-06-12T14:30:09.750400+00:00
- 证据边界：关键词指标只作为 proxy/context，不单独证明需求成立。

## 接口执行

| Tool | Status | Records | Raw |
|---|---:|---:|---|
| `dataapi.keyword.industry_keywords_7d` | success | 0 | `keyword/raw/industry_keywords_7d.json` |
| `dataapi.keyword.category_keywords_detail_v2` | success | 171 | `keyword/raw/category_keywords_detail_v2.json` |
| `dataapi.keyword.ads_industry_keywords_summary_m` | success | 75 | `keyword/raw/ads_industry_keywords_summary_m.json` |
| `dataapi.keyword.blue_keyword_7d_v2` | success | 0 | `keyword/raw/blue_keyword_7d_v2.json` |
| `dataapi.keyword.bluekeyword_trend` | success | 7 | `keyword/raw/bluekeyword_trend_入户地垫.json` |
| `dataapi.keyword.bluekeyword_trend` | success | 0 | `keyword/raw/bluekeyword_trend_防滑地垫.json` |
| `dataapi.keyword.bluekeyword_trend` | success | 0 | `keyword/raw/bluekeyword_trend_吸水地垫.json` |
| `dataapi.keyword.bluekeyword_trend` | success | 7 | `keyword/raw/bluekeyword_trend_门口地垫.json` |
| `dataapi.keyword.blue_keyword_relation` | success | 0 | `keyword/raw/blue_keyword_relation.json` |

## 排序结果

| Rank | Keyword | Source | Search | Supply | Pay Buyers | Priority |
|---:|---|---|---:|---:|---:|---|
| 1 | 入户地垫 | tenant_configured+dataapi_ranked | 35000.0 | 1.91 |  | high |
| 2 | 门口地垫 | tenant_configured+dataapi_ranked | 35000.0 | 0.55 |  | high |
| 3 | 玄关地垫 | tenant_configured |  |  |  | high |
| 4 | 防滑地垫 | tenant_configured |  |  |  | high |
| 5 | 吸水地垫 | tenant_configured |  |  |  | high |
| 6 | 刮泥地垫 | tenant_configured |  |  |  | medium |
| 7 | 可裁剪地垫 | tenant_configured |  |  |  | medium |
| 8 | 门垫家用 | tenant_configured |  |  |  | medium |
| 9 | 地毯榜 | dataapi_ranked | 1291.0 | 329.02 | 9.0 | medium |
| 10 | 一梯一户门口布置 | dataapi_ranked | 277.0 | 52.92 | 11.0 | medium |
| 11 | 美one优选地垫入户门进门地毯门口家用防滑新款可爱卡通 | dataapi_ranked | 50.0 | 24.5 |  | medium |
| 12 | 入户门地垫 | dataapi_ranked | 80000.0 | 1.85 |  | medium |
| 13 | 脚垫自由裁剪 | dataapi_ranked | 2081.0 | 4.11 | 291.0 | low |
| 14 | 门垫硅胶垫 | dataapi_ranked | 996.0 | 3.95 | 150.0 | low |
| 15 | 电梯地毯 | dataapi_ranked | 207.0 | 4.45 | 23.0 | low |
| 16 | 脚垫 | dataapi_ranked | 7503.0 | 2.44 | 1182.0 | low |
| 17 | 室内地垫 | dataapi_ranked | 6005.0 | 2.64 | 797.0 | low |
| 18 | 地垫入户门垫 | dataapi_ranked | 35000.0 | 0.6 |  | low |
| 19 | 入门地垫 | dataapi_ranked | 8400.0 | 3.19 |  | low |
| 20 | 入户地毯门内 | dataapi_ranked | 1050.0 | 3.38 |  | low |
| 21 | 欢迎光临门口地垫 | dataapi_ranked | 4663.0 | 0.49 | 1553.0 | low |
| 22 | 入门地垫免洗可擦 | dataapi_ranked | 350.0 | 3.14 |  | low |
| 23 | 入户门口外地垫耐脏免洗 | dataapi_ranked | 300.0 | 3.18 |  | low |
| 24 | 入门地垫2026新款 | dataapi_ranked | 1050.0 | 3.08 |  | low |
| 25 | 脚垫入户门高档 | dataapi_ranked | 750.0 | 2.8 |  | low |
| 26 | 高级感轻奢入户门高端别墅地垫地毯 | dataapi_ranked | 50.0 | 2.8 |  | low |
| 27 | pvc地垫 | dataapi_ranked | 12953.0 | 0.13 | 1728.0 | low |
| 28 | 出入平安地垫入户门垫 | dataapi_ranked | 3870.0 | 0.11 | 1014.0 | low |
| 29 | 防滑浴室地垫回购榜 | dataapi_ranked | 38.0 |  | 7.0 | low |
| 30 | 入户门专用地垫 | dataapi_ranked | 2400.0 | 1.84 |  | low |

## Gaps

- `dataapi.keyword.industry_keywords_7d`: industry_keywords_7d returned zero rows; fallback keyword sources executed.
- `trigger_keyword_plan.mustCollectKeywords`: 防滑地垫: missing DataAPI keyword metrics
- `trigger_keyword_plan.mustCollectKeywords`: 吸水地垫: missing DataAPI keyword metrics
