---
name: content-script
description: "Use this skill after `opportunity-action-plan` to materialize per-scenario content-script briefs for content-side scenarios. Consumes `execution_blueprint.json` + `opportunity_action_plan.json` and emits `execution/content-script_brief.json`. Outputs contentVariants[] (hook/proof/cta enums) + firstScreen anchors + renderEnums; no copy generation."
version: 1.0.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, execution, content-script]
    related_skills: [opportunity-action-plan, opportunity-execution-blueprint, opportunity-expression]
---

# Content Script Brief

## Scope

Scenario-level. Content-side only.

## Slice (verbatim from blueprint scenario)

```text
contentVariants[]              ← variantKey / hookEnum / proofEnum / ctaEnum / angle
firstScreen                    ← headlinePtr / sublinePtr / objectionHookPtr / keyTerms
renderEnums                    ← languageRegister / hookPatterns / mustAvoidPhrases
```

## Inputs

```text
blueprints/execution_blueprint.json                   required
opportunity/opportunity_action_plan.json              required
```

## Output

```text
execution/content-script_brief.json
```

## Run

```bash
python skills/execution/content-script/scripts/build_content_script_brief.py \
  --artifact-root <artifactRoot>

python skills/execution/content-script/scripts/validate_content_script_brief.py \
  --artifact-root <artifactRoot>
```

## Guardrails

- No copy generation; `contentVariants[*]` carries enums + pointers, not
  finished script text. The expression layer resolves text downstream.
- `hookEnum` / `proofEnum` / `ctaEnum` resolve via
  `visual_expression_render_map.md`.

## Validator

- `skillName` must equal `content-script`.
- Every `ready` item carries non-empty `slice.contentVariants` (≥1).
- `stats` recomputes against `items`.