---
name: parameter-pack-management
description: "Use when versioning industry default packs, category best parameter packs, resolved parameter packs, and strategy traces for reusable opportunity judgment policy."
version: 0.2.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, strategy, parameter-pack]
    related_skills: [strategy-auto-research, enterprise-strategy-calibration, client-opportunity-policy, opportunity-score-gate]
---

# Parameter Pack Management

## Overview

This skill manages versioned strategy assets for opportunity judgment. It keeps industry defaults, category side preferences, enterprise overrides, and resolved runtime packs separate.

## When to Use

Use when the user needs to:

- create or update industry default parameter packs
- create or update category best parameter packs
- resolve industry + category + enterprise strategy into `ResolvedParameterPack`
- record why weights, thresholds, fact weights, or gates changed
- define applicable scenes
- preserve known failure modes
- prepare rollback or comparison between versions

Do not use it to score a single opportunity directly.

## Inputs

```text
IndustryDefaultParameterPack
CategoryProfile
CategoryBestParameterPack optional
EnterpriseProfile optional
EnterpriseOpportunityStrategy optional
ClientOpportunityPolicy optional
PreviousParameterPack optional
EvalCriteria optional
```

## Outputs

```text
strategy/industry_default_parameter_pack.json
strategy/category_best_parameter_pack.json
strategy/resolved_parameter_pack.json
strategy/analysis_strategy_trace.json
strategy/parameter_pack_changelog.json
```

> **Note:** The resolver script (`scripts/build_resolved_parameter_pack.py`) only generates `resolved_parameter_pack.json` and `analysis_strategy_trace.json`. `parameter_pack_changelog.json` is not auto-generated — it must be created or updated manually (or by a wrapper script) whenever weights, gates, or thresholds change. The Verification Checklist's "Change log supports rollback" item requires this file to exist.

## Runtime Resolver

Use `scripts/build_resolved_parameter_pack.py` to compose a runtime pack:

```bash
python skills/strategy/parameter-pack-management/scripts/build_resolved_parameter_pack.py \
  --industry-pack strategy/industry_default_parameter_pack.json \
  --category-pack strategy/category_best_parameter_pack.json \
  --enterprise-profile strategy/enterprise_profile.json \
  --enterprise-strategy strategy/enterprise_opportunity_strategy.json \
  --client-policy strategy/client_opportunity_policy.json \
  --category-profile category/category_profile.json \
  --category-visual-policy categories/<categoryId>/visual_expression_policy.override.json \
  --output-dir strategy
```

Only `--industry-pack` and `--output-dir` are required. Missing category, enterprise profile, client policy, and enterprise strategy layers are valid fallback states and must be recorded in `fallbackFlags` and `missingStrategyInputs`.

The resolver does not learn weights, generate opportunity cards, or update category packs. It only merges:

```text
IndustryDefaultParameterPack
+ CategoryBestParameterPack optional
+ EnterpriseProfile optional
+ EnterpriseOpportunityStrategy optional
+ ClientOpportunityPolicy optional overlay
= ResolvedParameterPack
```

`EnterpriseProfile` carries enterprise identity only: own brand names, aliases, shop names, shop ids, and owned data refs. It does not change weights, thresholds, or gates. The resolver copies `enterpriseIdentity` into `ResolvedParameterPack` so `shelf-fit-analysis` can exclude own brand/shop evidence from competitor analysis.

`CategoryProfile.opportunityThemeTaxonomy` carries category-specific opportunity anchors, stop terms, merge signals, and split signals. `CategoryBestParameterPack.themeClusteringPolicy` controls clustering preference. If either is missing, record fallback status and let downstream opportunity generation use conservative merge-to-primary behavior rather than hardcoded category words.

`ClientOpportunityPolicy` is an optional overlay for customer playbooks and preferences. It must not replace `CategoryBestParameterPack` and must not downgrade the generic opportunity track when absent. The resolver writes `clientOpportunityPolicy`, `clientOverlayStatus`, and `enterpriseDataStatus` so downstream skills can clearly separate generic judgement from client-adjusted judgement.

`visualExpressionPolicy` is leaf-merged across three layers: `industry → category → tenant`. Industry baseline lives under `IndustryDefaultParameterPack.visualExpressionPolicy`; category override is loaded via `--category-visual-policy`; tenant override is read from `ClientOpportunityPolicy.tenantOverrides.visualExpression.data` so no extra CLI flag is required when client policy is already provided. The resolver writes `visualExpressionPolicy` (merged), `visualExpressionPolicySourceMap` (per-leaf source), and `visualExpressionPolicyLayerPresence` into the resolved pack, plus `policyTrace.visualExpressionPolicy` into the strategy trace. When all three layers are absent, `fallbackFlags.visualExpressionPolicyMissing = true` and `"VisualExpressionPolicy"` is appended to `missingStrategyInputs`. Downstream `opportunity-execution-blueprint` consumes the merged policy; `execution/*` skills render enumerated keys via `shared/visual_expression_render_map.md`.

Enterprise `gateOverrides` may activate or tighten gates. They must not silently deactivate high-risk gates such as `noDemandEvidence`, `weakDataQuality`, `complianceRisk`, or `promiseProofGap`; the resolver keeps those gates active and records a guardrail trace entry.

## Pack Types

```text
IndustryDefaultParameterPack: industry baseline
CategoryBestParameterPack: category side preferences
EnterpriseOpportunityStrategy: enterprise overrides
EnterpriseProfile: enterprise identity and owned asset refs
ClientOpportunityPolicy: optional customer playbook overlay
ResolvedParameterPack: runtime merged result
```

## Pitfalls

- **categoryProfile.industryId often missing**: EvidencePack's `categoryProfile` frequently contains only `{categoryId, categoryName, contentQueries, shelfTaskId}` without `industryId`. When resolving against `IndustryDefaultParameterPack`, you cannot explicitly link by `industryId` and must rely on a known default (e.g. `"industry_default_v1"`). To avoid silent mis-linking, always log the assumed industry pack ID in `missingStrategyInputs` when `industryId` is not present on the categoryProfile. Fix: either (a) add `"industryId": "commerce_default"` to the evidence pack's categoryProfile before resolution, or (b) always pass `--category-profile evidence/evidence_pack.json` to the resolver — the resolver will then detect the missing `industryId` and record `"CategoryProfile.industryId assumed <baseRef>"` in `missingStrategyInputs`. Without `--category-profile`, the check is skipped entirely and the fallback is silently missing from the trace.

- **Must always pass --category-profile to the resolver**: The resolver script only checks `categoryProfile.industryId` when `--category-profile` is provided. Without it, `missingStrategyInputs` silently omits the `"CategoryProfile.industryId assumed industry_default_v1"` entry, making the resolved pack appear more complete than it actually is. Always pass `--category-profile` pointing to the evidence_pack.json (which contains the categoryProfile) even when no category pack exists. This is the operational enabler of the industryId pitfall above.

- **Fallback trace must be explicit, not silent**: When `CategoryBestParameterPack` is absent, the resolution must set `fallbackFlags.categoryStrategyFallback = true` AND record a trace entry explaining which industry defaults were carried through unchanged. When `EnterpriseOpportunityStrategy` is absent, set `fallbackFlags.enterpriseStrategyMissing = true` and add `"EnterpriseOpportunityStrategy"` to `missingStrategyInputs`. The resolved pack must still be a valid output — missing layers are not errors, they are documented absences.

- **Enterprise identity is required for reliable competitor separation**: Without `EnterpriseProfile`, market list evidence cannot know whether a ranked item is own brand or competitor. Set `fallbackFlags.enterpriseProfileMissing = true`, add `"EnterpriseProfile"` to `missingStrategyInputs`, and downstream shelf analysis must mark ownership unknown instead of treating all market evidence as competitor evidence.

- **Client policy is optional, not a main-chain dependency**: Without `ClientOpportunityPolicy`, set `fallbackFlags.clientPolicyMissing = true`, add `"ClientOpportunityPolicy"` to `missingStrategyInputs`, and keep `clientOverlayStatus.policyAvailable = false`. Downstream opportunity translation and scoring must still produce generic actions and `baseGateDecision`.

- **CategoryProfile taxonomy gaps affect reasoning precision**: If `categoryProfile` lacks `demandTaxonomy`, `trendTaxonomy`, `visualPromiseTaxonomy`, or `shelfFitTaxonomy`, the four reasoning skills fall back to built-in defaults rather than category-tuned taxonomies. This is non-blocking but reduces precision of demand classification and trend signal extraction. Track as a suggested improvement in `quality.knownGaps`.

- **`--category-profile` must be passed to detect industryId gap**: The resolver only checks `categoryProfile.industryId` when `--category-profile` is provided. Without it, the `missingStrategyInputs` array is silently shorter — no `"CategoryProfile.industryId assumed industry_default_v1"` entry appears, and downstream consumers cannot tell whether the industry link was explicit or assumed. Always pass `--category-profile` pointing to the evidence pack (whose `categoryProfile` field the resolver reads) even when no explicit category pack exists.

- **`parameter_pack_changelog.json` is declared but not auto-generated**: The skill's Outputs section lists `strategy/parameter_pack_changelog.json`, but `build_resolved_parameter_pack.py` only writes `resolved_parameter_pack.json` and `analysis_strategy_trace.json`. The changelog must be created manually or by a separate tool. When auditing a task's strategy directory, do not treat a missing changelog as a resolver failure — it is expected behavior of the current script.

## Guardrails

- Every change must have a reason.
- Applicable industry, category, and scenes must be explicit.
- Known failure modes must be carried forward.
- Enterprise overrides should not be baked into category defaults.
- Enterprise identity should not be baked into category defaults.
- Missing category strategy should fallback to industry default and mark fallback.
- Missing enterprise strategy should mark enterprise unknown, not assume fit.
- Missing enterprise profile should mark competitor separation unknown.
- Missing client policy should mark overlay unavailable, not reduce generic opportunity judgement.
- Missing enterprise owned data should mark `enterpriseDataStatus=missing_or_unavailable`, not trigger `noEnterpriseFit` in generic scoring.

## Verification Checklist

- [ ] Pack has version and refs.
- [ ] Weight source is documented.
- [ ] Fact weights and dimension weights are separate.
- [ ] Gate rules are explicit.
- [ ] Resolution trace records overrides and fallback.
- [ ] Change log supports rollback.

## Support Files

- `references/verification-workflow.md` — step-by-step reproduce-and-diff verification pattern for validating resolved parameter packs against existing artifacts
- `scripts/build_resolved_parameter_pack.py` — resolver script (generates resolved pack + strategy trace)
