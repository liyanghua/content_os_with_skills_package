---
name: visual-demand-probe
description: "Use when interpreting images, covers, first frames, product main images, or video scenes as visual promises and demand hypotheses that still require evidence validation."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, reasoning, visual]
    related_skills: [evidence-pack, demand-analysis, analysis-card-visualization, insight-report]
---

# Visual Demand Probe

## Overview

This skill turns visual materials into visual promises and demand hypotheses. It is a probe, not a demand validator.

It consumes `ResolvedParameterPack.resolvedFactWeights` and active gates such as `visualOnlyClaim` and `promiseProofGap`. It must never turn visual appeal or content heat into verified demand.

## When to Use

Use when evidence includes covers, first frames, video scenes, product main images, before/after content, or visual proof patterns.

Do not use visual signals alone to claim verified user demand or opportunity priority.

## Input Discovery

When the user provides only `artifactRoot`, discover inputs from:

```text
{artifactRoot}/evidence/evidence_pack.json
{artifactRoot}/strategy/resolved_parameter_pack.json
{artifactRoot}/strategy/analysis_strategy_trace.json
```

Minimal user prompt:

```text
/visual-demand-probe
验证 taskId=g1_insight_validation
artifactRoot=projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

## Preflight

Before generating visual hypotheses:

- If `{artifactRoot}/evidence/evidence_pack.json` is missing, stop and say to run `evidence-pack`.
- If `{artifactRoot}/strategy/resolved_parameter_pack.json` is missing, stop and say to run `parameter-pack-management`.
- Count blocks whose `usableFor` contains `visualConsistency`.
- Count visual material blocks with `contentEvidence` plus visual fields such as `coverUrl`, `title`, `desc`, `rawExcerpt`, or product image fields.
- Count media assets from `facts.coverUrl`, `facts.mainImageUrl`, `facts.imageUrl`, `facts.videoFirstFrameUrl`, `facts.firstFrameUrl`, `facts.thumbnailUrl`, and `facts.posterUrl`; write the count to `evidenceCoverage.visualMediaAssetCount`.
- If no visual evidence exists, output a gap and do not generate visual promise cards.
- If only `commentEvidence` exists, do not generate visual promise conclusions.
- If `activeGates.visualOnlyClaim` or `activeGates.promiseProofGap` is active, keep all demand statements as hypotheses.

## Output Contract

Write outputs under the same `artifactRoot`:

```text
{artifactRoot}/reasoning/visual_hypotheses.json
{artifactRoot}/reasoning/visual_consistency_report.json
```

Use `templates/visual_hypotheses.json`. Populate:

```text
inputRefs
strategyRef
preflight
evidenceCoverage
appliedDimensionWeights
appliedFactWeights
activeGates
visualPromises
visualDemandHypotheses
contentShelfVisualConsistency
visualConsistencyReport
qualityEval
```

Each `visualPromise` must include:

```text
promiseId
promise
businessMeaning
visualElements
proofPattern
supportingEvidenceIds
counterEvidenceIds
proofGapIds
visualEvidenceAssets
missingEvidence
appliedRules
sourceEvidenceTypes
classificationRisk
whyThisIsVisualPromise
whyThisIsNotDemand
confidence
```

Each `visualEvidenceAssets` item must include:

```text
assetId
assetType
url
sourceEvidenceId
displayRole
caption
traceStatus
```

Allowed `assetType` values:

```text
cover
main_image
image
video_first_frame
thumbnail
poster
```

The `url` must come directly from the source EvidenceBlock facts fields: `coverUrl`, `mainImageUrl`, `imageUrl`, `videoFirstFrameUrl`, `firstFrameUrl`, `thumbnailUrl`, or `posterUrl`. Do not create, rewrite, summarize, or infer image URLs.

Each `visualDemandHypothesis` must include:

```text
hypothesisId
hypothesis
relatedPromiseIds
requiredDemandEvidence
status
```

Allowed statuses:

```text
unverified
partially_supported
validated_by_demand_evidence
```

`validated_by_demand_evidence` requires explicit demand-analysis evidence and still must not be presented as a visual-only demand conclusion.

After writing outputs, run:

```bash
python skills/reasoning/visual-demand-probe/scripts/validate_visual_demand_probe.py --artifact-root <artifactRoot>
```

To generate user-friendly visual cards after validation, run:

```bash
python skills/core/analysis-card-visualization/scripts/build_analysis_signal_cards.py \
  --artifact-root <artifactRoot> \
  --stage visual \
  --style xiaohongshu \
  --locale zh-CN
```

## Identity Contract (mandatory)

Each visual promise MUST carry an identity tuple drawn from
`category_profile.visualVocab`:

```text
identity = (visualScene_key, audience_key, promiseType, materialType)
```

- `visualScene_key` ∈ `visualVocab.scenes` (or `_other`).
- `audience_key` ∈ `visualVocab.audiences` (or `general`/`_other`).
- `promiseType` ∈ `visualVocab.promiseTypes` (or `_other`).
- `materialType` ∈ `visualVocab.materialTypes` (or `_other`).

Identity rules (P0):

- Empty / `unknown` / `null` on any identity field is a P0 validator failure.
- `audience_key=general` is the documented neutral fallback when the visual
  promise cannot be cross-referenced to a specific demand
  `customer_key`; it does NOT count as an independent identity dimension in
  opportunity clustering.
- `_other` is the explicit fallback; raises
  `vocabMissing.<segment>:<promiseId>` soft warnings under
  `qualityEval.issues`.

Each visual promise MUST also carry a `metrics` object:

```text
metrics = {
  confidence: low|medium|high,
  mediaAssetCount: int,
  promiseProofGapFlag: bool,
  supportingEvidenceCount: int,
  counterEvidenceCount: int,
}
```

LLM authors free-text `promise / businessMeaning / visualElements /
whyThisIsVisualPromise`. The deterministic builder
(`scripts/build_visual_hypotheses.py`) attaches `identity` and `metrics`.

## Consumed Strategy Fields

```text
resolvedDimensionWeights.visualConsistency
resolvedFactWeights.visualPromise
resolvedFactWeights.beforeAfterProof
resolvedFactWeights.realPersonTryOn
resolvedFactWeights.closeUpDetailProof
resolvedFactWeights.proofAssetCapability
activeGates.visualOnlyClaim
activeGates.promiseProofGap
```

## Guardrails

- Visual promise is not verified demand.
- Image assets only prove what the cover, main image, first frame, or product image visibly claims; they do not prove purchase intent.
- Never fabricate visual evidence assets. If image fields are unavailable, mark the proof gap instead of using a placeholder image.
- A visual hypothesis must be passed to `demand-analysis` or matched with demand evidence.
- Mark what the image claims, what it proves, and what it fails to prove.
- Cross-check content visuals, competitor visuals, and product visuals when available.
- If `promiseProofGap` is active, mark required proof before launch-oriented action.
- Do not output opportunity score, ranking, priority, or final gate decision.

## Pitfalls

- **`visualElements` must be non-empty**: The validator checks `if not visualElements` per promise. An empty list fails with `"visualElements must be non-empty"`. Always populate with at least one descriptive element like `"真人试戴前后对比"` or `"商品主图展示轻薄工艺"`.

- **`proofGapIds` OR `missingEvidence` must be non-empty**: The validator checks `if not proofGapIds and not missingEvidence`. Both empty fails with `"proof gaps or missing evidence must be explicit"`. At minimum, populate `missingEvidence` with items like `"缺少真实用户独立试戴反馈"`.

- **`requiredDemandEvidence` must be non-empty when status is unverified or partially_supported**: The validator checks this as a hard requirement. Even for hypotheses that reference existing demand signals, list them explicitly: `"requiredDemandEvidence": ["demand signal ds_002: 50 comments about thickness/unnatural"]`.

- **`relatedPromiseIds` must reference existing `promiseId` values**: The validator builds a set of all `promiseId` strings from visualPromises and then checks each `relatedPromiseIds` entry. Referencing a non-existent promise fails. Generate all promises first, then build hypotheses referencing them.

- **`contentEvidence` and `shelfEvidence` both pass `is_visual_evidence()` via VISUAL_FACT_KEYS**: The validator accepts these types as visual evidence when their facts contain any of: `coverUrl`, `imageUrl`, `mainImageUrl`, `title`, `desc`, `goodsName`, `sellingPoint`. Use these as supporting evidence for visual promises from both content-side and shelf-side. Comment evidence does NOT pass this check.

- **Hypothesis `status` cannot be "verified"**: Only allowed values are `unverified`, `partially_supported`, `validated_by_demand_evidence`. Using "verified" fails validation with `"status must not be verified demand"`.

## Effect Evaluation

Populate `qualityEval` with these checks:

```text
evidenceRefsValid
visualEvidenceValid
visualDemandSeparationPass
businessMeaningPass
proofGapsExplicit
strategyConsumed
noOpportunityScore
```

Recommended scoring:

```text
25 evidence reference correctness
25 visual evidence validity
20 visual / demand separation
10 business meaning
10 proof gap clarity
10 strategy consumption without scoring
```

`overallPass` requires all hard checks to pass and score >= 80.

## Verification Checklist

- [ ] Each visual promise cites evidence ids.
- [ ] Demand hypotheses are labeled as hypotheses.
- [ ] Proof gaps are listed.
- [ ] Visual consistency is separated from demand strength.
- [ ] Applied fact weights and active gates are referenced.
- [ ] `validate_visual_demand_probe.py` passes.
- [ ] `analysis-card-visualization --stage visual` can render visual cards.
- [ ] No opportunity priority or final score is produced.
