---
name: experiment-feedback
description: "Use when converting opportunity experiment results into outcome labels, strategy feedback signals, memory candidates, and future scoring calibration inputs."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, feedback, experiment]
    related_skills: [industry-memory, enterprise-strategy-calibration, parameter-pack-management]
---

# Experiment Feedback

## Overview

This skill converts real experiment outcomes into structured feedback for strategy, memory, and training samples.

It closes the loop between opportunity judgment and business result.

## When to Use

Use after an opportunity experiment, content test, shelf change, product test, or review decision has measurable outcome.

Do not use it when there is no outcome signal.

## Inputs

```text
OpportunityCard
ScoreGateResult
ReviewDecision optional
ExperimentResult
BusinessMetricSnapshot optional
```

## Outputs

```text
memory/experiment_feedback.json
memory/outcome_labels.json
memory/strategy_feedback_signals.json
```

## Outcome Labels

```text
validated
partially_validated
invalidated
inconclusive
blocked_before_test
```

## Feedback Targets

```text
demandStrength
trendStrength
contentPotential
shelfFit
ownProductFit
riskGate
executionFeasibility
```

## Guardrails

- Separate test execution failure from opportunity hypothesis failure.
- Keep inconclusive outcomes as inconclusive.
- Map feedback to the original scoring and gate assumptions.
- Feed both success and failure cases into memory.

## Verification Checklist

- [ ] Outcome label is explicit.
- [ ] Experiment metric or review basis is referenced.
- [ ] Feedback targets are mapped.
- [ ] Inconclusive cases are not forced into success/failure.
- [ ] Output can feed memory and training samples.