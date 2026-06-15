# 04 Gap To Target

Run: `run-20260612-1439`

## Blocking Gaps

### G1：Own Product Boundary Pending

Need:

- ownBrandNames
- ownShopIds
- ownGoodsCandidates

Impact:

- Cannot compute reliable ownCoverage.
- Cannot bind action targetObjects.
- Cannot decide whether actions are for own goods or competitor benchmark.

Blocks:

- E2E-3 own coverage
- P2 action target object specificity

### G2：DataAPI Not Called

Need:

- keyword metrics
- hot/speed goods
- price band
- own goods
- reviews / Q&A if available

Impact:

- Keyword plan has no real ranking.
- Shelf collection plan is not executable enough.
- Lane taxonomy has no evidence support.

Blocks:

- E2E-2 raw manifest
- E2E-3 EvidencePack and findings

## Non-blocking Gaps

### G3：Lane Taxonomy Needs Review

Current draft is usable as collection and reasoning configuration, but cannot prove opportunities.

Need:

- Human review of lane naming.
- Data evidence after E2E-2.

### G4：Content Query Scope Needs Review

Need:

- Decide whether XHS and DY use same trigger keywords.
- Decide whether to include kitchen/bathroom/pet scenarios in first collection.

## Risks

- If own boundary remains absent, P2 action cards will remain `data_needed`.
- If only keyword proxy is collected, opportunity cards must not be validated.
- If lane taxonomy is not reviewed, emergent lane suggestions must be marked `needsHumanReview=true`.
