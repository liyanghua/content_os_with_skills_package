---
name: enterprise-data-fusion
description: "Use when converting enterprise-owned products, price bands, brand policy, supply chain, content capability, risk preference, and historical experiments into strategy-ready enterprise evidence."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, strategy, enterprise]
    related_skills: [enterprise-strategy-calibration, opportunity-score-gate]
---

# Enterprise Data Fusion

## Overview

This skill turns enterprise-owned inputs into `EnterpriseEvidencePack`, `EnterpriseCapabilityProfile`, and `EnterpriseConstraintProfile`.

It makes enterprise strategy usable without hardcoding private details into Hermes skills.

## When to Use

Use when the user asks to judge opportunities for a specific company or brand and has enterprise data such as products, price bands, brand policy, supply chain, content capability, risk preference, or historical experiments.

Do not use this skill to define category-wide defaults.

## Inputs

```text
OwnProductCatalog
PriceBandProfile
BrandPolicy
SupplyChainCapability
HistoricalExperiment[]
ContentCapability
RiskPreference
```

## Outputs

```text
strategy/enterprise_evidence_pack.json
strategy/enterprise_capability_profile.json
strategy/enterprise_constraint_profile.json
```

## Guardrails

- Keep private enterprise data in artifacts or config, not skill prompt.
- Separate capabilities from constraints.
- Historical experiment outcomes should be normalized into reusable signals.
- Do not assume own product fit without evidence.

## Verification Checklist

- [ ] Own products are mapped to evidence ids or refs.
- [ ] Brand and risk constraints are explicit.
- [ ] Historical experiments include outcomes.
- [ ] Output can feed enterprise strategy calibration.
- [ ] No category default is overwritten here.