---
name: industry-memory
description: "Use when extracting reusable category knowledge, evidence patterns, successful cases, failed cases, risk patterns, and strategy evolution records from opportunity artifacts and reviews."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, memory]
    related_skills: [project-review-sandbox, experiment-feedback, training-dataset-builder]
---

# Industry Memory

## Overview

This skill extracts reusable industry memory from evidence, opportunity cards, scoring, reviews, and experiment outcomes.

Memory is not a session log. It is reusable judgment material for future opportunity reasoning.

## When to Use

Use after review, experiment feedback, or repeated evidence patterns appear.

Do not use it to save raw private data or temporary conversation progress.

## Inputs

```text
EvidencePack
OpportunityCard[]
ScoreGateResult
ReviewDecision optional
ExperimentResult optional
CategoryProfile
```

## Outputs

```text
memory/memory_items.jsonl
memory/evidence_patterns.json
memory/strategy_evolution_records.json
```

## Memory Types

```text
category_knowledge
success_case
failure_case
evidence_pattern
strategy_evolution
risk_pattern
```

## Guardrails

- Memory must cite artifact refs or evidence refs.
- Failed cases and risk patterns are first-class memory.
- Do not store raw private data when refs or summaries are enough.
- Add validity windows where market conditions may change.

## Verification Checklist

- [ ] Memory item has type and category id.
- [ ] Source refs are present.
- [ ] Confidence is explicit.
- [ ] Private raw data is not copied unnecessarily.
- [ ] Output can feed training sample generation.