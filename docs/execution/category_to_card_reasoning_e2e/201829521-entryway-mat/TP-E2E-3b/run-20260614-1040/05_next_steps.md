# Next Steps

## Immediate Manual / Approved Runtime Step

Run the blocked live collection command from a terminal with network access:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/data-collection/scripts/collect_xhs_content_tikhub.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --keywords 入户地垫 门口地垫 玄关地垫 \
  --search-pages 1 \
  --comments-max-pages 1 \
  --max-comment-notes 10 \
  --time-filter 一周内 \
  --sort-type general \
  --date-label 2026-06-14
```

Then run:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/content-category-aggregation/scripts/build_content_category_candidates.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/insight-report/scripts/build_insight_findings.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

## Acceptance After Live Raw Exists

- `category/content_evidence_candidates.json` has `commentEvidence > 0`.
- `evidence/evidence_pack.json` semantic coverage has `directDemandFactCount > 0`.
- `insight/insight_findings.json` has comment-derived demand/barrier findings if the collected comments contain those terms.
- No old wig/bangs terms leak into entryway outputs.
