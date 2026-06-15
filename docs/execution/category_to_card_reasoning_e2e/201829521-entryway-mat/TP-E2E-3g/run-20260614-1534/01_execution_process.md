# Execution Process

## Root Cause Investigation

The current brief looked empty because no formal opportunity card appeared in the visible HTML. Tracing the chain showed this is not an optimizer generation failure:

- `insight/opportunity_optimization_result.json`
  - `validatedOpportunities = 1`
  - validated opportunity: `lane_opportunity_purchase_entry`
  - title: `购买入口需求：链接`
  - `optimizationScore = 0.3628`
- `opportunity/score_gate_result.json`
  - `rankedOpportunityCards = 1`
  - score band: `low`
  - `baseWeightedScore = 0.3628`
- `opportunity/business_brief.json`
  - score mapped to `36`
  - `visibilityPolicy.minVisibleOpportunityScore = 70`
  - `visibleInBusinessBrief = false`
  - `hiddenReason = score_below_threshold`
  - `opportunityGroups.validatedOpportunities = []`
  - `opportunityGroups.candidateOpportunities = 1`

Conclusion: the opportunity exists in P1/score artifacts, but it is hidden from the formal opportunity section because the visible threshold is 70 and this opportunity scores 36.

## Code Changes

### Validator

Modified `skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py`:

- Load `strategy/category_profile.json`.
- Derive old-category forbidden terms from `riskBoundaries.oldCategoryForbiddenTerms`.
- Treat wig-specific legacy proof words such as `真人试戴 / 发缝 / 网底` as leakage for non-wig categories.
- Scan JSON, MD and HTML for old category term leakage.
- Add `low_score_hidden_only` mode.
- In low-score hidden mode, do not require visible formal opportunity labels, rating dimensions, action cards or full opportunity detail sections.
- In optimizer/P2 mode, do not require legacy refs such as `reasoningCardReportRef`, `actionPlanRef`, `blueprintRef`, `canvasViewRef` and `resolvedParameterPackRef`.
- Keep `scoreGateRef` required.
- Keep visible engineering-token checks.

### Builder

Modified `skills/core/opportunity-reasoning-report/scripts/build_business_brief.py`:

- Pass `category_profile` into `build_opportunity_groups`.
- Pass `category_profile` into `missing_proof_tasks`.
- Replace hardcoded visual proof fallback:

```text
真人试戴前后对比、发缝/网底近景、真实评价/买家秀
```

with category proof standards. For entryway-mat this now renders:

```text
防滑证明、真实使用场景、材质/底部结构
```

### Tests

Modified `tests/test_business_brief_contract.py`:

- Added a low-score hidden entryway fixture accepted by validator.
- Added a leakage fixture that injects `真人试戴前后对比` and must fail validator.

## Commands

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_business_brief_contract.py \
  -k "category_low_score_hidden or old_category_term_leakage" -q
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/opportunity-reasoning-report/scripts/build_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_business_brief_contract.py -q
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --fixture-id entryway_mat_201829521
```

