# Execution Process

Status: `partial_pass`

## Code Changes

Implemented and verified:

- Added `skills/core/data-collection/scripts/reconcile_xhs_manifests.py`.
- Registered `reconcile_xhs_manifests` in `skills/core/data-collection/skill_manifest.json`.
- Added record-count calibration during manifest reconciliation. If a manifest `recordCount` differs from actual JSONL rows, the unified manifest records the correction under `reconciliation.recordCountCorrections[]`.
- Hardened `skills/core/social-persona-segments/scripts/build_social_persona_segments.py` to recover JSON objects split across multiple physical JSONL lines.
- Added tests for manifest reconciliation and multiline JSONL recovery.

## Commands

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_data_collection_optional_runtime_contract.py \
  tests/test_xhs_content_collection_tikhub.py \
  -q
```

Result:

```text
17 passed
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/data-collection/scripts/reconcile_xhs_manifests.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Result:

```json
{
  "overallStatus": "completed",
  "quality": {
    "sourceCount": 2,
    "contentCommentSourcePresent": true,
    "personaSourcePresent": true,
    "contentCommentPersonaUnified": true
  }
}
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/data-collection/scripts/validate_mediacrawler_manifest.py \
  --raw-manifest projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json
```

Result:

```text
MediaCrawler manifest validation passed
```

## Downstream Rebuild

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/social-persona-segments/scripts/build_social_persona_segments.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/social-persona-segments/scripts/validate_social_persona_segments.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_evidence_pack.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/opportunity-score-gate/scripts/build_score_gate_result.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/reasoning/action-evaluation/scripts/build_action_evaluation.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/opportunity-reasoning-report/scripts/build_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 --fixture-id entryway_mat_201829521
```

## Issues Encountered

The first persona rebuild failed because `xhs_user_posted_notes_2026-06-14.jsonl` contained JSON objects split across physical lines. Root cause: multiline text inside a note description made the raw file not strict one-line JSONL for several records.

Fix: `build_social_persona_segments.py` now buffers physical lines until a complete JSON object is decoded.

The unified manifest also corrected stale row count:

```json
{
  "sourceDatasetId": "xhs_persona_tikhub",
  "field": "userPostedNoteFiles",
  "fileName": "xhs_user_posted_notes_2026-06-14.jsonl",
  "before": 1717,
  "after": 1720
}
```
