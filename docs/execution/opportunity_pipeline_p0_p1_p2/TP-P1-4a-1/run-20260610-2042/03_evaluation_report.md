# 03 Evaluation Report

## Summary

本轮评估结论：`passed`。

`demandConcentrations[0].summary` 已从表情/语气 token 改为业务需求词：

```text
用户原话需求集中在：链接、贵、自然、掉、发际线、头顶。
```

并新增：

- `businessDemandTerms[]`
- `filteredNoiseTerms[]`
- `termEvidenceStats[]`

## Acceptance Metrics

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `demandSummaryNoiseLeakageCount` | `0` | `0` | pass |
| `businessDemandTermsCount` | `>= 3` | `11` | pass |
| `filteredNoiseTermsCount` | `> 0` | `10` | pass |
| `termEvidenceStatsCount` | `> 0` | `11` | pass |
| `purchaseBarrierCount` | `>= 1` | `6` | pass |
| `keywordDemandSignalCount` | `>= 3` | `5` | pass |
| optimizer validated opportunities | no regression | `1` | pass |
| optimizer duplicate variants | no regression | `2` | pass |

## Test Results

| Command | Expected | Actual | Status |
|---|---|---|---|
| `content-os/.venv/bin/python -m pytest tests/test_insight_findings.py::test_demand_concentration_filters_emotion_tokens_and_prioritizes_business_terms -q` before implementation | fail | `KeyError: 'businessDemandTerms'` | red confirmed |
| same test after implementation | pass | `1 passed` | pass |
| `content-os/.venv/bin/python -m pytest tests/test_insight_findings.py -q` | pass | `3 passed` | pass |
| `content-os/.venv/bin/python -m pytest tests/test_insight_findings.py tests/test_normalized_fact_matrix.py tests/test_opportunity_vector_optimizer.py -q` | pass | `15 passed` | pass |
| WIG optimizer build | pass | `overallPass=True validated=1 duplicateVariants=2` | pass |
| optimizer validator | pass | `OK opportunity vector optimizer outputs valid` | pass |
| `content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py` | pass | `ok: 42 manifests validated` | pass |
| `content-os/.venv/bin/python skills/adapters/hermes_loader.py --check` | pass | `ok (check); drift=0` | pass |
| `content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check` | pass | `ok (check); drift=0` | pass |

## Boundary Checks

| Boundary | Result |
|---|---|
| 不让情绪 token 进入 demand summary | pass |
| keyword proxy 仍不进入 direct demand | pass |
| 不输出 opportunity score | pass |
| 不输出 action card | pass |
| 不改变现有机会分组 | pass |

## Review Notes

当前排序仍偏规则型：`链接` 和 `贵` 因命中数高排在前面。后续 `TP-P1-4a` 可继续引入更完整的 TF-IDF、IDF、用户数、笔记数和业务词分组，让 `自然/厚重/怕假发感/色差/掉` 这类质量顾虑和 `链接/色号` 这类购买入口需求可分桶展示。
