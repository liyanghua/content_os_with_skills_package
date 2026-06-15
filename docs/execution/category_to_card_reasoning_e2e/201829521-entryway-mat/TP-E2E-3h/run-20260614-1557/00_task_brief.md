# TP-E2E-3h Task Brief

## Task

`TP-E2E-3h：Direct P1/P2 Opportunity Brief Rendering`

## Objective

让 `business_brief.html` 在没有达到 70 分正式机会时，仍然能直接展示 P1/P2 产出的低分候选机会，并解释清楚为什么当前分数是 `36分`、为什么没有进入正式机会。

## Inputs

- `insight/opportunity_optimization_result.json`
- `opportunity/score_gate_result.json`
- `opportunity/action_candidate_matrix.json`
- `opportunity/action_quality_report.json`
- `strategy/category_profile.json`
- TP-E2E-3g category-aware validator changes

## Outputs

- Updated `build_business_brief.py`
- Updated `tests/test_business_brief_contract.py`
- Rebuilt `business_brief.json/md/html`
- Rebuilt `business_brief_readability_report.json/md`
- Rebuilt `eval/run_eval_report.json`

## Acceptance

- `business_brief.html` 不再只显示 `暂无结论`。
- 低于 70 分的机会不进入正式机会，但进入 `待补证候选机会`。
- 候选卡展示：
  - 当前分数 `36分`
  - `低于70分可见阈值`
  - `评分为什么是 36 分`
  - score gate 维度分
  - optimizer score trace
  - required evidence / reverse evidence
  - lane summary
- 不泄露旧假发类目词。
- validator 通过。

## Non-Goals

- 不修改 score gate 评分。
- 不把 `36分` 候选包装成正式机会。
- 不修改 `minVisibleOpportunityScore=70`。
- 不解决 action specificity。
- 不清理 freshness 全链路 stale artifact。

