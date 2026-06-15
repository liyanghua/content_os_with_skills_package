# Derived Task Packages

## TP-E2E-3a-1：XHS Persona Relevance Cleanup

Priority: `P0`

Source: `TP-E2E-3h`

Problem:

- XHS author persona raw has been collected and enters `social_persona_segments.json`, but the current persona summary can still mix low-relevance lifestyle notes or old-category terms.
- Persona/context should support audience and scenario lanes, but must not leak into `demandStrength` or create formal demand proof.

Acceptance:

- Generate `insight/social_persona_segments_clean.json`.
- Generate `insight/social_persona_relevance_report.json/md`.
- `oldCategoryPersonaLeakageCount = 0`.
- `personaJoinKeyCoverageRate >= 0.90`.
- `personaDemandStrengthLeakageCount = 0`.
- Output `categoryRelevantUserRate`, `categoryRelevantHistoryNoteRate`, and merchant/official account filter stats.

## TP-E2E-3a-2：Emergent Lane Candidate Builder

Priority: `P0`

Source: `TP-E2E-3h`

Depends on: `TP-E2E-3a-1`

Problem:

- Current entryway lane labels are still mostly `categoryBootstrap` / manual taxonomy.
- Cleaned XHS persona, direct comments, content, keyword proxy, shelf proxy, and reverse evidence need to produce auditable data-driven lane candidates before opportunity generation can become category-data-driven.

Acceptance:

- Generate `strategy/emergent_lane_candidates.json`.
- Generate `strategy/emergent_lane_review_report.md`.
- Generate `strategy/lane_taxonomy_merge_suggestions.json`.
- `emergentLaneCandidateCount >= 1` or explicit no-data gap.
- `candidateEvidenceGroundingRate >= 0.90`.
- `oldCategoryLaneLeakageCount = 0`.
- Every new lane has `needsHumanReview=true` and `relationToExistingLane`.

## TP-E2E-3i：Action-specific Evidence Tightening

Priority: `P1`

Source: `TP-E2E-3h`

Problem:

- The brief now explains the opportunity candidate, but action cards still reuse too much opportunity-level evidence.

Acceptance:

- `actionSpecificityRate >= 0.70`
- `actionEvidenceOverlapRate` decreases from `0.6667`
- Each action card has distinct action-specific evidence and rationale.

## TP-E2E-3j：Entryway Full Freshness Rebuild

Priority: `P1`

Source: `TP-E2E-3h`

Problem:

- `inputFreshnessPass=false`
- `staleArtifactCount=11`

Acceptance:

- Full rebuild or lineage reconciliation makes freshness state explainable.
- Stale count is 0, or each stale artifact has an accepted reason.

## TP-E2E-3k：Entryway Score Calibration And Proof Strength Upgrade

Priority: `P1`

Source: `TP-E2E-3h`

Problem:

- The score explanation is now visible, but it exposes that demand strength is only `36`.
- Need decide whether this is correct, too conservative, or caused by facts not being consumed into scoring.

Acceptance:

- Review how direct demand facts, XHS persona, scenario facts, shelf facts and negative expressions flow into score.
- Document formula and thresholds for entryway-mat.
- If changed, score gate tests prove the new score is grounded in facts.
