---
name: link-fission-planner
description: "Use this skill after `opportunity-action-plan` to materialize per-opportunity link-fission planning briefs (shelf-side). Consumes `execution_blueprint.json` + `opportunity_action_plan.json` and emits `execution/link-fission-planner_brief.json`. Outputs linkFissionHints (recommendedDimensions + variantSeeds) verbatim from blueprint; no SKU generation."
version: 1.0.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, execution, link-fission-planner]
    related_skills: [opportunity-action-plan, opportunity-execution-blueprint, client-opportunity-policy]
---

# Link Fission Planner Brief

## Scope

Opportunity-level. Shelf-side only.

## Slice (verbatim from blueprint top-level)

```text
linkFissionHints
  recommendedDimensions[]      ← from clientOpportunityPolicy.linkFission.dimensions
  variantSeeds[]
  rationale
```

When `linkFissionHints.recommendedDimensions` is empty, action_plan marks
the handoff as `blocked` and this skill propagates the block reason
verbatim — no fallback inference.

## Inputs

```text
blueprints/execution_blueprint.json                   required
opportunity/opportunity_action_plan.json              required
```

## Output

```text
execution/link-fission-planner_brief.json
```

## Run

```bash
python skills/execution/link-fission-planner/scripts/build_link_fission_planner_brief.py \
  --artifact-root <artifactRoot>

python skills/execution/link-fission-planner/scripts/validate_link_fission_planner_brief.py \
  --artifact-root <artifactRoot>
```

## Guardrails

- Dimensions are tenant-driven (resolved by `client-opportunity-policy`
  → `clientOpportunityPolicy.linkFission.dimensions`). Script body never
  hardcodes any dimension list.
- No SKU spec generation; this brief is a planning input for downstream
  one-product-many-link orchestration.

## Validator

- `skillName` must equal `link-fission-planner`.
- Every `ready` item carries non-empty
  `slice.linkFissionHints.recommendedDimensions` (≥1).
- Every `blocked` item carries non-empty `blockedReasons`.
- `stats` recomputes against `items`.