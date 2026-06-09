---
name: demand-analysis
description: "Use when separating verified user demand from visual or content hypotheses by analyzing comments, Q&A, search, transaction, customer service, review, repeat purchase, or enterprise demand evidence."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, reasoning, demand]
    related_skills: [evidence-pack, insight-report, visual-demand-probe]
---

# Demand Analysis

## Overview

This skill extracts real demand signals from evidence. Its job is to distinguish verified demand from weak signals, visual assumptions, and content popularity.

It consumes `ResolvedParameterPack.resolvedFactWeights` and `activeGates`; it does not calculate final opportunity score.

## When to Use

Use when an `EvidencePack` contains comments, Q&A, search, transaction, customer service, review, repeat purchase, or enterprise demand evidence.

Do not use this skill to validate demand from visual evidence alone.

## Inputs

```text
EvidencePack
CategoryProfile
ResolvedParameterPack
SceneProfile optional
EnterpriseOpportunityStrategy optional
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
/demand-analysis
验证 taskId=g1_insight_validation
artifactRoot=projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

## Preflight

Before generating demand signals:

- If `{artifactRoot}/evidence/evidence_pack.json` is missing, stop and say to run `evidence-pack`.
- If `{artifactRoot}/strategy/resolved_parameter_pack.json` is missing, stop and say to run `parameter-pack-management`.
- Count blocks whose `usableFor` contains `demandStrength`.
- Count `commentEvidence` blocks.
- Flag `classificationRisk` when `contentEvidence`, `engagementEvidence`, `shelfEvidence`, or `productEvidence` is tagged with `demandStrength`.
- If `demandStrength` evidence is 0, output a demand gap and do not generate `strong` demand.
- If `activeGates.noDemandEvidence` is active, do not mark any signal as `strong`.
- If `resolvedFactWeights` is missing or empty, lower confidence and record a gap.

## Outputs

```text
reasoning/demand_signals.json
reasoning/demand_gap_report.json
```

## Output Contract

Write outputs under the same `artifactRoot`:

```text
{artifactRoot}/reasoning/demand_signals.json
{artifactRoot}/reasoning/demand_gap_report.json
```

Use `templates/demand_signals.json`. Populate:

```text
inputRefs
strategyRef
preflight
evidenceCoverage
appliedFactWeights
activeGates
demandSignals
demandGapReport
qualityEval
```

Each `demandSignal` must include:

```text
signalId
customer
scenario
painOrJob
desiredOutcome
objections
strength
supportingEvidenceIds
counterEvidenceIds
missingEvidence
appliedRules
sourceEvidenceTypes
classificationRisk
whyThisIsDemand
confidence
```

After writing outputs, run:

```bash
python skills/reasoning/demand-analysis/scripts/validate_demand_analysis.py --artifact-root <artifactRoot>
```

## Identity Contract (mandatory)

Each demand signal MUST carry an identity tuple drawn from
`category_profile.demandVocab`:

```text
identity = (customer_key, scenario_key, painOrJob_key)
```

- `customer_key` ∈ `demandVocab.customers` (or `_other`).
- `scenario_key` ∈ `demandVocab.scenarios` (or `_other`).
- `painOrJob_key` ∈ `demandVocab.painOrJobs` (or `_other`).

Identity rules (P0):

- Empty / `unknown` / `null` on any identity field is a P0 validator failure.
- The identity tuple is the cluster key downstream consumers (insight-report,
  opportunity identity clustering) join on.
- `_other` is allowed as the explicit fallback and raises
  `vocabMissing.<segment>:<signalId>` soft warnings under
  `qualityEval.issues`; it does NOT count as an independent identity dimension
  in opportunity clustering.

Each demand signal MUST also carry a `metrics` object:

```text
metrics = {
  strength: low|medium|high|strong|unknown,
  confidence: low|medium|high,
  supportingEvidenceCount: int,
  counterEvidenceCount: int,
}
```

LLM authors free-text `customer / scenario / painOrJob / desiredOutcome /
whyThisIsDemand`. The deterministic builder
(`scripts/build_demand_signals.py`) attaches `identity` and `metrics`. Builder
runs in `post_process` mode when `demand_signals.json` already exists, or in
`pure_evidence` mode when the LLM did not produce a draft.

## Consumed Strategy Fields
resolvedFactWeights.transactionEvidence
resolvedFactWeights.reviewProof
activeGates.noDemandEvidence
activeGates.visualOnlyClaim
```

## Demand Signal Levels

```text
strong: repeated explicit pain, purchase intent, search/transaction/review support
medium: repeated concern or preference, but weak purchase evidence
weak: content reaction or isolated comment
hypothesis: inferred from visual/content evidence only
unknown: insufficient demand evidence
```

## Implementation Notes

- **No automation script exists.** Unlike `evidence-pack` (which has `build_evidence_pack.py`), this skill requires LLM-driven analysis. The agent reads evidence blocks, classifies comments by keyword matching, cross-validates with shelf data, and produces `demand_signals.json` + `demand_gap_report.json` directly.
- **Classification reference**: See `references/comment_demand_classification.md` for Chinese e-commerce comment keyword lists, typical distributions, strength assignment rules, and gap report patterns.
- **commentEvidence blocks lack pre-classified fields**: `demandTag`, `painPoint`, and `topic` are NOT populated by the evidence-pack builder. The agent must derive these from `rawExcerpt` / `facts.content` text analysis.
- **Output directory**: Write to `{artifactRoot}/reasoning/` (create if absent). Both `demand_signals.json` and `demand_gap_report.json` go in the same directory.
- **EngagementEvidence blocks have `usableFor: ["contentPotential"]` only** — they do NOT carry `demandStrength` and should only generate `weak` signals with the guardrail note "content engagement cannot verify demand alone".

## Pitfalls

- **`validate_demand_analysis.py` trap: noDemandEvidence in activeGates triggers false failure**: The validator checks `if signal.strength == "strong" and "noDemandEvidence" in demand_output.activeGates` → failure. Even when `noDemandEvidence` gate has PASSED (demandStrength blocks exist), including it in the demand output's `activeGates` will block all strong signals. Fix: exclude `noDemandEvidence` from the demand output's `activeGates` when the gate has passed. Keep only gates that still actively constrain the output (e.g. `visualOnlyClaim`, `weakDataQuality`).

- **`validate_demand_analysis.py` trap: supportingEvidenceIds must be non-empty for ALL signals**: The validator rejects any signal with empty `supportingEvidenceIds`, even if the signal is purely cross-validation context (e.g. shelf transaction evidence). You cannot have a "context-only" signal with zero supporting IDs. Fix: either merge cross-validation signals into existing demand signals as `appliedRules` text, or ensure every signal has at least one commentEvidence ID in `supportingEvidenceIds`.

- **`validate_demand_analysis.py` trap: qualityEval.score not totalScore**: The validator checks `qualityEval.score >= 80`. Using `totalScore` or any other key will fail validation. Also `qualityEval.overallPass` must be exactly `True` (boolean, not string).

- **~47% of comments are social noise**: In Chinese social platforms (Douyin, Xiaohongshu), nearly half of comments are @friends, emojis, off-topic chatter, or timestamps. Do not force-classify these — report as an info-level `classification_coverage` gap and exclude from signal evidence counts.
- **A comment can belong to multiple keyword categories**: e.g., "你的发色是什么颜色呀 感觉跟假刘海过度特别自然 我想去染这个后买！" matches both `pain_color_mismatch` and `purchase_intent_buy`. Assign the comment to ALL matching signal categories; the `supportingEvidenceIds` arrays may overlap.
- **contentEvidence blocks carry NO demand signal**: They describe the content itself (title, creator, hashtags), not user demand. Do not include them in demand signals directly — only use them as context for which content generated the comments.
- **Shelf evidence as demand cross-validation**: `monthly_top_goods` with high `salesRevenue` and `sellingPoint` that mirrors comment pain points is the strongest cross-validation. Always check `sellingPoint` text against classified pain categories.
- **riskEvidence blocks**: May contain compliance or safety concerns that become `counterEvidenceIds` or `objections` on relevant signals. Do not ignore them.

## Guardrails

- Visual promise can only produce `hypothesis` unless supported by demand evidence.
- Content engagement is not demand by itself.
- Separate target customer, scenario, pain, desired outcome, objection, and proof evidence.
- Use fact weights to rank evidence strength, but keep raw evidence ids visible.
- Report demand gaps instead of upgrading weak evidence.
- If `noDemandEvidence` is active, do not mark any signal as strong.
- Use only `commentEvidence` or blocks tagged `demandStrength` as supporting evidence for verified demand.
- `contentEvidence`, `engagementEvidence`, `shelfEvidence`, and `productEvidence` may be background or counter-evidence only; they are not verified demand.
- Do not output opportunity score, ranking, priority, or gate decision.

## Effect Evaluation

Populate `qualityEval` with these checks:

```text
evidenceRefsValid: every supportingEvidenceId exists in EvidencePack
demandIsolationPass: supporting evidence is demandStrength/commentEvidence only
businessSpecificityPass: customer, scenario, painOrJob, desiredOutcome are concrete
gapsExplicit: missing evidence is recorded
strategyConsumed: appliedFactWeights and activeGates are populated or gaps explain why
noOpportunityScore: output contains no opportunity score, weighted score, ranking, or priority
```

Recommended scoring:

```text
30 evidence reference correctness
25 demand / weak-signal isolation
20 business specificity
15 explicit gaps
10 strategy consumption without scoring
```

`overallPass` requires all hard checks to pass and score >= 80.

## Verification Checklist

- [ ] Each demand signal cites evidence ids.
- [ ] Hypotheses are not marked as verified demand.
- [ ] Demand gaps are explicit.
- [ ] Customer and scenario are stated.
- [ ] Applied fact weights and active gates are referenced.
- [ ] No final opportunity score is produced.
