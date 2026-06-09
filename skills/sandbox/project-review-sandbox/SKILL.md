---
name: project-review-sandbox
description: "Use when reviewing priority opportunity cards through multi-role project approval debate across demand, product, content, shelf, execution, and risk before experiment commitment."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, sandbox, review]
    related_skills: [opportunity-score-gate, sandbox-event-stream, experiment-feedback]
---

# Project Review Sandbox

## Overview

This skill structures a project review sandbox for priority opportunity cards. It helps decide whether an opportunity should be tested, revised, observed, or blocked.

## When to Use

Use after opportunity cards have score and gate decisions, especially when the decision requires business judgment or cross-role review.

Do not use it before evidence, card, and score are available.

## Inputs

```text
OpportunityCard[]
ScoreGateResult
EvidencePack
EnterpriseOpportunityStrategy optional
```

## Outputs

```text
sandbox/project_review_session.json
sandbox/events.jsonl
sandbox/review_decision.json
sandbox/review_risk_list.json
```

## Review Roles

```text
demand_reviewer
product_reviewer
content_reviewer
shelf_reviewer
risk_reviewer
operator_or_owner
```

## Decisions

```text
approve_experiment
needs_more_evidence
revise_card
observe
reject
blocked
```

## Guardrails

- Review must explain disagreements.
- A high score cannot override a blocking gate without human approval.
- Required evidence and next actions must be explicit.
- Review outcome should feed memory and experiment feedback.

## Verification Checklist

- [ ] Review decision is explicit.
- [ ] Risk list is explicit.
- [ ] Required evidence or actions are listed.
- [ ] Role opinions are preserved.
- [ ] Output can feed experiment feedback or industry memory.