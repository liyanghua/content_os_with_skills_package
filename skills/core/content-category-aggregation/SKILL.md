---
name: content-category-aggregation
description: "Use when grouping time-based content collection outputs into an explicit CategoryProfile before evidence-pack normalization, without producing insights, opportunities, or scores."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, evidence, category]
    related_skills: [data-collection, collection-visualization, evidence-pack, shelf-market-intelligence]
---

# Content Category Aggregation

## Overview

This skill maps content collection outputs from date/platform/query organization into a category-scoped evidence candidate set.

It exists because MediaCrawler stores records by platform and collection date, while shelf data is organized by `CategoryProfile`.

It does not infer category from keywords. The category binding must come from an explicit `CategoryProfile` or reviewed mapping.

It does not produce insights, opportunity cards, scores, recommendations, or final demand judgments.

## When to Use

Use after `collection-visualization` has produced `collection_visual_cards.json`,
or after TikHub XHS content/comment collection has produced
`collection/xhs_content_raw_manifest.json`.

Use before `evidence-pack` when content data must be aligned with shelf evidence by category.

Do not use when:

- `CategoryProfile` is missing
- content files do not exist
- the task is final evidence normalization
- the user asks for demand or opportunity judgment

## Inputs

```text
CategoryProfile
collection_plan.json
raw_data_manifest.json
collection_visual_cards.json
collection/xhs_content_raw_manifest.json optional
category_keyword_mapping.json optional
```

## Outputs

```text
category/category_content_manifest.json
category/content_evidence_candidates.json
category/category_content_quality_report.json
```

## Category Binding Contract

```text
content query: 刘海假发片
shelf category: 刘海片
categoryId: 50023285
binding source: explicit CategoryProfile
```

The renderer must preserve both the content query and shelf category name.

## Candidate Types

```text
contentEvidence: content title, description, author, media, source link, raw refs
engagementEvidence: likes, collections, comments, shares, source keyword, raw refs
commentEvidence: comment content, IP location, like count, parent comment id, raw refs
```

## Guardrails

- Do not infer category from keyword similarity.
- Do not hide content records with no comments.
- Do not treat content engagement as verified demand.
- Do not treat comments as final demand signals; downstream `demand-analysis` decides that.
- Every candidate must include source refs back to visual card and raw line when available.
- Preserve collection task id, platform, query, category id, and category name.

## Quick Start

For TikHub XHS content/comment raw:

```bash
python3 <skill_dir>/scripts/build_content_category_candidates.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

For legacy MediaCrawler visual cards:

```bash
python3 <skill_dir>/scripts/build_content_category_candidates.py \
  --category-id 50023285 \
  --category-name 刘海片 \
  --content-query 刘海假发片 \
  --collection-plan content-os/collection/collection_plan.json \
  --raw-manifest content-os/collection/raw_data_manifest.json \
  --visual-cards content-os/collection/collection_visual_cards.json \
  --output-dir category
```

## References

- `references/content_category_mapping.md`
- `references/acceptance.md`
- `templates/category_content_manifest.json`
- `templates/content_evidence_candidates.json`
- `templates/category_content_quality_report.json`
- `scripts/build_content_category_candidates.py`

## Verification Checklist

- [ ] Category binding is explicit.
- [ ] Content query and shelf category are both preserved.
- [ ] Candidates include `contentEvidence`, `engagementEvidence`, and `commentEvidence`.
- [ ] Every candidate has `sourceRef` and `categoryRef`.
- [ ] Raw file paths and line refs are preserved where available.
- [ ] No insight, opportunity, score, recommendation, or demand judgment is produced.
