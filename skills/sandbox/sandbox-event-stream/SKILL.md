---
name: sandbox-event-stream
description: "Use when representing opportunity generation or project review as replayable stage-level events for observability, questioning, and post-review memory extraction."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, sandbox, events]
    related_skills: [opportunity-sandbox-generation, project-review-sandbox, industry-memory]
---

# Sandbox Event Stream

## Overview

This skill defines the event stream for opportunity generation and project review sandboxes. It makes the decision process replayable and auditable.

## When to Use

Use when a sandbox session needs events for streaming, replay, review, or memory extraction.

Do not use it as a business judgment layer by itself.

## Inputs

```text
SandboxSession
RoleOpinion[]
OpportunityCard[] optional
ReviewDecision optional
```

## Outputs

```text
sandbox/events.jsonl
sandbox/sse_replay_log.json
```

## Event Types

```text
seed_generated
roles_created
discussion_started
argument_raised
risk_challenged
consensus_updated
report_generated
decision_finalized
```

## Guardrails

- Events should be append-only.
- Include references instead of embedding large artifacts.
- Mark assumptions and evidence references.
- Preserve dissent and challenge events.

## Verification Checklist

- [ ] Events have sessionId and eventId.
- [ ] Event order is replayable.
- [ ] Evidence refs are preserved.
- [ ] Decisions are represented as events.
- [ ] Output can feed memory extraction.