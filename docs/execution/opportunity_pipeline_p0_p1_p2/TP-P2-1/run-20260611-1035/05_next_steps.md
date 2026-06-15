# TP-P2-1 Next Steps

## Recommendation

Stop for user review.

## Next Task If Approved

`TP-P2-2：action_candidate_matrix 产物`

Expected scope:

- Consume `OpportunityOptimizationResult.verifiableActionCandidates[]`.
- Consume `EvidencePack 2.0`, `NormalizedFactMatrix`, and `ScoreGateResult`.
- Generate `opportunity/action_candidate_matrix.json`.
- For each action intent, create an `actionCandidate` with:
  - `actionId`
  - `opportunityId`
  - `actionType`
  - `sourceActionIntentRef`
  - `targetObjects[]`
  - `benchmarkObjects[]`
  - `actionEvidenceBundle`
  - `dataRequirements[]`
  - `analysisNeeded[]`
  - `executionBoundary`
  - `validationMetric`
  - `exitCriteria`
  - `readinessSeed`

## Caution For TP-P2-2

Do not mark readiness yet. TP-P2-2 can carry `readinessSeed`, but final readiness belongs to TP-P2-3.

Do not let `opportunity-action-plan` or `business_brief` consume partial P2 output until `action_quality_report` exists.
