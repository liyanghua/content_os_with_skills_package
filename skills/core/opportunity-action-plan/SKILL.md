---
name: opportunity-action-plan
description: "Use this skill after `opportunity-execution-blueprint` to translate per-scenario blueprints into a deterministic execution handoff bundle that downstream execution skills (title / image / detail / video / content / link-fission / new-product) consume. This skill writes no creative copy and never changes scores, score bands, gates, or rankings."
version: 1.0.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, action-plan]
    related_skills: [opportunity-score-gate, opportunity-execution-blueprint, parameter-pack-management]
---

# Opportunity Action Plan — Execution Handoff Generator

## Overview

Thin handoff layer between `opportunity-execution-blueprint` and the
`execution/*` skills (七剑客). It does no inference, no scoring, no copy
generation. Its only job is to produce a deterministic dispatch table that
points every downstream skill at the exact blueprint scenarios and
artifact slices it should consume, plus a tiny decision-summary doc.

```text
score_gate_result.json
+ execution_blueprint.json
+ resolved_parameter_pack.json
→ opportunity/opportunity_action_plan.json     ← executionHandoffs[]
→ opportunity/opportunity_action_plan.md       ← decision summary + chain index
→ opportunity/opportunity_action_plan.html     ← same content, browser-friendly
```

## What This Skill IS

- Producer of `executionHandoffs[]`, one entry per (blueprintId, scenarioId, executionSkill).
- Materializer of a small decision summary (md + html) showing per-opportunity
  scoreBand / recommendedPath / sideRouting / materialGaps and links to the
  blueprint source-of-truth.
- A blocking validator gate: if the upstream blueprint has unresolved
  pointers or render-map misses, this skill surfaces them but does not
  rewrite them.

## What This Skill IS NOT

- It does not invent any selling-point copy, hero copy, or script lines.
- It does not generate `ownProductOptimizationBrief / contentValidationBrief /
  shelfRepairBrief / linkFissionBrief / newProductValidationBrief` — those
  briefs are the responsibility of the `execution/*` skills, each owning its
  own brief schema.
- It does not change `scoreBand`, `triggeredGates`, `baseGateDecision`, or
  `clientAdjustedGateDecision`.
- It does not consume `evidence_pack.json`, `metric_matrix.json`, raw
  candidate cards, or any tenant raw_doc directly. All references go via the
  blueprint's `sourceTrace`.

## Inputs

```text
opportunity/score_gate_result.json                    required
blueprints/execution_blueprint.json                   required
strategy/resolved_parameter_pack.json                 required
```

If `--opportunity-id` is provided, only that opportunity is handed off.

## Outputs

```text
opportunity/opportunity_action_plan.json     handoff bundle (machine consumed)
opportunity/opportunity_action_plan.md       decision summary + chain index
opportunity/opportunity_action_plan.html     same as md, browser-friendly
```

## Run

```bash
python skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py \
  --artifact-root <artifactRoot>

python skills/core/opportunity-action-plan/scripts/validate_opportunity_action_plan.py \
  --artifact-root <artifactRoot>
```

Both scripts only take `--artifact-root` (and optional `--opportunity-id`).

## Output Schema (handoff bundle)

```text
taskId
skillName                         "opportunity-action-plan"
createdAt
inputRefs                         dict of upstream artifact paths
opportunityCount
opportunityHandoffs[]             one per opportunity
materialGapsRollup[]              flattened from blueprint, severity-ordered;
                                  each entry: gapType + sourceRef +
                                  missingFieldPath + expectedSignalIds[] +
                                  evidenceOverlap[] + severity. Human-readable
                                  labels are NOT stored here; markdown rendering
                                  resolves them via shared/gap_type_labels.json.
qualityEval                       overallPass / warningCount / issueCount
```

Per opportunity:

```text
opportunityId
blueprintId                       blueprints/execution_blueprint.json#<blueprintId>
scoreBand                         from score_gate; verbatim
recommendedPath                   from score_gate; verbatim
gateDecision                      { base, clientAdjusted }
sideRouting                       from blueprint; verbatim
sourceTrace                       from blueprint; verbatim
executionHandoffs[]               see below
```

Per handoff entry (`executionHandoffs[]`):

```text
handoffId                         <opportunityId>__<scenarioId>__<executionSkill>
executionSkill                    title-optimizer | main-image-spec |
                                  detail-page-builder | video-storyboard |
                                  content-script | link-fission-planner |
                                  new-product-validation
executionStage                    shelf | content | both
scenarioRef                       blueprints/execution_blueprint.json#<blueprintId>/<scenarioId>
sliceKey                          inherits from scenario.sliceKey if present
inputs                            dict of pointer paths into the blueprint
                                  (e.g. firstScreenPtr, shotListPtr, blocksPtr)
status                            "ready" | "blocked" | "skipped"
blockedReasons[]                  populated when status != ready
priorityHint                      P0 | P1 | P2 derived from scoreBand + recommendedPath
```

## Routing Table (executionSkill ← blueprint signals)

```text
executionSkill              required scenario fields                        executionStage
title-optimizer             firstScreen.headlinePtr + sublinePtr            both
main-image-spec             shotList[] + firstScreen.proofAssetPtr          shelf
detail-page-builder         detailPageBlocks[] (≥1)                          shelf
video-storyboard            shotList[] + renderEnums.hookPatterns[]         both
content-script              contentVariants[] (≥1)                          content
link-fission-planner        opportunity.linkFissionHints                    shelf
                            (≥2 dimensionsActivated; otherwise blocked)
new-product-validation      opportunity.newProductHypothesis                both
                            (only when recommendedPath ∈
                             {new_product_validation, modify_existing_product})
```

If a required slot is empty, the handoff is emitted with `status="blocked"`
and the relevant `materialGap.kind` propagated to `blockedReasons[]`.

## Priority Hint Derivation

```text
scoreBand=high  AND recommendedPath ∈ {modify_existing_product, link_fission_test}    → P0
scoreBand=high  AND other paths                                                       → P1
scoreBand=medium                                                                      → P1
scoreBand=low                                                                         → P2
gateDecision=reject                                                                   → P2 (status=skipped)
```

## Decision Summary (md / html)

The md / html files contain only:

- Per opportunity: title, scoreBand, scoreBandLabel, recommendedPath,
  sideRouting, materialGaps count + severity tally, and a flat list of
  `executionHandoffs[]` with status badges.
- Top-level: opportunityCount, ready / blocked / skipped tallies, link
  back to the blueprint and to the resolved parameter pack.

No selling-point copy, no scenario walkthrough, no render-map keys
translated to natural language. Translation is the expression layer's job.

## Guardrails

- No category-specific strings in the script body. The decision summary is
  built from blueprint values and render-map keys only; render-map
  translation happens upstream of this skill or not at all.
- No score / gate / band recomputation. Read-only consumption of
  `score_gate_result`.
- No mutation of blueprint pointers; the handoff inputs are pointer paths
  (e.g. `"$.blueprints[*].scenarios[?(@.scenarioId=='...')].shotList"`),
  not inlined values.
- `materialGapsRollup[]` aggregates per-opportunity gaps by severity but
  never adds new gaps. New gaps must be raised inside the blueprint skill.

## Validator Behavior

The validator runs after build and asserts:

1. `executionHandoffs[].handoffId` is unique per file.
2. Every `scenarioRef` resolves to an existing `(blueprintId, scenarioId)`
   pair in `execution_blueprint.json`.
3. Every `executionSkill` is a known skill id; `executionStage` is
   consistent with the routing table.
4. `status="blocked"` ⇒ `blockedReasons[]` non-empty.
5. `status="ready"` ⇒ all required scenario fields populated per routing
   table.
6. `materialGapsRollup[]` count equals sum of per-blueprint
   `materialGaps[]` counts.
7. md / html files exist and are non-empty; html mirrors the md content
   structurally.
8. `qualityEval.overallPass=true` iff `issues=[]`. `materialGaps` only
   contribute warnings, never block.

## Effect Evaluation

Pass when:

- Every high/medium opportunity in `score_gate_result.rankedOpportunityCards`
  has at least 1 `executionHandoffs[]` entry per applicable execution skill.
- Every blocked handoff carries a meaningful `blockedReasons[]` list.
- No legacy `executionBrief` / `briefRole` / `heroCopyDrafts` /
  `linkSplitMethod` / category-specific strings appear anywhere in the
  output JSON.
- Decision summary md/html files are present and structurally valid.