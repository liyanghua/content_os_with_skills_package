---
name: client-opportunity-policy
description: "Use when a tenant provides raw strategy documents that should be turned into a structured ClientOpportunityPolicy overlay via a tenant manifest."
version: 0.2.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, client-policy, tenant-onboarding]
    related_skills: [parameter-pack-management, opportunity-card, opportunity-score-gate]
---

# Client Opportunity Policy

## Overview

This skill turns a tenant's raw strategy documents into a structured `ClientOpportunityPolicy`. The policy is an optional overlay that can shape client-adjusted actions, cards, and score gates without replacing generic category strategy or blocking the main chain when absent.

The skill is fully manifest-driven. It does not embed any tenant-specific identifiers, document file names, rule keys, or taxonomy literals. New tenants are added by writing a `tenant_manifest.json` and raw docs under `content_os/tenants/<tenantId>/`; the script is not edited.

## Tenant Manifest Contract

The single entry input is the tenant manifest:

```text
content_os/tenants/<tenantId>/tenant_manifest.json
```

The manifest contract is defined in `skills/onboarding/tenant_manifest_schema.md`. Key fields:

- `tenantId` and `tenantName` for identity, used as `enterpriseId`/`enterpriseName` in the output policy
- `rawDocs[]` mapping each `alias` to a path under `content_os/tenants/<tenantId>/raw_docs/`
- `policyRuleBindings[]` declaring which rule extracts from which doc aliases, what `ruleType` and `recommendedActionType` it carries, and which keywords drive deterministic excerpt selection
- `visualTaxonomyBindings[]` for visual-to-demand rules
- `requiredConclusions`, `inferenceTasks`, optional `guardrailsExtra`
- Optional pointers to overrides under `overrides/`: `visualExpressionOverrideRef`, `gateOverridesRef`, `enterpriseProfileRef`

The shared rule dictionary lives at:

```text
content_os/skills/onboarding/templates/policy_rule_dictionary.template.json
```

It enumerates valid `ruleType`, `recommendedActionType`, the legal `ruleType → action` matrix, and the link-fission dimension dictionary. The builder validates each binding against this dictionary; unknown or mismatched values become hard issues.

## Run

```bash
python skills/strategy/client-opportunity-policy/scripts/build_client_opportunity_policy.py \
  --tenant-manifest content_os/tenants/<tenantId>/tenant_manifest.json \
  --artifact-root <artifactRoot>

python skills/strategy/client-opportunity-policy/scripts/validate_client_opportunity_policy.py \
  --artifact-root <artifactRoot>
```

Both scripts auto-locate the rule dictionary via repo-root walking and accept `--rule-dict` for explicit override.

## Output Contract

Writes:

```text
<artifactRoot>/strategy/client_opportunity_policy.json
```

Required fields:

```text
policyId
enterpriseId
enterpriseName
tenantManifestRef
ruleDictionaryRef
sourceDocs
policyRules
clientGuardrails
requiredConclusions
inferenceTasks
linkSplitMethod
visualDemandRules
tenantOverrides
qualityEval
```

Each `policyRules[]` item carries:

```text
ruleId
ruleType
trigger
recommendedActionType
sourceRefs
sourceExcerpt
```

`tenantOverrides` is a passthrough container. Each override (`visualExpression`, `gates`, `enterpriseProfile`) is included only when the corresponding ref in the manifest exists; downstream resolvers read it without re-discovering paths.

## Resolver Handoff

After building the policy, run `parameter-pack-management` with:

```text
--client-policy <artifactRoot>/strategy/client_opportunity_policy.json
```

`tenantOverrides.visualExpression` and `tenantOverrides.gates` flow into the resolved parameter pack. Missing policy is valid fallback and must not affect generic track decisions.

## Guardrails

- Do not invent client preferences not present in source docs.
- Do not convert client policy into category defaults.
- Do not output scores, rankings, priorities, or final gate decisions.
- Visual design rules can guide content validation, but cannot prove real demand.
- Client policy is additive; generic opportunity judgement remains independent.
- Generic baseline guardrails are emitted by the builder; only tenant-specific deltas live in `tenant_manifest.guardrailsExtra`.

## Effect Evaluation

Pass when:

- A valid policy JSON is written when the tenant manifest resolves at least one raw doc.
- `policyRules` cover every binding declared in `tenant_manifest.policyRuleBindings`.
- Every rule's `ruleType` and `recommendedActionType` are accepted by the rule dictionary, and every pair satisfies `ruleTypeActionMatrix`.
- `sourceDocs` and per-rule `sourceRefs` retain repo-relative paths under `content_os/`.
- Validator passes.
- Resolver can merge the generated policy into `resolved_parameter_pack.json`.

## Adding a New Tenant

1. Create `content_os/tenants/<newTenantId>/raw_docs/` and place strategy markdown there.
2. Write `content_os/tenants/<newTenantId>/tenant_manifest.json` per `skills/onboarding/tenant_manifest_schema.md`.
3. Optionally add overrides under `overrides/`.
4. Run the build and validate commands above with the new manifest path. No script edits.