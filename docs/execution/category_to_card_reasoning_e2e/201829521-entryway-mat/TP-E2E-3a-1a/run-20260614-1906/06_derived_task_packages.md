# Derived Task Packages

## TP-E2E-3a-1b：Persona TF-IDF Ranking Calibration

Priority: `P2`

Source: `TP-E2E-3a-1a`

Problem:

- Current rebuild ranking uses deterministic term matching and simple tf/interaction ordering.
- It is useful enough for context recovery but not yet a calibrated TF-IDF model.

Acceptance:

- Compute corpus-level `idf` for rebuilt labels and terms.
- Filter broad category stopwords such as `地`.
- Report top labels by `tfIdfScore`, `noteCount`, `userCount`, and `interactionTotal`.

## TP-E2E-3a-1c：Audience Persona Group Builder

Priority: `P0`

Source: `TP-E2E-3a-1a`

Problem:

- TP-E2E-3a-1a restored category-aware needs/scenes/barriers, and clean persona contains gender/age/region distributions.
- It still does not generate business-readable audience persona groups such as `新家装修/玄关软装用户`, `宠物家庭入户清洁用户`, or `浴室/湿区防滑吸水用户`.

Acceptance:

- Generate `insight/audience_persona_groups.json`.
- Generate `insight/audience_persona_groups_report.md`.
- `audiencePersonaGroupCount >= 1` or explicit no-data gap.
- `personaGroupEvidenceCoverageRate >= 0.90`.
- Each group includes `userCount`, `historyNoteCount`, `interactionTotal`, `attributeDistribution`, `coreNeeds`, `scenes`, `purchaseBarriers`, `supportingUserRefs`, and `supportingNoteRefs`.
- `oldCategoryPersonaLeakageCount = 0`.
- `personaGroupDemandStrengthLeakageCount = 0`.
- Groups are `proofPower=context`, not direct demand proof.

## TP-E2E-3a-2：Emergent Lane Candidate Builder

Priority: `P0`

Source: `TP-E2E-3a-1a`

Depends on:

- `TP-E2E-3a-1c`

Acceptance:

- Consume `insight/social_persona_segments_clean.json`.
- Consume `insight/audience_persona_groups.json`.
- Generate `strategy/emergent_lane_candidates.json`.
- Generate `strategy/emergent_lane_review_report.md`.
- Persona-supported candidates are marked `proofPower=context`.
