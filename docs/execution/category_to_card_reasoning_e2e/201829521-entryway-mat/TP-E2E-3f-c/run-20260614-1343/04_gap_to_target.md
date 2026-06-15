# Gap To Target

Status: `partial_pass`

## Closed Gaps

1. `collection/raw_data_manifest.json` now contains both XHS content/comment and XHS persona sources.
2. Manifest validator passes against the unified manifest.
3. XHS user persona raw now produces `social_persona_segments.json`.
4. EvidencePack contains `socialPersonaEvidence`.
5. Normalized fact matrix contains `audienceFacts` and `scenarioFacts`.
6. Opportunity optimizer produces one validated entryway-mat opportunity and seven candidates.
7. Action evaluation produces three `action_ready` actions bound to the validated opportunity.

## Remaining Gaps

### G1: Category-aware business brief validator is not ready

`validate_business_brief.py` still expects wig-specific proof tasks. This creates false failures for entryway-mat.

Impact:

- Blocks clean business brief validation for new categories.
- Produces confusing error text such as `真人试戴前后对比` and `发缝/网底近景`.

### G2: Old category terms still leak into JSON fallback material todo

Quick scan:

```text
business_brief.json: 真人试戴=1, 发缝=1, 网底=1
business_brief.md/html: no hits for the checked old-category terms
```

Impact:

- Visible report is mostly clean, but machine JSON still violates category portability.

### G3: Action-specificity remains low

`actionSpecificityRate = 0.3333`, `actionEvidenceOverlapRate = 0.6667`.

Impact:

- Actions are ready by current readiness rules, but action-specific evidence is still too close to opportunity evidence.

### G4: Freshness gate remains false

`inputFreshnessPass=false`.

Likely reason:

- Some legacy artifacts still lack lineage or expected upstream refs.
- Business brief still references missing legacy chain files.

### G5: reverseEvidenceFacts is zero

`normalized_fact_matrix.quality.reverseEvidenceCount = 0`, though L2 reverse coverage reports attached reverse/gap coverage at opportunity level.

Impact:

- Fact-layer reverse evidence and opportunity-level reverse/gap accounting are not yet fully aligned.

## Does This Block Next Step?

No for P1/P2 data flow review: manifest reconciliation and persona ingestion are working.

Yes for final category E2E acceptance: G1, G2, and G3 must be handled before declaring the new-category brief production-ready.
