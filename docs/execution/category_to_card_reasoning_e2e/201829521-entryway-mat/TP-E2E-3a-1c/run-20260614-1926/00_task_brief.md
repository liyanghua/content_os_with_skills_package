# TP-E2E-3a-1c Task Brief

## Task

`TP-E2E-3a-1c：Audience Persona Group Builder`

## Objective

把 TP-E2E-3a-1a 产出的属性分布、类目化需求/场景/顾虑标签和 XHS 作者历史笔记，进一步聚合成业务可读的人群画像分组。

## Inputs

- `insight/social_persona_segments_clean.json`
- `insight/social_persona_relevance_report.json`
- `collection/xhs_user_info_*.jsonl`
- `collection/xhs_user_posted_notes_*.jsonl`
- `strategy/category_profile.json`
- `strategy/lane_taxonomy_resolved.json`

## Outputs

- `insight/audience_persona_groups.json`
- `insight/audience_persona_groups_report.md`
- New builder / validator scripts under `skills/core/social-persona-segments/scripts/`
- Tests

## Acceptance

- `audiencePersonaGroupCount >= 1`
- `personaGroupEvidenceCoverageRate >= 0.90`
- Each group includes `userCount`, `historyNoteCount`, `interactionTotal`, `attributeDistribution`, `coreNeeds`, `scenes`, `purchaseBarriers`, `supportingUserRefs`, and `supportingNoteRefs`.
- `oldCategoryPersonaLeakageCount = 0`
- `personaGroupDemandStrengthLeakageCount = 0`
- Groups use `proofPower=context`, not direct demand proof.

## Non-Goals

- 不生成 emergent lane candidates。
- 不修改 `lane_taxonomy_resolved.json`。
- 不修改 score gate、business brief 或机会阈值。
- 不编造年龄、性别、职业、收入、家庭结构。
