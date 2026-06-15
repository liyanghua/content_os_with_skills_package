# 03 Evaluation Report

Run: `run-20260612-1439`  
Status: `partial_pass`

## Metrics

| Metric | Target | Actual | Status | Notes |
|---|---:|---:|---|---|
| `categoryIdentityPresent` | `true` | `true` | pass | Category name/id and industry are present. |
| `tenantRuntimeConfigPresent` | `true` | `true` | pass | Required `.env` keys are present. Values hidden. |
| `businessGoalDefined` | `true` | `true` | pass | Comprehensive opportunity discovery declared. |
| `forbiddenClaimListPresent` | `true` | `true` | pass | High-risk claims listed. |
| `ownCompetitorBoundaryReviewed` | `true or gap` | `gap` | partial | Own/competitor boundary requires human review. |
| `categoryProfileRequiredFieldCoverageRate` | `>= 0.90` | `0.91` | pass | Missing own goods/shop fields. |
| `triggerKeywordPlanCoverageRate` | `>= 0.90` | `0.90` | pass | Metrics pending. |
| `mustCollectKeywordMetricCoverageRate` | `>= 0.90 or gap` | `not_available` | partial | DataAPI not called. |
| `shelfCollectionPlanExecutableRate` | `>= 0.90` | `0.75` | fail_expected | Own goods blocked; API not called. |
| `laneTaxonomyReviewStatus` | `approved or emergent_needed` | `draft_needs_human_review` | partial | Draft generated, needs business review. |
| `oldCategoryTermLeakageCount` | `= 0` | `0` | pass | Old terms appear only in guardrail context. |
| `sampleDataSubstitutionCount` | `= 0` | `0` | pass | No sample data was used as real data. |

## Verification Commands

```bash
rg -n "入户地垫|201829521|防滑|吸水|刮泥|门缝高度" \
  projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 -m json.tool \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/category_profile.json
```

## Result

`partial_pass`

Reason:

- E2E-0 is sufficient for review.
- E2E-1 draft artifacts exist and are internally consistent.
- DataAPI metrics, raw collection, own goods and competitor review are still missing.
