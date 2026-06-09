---
name: trend-insight
description: "Use when extracting category trend signals from content hotspots, competitor patterns, style, craft, price band, and lifecycle evidence before opportunity scoring."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, reasoning, trend]
    related_skills: [evidence-pack, insight-report, opportunity-score-gate]
---

# Trend Insight

## Overview

This skill identifies market trend signals and separates temporary attention from durable opportunity direction.

It consumes `ResolvedParameterPack.resolvedFactWeights` and category trend taxonomy; it does not infer enterprise fit and does not calculate final opportunity score.

## When to Use

Use when evidence contains platform content, competitor products, pricing, style words, craft terms, shelf changes, or lifecycle signals.

Do not treat trend heat as business priority without demand and fit checks.

## Inputs

```text
EvidencePack
CategoryProfile
ResolvedParameterPack
SceneProfile optional
```

## Input Discovery

When the user provides only `artifactRoot`, discover inputs from:

```text
{artifactRoot}/evidence/evidence_pack.json
{artifactRoot}/strategy/resolved_parameter_pack.json
{artifactRoot}/strategy/analysis_strategy_trace.json
```

If `taskId` is provided without `artifactRoot`, ask for `artifactRoot` or use the current task artifact root already tracked by `industry-opportunity-brain`.

Minimal user prompt:

```text
/trend-insight
验证 taskId=g1_insight_validation
artifactRoot=projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

## Preflight

Before generating trend signals:

- If `{artifactRoot}/evidence/evidence_pack.json` is missing, stop and say to run `evidence-pack`.
- If `{artifactRoot}/strategy/resolved_parameter_pack.json` is missing, stop and say to run `parameter-pack-management`.
- Count blocks whose `usableFor` contains `trendStrength`.
- Count latent trend blocks: `monthly_speed_goods`, `weekly_speed_goods`, facts containing `salesRevenueMoM`, `salesRevenueYoY`, `salesVolumeMoM`, `salesVolumeYoY`, and `keyword_price_demand_proxy`.
- If `trendStrength` and latent trend evidence are both 0, output a trend gap and do not generate high-strength trend.
- Flag classification risk when `commentEvidence` or demand-only evidence is used as trend main evidence.
- If only `contentEvidence` or `engagementEvidence` exists, output `contentHotspot` or weak/medium trend only.
- If `activeGates.weakDataQuality` is active, confidence should not exceed medium unless speed or lifecycle evidence is present.

## Outputs

```text
reasoning/trend_signals.json
reasoning/trend_lifecycle_report.json
```

## Output Contract

Write outputs under the same `artifactRoot`:

```text
{artifactRoot}/reasoning/trend_signals.json
{artifactRoot}/reasoning/trend_lifecycle_report.json
```

Use `templates/trend_signals.json`. Populate:

```text
inputRefs
strategyRef
preflight
evidenceCoverage
appliedDimensionWeights
appliedFactWeights
activeGates
trendSignals
trendLifecycleReport
qualityEval
```

Each `trendSignal` must include:

```text
signalId
trendName
trendType
businessMeaning
trendDirection
description
lifecycle
strength
supportingEvidenceIds
counterEvidenceIds
lifecycleEvidenceIds
saturationEvidenceIds
missingEvidence
appliedRules
sourceEvidenceTypes
classificationRisk
whyThisIsTrend
whyThisIsNotDemand
confidence
```

After writing outputs, run:

```bash
python skills/reasoning/trend-insight/scripts/validate_trend_insight.py --artifact-root <artifactRoot>
```

To generate user-friendly trend cards after validation, run:

```bash
python skills/core/analysis-card-visualization/scripts/build_analysis_signal_cards.py \
  --artifact-root <artifactRoot> \
  --stage trend \
  --style xiaohongshu \
  --locale zh-CN
```

## Identity Contract (mandatory)

Each trend signal MUST carry an identity tuple drawn from
`category_profile.trendVocab`:

```text
identity = (theme_key, priceBandKey, styleAttrKey, lifecycle)
```

- `theme_key` ∈ `trendVocab.themes` (or `_other`).
- `priceBandKey` ∈ `trendVocab.priceBands` (or `_other`).
- `styleAttrKey` ∈ `trendVocab.styleAttrs` (or `_other`).
- `lifecycle` ∈ `trendVocab.lifecycleEnum`
  (`emerging|growing|mature|saturated|declining`) or `unknown`.

Identity rules (P0):

- Empty / `null` on any identity field is a P0 validator failure.
- `unknown` is allowed only on `lifecycle` and only when no
  `subType→lifecycle` mapping fires; it counts as `_other`-equivalent for
  clustering.
- `_other` is the explicit fallback; raises `vocabMissing.<segment>:<id>`
  soft warnings under `qualityEval.issues`.

Each trend signal MUST also carry a `metrics` object:

```text
metrics = {
  strength: low|medium|high|unknown,
  confidence: low|medium|high,
  MoMRange: {min, max} | null,
  YoYRange: {min, max} | null,
  durabilityFlag: bool,
  supportingEvidenceCount: int,
  counterEvidenceCount: int,
}
```

LLM authors free-text `trendName / description / whyThisIsTrend /
businessMeaning`. The deterministic builder
(`scripts/build_trend_signals.py`) attaches `identity` and `metrics`.

## Consumed Strategy Fields
resolvedFactWeights.priceBandMovement
resolvedFactWeights.lifecycleEvidence
activeGates.weakDataQuality
```

## Trend Dimensions

```text
contentHotspot
styleTrend
craftTrend
visualTrend
priceBandTrend
competitorPattern
lifecycleSignal
saturationSignal
```

## Pitfalls

- **`validate_trend_insight.py` trap: contentHotspot-only supporting evidence fails**: The validator checks `if not any(is_trend_evidence(block) for block in supporting_blocks)` and rejects signals where ALL supporting evidence is `contentEvidence` / `engagementEvidence`. Fix: always include at least one `trendStrength`-tagged or latent-trend block (speed goods, keyword_price_demand_proxy) in `supportingEvidenceIds`. Content/engagement IDs can be appended after the trend evidence IDs.

- **`validate_trend_insight.py` trap: keyword_price_demand_proxy requires "proxy" in appliedRules**: When any `supportingEvidenceIds` points to a `keyword_price_demand_proxy` block, the validator greps `appliedRules` (joined as text) for the word "proxy". If absent, it fails. Fix: always include a rule like `"keyword_price_demand_proxy blocks used as supporting — marked as PROXY evidence"` when proxy blocks appear in supporting IDs.

- **`salesRevenueMoM` / `salesRevenueYoY` are strings, not numbers**: Evidence pack facts store MoM/YoY values as JSON strings (e.g. `"91.7867"`) or sometimes `None`. Python format specs like `f"{mom:.1f}%"` will raise `ValueError: Unknown format code 'f' for object of type 'str'`. Always cast first: `f"{float(mom):.1f}%"` or use a safe helper `def safe_float(v): try: return float(v) except (TypeError, ValueError): return None`.

- **Evidence packs often have 0 blocks tagged `trendStrength`**: This is a common upstream gap in `evidence-pack`. Speed/velocity evidence (`monthly_speed_goods`, `weekly_speed_goods` with MoM/YoY) and `keyword_price_demand_proxy` blocks carry trend data but are frequently only tagged `["shelfFit"]` or `["contentPotential"]`. Before concluding there is no trend evidence, scan blocks whose subType contains "speed" or whose facts contain `salesRevenueMoM`/`salesRevenueYoY` — these are latent trend signals. If the evidence pack has not tagged them for `trendStrength`, either (a) request the pack be rebuilt with expanded usableFor, or (b) use them as trend proxies and record `appliedFactWeights.trendStrength` with a note about evidence reclassification. In degraded mode, output trend signals with `confidence: "low"` and populate `missingEvidence` on each signal.

## Guardrails

- Trend strength is not demand strength.
- Trend must be connected to evidence coverage and lifecycle status.
- Mark novelty, diffusion, saturation, and decline separately.
- Content heat alone is a hotspot, not a durable trend.
- Do not infer enterprise fit here.
- Do not use `commentEvidence` or `demandStrength` as trend main evidence.
- `keyword_price_demand_proxy` is a trend proxy and must be labeled as proxy.
- Do not output opportunity score, ranking, priority, or gate decision.

## Effect Evaluation

Populate `qualityEval` with these checks:

```text
evidenceRefsValid: every evidence id exists in EvidencePack
trendEvidenceValid: supporting evidence is trendStrength or documented latent trend evidence
lifecycleExplicit: lifecycle and trendDirection are populated
trendDemandSeparationPass: trend does not rely on demand/comment evidence as main proof
businessMeaningPass: trendName and businessMeaning are concrete
gapsExplicit: missing evidence is recorded
strategyConsumed: appliedDimensionWeights or appliedFactWeights are populated
noOpportunityScore: output contains no opportunity score, weighted score, ranking, or priority
```

Recommended scoring:

```text
25 evidence reference correctness
25 trend evidence validity
15 lifecycle clarity
15 trend / demand separation
10 business meaning
10 strategy consumption without scoring
```

`overallPass` requires all hard checks to pass and score >= 80.

## Verification Checklist

- [ ] Each trend cites evidence ids.
- [ ] Lifecycle status is explicit.
- [ ] Trend and demand are not conflated.
- [ ] Weak or saturated trends are marked.
- [ ] Applied fact weights and active gates are referenced.
- [ ] No final opportunity score is produced.
- [ ] `validate_trend_insight.py` passes.
- [ ] `analysis-card-visualization --stage trend` can render trend cards.
