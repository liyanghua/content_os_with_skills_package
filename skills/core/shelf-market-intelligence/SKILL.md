---
name: shelf-market-intelligence
description: "Use when collecting and structuring shelf-commerce market data from Sky Tree interfaces before evidence-pack, without producing opportunity cards or scores."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, shelf, market-intelligence]
    related_skills: [data-collection, collection-visualization, evidence-pack, shelf-fit-analysis]
---

# Shelf Market Intelligence

## Overview

This skill turns shelf-commerce API data into structured market snapshots and full evidence candidates.

It is the shelf-side counterpart of content platform collection. It sits before `evidence-pack` and prepares product, price-band, keyword, and own-product facts. `shelf_evidence_candidates.json` is a full raw-backed candidate layer: if raw shelf records were collected, they should be represented as candidates before downstream pruning or prioritization.

It does not produce final demand conclusions, opportunity cards, scores, rankings for action, or business recommendations.

## When to Use

Use when the user wants to analyze shelf-commerce data from Sky Tree / market insight APIs, including:

- competitor hot goods
- fast-growing goods
- price-band structure
- goods under a price band
- keyword × price-band shelf demand proxy
- own product coverage and performance
- shelf-side evidence candidates for `evidence-pack`

Do not use when:

- the user only wants content platform collection
- raw shelf API data or tool access is unavailable
- the task is final opportunity scoring
- the user asks for final business recommendation without an `EvidencePack`

## Inputs

```text
BusinessQuestion
CategoryProfile
TenantProfile
DateRange
KeywordSeeds optional
OwnBrandProfile optional
SkyTreeToolConfig
```

Minimum category profile:

```json
{
  "categoryId": "50023285",
  "categoryName": "刘海片",
  "tenantId": "008385",
  "userId": "1992156223758704642",
  "businessDate": "2026-04-01",
  "weekStartDate": "2026-05-04",
  "keywordSeeds": ["头顶", "白发", "自然", "轻薄", "真发"],
  "industryKeywordFallbackCategories": [
    {
      "categoryId": "50023325",
      "categoryName": "其它假发",
      "reason": "刘海片近 7 天关键词为空，用上级/相邻假发类目补充搜索趋势代理。"
    }
  ],
  "ownBrandNames": ["沐妍"],
  "ownShopIds": ["369140217"]
}
```

## Outputs

```text
shelf/shelf_collection_plan.json
shelf/raw_shelf_manifest.json
shelf/shelf_market_snapshot.json
shelf/shelf_evidence_candidates.json
shelf/shelf_data_gap_report.json
```

Optional raw outputs:

```text
shelf/raw/monthly_top_goods.json
shelf/raw/monthly_speed_goods.json
shelf/raw/weekly_top_goods.json
shelf/raw/weekly_speed_goods.json
shelf/raw/price_band_summary.json
shelf/raw/industry_keywords_7d.json
shelf/raw/industry_keywords_7d__fallback_<categoryId>.json
shelf/raw/price_band_goods_*.json
shelf/raw/own_goods.json
shelf/raw/own_goods_metrics_nd.json
```

## Analysis Dimensions

The skill organizes shelf facts across eight dimensions:

```text
market hot goods
growth structure
price-band structure
keyword × price-band shelf demand proxy
selling-point structure
product form structure
own-product fit proxy
risk and data gaps
```

## Tool Contract

Sky Tree API capabilities are treated as tools. Hermes should not invent endpoints.

Tool definitions are documented in:

```text
references/sky_tree_market_tools.md
```

Each tool call must preserve:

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

## Execution Scripts

Use the concrete runner for real Sky Tree collection:

```shell
python3 skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py \
  --artifact-root <artifact-root>
```

The runner reads `shelf/shelf_collection_plan.json`, executes Phase 1 and Phase 2 tool calls, writes raw responses under `shelf/raw/`, paginates until collected records reach `totalNum`, and writes `shelf/raw_shelf_manifest.json`.

If `sky_tree.market.industry_keywords_7d` returns zero rows for the target category, the runner may call `categoryProfile.industryKeywordFallbackCategories` in order. Fallback rows must be written to a separate raw file and manifest execution, with both the target category and fallback category recorded. Do not silently replace the target category request.

Then build the full candidate layer:

```shell
python3 skills/core/shelf-market-intelligence/scripts/build_shelf_evidence_candidates.py \
  --artifact-root <artifact-root>
```

The candidate builder consumes `shelf/raw_shelf_manifest.json` and raw files. It should not make network calls.

## Evidence Boundary

This skill may produce `shelf_evidence_candidates.json`, but it does not produce the final `EvidencePack`.

The downstream `evidence-pack` skill decides final evidence block normalization.

`shelf_evidence_candidates.json` is not a sampled summary. It must preserve all collected raw records for supported shelf tools:

```text
monthly_top_goods
monthly_speed_goods
weekly_top_goods
weekly_speed_goods
price_band_summary
price_band_goods
own_product
own_product_performance
industry_keyword_7d when collected
industry_keyword_7d fallback rows when explicitly marked with target and fallback category refs
keyword_price_demand_proxy aggregates derived from price_band_goods
```

If an upstream tool was not collected, record a data gap. Do not fabricate empty candidates.

Allowed evidence candidate families:

```text
productEvidence
shelfEvidence
enterpriseEvidence
riskEvidence
engagementEvidence
```

Do not produce:

```text
OpportunityCard
OpportunityScore
GateDecision
final demand conclusion
final trend conclusion
```

## Multi-Category Rules

- Do not hardcode category-specific logic into the skill prompt.
- Use `CategoryProfile` to provide `categoryId`, category name, keyword seeds, own brands, competitor brands, and price-band policy.
- The same skill must work for wig categories, desk mats, rugs, or other commerce categories if the API supports the category id.
- If an endpoint returns empty data for a category, preserve it as a data gap rather than changing the analysis scope silently.

## Hermes Usage Pattern

When activated, Hermes should:

1. Confirm `tenantId`, `userId`, category id, and date range.
2. Build `shelf_collection_plan.json`.
3. Run `scripts/run_shelf_collection.py` to execute Phase 1 API calls (independent tools) — see `references/execution_patterns.md` for dependency order.
4. Let the runner execute Phase 2 API calls (dependent on Phase 1 results): iterate price_band_goods per (band × keyword), call goods_metrics_nd with collected goods_id_list.
5. Verify raw responses were saved to `shelf/raw/` and `raw_shelf_manifest.json` was written. Failed tools must still appear in `toolExecutions` with `status=failed`; do not fabricate raw files for failures.
6. Build `shelf_market_snapshot.json` with real data across all 8 analysis dimensions.
7. Run `scripts/build_shelf_evidence_candidates.py` to build full `shelf_evidence_candidates.json` with `sourceRef`, `confidence`, and `evidenceType` per raw-backed candidate.
8. Build `shelf_data_gap_report.json` listing pending tools and missing dimensions.
9. Report record counts, endpoint gaps, and next recommended skill (`evidence-pack`).
10. Avoid final insights, scores, or opportunity cards.

## Pitfalls

- **`max_price` is REQUIRED** on `price_band_goods` — never pass null. For open-ended bands from `price_band_summary` (where `max_price` is null), use `"99999"` as ceiling.
- **`get_goods` uses `c_id` not `cid`** — different parameter naming convention than market endpoints. Also requires `sortColumn`, `user_id_list`, `start_date`, `end_date` in body even though it's a list endpoint.
- **Auth goes in URL query string** — `tenantId` and `userId` are query params on the URL, NOT in the JSON body. Pattern: `POST {base}/{endpoint}?tenantId={T}&userId={U}`.
- **Keyword fields are multi-tag** — goods records have `\n`-separated keyword strings. Choose an aggregation strategy (e.g. last-tag as primary) and document it in evidence candidate `limitations`.
- **Pagination gaps** — `totalNum` can exceed `pageSize`. For comprehensive collection, implement multi-page `pageNum` iteration until all records retrieved.
- **Phase 1 / Phase 2 dependency** — `price_band_goods` needs band ranges from `price_band_summary`; `goods_metrics_nd` needs `goods_id_list` from `goods_list`. Never call Phase 2 tools before Phase 1 results arrive.
- **Candidate layer is full, not sampled** — do not take top N inside `shelf_evidence_candidates.json`. Noise reduction and opportunity ranking happen after `EvidencePack`, not in this skill.

## References

- `references/sky_tree_market_tools.md` — tool contract, endpoints, params, field definitions, known API pitfalls
- `references/execution_patterns.md` — curl templates, dependency resolution, iteration logic, observed data volumes
- `references/shelf_evidence_mapping.md` — how shelf data maps to evidence candidates
- `references/subskill_split_policy.md` — future skill decomposition plan
- `references/acceptance.md` — acceptance test cases
- `templates/shelf_collection_plan.json`
- `templates/raw_shelf_manifest.json`
- `templates/shelf_market_snapshot.json`
- `templates/shelf_evidence_candidates.json`

## Verification Checklist

- [ ] `tenantId` and `userId` are explicit.
- [ ] Category id and date range are explicit.
- [ ] Tool endpoints are selected from `sky_tree_market_tools.md`.
- [ ] Raw responses are referenced in `raw_shelf_manifest.json`.
- [ ] Shelf snapshots separate competitor, price band, keyword, and own-product facts.
- [ ] Evidence candidates include `sourceRef`.
- [ ] `quality.candidateCoverage` compares raw record counts with candidate counts and reports missing candidates.
- [ ] Normal supported raw sources are fully mapped; uncollected optional sources are listed as data gaps.
- [ ] No final opportunity card, score, or business recommendation is produced.
