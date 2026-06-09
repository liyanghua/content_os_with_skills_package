---
name: new-product-validation
description: "Use this skill after `opportunity-action-plan` to materialize per-opportunity new-product validation briefs. Consumes `execution_blueprint.json` + `opportunity_action_plan.json` and emits `execution/new-product-validation_brief.json`. Outputs newProductHypothesis (sku/spec/positioning anchors) + recommendedPath verbatim from blueprint; no SKU spec authoring."
version: 1.0.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, execution, new-product-validation]
    related_skills: [opportunity-action-plan, opportunity-execution-blueprint, opportunity-score-gate]
---

# New Product Validation Brief

## Scope

Opportunity-level. Both shelf-side and content-side downstream consumers.

## Slice (verbatim from blueprint top-level)

```text
newProductHypothesis
  hypothesisStatement
  productKind                  ← 命题级品类锚点（来自 demand_signals）
  evidenceRefs[]               ← demand / visual / shelf 引用
  validationPlan
    method                     ← market_test | concept_test | sample_test | ...
    successMetric
recommendedPath                ← evaluate / accept / reject / hold（gateDecision 路径）
```

## Inputs

```text
blueprints/execution_blueprint.json                   required
opportunity/opportunity_action_plan.json              required
```

## Output

```text
execution/new-product-validation_brief.json
```

## Run

```bash
python skills/execution/new-product-validation/scripts/build_new_product_validation_brief.py \
  --artifact-root <artifactRoot>

python skills/execution/new-product-validation/scripts/validate_new_product_validation_brief.py \
  --artifact-root <artifactRoot>
```

## Guardrails

- No SKU spec authoring; this brief is a validation plan input for
  downstream new-product test orchestration.
- `validationPlan.method` resolves via tenant policy / category profile;
  the script never invents a method.
- `recommendedPath` is propagated verbatim from action_plan; this skill
  never overrides gate decisions.

## Validator

- `skillName` must equal `new-product-validation`.
- Every `ready` item carries non-empty
  `slice.newProductHypothesis.hypothesisStatement` and
  non-empty `slice.recommendedPath`.
- Every `blocked` item carries non-empty `blockedReasons`.
- `stats` recomputes against `items`.