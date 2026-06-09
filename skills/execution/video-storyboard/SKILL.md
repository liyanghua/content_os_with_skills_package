---
name: video-storyboard
description: "Use this skill after `opportunity-action-plan` to materialize per-scenario video storyboard briefs. Consumes `execution_blueprint.json` + `opportunity_action_plan.json` and emits `execution/video-storyboard_brief.json`. Outputs shotList + firstScreen anchors + renderEnums + contentVariants; no script copy generation."
version: 1.0.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, execution, video-storyboard]
    related_skills: [opportunity-action-plan, opportunity-execution-blueprint, opportunity-expression]
---

# Video Storyboard Brief

## Scope

Scenario-level. Both shelf-side and content-side scenarios route here.

## Slice (verbatim from blueprint scenario)

```text
shotList[]                     ← order / shotKey / mandatory / rationale
firstScreen                    ← headlinePtr / sublinePtr / objectionHookPtr / proofAssetPtr / keyTerms
renderEnums                    ← languageRegister / hookPatterns / mustAvoidPhrases
contentVariants[]              ← hookEnum / proofEnum / ctaEnum (when content side)
```

## Inputs

```text
blueprints/execution_blueprint.json                   required
opportunity/opportunity_action_plan.json              required
```

## Output

```text
execution/video-storyboard_brief.json
```

## Run

```bash
python skills/execution/video-storyboard/scripts/build_video_storyboard_brief.py \
  --artifact-root <artifactRoot>

python skills/execution/video-storyboard/scripts/validate_video_storyboard_brief.py \
  --artifact-root <artifactRoot>
```

## Guardrails

- No script copy generation; this is a pointer-only brief for the
  expression layer + downstream video-gen orchestrator.
- `shotList[*].shotKey` and `renderEnums.hookPatterns[*]` resolve via
  `visual_expression_render_map.md`.

## Validator

- `skillName` must equal `video-storyboard`.
- Every `ready` item carries non-empty `slice.shotList` (≥1).
- `stats` recomputes against `items`.