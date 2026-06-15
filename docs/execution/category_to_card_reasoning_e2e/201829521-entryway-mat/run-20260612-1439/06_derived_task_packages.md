# 06 Derived Task Packages

Run: `run-20260612-1439`

## TP-E2E-2a：DataAPI Keyword And Shelf Raw Collection

Priority: P0 blocking for E2E-3

Source:

- G2 DataAPI not called.

Scope:

- Use `trigger_keyword_plan.json` and `shelf_collection_plan.json`.
- Call keyword metrics, hot/speed goods, price band and reviews/Q&A if available.
- Generate raw manifests and gap report.

Acceptance:

- `rawManifestPresent = true`
- `shelfManifestPresent = true`
- `mustCollectKeywordRawCoverageRate >= 0.80 or explicit gap`
- `sampleDataSubstitutionCount = 0`

## TP-E2E-0a：Own And Competitor Boundary Review

Priority: P0 blocking for action target specificity

Source:

- G1 Own product boundary pending.

Scope:

- Confirm ownBrandNames.
- Confirm ownShopIds.
- Confirm ownGoodsCandidates.
- Confirm must-include and excluded competitors.

Acceptance:

- `ownCompetitorBoundaryReviewed = true`
- shelf plan `own_goods` no longer blocked by boundary review

## TP-E2E-1a：Lane Taxonomy Business Review

Priority: P1

Source:

- G3 lane taxonomy needs review.

Scope:

- Review audience, scenario, problem, material/craft, style and proof standard lanes.
- Decide whether to approve draft lanes or mark some as emergent-only.

Acceptance:

- `laneTaxonomyReviewStatus = approved` or explicit `emergent_needed`

## TP-E2E-1b：Content Query Review

Priority: P1

Source:

- G4 content query scope needs review.

Scope:

- Decide XHS/DY query set.
- Decide whether kitchen/bathroom/pet scenarios are in first collection.

Acceptance:

- content queries added to category profile or trigger keyword plan

## TP-E2E-3a：Data-driven Emergent Lane Discovery

Priority: P1 after E2E-2 raw collection and E2E-3 fact/findings generation

Source:

- User requested explicit E2E-3a placement for data-driven emergent lane discovery.
- Current E2E-1 lane taxonomy is only `manual_bootstrap`.

Scope:

- Consume `evidence/evidence_pack.json`, `insight/normalized_fact_matrix.json`, and `insight/insight_findings.json`.
- Extract emergent lane candidates from direct demand, content/comment scenarios, persona context, keyword/shelf proxy and reverse evidence.
- Generate `strategy/emergent_lane_candidates.json`.
- Generate `strategy/emergent_lane_review_report.md`.
- Update lane taxonomy only for human-reviewed accepted lanes.

Acceptance:

- `emergentLaneCandidateCount >= 1` or explicit no-data gap.
- `emergentLaneTraceCoverageRate >= 0.90`.
- `emergentLaneHumanReviewRequiredRate = 1.0` for new lanes.
- `proxyOnlyEmergentLaneCount` recorded.
- `oldCategoryTermLeakageCount = 0`.

Boundary:

- Emergent lanes can support candidate discovery but cannot directly create validated opportunities.
- TF-IDF high score is not demand validation.
