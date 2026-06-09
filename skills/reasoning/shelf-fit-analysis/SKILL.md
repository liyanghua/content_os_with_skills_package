---
name: shelf-fit-analysis
description: "Use when judging whether content, demand, trend, or visual directions can be carried by products, SKU structure, main images, price band, reviews, links, and competitor differentiation before opportunity prioritization."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, reasoning, shelf]
    related_skills: [evidence-pack, shelf-market-intelligence, analysis-card-visualization, insight-report]
---

# Shelf Fit Analysis

## Overview

This skill evaluates whether a demand, trend, content, or visual direction can be carried by the shelf: products, SKU, price, main image, review proof, and link structure.

It also evaluates competitive differentiation. If competitors already carry a direction, own shelf fit must answer what they cover, where they are weak, and what differentiated angle is available.

It consumes `ResolvedParameterPack.resolvedFactWeights`, `activeGates`, and optional enterprise strategy. It does not infer demand strength or produce opportunity priority.

## When to Use

Use when evidence includes competitor products, own products, commerce pages, SKU, price bands, product images, reviews, link structure, or a direction that needs commerce validation.

Do not use it to infer demand strength or final opportunity score.

## Input Discovery

When the user provides only `artifactRoot`, discover inputs from:

```text
{artifactRoot}/evidence/evidence_pack.json
{artifactRoot}/strategy/resolved_parameter_pack.json
{artifactRoot}/strategy/analysis_strategy_trace.json
{artifactRoot}/reasoning/demand_signals.json optional
{artifactRoot}/reasoning/trend_signals.json optional
{artifactRoot}/reasoning/visual_hypotheses.json optional
```

Minimal user prompt:

```text
/shelf-fit-analysis
验证 taskId=g1_insight_validation
artifactRoot=projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

## Preflight

Before generating shelf fit signals:

- If `{artifactRoot}/evidence/evidence_pack.json` is missing, stop and say to run `evidence-pack`.
- If `{artifactRoot}/strategy/resolved_parameter_pack.json` is missing, stop and say to run `parameter-pack-management`.
- Count blocks whose `usableFor` contains `shelfFit`.
- Count `shelfEvidence` and `productEvidence` blocks, plus commerce-like facts such as `goodsName`, `sellingPoint`, `price`, `priceBand`, `sku`, `review`, `link`, `mainImageUrl`.
- If no shelf/product evidence exists, output a shelf gap and keep fit as `unknown`.
- Missing enterprise data is not an error, but own fit must be `unknown` or carry `enterpriseGap`.
- If competitor shelf fit is `strong` or `medium`, require `competitiveDifferentiation`.
- Read `resolved_parameter_pack.enterpriseIdentity` before competitor analysis. Market evidence whose `brandName`, `shopName`, or `shopId` matches own identity is own market performance, not competitor evidence.

## Output Contract

Write output under the same `artifactRoot`:

```text
{artifactRoot}/reasoning/shelf_fit_report.json
```

Use `templates/shelf_fit_report.json`. Populate:

```text
inputRefs
strategyRef
preflight
evidenceCoverage
appliedDimensionWeights
appliedFactWeights
activeGates
ownershipResolution
shelfFitSignals
qualityEval
```

Each `shelfFitSignal` must include:

```text
signalId
opportunityDirectionRef
businessMeaning
competitorShelfFit
ownShelfFit
priceBandFit
skuFit
mainImageProof
reviewProof
linkStructureFit
supportingEvidenceIds
counterEvidenceIds
enterpriseGap
shelfGaps
recommendedFixes
appliedRules
sourceEvidenceTypes
classificationRisk
competitiveDifferentiation
ownMarketPerformance
competitorComparison
```

`competitiveDifferentiation` must include:

```text
competitorAlreadyCovers
competitorProofLevel
competitorWeaknesses
parityRisk
differentiationAngles
ownDifferentiationReadiness
requiredShelfChanges
supportingCompetitorEvidenceIds
```

`ownershipResolution` must include:

```text
identitySource
ownBrandNames
ownShopNames
ownShopIds
ownMarketEvidenceIds
ownEnterpriseEvidenceIds
competitorEvidenceIds
excludedOwnEvidenceIds
ownershipWarnings
```

`ownMarketPerformance` captures own brand appearing in market lists. `competitorComparison` captures only true competitor evidence after own brand/shop exclusion.

After writing output, run:

```bash
python skills/reasoning/shelf-fit-analysis/scripts/validate_shelf_fit_analysis.py --artifact-root <artifactRoot>
```

To generate user-friendly shelf cards after validation, run:

```bash
python skills/core/analysis-card-visualization/scripts/build_analysis_signal_cards.py \
  --artifact-root <artifactRoot> \
  --stage shelf \
  --style xiaohongshu \
  --locale zh-CN
```

## Identity Contract (mandatory)

Each shelf-fit signal MUST carry an identity tuple drawn from
`category_profile.shelfVocab`:

```text
identity = (productScope_key, gapType, competitorCoverage, ownCoverage, priceBandKey)
```

- `productScope_key` ∈ `shelfVocab.productScopes` (or `_other`).
- `gapType` ∈ `shelfVocab.gapTypes` (or `_other`).
- `competitorCoverage` ∈ `shelfVocab.coverageLevels`
  (`uncovered|partial|fully_covered`).
- `ownCoverage` ∈ `shelfVocab.coverageLevels`.
- `priceBandKey` ∈ `shelfVocab.priceBandKeys`
  (`entry|mid|premium|luxury`) or `_other`.

Identity rules (P0):

- Empty / `unknown` / `null` on any identity field is a P0 validator failure.
- `coverage` levels are deterministic functions of own/rival SKU counts
  (`<1 → uncovered`, `<3 → partial`, `≥3 → fully_covered`).
- `_other` is the explicit fallback for `productScope_key / gapType /
  priceBandKey` only; raises `vocabMissing.<segment>:<signalId>` soft
  warnings under `qualityEval.issues`.

Each shelf signal MUST also carry a `metrics` object:

```text
metrics = {
  competitorShelfFit: weak|medium|strong|unknown,
  ownShelfFit: weak|medium|strong|unknown,
  skuCount: int,
  ownSkuCount: int,
  rivalSkuCount: int,
  priceBandWidth: float,
  reviewCount: int,
  supportingEvidenceCount: int,
  counterEvidenceCount: int,
}
```

LLM authors free-text `businessMeaning / enterpriseGap / shelfGaps /
recommendedFixes / competitiveDifferentiation`. The deterministic builder
(`scripts/build_shelf_fit_report.py`) attaches `identity`, `metrics`, and
the `ownershipResolution` block based on
`resolved_parameter_pack.enterpriseIdentity`.

## Consumed Strategy Fields
resolvedFactWeights.ownProductCoverage
resolvedFactWeights.priceBandCapability
resolvedFactWeights.reviewProof
resolvedFactWeights.proofAssetCapability
resolvedFactWeights.competitorPattern
activeGates.noShelfFit
activeGates.noEnterpriseFit
activeGates.promiseProofGap
```

## Competitive Differentiation Rules

- Do not treat all `market.*` evidence as competitor evidence.
- `toolName` containing `.self.` or `type=enterpriseEvidence` is own evidence.
- `market.*` evidence matching `enterpriseIdentity.ownBrandNames`, `ownShopNames`, or `ownShopIds` is own market performance.
- Only market evidence that does not match own identity can enter `supportingCompetitorEvidenceIds` or `competitorComparison.trueCompetitorEvidenceIds`.
- If own brand ranks #1, write "自有品牌已在市场验证该方向"; never write "竞品{ownBrandName}".
- If `competitorShelfFit` is `strong` or `medium`, `competitiveDifferentiation` is required.
- If competitors already cover the direction, do not conclude own fit without a differentiation angle or explicit parity risk.
- If `differentiationAngles` is empty, set `parityRisk=high` or `ownDifferentiationReadiness=weak`, and populate `requiredShelfChanges`.
- Differentiation angles must come from shelf evidence: price band space, material/craft, wearing method, main image proof, review proof, SKU composition, use scenario, service, delivery, or enterprise capability.
- Competitor proof does not imply own product fit.

## Pitfalls

- **`ownShelfFit` non-unknown requires non-empty `enterpriseGap`**: The validator checks `if own_fit in {"weak", "medium", "strong"} and not enterprise_gap` and fails with `"ownShelfFit cannot be assumed without enterpriseGap or own evidence"`. Fix: whenever `ownShelfFit` is anything other than `"unknown"`, populate `enterpriseGap` with at least one item describing what is known/unknown about own capability. Even when own products cover the direction, list gaps like "all products are old SKUs" or "missing proof assets for this specific angle".

- **All seven fit-level fields must use exact enum values**: `competitorShelfFit`, `ownShelfFit`, `priceBandFit`, `skuFit`, `mainImageProof`, `reviewProof`, `linkStructureFit` — each must be one of `{"unknown", "weak", "medium", "strong"}`. Any typo or null value fails immediately per-field. Use `"unknown"` as default rather than omitting or leaving null.

- **`competitiveDifferentiation` must contain all 8 sub-fields when competitorShelfFit is medium/strong**: The validator checks for: `competitorAlreadyCovers`, `competitorProofLevel`, `parityRisk`, `differentiationAngles`, `ownDifferentiationReadiness`, `requiredShelfChanges`, `supportingCompetitorEvidenceIds`. Missing any one fails.

- **Empty `differentiationAngles` triggers three cascading requirements**: If the list is empty: (1) `parityRisk` must be `"high"`, (2) `ownDifferentiationReadiness` must be `"weak"` or `"unknown"`, (3) `requiredShelfChanges` must be non-empty. All three fire independently.

- **`shelfGaps` and `recommendedFixes` must be non-empty together**: The validator checks `if not shelfGaps and not recommendedFixes` — at least one must be a non-empty list. Both empty fails with `"shelfGaps or recommendedFixes must be actionable"`.

- **`supportingEvidenceIds` must only reference shelf/product evidence**: The validator calls `is_shelf_evidence()` which accepts blocks with `shelfFit` in usableFor, type `shelfEvidence`/`productEvidence`, or facts containing commerce keys. `commentEvidence`, `engagementEvidence`, and bare `contentEvidence` blocks will be rejected. Use price_band_summary, monthly_top_goods, and enterpriseEvidence IDs.

- **Validator's own-brand-in-copy detection is pattern-based, not substring**: The validator uses exact patterns (`竞品{brand}`, `竞品 {brand}`, `避开{brand}正面斗争`, `避开 {brand} 正面斗争`) and a regex (`竞品[^，。；;]*{brand}`). Portfolio strategy text like `"避开天空树'薄到透明'正面对标"` or `"自有品牌已在市场验证该方向"` passes because it does not match these patterns. This is correct behavior — recommendedFixes may mention own brand as context (e.g. "avoid cannibalizing own SKU positioning") without labeling it as a competitor. Do not manually flag these as violations.

## Guardrails

- Shelf fit is not demand.
- Weak shelf fit should downgrade launch readiness in later scoring, not here.
- Separate competitor shelf fit and own shelf fit.
- Own product fit must not be assumed from competitor fit.
- Missing enterprise data must become `unknown` or `enterpriseGap`, not assumed fit.
- Do not output opportunity score, ranking, priority, or final gate decision.

## Effect Evaluation

Populate `qualityEval` with these checks:

```text
evidenceRefsValid
shelfEvidenceValid
competitorOwnSeparationPass
competitiveDifferentiationPass
enterpriseUnknownHandled
businessMeaningPass
shelfGapsActionable
strategyConsumed
noOpportunityScore
```

Recommended scoring:

```text
20 evidence reference correctness
20 shelf/product evidence validity
20 competitor / own separation
15 competitive differentiation
10 enterprise gap handling
10 actionable shelf fixes
5 strategy consumption without scoring
```

`overallPass` requires all hard checks to pass and score >= 80.

## Verification Checklist

- [ ] Product and SKU evidence is cited.
- [ ] Price band fit is explicit.
- [ ] Own product fit is not assumed from competitor fit.
- [ ] Competitive differentiation is explicit when competitor fit is medium or strong.
- [ ] Shelf gaps are actionable.
- [ ] Applied fact weights and active gates are referenced.
- [ ] `validate_shelf_fit_analysis.py` passes.
- [ ] `analysis-card-visualization --stage shelf` can render shelf cards.
- [ ] No final score is produced.
