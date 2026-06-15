# Derived Task Packages

## TP-E2E-3a-1a：Category-aware Persona Label Rebuild

Priority: `P0`

Source: `TP-E2E-3a-1`

Problem:

- Cleanup removed old-category persona labels correctly, but the remaining entryway persona context is too thin.
- Current upstream persona aggregation still uses fixed wig-oriented label dictionaries.

Acceptance:

- Rebuild persona `coreNeeds/scenes/purchaseBarriers` from raw XHS posted notes using:
  - `strategy/category_profile.json`
  - `strategy/trigger_keyword_plan.json`
  - `strategy/lane_taxonomy_resolved.json`
  - negative expression lexicon / category proof standards
- `oldCategoryPersonaLeakageCount = 0`.
- `cleanCoreNeeds` or `cleanScenes` is non-empty for entryway if raw evidence supports it.
- `categoryRelevantHistoryNoteRate` improves or the report explains why raw notes are genuinely weak.
- Still no `demandStrength` in persona segment business content.

## TP-E2E-3a-2：Emergent Lane Candidate Builder

Priority: `P0`

Source: `TP-E2E-3a-1`

Depends on:

- `TP-E2E-3a-1`
- Optional but recommended: `TP-E2E-3a-1a`

Acceptance:

- Consume `insight/social_persona_segments_clean.json`, not raw `social_persona_segments.json`.
- Generate `strategy/emergent_lane_candidates.json`.
- Generate `strategy/emergent_lane_review_report.md`.
- Mark persona-supported lane candidates as weak/context-only when clean persona only has keyword refs.
