# Derived Task Packages

## TP-E2E-3a-1d：Audience Persona Group Precision Tightening

Priority: P1 non-blocking.

Source: TP-E2E-3a-1c evaluation.

Problem:

The initial audience persona group builder uses deterministic term rules. It is traceable and passes the context-layer acceptance target, but some broad home-decor terms can include adjacent non-entryway notes.

Scope:

- Require each matched note to include:
  - at least one group-specific audience/scenario term, and
  - at least one hard entryway-mat category term.
- Add per-group precision diagnostics:
  - `hardCategoryTermCoverageRate`
  - `broadHomeDecorOnlyNoteCount`
  - `excludedBroadContextNoteCount`
- Keep groups context-only.

Inputs:

- `insight/audience_persona_groups.json`
- `collection/xhs_user_posted_notes_*.jsonl`
- `strategy/category_profile.json`
- `strategy/lane_taxonomy_resolved.json`

Outputs:

- updated `insight/audience_persona_groups.json`
- updated `insight/audience_persona_groups_report.md`

Acceptance:

- `hardCategoryTermCoverageRate >= 0.80` for each displayed group, or explicit data gap.
- `oldCategoryPersonaLeakageCount = 0`.
- `personaGroupDemandStrengthLeakageCount = 0`.

Blocking:

- Not blocking TP-E2E-3a-2 if TP-E2E-3a-2 keeps groups as weak context and requires direct demand evidence separately.
