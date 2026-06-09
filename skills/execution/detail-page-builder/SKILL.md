---
name: detail-page-builder
description: "Use this skill after `opportunity-action-plan` to materialize per-scenario detail-page (4-block) briefs for shelf-side scenarios. Consumes `execution_blueprint.json` + `opportunity_action_plan.json` and emits `execution/detail-page-builder_brief.json`. Outputs detailPageBlocks[] (selling_proof / material_structure / objection_answer / review_proof) plus shelfRepair directives."
version: 1.0.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, execution, detail-page-builder]
    related_skills: [opportunity-action-plan, opportunity-execution-blueprint, opportunity-expression]
---

# Detail Page Builder Brief

## Scope

Scenario-level. Shelf-side only.

## Slice (verbatim from blueprint scenario)

```text
detailPageBlocks[]
  blockOrder
  blockType                    selling_proof | material_structure | objection_answer | review_proof
  moduleKey                    detail_block_*
  label
  contentPtr                   sourceField + sourceRefs[]
  requiredAssets[]
shelfRepair
  repairNeeded
  directives[]                 sku_differentiation / price_band_hold / ...
```

## Inputs

```text
blueprints/execution_blueprint.json                   required
opportunity/opportunity_action_plan.json              required
```

## Output

```text
execution/detail-page-builder_brief.json
```

## Run

```bash
python skills/execution/detail-page-builder/scripts/build_detail_page_builder_brief.py \
  --artifact-root <artifactRoot>

python skills/execution/detail-page-builder/scripts/validate_detail_page_builder_brief.py \
  --artifact-root <artifactRoot>
```

## Guardrails

- Each `detailPageBlocks[*].moduleKey` must exist in
  `visual_expression_render_map.md`. Translation happens upstream of this
  skill or in the expression layer.
- No copy generation; `contentPtr` carries pointers, not text.

## Validator

- `skillName` must equal `detail-page-builder`.
- `ready` items must carry non-empty `slice.detailPageBlocks` (≥1).
- `stats` recomputes against `items`.