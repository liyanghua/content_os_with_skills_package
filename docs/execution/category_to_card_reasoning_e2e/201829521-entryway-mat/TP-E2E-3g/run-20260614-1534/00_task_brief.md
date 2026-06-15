# TP-E2E-3g Task Brief

## Task

`TP-E2E-3g：Category-aware Business Brief Validator`

## Objective

让 `business_brief` 验证器能按新品类配置验收入户地垫报告，而不是继续套用假发类目的 proof task 和旧链路 artifact 要求。同时分析当前 `business_brief.html` 没有正式机会的真实原因。

## Inputs

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/category_profile.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/opportunity_optimization_result.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/score_gate_result.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/action_candidate_matrix.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/action_quality_report.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.md`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.html`

## Outputs

- Category-aware `validate_business_brief.py`
- Updated business brief rendering for category-specific visual proof fallback
- Rebuilt entryway `business_brief.json/md/html`
- Rebuilt `business_brief_readability_report.json/md`
- Updated `run_eval_report.json`
- This execution document package

## Acceptance

- `validate_business_brief.py` passes for entryway-mat when brief is category-correct.
- Old category term leakage in JSON/MD/HTML is blocking.
- Low-score hidden opportunities are distinguished from missing/generated-failed opportunities.
- Validator does not require legacy reasoning/action-plan artifacts when current optimizer/P2 artifacts are present.

## Non-Goals

- Do not change opportunity scoring.
- Do not change the 70-point business brief visible threshold.
- Do not promote low-score candidates into visible formal opportunities.
- Do not implement TP-E2E-3h direct P1/P2 opportunity rendering.
- Do not implement TP-E2E-3i action-specific evidence tightening.

