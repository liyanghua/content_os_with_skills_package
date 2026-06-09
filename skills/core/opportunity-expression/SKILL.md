---
name: opportunity-expression
description: "Use this skill after the seven execution brief skills to materialize per-skill expression artifacts. Resolves every ptr in `execution/<skillId>_brief.json` against canonical upstream documents (demand_signals / visual_hypotheses / shelf_fit_report / candidate_opportunity_cards / resolved_parameter_pack) and assembles deterministic prompts. Emits `expression/<skillId>_expression.json`. Does not call any LLM."
version: 1.0.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, core, opportunity-expression]
    related_skills: [opportunity-action-plan, opportunity-execution-blueprint, title-optimizer, main-image-spec, detail-page-builder, video-storyboard, content-script, link-fission-planner, new-product-validation]
---

# Opportunity Expression

## Position in the chain

```text
opportunity-execution-blueprint   →  blueprints/execution_blueprint.json
opportunity-action-plan           →  opportunity/opportunity_action_plan.json
                                     (deterministic dispatch)

execution/<skillId>               →  execution/<skillId>_brief.json   (七剑客 — slice w/ ptrs)
                                          ↓
opportunity-expression            →  expression/<skillId>_expression.json
                                     (resolvedSlots + draftPrompt;  no LLM call)
                                          ↓
runtime (hermes / openclaw)       →  feed draftPrompt into the model layer of choice
```

## What it does

- For every handoff in every per-skill brief, walks the `slice` tree and
  replaces every ptr node (`{sourceField, sourceRef[s]}`) with a resolved
  augmentation (`value`, `resolveStatus`, `resolvedFrom`, `resolvedKey`).
- Assembles a deterministic system+user prompt by formatting the
  per-skillId entry in `templates/prompt_templates.json` against the
  flattened resolved tree.
- Records a `ptrTrace[]` per item plus aggregate counters in `stats`.
- Inherits status / blockedReasons / priorityHint verbatim from the brief.
  Downgrades a `ready` item to `blocked` when every non-empty ptr in the
  slice fails to resolve, and lists the offending sourceFields in the
  added blocked reason.

## Resolver routing

| sourceField prefix              | resolves against                                     | indexed by              |
|---------------------------------|------------------------------------------------------|-------------------------|
| `demand_signals.*`              | `reasoning/demand_signals.json`                      | `signalId`              |
| `visual_hypotheses.*`           | `reasoning/visual_hypotheses.json`                   | `promiseId`             |
| `shelf_fit_report.*`            | `reasoning/shelf_fit_report.json`                    | `signalId`              |
| `candidate_opportunity_cards.*` | `insight/candidate_opportunity_cards.json`           | `opportunityId`         |
| `client_opportunity_policy.*`   | `strategy/resolved_parameter_pack.json#clientOpportunityPolicy` | `policyRules[].ruleId` (then sub-path) |

Multi-source fields use ` + ` as a separator and align positionally with
`sourceRefs[]`. See `references/slot_contract.md` for the full table.

## Inputs / Outputs

```text
INPUT   blueprints/execution_blueprint.json
INPUT   opportunity/opportunity_action_plan.json
INPUT   execution/<skillId>_brief.json                               (one per skillId)
INPUT   reasoning/demand_signals.json
INPUT   reasoning/visual_hypotheses.json
INPUT   reasoning/shelf_fit_report.json
INPUT   insight/candidate_opportunity_cards.json
INPUT   strategy/resolved_parameter_pack.json
INPUT   templates/prompt_templates.json                               (this skill)

OUTPUT  expression/<skillId>_expression.json                          (one per skillId)
```

## Run

```bash
python skills/core/opportunity-expression/scripts/build_opportunity_expression.py \
    --artifact-root <artifactRoot>

python skills/core/opportunity-expression/scripts/build_opportunity_expression.py \
    --artifact-root <artifactRoot> --skill-id title-optimizer

python skills/core/opportunity-expression/scripts/validate_opportunity_expression.py \
    --artifact-root <artifactRoot>
```

## Guardrails

- No LLM call inside this skill. `draftPrompt.system / draftPrompt.user`
  are produced verbatim from `templates/prompt_templates.json`. The
  runtime layer is responsible for execution.
- No category / tenant literals in script body.
- Status / priorityHint / blockedReasons inherit from the brief verbatim,
  except for the documented `ready → blocked` downgrade described above.
- Resolver is fail-loud: a missing upstream document degrades every ptr
  pointing at it to `ref_unknown`; an unknown sub-path degrades the ptr
  to `field_unresolved`. Both are reflected in `stats` and `ptrTrace`.

## Validator

- Top-level keys: `taskId / skillName / skillScope / executionStage /
  createdAt / sourceRefs / stats / items`.
- Every `ready` item carries non-empty `resolvedSlots`. Empty `draftPrompt`
  on a `ready` item is a warning (template missing).
- Every `blocked` item carries non-empty `blockedReasons`.
- `stats.ready / blocked / skipped` recompute against `items`.