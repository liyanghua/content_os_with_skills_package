# Shelf Evidence Mapping

This document defines how shelf-commerce data becomes evidence candidates before `evidence-pack`.

The final `EvidencePack` is owned by the `evidence-pack` skill. This skill only prepares traceable candidates.

`shelf_evidence_candidates.json` is a full raw-backed candidate layer, not a sampled analysis summary. If a supported raw shelf source is present in `raw_shelf_manifest.json`, every loaded raw record must become a candidate before downstream ranking, pruning, or opportunity reasoning.

## Mapping Table

| Shelf source | Candidate evidenceType | subType | Key facts | sourceRef |
| --- | --- | --- | --- | --- |
| Monthly top goods | `shelfEvidence` | `monthly_top_goods` | goods id, rank, revenue, unit price, sales ratio, selling point | endpoint + raw path + record index |
| Monthly speed goods | `shelfEvidence` | `monthly_speed_goods` | goods id, speed type, month-over-month, year-over-year, revenue | endpoint + raw path + record index |
| Weekly top goods | `shelfEvidence` | `weekly_top_goods` | goods id, weekly rank, category, shop, keywords | endpoint + raw path + record index |
| Weekly speed goods | `shelfEvidence` | `weekly_speed_goods` | goods id, weekly rank movement, speed proxy | endpoint + raw path + record index |
| Price band summary | `shelfEvidence` | `price_band_summary` | min price, max price, revenue, business date | endpoint + raw path + record index |
| Price band goods | `shelfEvidence` | `price_band_goods` | goods id, price band, rank, revenue, keywords, selling point | endpoint + raw path + record index |
| Keyword × price band goods | `engagementEvidence` | `keyword_price_demand_proxy` | keyword, aggregate revenue, goods count, business date | endpoint + raw path + aggregate key |
| Own goods list | `enterpriseEvidence` | `own_product` | own goods id, shop id, category id, product level, lifecycle flag | endpoint + raw path + record index |
| Own goods metrics | `enterpriseEvidence` | `own_product_performance` | visitors, search visitors, pay rate, real amount, refund rate, avg stay time | endpoint + raw path + record index |
| Industry keyword 7d | `engagementEvidence` | `industry_keyword_7d` | keyword, search popularity range, pay buyers, pay rate, supply-demand ratio, click share | endpoint + raw path + record index |
| Own goods diagnosis / refund / conversion issue | `riskEvidence` | `shelf_fit_gap` | diagnosis content, conversion gap, refund risk, traffic gap | endpoint + raw path + record index |

## Full Candidate Coverage

The builder must compare collected raw counts and mapped candidate counts by `toolName`.

```json
{
  "quality": {
    "coverageMode": "full_raw_manifest",
    "candidateCoverage": {
      "sky_tree.market.price_band_goods": {
        "status": "mapped",
        "rawRecordCount": 1485,
        "loadedRawRecordCount": 1485,
        "candidateCount": 1485,
        "missingCandidateCount": 0,
        "rawFileCount": 30
      }
    },
    "dataGaps": []
  }
}
```

Expected behavior:

- `price_band_goods_*.json` expands all files and all rows.
- `own_goods.json` expands every own product.
- `own_goods_metrics_nd.json` expands every `(goodsId, date)` metric row.
- Monthly/weekly top and speed goods expand every raw row.
- `industry_keyword_7d` expands only if raw was collected; otherwise record a data gap.
- `keyword_price_demand_proxy` is derived from full `price_band_goods`, grouped by `sourceKeyword`.
- No candidate builder step may take top N or drop low-ranked rows for denoising.

## Candidate Shape

```json
{
  "candidateId": "shelf_price_band_001",
  "evidenceType": "shelfEvidence",
  "subType": "price_band_summary",
  "claim": "A price band has measurable revenue in the selected category and month.",
  "facts": {
    "categoryId": "50023285",
    "minPrice": 0,
    "maxPrice": 35,
    "salesRevenue": 272906.28,
    "businessDate": "2026-04-01"
  },
  "sourceRef": {
    "toolName": "sky_tree.market.price_band_summary",
    "endpoint": "ads_price_range_rank_m",
    "rawPath": "shelf/raw/price_band_summary.json",
    "recordIndex": 0
  },
  "confidence": "medium",
  "limitations": ["API data reflects shelf transaction proxy, not final user demand."]
}
```

## Confidence Rules

```text
high: raw source present, key fields present, period and category match, record is directly observed
medium: raw source present but some fields are interval/null/proxy fields
low: raw source present but key metric is missing or only indirectly derived
unknown: source missing, empty, or mismatched
```

## Required SourceRef

Every candidate must include:

```text
toolName
endpoint
rawPath
recordIndex or aggregateKey
requestParams
categoryId
period
```

## Guardrails

- Do not promote `keyword_price_demand_proxy` to verified user demand.
- Do not convert rank or revenue into opportunity score.
- Do not treat competitor fit as own product fit.
- Do not hide empty API results; preserve them in `shelf_data_gap_report.json`.
- Do not fabricate price bands, keywords, or own products that are not present in raw data.
- Do not sample or dedupe away raw records in `shelf_evidence_candidates.json`.
- Do not treat `EvidencePack` raw supplement fallback as the normal path. Fallback means the candidate layer is incomplete and must be fixed upstream.

## Downstream Usage

`evidence-pack` may normalize candidates into:

```text
productEvidence
shelfEvidence
engagementEvidence
enterpriseEvidence
riskEvidence
```

Then downstream reasoning skills may use them as follows:

```text
demand-analysis: uses shelf demand proxy only as supporting evidence
trend-insight: uses growth goods and weekly/monthly changes
shelf-fit-analysis: uses price band, product, own product, and risk evidence
opportunity-card: uses only normalized EvidencePack + validated insight report
```
