---
name: main-image-spec
description: "Use this skill after `opportunity-action-plan` to materialize per-scenario main-image briefs for shelf-side scenarios. Consumes `execution_blueprint.json` + `opportunity_action_plan.json` and emits `execution/main-image-spec_brief.json`. Outputs shotList + proofAssetPtr + keyTerms; no rendering."
version: 1.0.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, execution, main-image-spec]
    related_skills: [opportunity-action-plan, opportunity-execution-blueprint, opportunity-expression]
---

# Main Image Spec Brief

## Scope

Scenario-level. Shelf-side only.

## Slice (verbatim from blueprint scenario)

```text
shotList[]                     ← order / shotKey / mandatory / rationale
firstScreen.proofAssetPtr      ← visual_hypotheses.proofPattern
firstScreen.keyTerms[]
firstScreen.headlinePtr        ← anchor for hero composition
```

## Inputs

```text
blueprints/execution_blueprint.json                   required
opportunity/opportunity_action_plan.json              required
```

## Output

```text
execution/main-image-spec_brief.json
```

## Run

```bash
python skills/execution/main-image-spec/scripts/build_main_image_spec_brief.py \
  --artifact-root <artifactRoot>

python skills/execution/main-image-spec/scripts/validate_main_image_spec_brief.py \
  --artifact-root <artifactRoot>
```

## Guardrails

- No rendering, no model invocation; downstream image-gen orchestrator
  consumes this brief.
- Shot keys are enums (e.g. `shot_white_background`, `shot_close_up`),
  resolved via `visual_expression_render_map.md`.

## Validator

Same shape rules as `_shared/execution_brief_lib.py`:

- `skillName` must equal `main-image-spec`.
- Every `ready` item carries non-empty `slice` and a resolvable `scenarioId`.
- `stats` recomputes against `items`.