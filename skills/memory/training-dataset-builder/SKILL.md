---
name: training-dataset-builder
description: "Use when converting reviewed opportunity cards, score gates, sandbox decisions, industry memory, and experiment outcomes into supervised or preference training samples."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, training-data]
    related_skills: [industry-memory, experiment-feedback]
---

# Training Dataset Builder

## Overview

This skill converts evaluated opportunity artifacts into training samples for future industry or strategy models.

It should only use artifacts with review, evaluation, or outcome labels.

## When to Use

Use when there are reviewed cards, score/gate results, sandbox decisions, memory items, or experiment outcomes ready for dataset construction.

Do not use it to train on raw unreviewed outputs.

## Inputs

```text
OpportunityCard[]
ScoreGateResult
ReviewDecision optional
ExperimentFeedback optional
IndustryMemoryItem[] optional
EvalRecord[]
```

## Outputs

```text
training/supervised_samples.jsonl
training/preference_pairs.jsonl
training/reasoning_trace_samples.jsonl
```

## Sample Types

```text
SupervisedSample
PreferencePair
ReasoningTraceSample
```

## Guardrails

- Only include reviewed, evaluated, or outcome-labeled artifacts.
- Keep private raw data as references or redacted summaries.
- Preserve negative and blocked examples.
- Include gate labels, not only score labels.
- Do not mix enterprise-private samples into category-general datasets without marking scope.

## Verification Checklist

- [ ] Sample source artifact is traceable.
- [ ] Label source is explicit.
- [ ] Private data is referenced or redacted.
- [ ] Success, failure, blocked, and inconclusive cases are preserved.
- [ ] Dataset scope is marked as category-general or enterprise-specific.