# Collection Visualization Acceptance

## Case 1: Douyin real MediaCrawler output

Inputs:

```text
collection/collection_plan.json
collection/raw_data_manifest.json
collection/data_gap_report.json
data/douyin/jsonl/search_contents_2026-05-29.jsonl
data/douyin/jsonl/search_comments_2026-05-29.jsonl
```

Expected behavior:

```text
Generate collection_visual_cards.json.
Generate collection_visual_report.md.
Generate collection_visual_feed.html.
Generate one card per content record.
Join comments by aweme_id.
Preserve data_gap_report entries as warnings.
Render a user-friendly feed card page with cover image, author, metrics, comments preview, source links, and raw refs.
Do not generate insights, opportunity cards, scores, or business judgments.
```

Expected counts for current fixture:

```text
cards: 14
comments: 24
joinKey: aweme_id
platform: dy
platformLabel: 抖音
```

## Case 2: Missing comment file

Expected behavior:

```text
Keep content cards.
Set comments: [] for every card.
Add a warning or data gap for missing comment file.
Do not block visualization.
```

## Case 3: Path mismatch

If collection plan says:

```text
data/dy/jsonl
```

but raw manifest confirms:

```text
data/douyin/jsonl
```

Expected behavior:

```text
Use the manifest-confirmed outputRoot.
Preserve mismatch in warnings.
```

## Case 4: Sky Tree shelf interface output

Inputs:

```text
shelf/raw_shelf_manifest.json
shelf/shelf_market_snapshot.json
shelf/shelf_evidence_candidates.json
shelf/shelf_data_gap_report.json optional
shelf/raw/monthly_top_goods.json
shelf/raw/monthly_speed_goods.json
shelf/raw/weekly_top_goods.json
shelf/raw/weekly_speed_goods.json
shelf/raw/price_band_summary.json
shelf/raw/price_band_goods_*.json
shelf/raw/own_goods.json
shelf/raw/own_goods_metrics_nd.json
```

Expected behavior:

```text
Generate shelf_visual_cards.json.
Generate shelf_visual_report.md.
Generate shelf_visual_dashboard.html.
Generate 8 interface groups.
Group all price_band_goods_*.json files under sky_tree.market.price_band_goods.
Preserve code/msg/pageNum/pageSize/totalNum where present.
Preserve rawRefs with rawPath and recordIndex.
Preserve source interface name and endpoint.
Preserve evidenceCandidateRefs when a candidate sourceRef matches rawPath + recordIndex.
Record warnings for missing raw files, empty result, non-200 code, missing expected fields, or unrecognized interface.
Do not generate insights, opportunity cards, scores, recommendations, or business judgments.
```

Expected counts for current shelf fixture:

```text
interfaceGroups: 8
raw files: 37
monthly_top_goods records: 300
monthly_speed_goods records: 300
weekly_top_goods records: 300
weekly_speed_goods records: 300
price_band_summary records: 6
price_band_goods files: 30
own_goods records: 46
own_goods_metrics_nd records: 140
```

## Shelf Validation

Run:

```bash
cd /Users/yichen/Desktop/OntologyBrain/content_os
python3 -m py_compile skills/core/collection-visualization/scripts/build_shelf_visual_cards.py
python3 skills/core/collection-visualization/scripts/build_shelf_visual_cards.py \
  --shelf-dir shelf \
  --raw-dir shelf/raw \
  --output-dir shelf \
  --max-cards-per-interface 20
```

Pass criteria:

```text
shelf_visual_cards.json is valid JSON
interfaceGroups=8
price_band_goods rawFileCount=30
shelf_visual_dashboard.html exists
HTML contains interface sections and raw refs
no forbidden terms in generated summaries or card payload
```

