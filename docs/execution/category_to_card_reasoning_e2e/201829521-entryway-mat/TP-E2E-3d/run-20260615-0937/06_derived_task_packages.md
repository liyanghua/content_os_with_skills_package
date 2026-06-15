# Derived Task Packages

## TP-E2E-3i：Action-specific Evidence Tightening

Priority: P0 next

Source: action quality after TP-E2E-3d

Reason:

- `actionSpecificityRate = 0.3333`
- `actionEvidenceOverlapRate = 0.6667`
- target objects now include own goods, but action-specific refs still mix opportunity evidence and content notes.

Acceptance:

- title/link/content actions use action-specific evidence bundles.
- own SKU/link target refs are separated from XHS content refs.
- readiness cannot be `action_ready` when action-specific proof is only opportunity-level evidence.

## TP-E2E-3d-live：Refresh Top300 Raw

Priority: P0 data verification

Source: live collection blocked by environment approval

Reason:

- Plan now points to `/data/ads_rpt_category_top300_analysis`.
- Existing local `raw_shelf_manifest.json` still records `ads_ind_trade_category_goods_m`.

Acceptance:

- `raw_shelf_manifest.json` monthly_top execution has `endpoint = ads_rpt_category_top300_analysis`.
- `shelf/raw/monthly_top_goods.json` is refreshed from top300 endpoint.
- downstream rebuild keeps validators passing.

## TP-E2E-3d-sku：Own Goods Driven Competitor SKU Binder

Priority: P0 before TP-E2E-3i

Source: user confirmed `/get_sku_info_pro` can fetch competitor SKU analysis with own goods ID list.

Reason:

- top300 gives category-level competitor benchmark.
- `/get_sku_info_pro` gives own-goods-driven SKU/规格/sku_info/proportion details, closer to action card benchmark needs.
- TP-E2E-3i needs benchmark objects that are not generic top goods and not XHS content notes.

Input:

- `ownGoodsIdsCsv` from `dim_ind_goods_m`, e.g. `896924077268,983239253951`.

Endpoint:

```text
POST /get_sku_info_pro?goods_id_list=${ownGoodsIdsCsv}
```

Expected mapping:

- `goods_id` -> join key.
- `goods_name / shop / image_href` -> benchmark object display fields.
- `sku_info / sku_name / sku_size / proportion` -> competitor SKU proof facts.
- Evidence role -> `competitorBenchmark` or `competitionGap`.
- Proof power -> `proxy` unless paired with direct评价/问大家/详情页证明。

Acceptance:

- raw file exists, for example `shelf/raw/competitor_sku_info_pro.json`.
- EvidencePack contains competitor SKU evidence with source trace to `/get_sku_info_pro`.
- action candidate `benchmarkObjectRefs` can include SKU-level refs from this endpoint.
- `/get_sku_info_pro` rows never become `verifiedDemand`.

## TP-E2E-3d-r：Own Operation Reverse Evidence Binder

Priority: P1

Source: `reverseEvidenceFacts = 0`

Reason:

- `dim_ind_goods_m` proves own goods exist, but does not provide评价/退款/详情页/客服咨询/转化弱项。

Acceptance:

- own operation metric APIs map to `reverseEvidence` when weak conversion/refund/coverage gaps are detected.
- standard gate can use reverse evidence to decide optimization vs new opportunity.
