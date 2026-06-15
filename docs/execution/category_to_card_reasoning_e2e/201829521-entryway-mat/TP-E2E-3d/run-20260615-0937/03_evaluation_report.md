# Evaluation Report

## Tests

Passed:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_evidence_pack_mapping.py -q
```

Result: `21 passed`

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_normalized_fact_matrix.py -q
```

Result: `5 passed`

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_shelf_collection_runner_contract.py -q
```

Result: `12 passed`

## Validators

Passed:

- `validate_opportunity_vector_optimizer.py`
- `validate_action_evaluation.py`
- `validate_opportunity_standard_gate.py`
- `validate_opportunity_insight_report.py`
- `validate_e2e_business_brief.py`
- `validate_runtime_card_artifacts.py`
- `validate_open_llm_wiki_export.py`

## Metrics

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `ownCoverageFacts` | `> 0` | `2` | pass |
| `enterpriseEvidence` | `> 0` | `2` | pass |
| `ownGoodsExcludedFromCompetitorCount` | `> 0` | `9` | pass |
| `missingJoinKeyCount` | `0` | `0` | pass |
| `action target own goods bound` | yes | `896924077268 / 983239253951` | pass |
| `business brief formal opportunities` | review | `0` | unchanged |
| live top300 raw refreshed | yes | blocked by environment approval | gap |

## Opportunity And Action Impact

Optimizer:

- `validatedOpportunities = 1`
- `candidateOpportunities = 7`
- `overallPass = true`

Standard gate:

- `opportunityCandidateCount = 0`
- `dataNeededCount = 10`
- `oldCategoryOpportunityLeakageCount = 0`

Action evaluation:

- `actionCandidateCount = 3`
- `targetObjectSpecificityRate = 1.0`
- `actionSpecificityRate = 0.3333`
- `actionEvidenceOverlapRate = 0.6667`

Interpretation:

TP-E2E-3d 修复了自有/竞品对象绑定，但没有让正式机会直接出现。标准门槛仍认为 10 个 scene gate 需要补数据。
