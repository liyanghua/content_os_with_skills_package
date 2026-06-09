---
name: enterprise-strategy-calibration
description: "Use when adapting category best opportunity parameters into enterprise-specific weights, thresholds, gates, and execution preferences based on company evidence and historical outcomes."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, strategy, enterprise]
    related_skills: [enterprise-data-fusion, parameter-pack-management, opportunity-score-gate]
---

# Enterprise Strategy Calibration

## Overview

This skill adapts a category parameter pack into an enterprise-specific opportunity judgment strategy.

It answers: which category opportunities are worth doing for this company?

## When to Use

Use when the user wants to re-rank or re-judge opportunities using enterprise products, capabilities, risk preference, brand constraints, and historical experiments.

Do not use it to replace the category parameter pack.

## Inputs

```text
CategoryBestParameterPack
EnterpriseEvidencePack
EnterpriseCapabilityProfile
EnterpriseConstraintProfile
HistoricalExperiment[] optional
BusinessGoal
```

## Outputs

```text
strategy/enterprise_opportunity_strategy.json
```

## Calibration Targets

```text
weightOverrides
thresholdOverrides
gateOverrides
executionPreference
fastValidationPolicy
riskPreference
```

## Guardrails

- Industry-valid does not mean enterprise-valid.
- Enterprise inability to prove a promise should downgrade or gate the opportunity.
- Fast low-cost validation capability can move weak signals into `evaluate`, not directly `initiate`.
- Keep category defaults and enterprise overrides separate.

## Verification Checklist

- [ ] Base parameter pack is referenced.
- [ ] Enterprise overrides have evidence.
- [ ] Gate changes are explicit.
- [ ] Execution preferences are actionable.
- [ ] Output can feed opportunity scoring.