# Derived Task Packages

## TP-E2E-3h：Direct P1/P2 Opportunity Brief Rendering

Priority: `P0`

Source: `TP-E2E-3g`

Problem:

- P1 creates one validated optimizer opportunity, but score 36 hides it from formal opportunity display.
- Current HTML does not explain the hidden candidate well enough for business review.

Acceptance:

- Brief displays a clear low-score/candidate explanation section.
- Candidate display includes score, hidden reason, lane summary, missing proof tasks and proof-next actions.
- Candidate display does not violate the 70-point formal opportunity threshold.
- No old category term leakage.

## TP-E2E-3i：Action-specific Evidence Tightening

Priority: `P1`

Source: `TP-E2E-3g`

Problem:

- `actionSpecificityRate = 0.3333`
- `actionEvidenceOverlapRate = 0.6667`

Acceptance:

- `actionSpecificityRate >= 0.70`
- `actionEvidenceOverlapRate` decreases from baseline.
- Each action card separates opportunity evidence from action-specific evidence.

## TP-E2E-3j：Entryway Full Freshness Rebuild

Priority: `P1`

Source: `TP-E2E-3g`

Problem:

- `inputFreshnessPass=false`
- `staleArtifactCount=11`
- `strategy/category_profile.json` lacks lineage.

Acceptance:

- Full E2E rebuild produces `inputFreshnessPass=true`.
- Stale artifact count is 0 or each stale item has a documented accepted reason.
- Category profile lineage is added or explicitly exempted.

