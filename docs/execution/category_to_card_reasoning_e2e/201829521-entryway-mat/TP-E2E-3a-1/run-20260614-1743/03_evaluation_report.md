# Evaluation Report

## Status

`partial_pass`

The cleanup mechanism and hard guardrails pass, but the real entryway persona sample does not retain structured `coreNeeds/scenes/purchaseBarriers` after removing old-category and low-relevance labels.

## Metrics

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `personaRawAvailable` | `true` | `true` | pass |
| `personaJoinKeyCoverageRate` | `>= 0.90` | `1.0` | pass |
| `oldCategoryPersonaLeakageCount` | `0` | `0` | pass |
| `personaDemandStrengthLeakageCount` | `0` | `0` | pass |
| `categoryRelevantUserRate` | diagnostic | `1.0` | diagnostic |
| `categoryRelevantHistoryNoteRate` | diagnostic | `0.0202` | weak |
| `cleanPersonaSegmentCount` | `>= 1` or gap | `1` | pass |
| `merchantFilteredCount` | present | `13` | pass |

## Verification

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_xhs_persona_relevance_cleanup.py tests/test_social_persona_segments.py -q
→ 5 passed in 0.30s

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

The raw persona collection is connected and traceable. The cleanup layer successfully prevents old wig-category leakage and demand-strength leakage. However, the current upstream persona aggregation still uses hardcoded wig-oriented label maps, so after cleanup the entryway category keeps only keyword-level context (`入户地垫`, `玄关地垫`) and loses structured people/scenario/barrier labels.
