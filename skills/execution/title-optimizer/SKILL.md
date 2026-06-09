---
name: title-optimizer
description: "Use this skill after `opportunity-action-plan` to materialize per-scenario title-optimization briefs. Consumes `execution_blueprint.json` + `opportunity_action_plan.json` and emits `execution/title-optimizer_brief.json` keyed by handoff status. Writes no copy; downstream expression layer (LLM-assisted) consumes the slice."
version: 1.0.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, execution, title-optimizer]
    related_skills: [opportunity-action-plan, opportunity-execution-blueprint, opportunity-expression]
---

# Title Optimizer Brief

## Scope

Scenario-level. Both shelf-side and content-side scenarios are routed here.

## Slice (verbatim from blueprint scenario)

```text
firstScreen.headlinePtr        ← desiredOutcome (demand_signals)
firstScreen.sublinePtr         ← painOrJob / proofPoint
firstScreen.objectionHookPtr   ← topFear (optional)
firstScreen.keyTerms[]         ← seo / discovery terms
renderEnums.languageRegister
renderEnums.mustAvoidPhrases[]
```

## Inputs

```text
blueprints/execution_blueprint.json                   required
opportunity/opportunity_action_plan.json              required
```

## Output

```text
execution/title-optimizer_brief.json                  flat aggregate
```

Schema:

```text
taskId / skillName / skillScope=scenario / executionStage=both
sourceRefs                  blueprintRef + actionPlanRef
stats                       ready / blocked / skipped / total
items[]
  handoffId                 inherited from action_plan
  opportunityId / blueprintId / scenarioId / scenarioRef
  status                    ready | blocked | skipped
  priorityHint              P0 | P1 | P2
  blockedReasons[]
  slice                     verbatim slice keys (see above) when status=ready
```

## Run

```bash
python skills/execution/title-optimizer/scripts/build_title_optimizer_brief.py \
  --artifact-root <artifactRoot>

python skills/execution/title-optimizer/scripts/validate_title_optimizer_brief.py \
  --artifact-root <artifactRoot>
```

## Guardrails

- No copy generation. Slice is pointer-only; downstream expression layer
  resolves text.
- No category-specific strings in script body.
- Status, priorityHint, blockedReasons inherit verbatim from
  `opportunity_action_plan`. This skill never reclassifies them, except to
  downgrade `ready` → `blocked` when `scenarioRef` cannot be resolved.

## Validator

- `skillName` must equal `title-optimizer`.
- Every `ready` item carries non-empty `slice`.
- Every `blocked` item carries non-empty `blockedReasons`.
- `stats` recomputes against `items`.