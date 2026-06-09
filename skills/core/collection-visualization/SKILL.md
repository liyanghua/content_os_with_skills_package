---
name: collection-visualization
description: "Use when turning verified collection outputs, raw platform records, and shelf interface responses into visual card data without producing insights, opportunity cards, or scores."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, collection, visualization]
    related_skills: [data-collection, evidence-pack]
---

# Collection Visualization

## Overview

This skill turns verified collection outputs into visual card data for review.

It supports two review layers:

```text
content collection visualization: MediaCrawler raw records -> content cards -> static feed
shelf interface visualization: Sky Tree raw responses -> interface groups -> shelf cards -> static dashboard
```

It reads collection manifests and raw JSONL records, joins content and comments, and produces UI-friendly card artifacts.

It can also read `shelf-market-intelligence` raw manifests and local Sky Tree response files to produce interface-level shelf cards.

It does not produce insights, opportunity cards, scores, rankings, or business conclusions. Raw fields such as `rank` may be displayed only as original interface fields.

## When to Use

Use after `data-collection` has produced real raw files and a `raw_data_manifest`.

Use after `shelf-market-intelligence` has produced local Sky Tree raw files and `raw_shelf_manifest`.

Use when the user wants to:

- inspect collected records
- preview platform content and comments
- verify shelf interface responses by interface group
- verify field completeness
- prepare UI card data for Content OS or Hermes display

Do not use when:

- raw files do not exist
- the user asks for opportunity judgment
- the task is evidence normalization, insight generation, scoring, or strategy calibration

## Inputs

```text
collection_plan.json
raw_data_manifest.json
data_gap_report.json optional
search_contents_*.jsonl
search_comments_*.jsonl optional

raw_shelf_manifest.json optional
shelf_market_snapshot.json optional
shelf_evidence_candidates.json optional
shelf_data_gap_report.json optional
shelf/raw/*.json optional
```

## Outputs

```text
collection/collection_visual_cards.json
collection/collection_visual_report.md
collection/collection_visual_feed.html

shelf/shelf_visual_cards.json
shelf/shelf_visual_report.md
shelf/shelf_visual_dashboard.html
```

## Card Assembly Contract

For MediaCrawler Douyin output:

```text
content id key: aweme_id
comment join key: aweme_id
one content record -> one visual card
comments with same aweme_id -> card.comments[]
```

Required card sections:

```text
source summary
content identity
author
engagement metrics
media links
original platform link
comments
raw references
data gaps and warnings
```

## Shelf Interface Card Assembly Contract

For Sky Tree shelf output:

```text
one tool execution -> one interface group
one raw result record -> one visual card
price_band_goods raw glob -> one interface group with many raw files
```

Required shelf card sections:

```text
interface summary
raw response metadata
entity identity
primary metrics
secondary metrics
dimensions
price band and keyword context when present
evidence candidate refs when present
raw references
data gaps and warnings
```

The renderer must preserve 8 interface groups when all shelf tools completed:

```text
sky_tree.market.monthly_top_goods
sky_tree.market.monthly_speed_goods
sky_tree.market.weekly_top_goods
sky_tree.market.weekly_speed_goods
sky_tree.market.price_band_summary
sky_tree.market.price_band_goods
sky_tree.self.goods_list
sky_tree.self.goods_metrics_nd
```

## Guardrails

- Only show fields that exist in raw data or manifests.
- Do not infer user demand, trend, opportunity, or score.
- Do not rewrite raw files.
- Do not call upstream platform or shelf APIs.
- Do not fabricate missing comments, covers, avatars, links, counts, metrics, price bands, keywords, or timestamps.
- If comments are missing, keep `comments: []` and record a warning or data gap.
- If `data_gap_report` or `shelf_data_gap_report` contains info or resolved gaps, preserve them in `warnings`.
- If a platform-specific or interface-specific field is unknown, keep it null rather than inventing a value.
- Keep tenant and user identifiers as presence flags in visualization summaries unless preserving raw source references requires an existing field.
- Raw fields such as `rank`, `speed_type`, or diagnostic fields can be displayed as source fields, but must not become generated judgment.

## Hermes Usage Pattern

When activated, Hermes should:

1. Confirm the paths to `collection_plan`, `raw_data_manifest`, and raw JSONL files.
2. Inspect `raw_data_manifest` to locate content and comment files.
3. Join records using `contentIdKey` / `commentJoinKey`.
4. Generate `collection_visual_cards.json`, optional `collection_visual_report.md`, and optional `collection_visual_feed.html`.
5. Report card count, comment count, data gaps, HTML preview path, and output paths.
6. Avoid insights, opportunity cards, scoring, or recommendations.

**Quick start** — invoke the build script directly (idempotent, safe to re-run):

```bash
python3 <skill_dir>/scripts/build_collection_visual_cards.py \
  --collection-dir <path_to_collection_dir> \
  --output-dir <path_to_collection_dir> \
  --report-output <path_to_collection_dir>/collection_visual_report.md
```

**Shelf quick start** — invoke the shelf build script directly (idempotent, local-only):

```bash
python3 <skill_dir>/scripts/build_shelf_visual_cards.py \
  --shelf-dir <path_to_shelf_dir> \
  --raw-dir <path_to_shelf_dir>/raw \
  --output-dir <path_to_shelf_dir> \
  --max-cards-per-interface 20
```

The script groups all `price_band_goods_*.json` files under `sky_tree.market.price_band_goods`, so the dashboard stays aligned to the 8 shelf tools rather than the number of raw files.

### Chat Display Format (user preference)

When presenting results in chat, do **not** dump the full JSON. Use this structure:

1. **采集概览 table** — platform, query, contentCount, commentCount, warning count, HTML path.
2. **Output files list** — paths to `.json`, `.md`, `.html` artifacts.
3. **Top-5 card summaries** in a mobile-feed-card style:
   - Title (truncated to ~80 chars)
   - Author nickname
   - Metrics row: 点赞 / 收藏 / 评论 / 分享 (humanized counts like `5.2k`, `1.1w`)
   - Comment preview: first 2 comments with nickname, IP location, text
   - 原帖链接 (full URL)
   - rawRefs: contentFile:contentLine | joinKey
4. **Warnings summary** — type, severity, one-line detail.
5. **HTML feed path** — prominently displayed as the "open in browser" action.
6. **Guardrail footer** — reminder that no insight/score/judgment is included.

## References

- `references/mediacrawler_visual_card_mapping.md`
- `references/shelf_visual_card_mapping.md`
- `references/acceptance.md`
- `templates/collection_visual_cards.json`
- `templates/collection_visual_report.md`
- `templates/collection_visual_feed.html`
- `templates/shelf_visual_cards.json`
- `templates/shelf_visual_report.md`
- `templates/shelf_visual_dashboard.html`
- `scripts/build_collection_visual_cards.py`
- `scripts/build_shelf_visual_cards.py`

## Verification Checklist

- [ ] Output card count equals available content records.
- [ ] Comments are joined by `aweme_id` for Douyin.
- [ ] Numeric metrics are normalized as numbers.
- [ ] Raw refs point to the actual content/comment files.
- [ ] `collection_visual_feed.html` renders a readable card feed with cover, author, metrics, comment preview, and source links.
- [ ] Shelf visualization preserves 8 interface groups for completed Sky Tree tool runs.
- [ ] `price_band_goods_*.json` files are grouped under one shelf interface group.
- [ ] Shelf cards preserve `rawRefs`, interface name, record index, warnings, and optional evidence candidate refs.
- [ ] `shelf_visual_dashboard.html` renders a readable interface dashboard.
- [ ] Data gaps and warnings are preserved.
- [ ] No insight, opportunity, score, recommendation, or business judgment is produced.