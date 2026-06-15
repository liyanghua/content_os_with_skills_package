# Evaluation Report

## 单测

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_shelf_evidence_candidates_full_contract.py tests/test_evidence_pack_mapping.py tests/test_normalized_fact_matrix.py tests/test_e2e_business_brief_direct_renderer.py tests/test_entryway_goal_70_action_audit.py -q
```

结果：`41 passed in 0.97s`

## Validator

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_standard_gate.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/validate_opportunity_insight_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/validate_e2e_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

结果：

- `ok: opportunity standard gate valid`
- `ok: opportunity insight report valid`
- `ok: e2e business brief valid`

## G70 Audit

| Metric | Actual | Target | Status |
| --- | ---: | --- | --- |
| `formalOpportunityCount` | 10 | `>= 1` | passed |
| `maxFormalOpportunityScore` | 100 | `> 70` | passed |
| `businessBriefVisibleOpportunityCount` | 10 | `>= 1` | passed |
| `visibleActionCardCount` | 3 | `>= 3` | passed |
| `visibleActionCardsWithSpecificCauseAnalysis` | 1 | `>= 3` | failed |
| `actionSpecificityRate` | 0.3333 | `>= 0.85` | failed |
| `actionEvidenceOverlapRate` | 0.6667 | `<= 0.10` | failed |
| `targetObjectSpecificityRate` | 1.0 | `== 1.0` | passed |
| `validationMetricCoverageRate` | 1.0 | `== 1.0` | passed |
| `oldCategoryOpportunityLeakageCount` | 0 | `== 0` | passed |
| `oldCategoryTermLeakageCount` | 0 | `== 0` | passed |

结论：G70-2 通过本任务目标。正式机会已经出现，且 `>70` 目标已满足；总目标仍未完成，原因是动作专属依据不足。

## L2 Eval

```bash
python3 skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 --fixture-id entryway_mat_201829521
```

结果：`overallPass=False`

关键 L2：

- `opportunityQuality.distinctOpportunityRate = 1.0`
- `opportunityQuality.reverseEvidenceCoverageRate = 1.0`
- `opportunityQuality.reverseEvidenceAttachedRate = 1.0`
- `opportunityQuality.ownCoverageFalseOpportunityCount = 0`
- `actionExecutability.actionSpecificityRate = 0.3333`
- `actionExecutability.actionEvidenceOverlapRate = 0.6667`

L2 的 `briefQuality.actionCardCount=0` 仍在使用旧 brief 结构读取方式，后续需要单独处理。
