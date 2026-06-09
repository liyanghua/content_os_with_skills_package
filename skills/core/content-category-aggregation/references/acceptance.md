# Content Category Aggregation Acceptance

## Case 1: Douyin 刘海假发片 content to 刘海片 category

Inputs:

```text
content-os/collection/collection_plan.json
content-os/collection/raw_data_manifest.json
content-os/collection/collection_visual_cards.json
CategoryProfile(categoryId=50023285, categoryName=刘海片, contentQuery=刘海假发片)
```

Expected behavior:

```text
Generate category_content_manifest.json.
Generate content_evidence_candidates.json.
Generate category_content_quality_report.json.
Keep category binding explicit.
Generate contentEvidence for each content card.
Generate engagementEvidence for each content card metrics row.
Generate commentEvidence for each joined comment.
Preserve visual card path, card index, content raw file/line, comment raw file/line where available.
Do not generate insights, opportunity cards, scores, recommendations, or demand judgments.
```

Expected counts for current fixture:

```text
content cards: 14
joined comments: 242
content candidates: 14
engagement candidates: 14
comment candidates: 242
total candidates: 270
```

## Validation

Run:

```bash
cd /Users/yichen/Desktop/OntologyBrain/content_os
python3 -m py_compile skills/core/content-category-aggregation/scripts/build_content_category_candidates.py
python3 skills/core/content-category-aggregation/scripts/build_content_category_candidates.py \
  --category-id 50023285 \
  --category-name 刘海片 \
  --content-query 刘海假发片 \
  --collection-plan content-os/collection/collection_plan.json \
  --raw-manifest content-os/collection/raw_data_manifest.json \
  --visual-cards content-os/collection/collection_visual_cards.json \
  --output-dir category
```

Pass criteria:

```text
content_evidence_candidates.json is valid JSON
categoryId=50023285
candidate count=270
all candidates have categoryRef and sourceRef
no forbidden business judgment terms are generated
```