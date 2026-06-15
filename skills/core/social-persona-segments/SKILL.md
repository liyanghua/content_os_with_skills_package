---
name: social-persona-segments
description: "Use when aggregating XHS user profile and posted-note raw data into optional social persona segments for audience and scenario lane support."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, persona, xhs]
    related_skills: [data-collection, evidence-pack, opportunity-vector-optimizer, opportunity-reasoning-report]
---

# Social Persona Segments

## Overview

This skill aggregates XHS content-side user profiles and posted-note history into
`insight/social_persona_segments.json`.

It is an optional fact-layer input. It helps downstream skills understand
audience lanes, scenario preferences, and content-expression preferences. It
does not create opportunity cards, scores, GAPs, action status, or verified
demand evidence.

## Inputs

```text
collection/raw_data_manifest.json
collection/xhs_user_info_*.jsonl
collection/xhs_user_posted_notes_*.jsonl
strategy/category_profile.json optional
```

## Output

```text
insight/social_persona_segments.json
insight/social_persona_segments_clean.json optional cleanup output
insight/social_persona_relevance_report.json optional cleanup report
insight/social_persona_relevance_report.md optional cleanup report
insight/audience_persona_groups.json optional audience group output
insight/audience_persona_groups_report.md optional audience group report
```

## Guardrails

- XHS only for this version; DY collection remains unchanged.
- Filter brand, buyer, official seller, and merchant-like accounts from ordinary
  consumer persona samples.
- User history notes support `audienceLaneSupport` and `scenarioPreference`;
  they must never become `demandStrength`.
- Missing profile fields stay missing. Do not infer gender, age, red_id, home
  page, or historical notes that raw data did not provide.

## Acceptance Checklist

After XHS raw collection is uploaded, build and validate:

```bash
python3 skills/core/social-persona-segments/scripts/build_social_persona_segments.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

python3 skills/core/social-persona-segments/scripts/validate_social_persona_segments.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

`insight/social_persona_segments.json` passes acceptance when:

- `segments[]` is non-empty for a completed persona collection run.
- `sourcePlatform` is `xhs`.
- `quality.sampleUserCount > 0`.
- `quality.sampledHistoryNoteCount >= 8` for a minimally useful persona sample.
- `quality.filteredMerchantCount` is present, even when it is `0`.
- The segment contains useful `coreNeeds`, `scenes`, `purchaseBarriers`, and `keywords`.
- `sampledUsers[].historyNoteCount` is greater than `0` for sampled users.
- `evidenceRoles` includes `audienceLaneSupport`, `scenarioPreference`, and `contentExpressionPreference`.
- The payload does not contain `demandStrength`.

If `segments[]` is empty, check these causes before using persona data downstream:

- `collection/raw_data_manifest.json` has no XHS source.
- `userProfileFiles[]` or `userPostedNoteFiles[]` are missing, not `available`, or point to files that do not exist.
- JSONL record counts do not match manifest `recordCount`.
- All candidates were filtered as brand, buyer, official seller, or merchant-like accounts.
- Posted notes are outside the configured `timeWindowDays`.
- Posted notes have too little category/lane relevance to satisfy the hybrid selection policy.

Persona segments are optional. Missing or empty persona segments should create data gaps, not block evidence-pack, opportunity-vector, reasoning report, or business brief generation.

## Relevance Cleanup Before Emergent Lane Discovery

When XHS persona signals will be used for data-driven emergent lane discovery,
run the cleanup step after building `insight/social_persona_segments.json`.

```bash
python3 skills/core/social-persona-segments/scripts/build_xhs_persona_relevance_cleanup.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/social-persona-segments/scripts/validate_xhs_persona_relevance_cleanup.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

This writes:

```text
insight/social_persona_segments_clean.json
insight/social_persona_relevance_report.json
insight/social_persona_relevance_report.md
```

Acceptance:

- `personaRawAvailable = true` when XHS persona collection is enabled.
- `personaJoinKeyCoverageRate >= 0.90`.
- `oldCategoryPersonaLeakageCount = 0`.
- `personaDemandStrengthLeakageCount = 0`.
- `categoryRelevantUserRate` and `categoryRelevantHistoryNoteRate` are present.
- `merchantFilteredCount` is present.

The cleanup artifact is the only persona input allowed for emergent lane
candidate generation. The raw `social_persona_segments.json` remains a factual
aggregation artifact and must not be edited to hide data quality problems.

## Audience Persona Groups

After cleanup has passed, build business-readable audience persona groups before
data-driven emergent lane discovery:

```bash
python3 skills/core/social-persona-segments/scripts/build_audience_persona_groups.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/social-persona-segments/scripts/validate_audience_persona_groups.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

This writes:

```text
insight/audience_persona_groups.json
insight/audience_persona_groups_report.md
```

Acceptance:

- `audiencePersonaGroupCount >= 1` when XHS persona history notes are available.
- `personaGroupEvidenceCoverageRate >= 0.90`.
- `oldCategoryPersonaLeakageCount = 0`.
- `personaGroupDemandStrengthLeakageCount = 0`.
- Each group has `sourcePlatform=xhs`, `proofPower=context`, user refs, note refs,
  attribute distribution, and at least one bound `coreNeeds` or `scenes` label.
- Each group has a `dominantPersonaGroup` built from the top observed gender,
  age tag, and region plus the group label, for example
  `女 · Age 30 · 浙江 · 新家装修/玄关软装用户`.
- Keep exact gender-age-region combinations in `attributeCombinationDistribution`
  for audit. Do not let a larger missing-age exact combination suppress an
  observed top age tag in `dominantPersonaGroup`.

Audience persona groups are context inputs for audience lane and scenario lane
generation. They must not be interpreted as direct demand proof, and they must
not expose user homepage, `red_id`, or inferred demographic fields that were not
present in raw data. Missing demographic attributes must be shown as `性别待补`,
`年龄待补`, or `地域待补`, not inferred.

## Command

```bash
python3 skills/core/social-persona-segments/scripts/build_social_persona_segments.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

Validate:

```bash
python3 skills/core/social-persona-segments/scripts/validate_social_persona_segments.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```
