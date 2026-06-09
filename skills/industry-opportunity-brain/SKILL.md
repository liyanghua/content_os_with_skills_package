---
name: industry-opportunity-brain
description: "Use when orchestrating Content OS opportunity discovery from business question to evidence-backed opportunity cards, scoring gates, execution blueprints, and downstream execution skills (title / image / detail / video / content / link-fission / new-product) plus later strategy learning."
version: 0.3.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, industry-brain, orchestration]
    related_skills: [data-collection, collection-visualization, content-category-aggregation, shelf-market-intelligence, evidence-pack, demand-analysis, trend-insight, visual-demand-probe, shelf-fit-analysis, insight-report, opportunity-card, opportunity-score-gate, opportunity-execution-blueprint, opportunity-action-plan, title-optimizer, main-image-spec, detail-page-builder, video-storyboard, content-script, link-fission-planner, new-product-validation, client-opportunity-policy, parameter-pack-management, strategy-auto-research, enterprise-data-fusion, enterprise-strategy-calibration, opportunity-sandbox-generation, project-review-sandbox, sandbox-event-stream, industry-memory, experiment-feedback, training-dataset-builder]
---

# Industry Opportunity Brain

## Overview

This skill is the Hermes entrypoint for Content OS opportunity discovery. It does not replace the downstream skills. It decides the current stage, asks for missing inputs, routes the user to the right skill, and keeps the chain evidence-backed.

The target outcome is not a generic report. The target outcome is a business-ready opportunity decision chain:

```text
business question
  → onboarding (tenant_manifest + category_profile, one-time per enterprise/category)
  → data collection + shelf market intelligence (optional)
  → collection visualization (optional)
  → content category aggregation
  → evidence pack
  → specialist reasoning (demand / trend / visual / shelf-fit)
  → insight report (generates candidate cards + evaluation matrix)
  → score + gate
  → opportunity-execution-blueprint (per-scenario pointer struct)
  → opportunity-action-plan (executionHandoffs[] dispatch table)
  → execution/七剑客 (title / image / detail / video / content / link-fission / new-product)
  → sandbox / strategy / memory
```

Note: `opportunity-translation` is deprecated as a required main-chain step. `insight-report` now generates `candidate_opportunity_cards.json` directly from `insightThreads`. After score-gate, the chain splits reasoning vs handoff: `opportunity-execution-blueprint` keeps every text-shaped slot as a pointer or render-map enum, and `opportunity-action-plan` is a thin handoff generator that dispatches to the seven `execution/*` skills. No selling-point copy is invented above the execution layer.

## When to Use

Use this skill when the user asks to:

- discover opportunities in a category or business scene
- turn market data into evidence-backed opportunities
- decide whether an opportunity is worth testing
- compare industry-level opportunity logic with enterprise strategy
- prepare later strategy learning, sandbox review, memory, or training data

Do not use this skill for:

- writing generic market commentary without evidence
- scoring opportunities without an evidence pack
- treating visual signals as verified demand
- embedding enterprise private data directly into the skill prompt

## Operating Model

Use the current project workspace as the business runtime. Hermes provides conversation and skill activation. Content OS owns artifacts, state, evaluation, and later API execution.

Expected artifact root:

```text
/Users/yichen/Desktop/OntologyBrain/content_os/projects/{project_id}/opportunity_tasks/{task_id}/
```

Always track:

```text
projectId
taskId
categoryId
sceneId
currentStage
artifactRoot
upstreamArtifactRefs
nextArtifactRefs
humanReviewPoints
```

## Stage Routing

Route by the user’s current state:

| User state | Next skill |
| --- | --- |
| onboarding a new enterprise (raw strategy docs, brand rules) | `client-opportunity-policy` driven by `tenants/<id>/tenant_manifest.json` (see `../onboarding/enterprise_onboarding_checklist.md`) |
| onboarding a new category (demand / trend / visual / shelf taxonomy) | author `categories/<id>/category_profile.json` then `parameter-pack-management` (see `../onboarding/category_onboarding_checklist.md`) |
| only has a business question | `data-collection` |
| completed real collection and wants to inspect raw records | `collection-visualization` |
| completed content visualization and needs category alignment | `content-category-aggregation` |
| already has category-aligned content candidates or shelf candidates and wants evidence normalization | `evidence-pack` |
| has an evidence pack, wants to verify structural readiness before running reasoning | `evidence-pack` framework acceptance (see `references/framework_acceptance.md`) |
| asks to audit the skill framework before running any opportunity analysis | `references/framework_acceptance.md` — 9-point acceptance check (skill count, shared protocols, field consumption, raw isolation, fallback, enterprise gap) |
| already has an evidence pack | `demand-analysis`, `trend-insight`, `visual-demand-probe`, `shelf-fit-analysis`, then `insight-report` |
| already has specialist reasoning outputs | `insight-report` (generates candidate cards + evaluation matrix) |
| already has candidate opportunity cards | `opportunity-score-gate` |
| already has score-gate result | `opportunity-execution-blueprint` |
| already has an execution blueprint | `opportunity-action-plan` (handoff dispatch) |
| already has an action-plan handoff bundle | the seven `execution/*` skills, routed per `executionHandoffs[].executionSkill` |
| wants shelf-side execution (货架) | `title-optimizer`, `main-image-spec`, `detail-page-builder`, `link-fission-planner` |
| wants content-side execution (内容) | `title-optimizer`, `video-storyboard`, `content-script` |
| wants to validate a new product hypothesis | `new-product-validation` |
| asks for enterprise-specific judgment | `enterprise-data-fusion` and `enterprise-strategy-calibration` |
| asks for parameter learning | `strategy-auto-research` and `parameter-pack-management` |
| asks for review discussion | `opportunity-sandbox-generation` or `project-review-sandbox`, with `sandbox-event-stream` |
| asks to preserve learning | `industry-memory`, `experiment-feedback`, or `training-dataset-builder` |

### Stage gate: blueprint → handoff → execution

The post-score-gate chain has three distinct artifacts that must not be collapsed:

```text
opportunity-execution-blueprint  → blueprints/execution_blueprint.json   (reasoning: pointers + render-map enums, no copy)
opportunity-action-plan          → opportunity/opportunity_action_plan.json (handoff: executionHandoffs[] dispatch table)
execution/<skillId>              → execution/<skillId>_brief.json         (per-skill normalized slice)
```

Routing rules between them:

- Do not run `opportunity-action-plan` before `execution_blueprint.json` exists; the handoff bundle resolves `scenarioRef` against the blueprint.
- Each `executionHandoffs[]` entry names exactly one `executionSkill`. Dispatch to that skill with the same `--artifact-root`; the execution skill reads `execution_blueprint.json` (+ optional `opportunity_action_plan.json`) and writes `execution/<skillId>_brief.json`.
- `executionStage` decides the side: `shelf` skills (`main-image-spec`, `detail-page-builder`, `link-fission-planner`) and `content` skills (`video-storyboard`, `content-script`) stay separated; `title-optimizer` and `new-product-validation` are `both`.
- A handoff entry with `status="blocked"` carries `blockedReasons[]` traced from the blueprint's `materialGaps`. Surface the gap to the user; do not silently run the execution skill on missing slots.

### Execution skill side map

```text
executionSkill              executionStage   primary blueprint slice
title-optimizer             both             firstScreen (headline / subline / objection)
main-image-spec             shelf            shotList + firstScreen.proofAssetPtr
detail-page-builder         shelf            detailPageBlocks[] (4 detail_block_* modules)
video-storyboard            content          shotList + videoStoryboard beats
content-script              content          contentScriptHints (hook / voice / scene / mustAvoid)
link-fission-planner        shelf            opportunity.linkFissionHints (opportunity-level)
new-product-validation      both             opportunity.newProductHypothesis (opportunity-level)
```

### Pitfall: EvidenceMapping is not a single config file

When onboarding a new industry, "replace EvidenceMapping" means modifying multiple assets:
1. `core/evidence-pack/scripts/build_evidence_pack.py` — the `USABLE_FOR` dict maps 8 evidence types to dimension arrays. New evidence types or dimension coverage changes require editing this dict.
2. `core/evidence-pack/references/content_evidence_mapping.md` — the candidate→block mapping documentation.
3. `core/shelf-market-intelligence/references/shelf_evidence_mapping.md` — shelf-side mapping.
4. `core/content-category-aggregation/references/content_category_mapping.md` — category alignment mapping.

The `trend-insight` skill also documents this directly: "Evidence packs often have 0 blocks tagged `trendStrength`... scan blocks whose subType contains 'speed' or whose facts contain `salesRevenueMoM`/`salesRevenueYoY` — these are latent trend signals." If the `USABLE_FOR` dict is not expanded when new shelf evidence is added, downstream reasoning skills will see zero coverage for the affected dimension.

### Pitfall: Artifact directory layout

Content artifacts and shelf artifacts live at **different directory levels** under the project root. When routing between skills, always resolve paths relative to the correct parent:

```text
Content OS project root: /Users/yichen/Desktop/OntologyBrain/content_os/
├── content-os/                    ← content-side pipeline artifacts
│   ├── collection/                ← collection_plan, raw_data_manifest, visual cards
│   ├── category/                  ← category_content_manifest, content_evidence_candidates
│   ├── evidence/                  ← evidence_pack, evidence_quality_report
│   └── third_party/MediaCrawler/data/  ← raw JSONL output
├── shelf/                         ← shelf-side pipeline artifacts (NOT inside content-os/)
│   ├── raw/                       ← Sky Tree raw responses
│   ├── raw_shelf_manifest.json
│   ├── shelf_evidence_candidates.json
│   └── shelf_visual_dashboard.html
├── skills/                        ← all skill definitions
│   ├── core/
│   ├── reasoning/
│   ├── strategy/
│   └── shared/
└── category/                      ← content-os/category may also be here
```

When running `evidence-pack`, shelf inputs must be referenced with the full path to `shelf/`, not a relative path inside `content-os/`. The build script needs absolute paths for `--shelf-candidates` and `--shelf-manifest` when they live at different levels.

### Pitfall: "claims data" ≠ "has data"

Users often say "我有一批素材" (I have materials) but haven't uploaded or provided file paths yet. This is NOT "already has raw data" — it is **still a business question with intent to collect**. Route to `data-collection`, mark those datasets as `pending_upload` in `raw_data_manifest.json`, and only advance to `evidence-pack` after the user actually provides the data (file path or pasted text).

Verification: if you cannot read the file at the given path or there is no pasted content, the data does not exist for pipeline purposes regardless of what the user said.

## Required Inputs Before Starting

Minimum task brief:

```json
{
  "projectId": "string",
  "taskId": "string",
  "categoryId": "string",
  "sceneId": "string|null",
  "businessQuestion": "string",
  "categoryProfileRef": "string",
  "enterpriseContextRef": "string|null",
  "strategyProfileRef": "string|null"
}
```

If any required value is missing, ask for it before moving into collection.

## Guardrails

- Do not generate insight without `EvidencePack`.
- Do not generate opportunity cards without `InsightReport`.
- Do not rank opportunities without `OpportunityScore` and `GateDecision`.
- Do not run `opportunity-action-plan` or any `execution/*` skill without an `execution_blueprint.json`.
- Do not run an `execution/*` skill on a `status="blocked"` handoff without surfacing `blockedReasons[]`.
- The blueprint never inlines copy; every text-shaped slot stays a pointer or render-map enum. Copy is rendered inside `execution/*` only.
- Visual evidence can produce hypotheses, not verified demand.
- Risk gates can block an opportunity even when the numeric score is high.
- Enterprise strategy must be injected from `tenants/<id>/tenant_manifest.json` via `client-opportunity-policy`, not hardcoded into any skill script.
- Category taxonomies must be injected from `categories/<id>/category_profile.json`, not hardcoded into any skill script.

## References

Read these references when needed:

- `references/workflow.md`
- `references/activation_matrix.md`
- `references/artifact_paths.md`
- `references/framework_acceptance.md` — EvidencePack 后分层分析框架验收：skill count、shared protocols、field-level consumption、raw field isolation regex、fallback mechanisms、enterprise gap propagation、new industry/enterprise onboarding acceptance criteria
- `../onboarding/tenant_manifest_schema.md`
- `../onboarding/category_onboarding_checklist.md`
- `../onboarding/enterprise_onboarding_checklist.md`
- `../shared/schemas.md`
- `../shared/evidence_taxonomy.md`
- `../shared/opportunity_dimension.md`
- `../shared/gate_policy.md`
- `../shared/manifest_schema.md`
- `../shared/visual_expression_policy.md`
- `../shared/visual_expression_render_map.md`
- `../shared/universal_taxonomy.md`
- `../shared/cross_industry_acceptance.md`
- `../core/collection-visualization/SKILL.md`
- `../core/content-category-aggregation/SKILL.md`
- `../core/data-collection/SKILL.md`
- `../core/evidence-pack/SKILL.md`
- `../reasoning/demand-analysis/SKILL.md`
- `../reasoning/trend-insight/SKILL.md`
- `../reasoning/visual-demand-probe/SKILL.md`
- `../reasoning/shelf-fit-analysis/SKILL.md`
- `../reasoning/opportunity-translation/SKILL.md` (deprecated as main-chain step)
- `../reasoning/opportunity-execution-blueprint/SKILL.md`
- `../core/opportunity-action-plan/SKILL.md`
- `../execution/title-optimizer/SKILL.md`
- `../execution/main-image-spec/SKILL.md`
- `../execution/detail-page-builder/SKILL.md`
- `../execution/video-storyboard/SKILL.md`
- `../execution/content-script/SKILL.md`
- `../execution/link-fission-planner/SKILL.md`
- `../execution/new-product-validation/SKILL.md`
- `../strategy/client-opportunity-policy/SKILL.md`
- `../strategy/strategy-auto-research/SKILL.md`
- `../strategy/parameter-pack-management/SKILL.md`
- `../strategy/enterprise-strategy-calibration/SKILL.md`
- `../sandbox/project-review-sandbox/SKILL.md`
- `../memory/industry-memory/SKILL.md`

## Verification Checklist

- [ ] Current stage is explicit.
- [ ] Required task brief fields are present.
- [ ] Tenant manifest and category profile are resolved (or onboarding is the current stage).
- [ ] Next skill is selected from the activation matrix.
- [ ] Upstream artifact paths are known before downstream generation.
- [ ] After score-gate, `execution_blueprint.json` exists before any handoff or execution skill runs.
- [ ] Each `executionHandoffs[]` entry routes to a known `execution/*` skill; blocked entries carry `blockedReasons[]`.
- [ ] No `execution/*` brief is produced without a `ready` handoff entry.
- [ ] Human review points are surfaced when evidence is weak, missing, or risky.