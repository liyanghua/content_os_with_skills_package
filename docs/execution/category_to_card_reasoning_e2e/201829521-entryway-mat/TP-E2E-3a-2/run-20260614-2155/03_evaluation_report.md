# Evaluation Report

## Status

`partial_pass`

Core artifact generation and hard validation passed. The run is intentionally not marked full `passed` because the output contains review-only context/proxy lanes that still require human merge/promotion decisions before opportunity generation should consume them as stable lanes.

## Metrics

| metric | target | actual | status |
|---|---:|---:|---|
| `emergentLaneCandidateCount` | `>= 1` | `21` | pass |
| `emergentLaneTraceCoverageRate` | `>= 0.90` | `1.0` | pass |
| `candidateEvidenceGroundingRate` | `>= 0.90` | `1.0` | pass |
| `candidateWithoutEvidenceCount` | `0` | `0` | pass |
| `oldCategoryLaneLeakageCount` | `0` | `0` | pass |
| `emergentLaneHumanReviewRequiredRate` | `1.0` | `1.0` | pass |
| `proxyOnlyEmergentLaneCount` | diagnostic | `5` | diagnostic |
| `directSupportedEmergentLaneRate` | diagnostic | `0.0952` | diagnostic |
| `dataDrivenLanePromotionRate` | diagnostic | `0.0` | expected |

## Verification Commands

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_emergent_lane_candidate_builder.py -q
Result: 1 passed

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_emergent_lane_candidate_builder.py tests/test_opportunity_vector_optimizer.py tests/test_audience_persona_groups.py -q
Result: 16 passed

python3 skills/core/opportunity-vector-optimizer/scripts/validate_emergent_lane_candidates.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
Result: ok: emergent lane candidates valid

python3 skills/adapters/validate_skill_manifests.py
Result: ok: 43 manifests validated

python3 skills/adapters/hermes_loader.py --check
Result: ok (check); drift=0

python3 skills/adapters/openclaw_loader.py --check
Result: ok (check); drift=0
```

Leakage scan:

```text
rg -n "发量|发缝|网底|试戴|假发|高颅顶|遮白发|demandStrength" ...
Result: no matches
```

## Interpretation

- 人群画像和场景结构已经进入可计算候选层，但默认是 `context_only`。
- 关键词和货架规模进入 `proxy_only`，不会被误用为 direct demand。
- 当前 direct-supported 候选较少，说明后续正式机会生成仍需要继续依赖评论/内容原话证据和反向证据组合，而不能把画像和关键词直接升格。
