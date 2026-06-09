---
name: strategy-auto-research
description: "Use when freezing the same dataset and comparing multiple opportunity scoring and gate parameter sets to learn category-level best opportunity judgment parameters."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, strategy, auto-research]
    related_skills: [opportunity-score-gate, parameter-pack-management]
---

# Strategy Auto Research

## Overview

This skill learns category-level opportunity judgment parameters by freezing one dataset and comparing multiple parameter sets across the same opportunity generation chain.

It does not create private enterprise strategy. It learns category defaults.

## When to Use

Use when the user asks to:

- find the best scoring weights for a category
- compare demand-first vs trend-first strategies
- tune gates and evidence penalties
- produce a reusable category parameter pack

Do not use when the dataset is not frozen or the evaluation criteria are unclear.

## Inputs

```text
FrozenDataset
EvidencePack
OpportunityCard[]
CandidateParameterSets
EvalCriteria
CategoryProfile
```

## Outputs

```text
strategy/auto_research_runs.json
strategy/parameter_comparison_report.json
strategy/category_best_parameter_pack.json
```

`strategy/category_best_parameter_pack.json` must conform to the `parameter-pack-management` `CategoryBestParameterPack` protocol:

```text
packType = categoryBest
baseIndustryPackRef
dimensionOverrides
factOverrides
thresholdOverrides
gateOverrides
evidencePreference
experimentPolicy
applicableScenes
knownFailureModes
learnedFromRuns
```

`auto_research_runs.json` should retain candidate parameter sets, score results, failure modes, winning reasons, and known overfit risks. The recommended pack is written as a reusable category pack and then consumed by `parameter-pack-management`.

## Tunable Parameters

```text
demandStrength weight
trendStrength weight
contentPotential weight
shelfFit weight
ownProductFit weight
visualConsistency weight
dataQuality penalty
risk gate threshold
weak evidence handling
observe/evaluate/initiate thresholds
```

## Guardrails

- Use the same frozen dataset for all runs.
- Compare parameter sets with the same evaluation criteria.
- Record failure modes, not only winners.
- Do not overfit to one enterprise’s constraints.
- Category pack should be reusable across enterprises.
- Do not run auto-research in the runtime reasoning chain.
- Do not write enterprise private strategy back into `CategoryBestParameterPack`.

## Verification Checklist

- [ ] Dataset is frozen.
- [ ] Parameter sets are explicit.
- [ ] Evaluation criteria are explicit.
- [ ] Comparison includes tradeoffs and failure modes.
- [ ] Output can feed `parameter-pack-management`.
