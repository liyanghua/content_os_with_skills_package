# Evaluation Report

## Status

`passed`

Category-aware persona rebuild recovered entryway-specific people/scenario/barrier context from raw XHS posted notes while preserving the safety boundary that persona is context, not demand proof.

## Metrics

| Metric | Baseline TP-E2E-3a-1 | Actual | Status |
|---|---:|---:|---|
| `oldCategoryPersonaLeakageCount` | `0` | `0` | pass |
| `personaDemandStrengthLeakageCount` | `0` | `0` | pass |
| `categoryRelevantHistoryNoteRate` | `0.0202` | `0.3131` | improved |
| `rawPostedNoteCount` | n/a | `834` | diagnostic |
| `categoryRelevantRawPostedNoteCount` | n/a | `406` | diagnostic |
| `categoryAwareRebuiltLabelCount` | n/a | `12` | pass |
| `supportingNoteRefsCount` | `8` | `124` | improved |

## Verification

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_xhs_persona_relevance_cleanup.py tests/test_social_persona_segments.py -q
→ 6 passed in 0.36s

python3 skills/core/social-persona-segments/scripts/validate_xhs_persona_relevance_cleanup.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
→ OK projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/social_persona_segments_clean.json

python3 skills/adapters/validate_skill_manifests.py
→ ok: 43 manifests validated

python3 skills/adapters/hermes_loader.py --check
→ ok (check); drift=0

python3 skills/adapters/openclaw_loader.py --check
→ ok (check); drift=0

rg -n "发量|发缝|网底|试戴|假发|高颅顶|遮白发|demandStrength" projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/social_persona_segments_clean.json
→ no matches
```

## Interpretation

The XHS persona layer is now useful for emergent lane discovery as context. It can support audience/scenario/purchase-barrier lane candidates such as `入户门/玄关进门场景`, `防滑安全问题`, `吸水防湿问题`, and `门缝高度/不卡门问题`. It still must not be used as direct demand proof.
