---
name: opportunity-sandbox-generation
description: "Use when running a reviewable multi-role opportunity generation session from evidence, parameter packs, and existing opportunity cards before final business review."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, sandbox]
    related_skills: [opportunity-card, opportunity-score-gate, sandbox-event-stream]
---

# Opportunity Sandbox Generation

## Overview

This skill structures a multi-role opportunity generation sandbox. It makes opportunity creation observable, debatable, and revisable.

The output is not only a better card, but also a trace of how the card changed.

## When to Use

Use when the user wants to generate or revise opportunities through a visible discussion process.

Do not use it as a replacement for evidence pack or scoring.

## Inputs

```text
EvidencePack
InsightReport
OpportunityCard[] optional
CategoryBestParameterPack optional
EnterpriseOpportunityStrategy optional
```

## Outputs

```text
sandbox/opportunity_generation_session.json
sandbox/events.jsonl
sandbox/revised_opportunity_cards.json
sandbox/consensus_report.json
```

## Roles

```text
demand_analyst
trend_analyst
product_operator
content_strategist
risk_reviewer
enterprise_representative optional
```

## Guardrails

- Every role argument should cite evidence or state assumptions.
- Consensus should not hide disagreements.
- Revisions must preserve evidence references.
- Sandbox output still requires score + gate before prioritization.

## Verification Checklist

- [ ] Session roles are explicit.
- [ ] Discussion trace exists.
- [ ] Revisions cite evidence.
- [ ] Consensus and disagreements are both captured.
- [ ] Output can feed project review or scoring.