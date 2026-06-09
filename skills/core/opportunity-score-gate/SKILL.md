---
name: opportunity-score-gate
description: "Use when scoring opportunity cards with resolved dimension weights and applying generic vs client-adjusted gates before prioritization or experiment decisions."
version: 0.2.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, scoring, gate]
    related_skills: [opportunity-card, parameter-pack-management, client-opportunity-policy, opportunity-execution-blueprint]
---

# Opportunity Score Gate

## Overview

This skill scores opportunity cards and applies gates in two independent tracks:

- **Generic Track**: category/industry opportunity judgement, always runnable.
- **Client Overlay Track**: client policy, enterprise own data, capability and constraint overlays, only when available.

Missing client policy or enterprise data is not a failure and must not downgrade the generic decision.

## Input Discovery

Given only `artifactRoot`, Hermes should first look for the new-chain inputs:

```text
insight/candidate_opportunity_cards.json
insight/opportunity_evaluation_matrix.json
strategy/resolved_parameter_pack.json
```

Legacy fallback is supported when the new files are absent:

```text
opportunity/opportunity_cards.json
reasoning/opportunity_directions.json
insight/insight_report.json
metrics/metric_matrix.json
```

Then run:

```bash
python skills/core/opportunity-score-gate/scripts/build_score_gate_result.py --artifact-root <artifactRoot>
python skills/core/opportunity-score-gate/scripts/validate_score_gate_result.py --artifact-root <artifactRoot>
```

## Opportunity Evaluation Matrix

In the new chain, score-gate does not infer dimension strength from card copy. It consumes `opportunity_evaluation_matrix.json`:

```text
baseScores = baseDimensionFacts.numericHint × resolvedDimensionWeights
clientAdjustedScores = baseDimensionFacts + clientOverlayDimensionFacts
triggeredGates = candidateTriggeredGateFacts filtered by activeGates
```

`activeGates` are available checks only. They become triggered gates only when the evaluation matrix records a matching candidate gate fact.

## Generic Track

`baseScores` and `baseGateDecision` only consume industry/category evidence quality and resolved generic dimensions:

```text
demandStrength
trendStrength
contentPotential
shelfFit
competitionGap
visualConsistency
dataQuality
executionFeasibility
```

`baseGateDecision` must not use `noEnterpriseFit`, client guardrails, customer playbooks, or missing enterprise data.

## Client Overlay Track

`clientAdjustedScores` and `clientAdjustedGateDecision` may consume:

```text
ClientOpportunityPolicy
enterpriseIdentity
own product metrics
enterprise capability/constraint/evidence inputs
EnterpriseOpportunityStrategy
```

If no usable overlay exists:

```json
"clientAdjustedGateDecision": null
```

This null state does not affect `baseGateDecision`.

## Output Contract

Write:

```text
opportunity/score_gate_result.json
opportunity/opportunity_score_list.json
opportunity/opportunity_score_list.html
opportunity/opportunity_score_report.md
opportunity/score_gate_report.md
```

Required fields:

```text
inputRefs
overlayStatus
scoreProfile
baseScores
baseGateDecision
clientAdjustedScores
clientAdjustedGateDecision
rankedOpportunityCards
displayListRef
scoreExplainability
qualityEval
```

## Customer Score List Contract

`opportunity_score_list.json/html` is the customer-facing opportunity score list. It must score every `opportunityCards[]` item, not only the first card.

Each visible list item should answer:

```text
机会是什么
推荐状态
分数等级
为什么排在这里
关键维度：需求、趋势、内容、货架、自有商品、竞争差异、数据质量
Gate 提示
需要补什么证据
推荐动作
客户策略命中
```

The customer view shows score bands and explanations. Exact numeric scores, weights and evidence refs stay in the folded trace area and JSON.

## Ranking Basis Contract

Default ranking is:

```text
client_adjusted when clientOverlayAvailable=true
base when clientOverlayAvailable=false
```

`scoreProfile.defaultRankingBasis` must match the sort order of `rankedOpportunityCards[]`.

Base ranking remains traceable even when customer ranking uses client-adjusted scores.

## Score Band Contract

Use business-friendly bands:

```text
high     -> 优先验证
medium   -> 补证据后验证
low      -> 观察
blocked  -> 暂停，先排除阻断风险
```

Do not show raw precise score as the primary visual status.

## Gate Explanation Contract

`activeGates` are only available checks. A gate enters `triggeredGates` only when the evidence condition is actually met.

Examples:

```text
promiseProofGap -> show 补证明后验证
visualOnlyClaim -> cannot show 优先推进
noEnterpriseFit -> client-adjusted only, never baseGateDecision
```

## HTML Display Contract

The HTML title is `机会评分列表`. The top summary shows:

```text
默认排序口径
机会数量
客户策略状态
企业数据状态
```

Each card uses customer language and must not expose engineering fields such as `supportingEvidenceIds`, `sourceSignalId`, or raw `weightedScore` labels in the main view. Do not write self-owned brands as competitors, e.g. no `竞品天空树`.

## Guardrails

- Do not output final business launch decisions.
- Keep gate decisions separate from numeric score.
- Do not let `noEnterpriseFit` affect `baseGateDecision`.
- Missing client strategy or enterprise data is an overlay status, not a generic risk.
- Client policy can explain a client-adjusted path, but cannot rewrite source evidence.
- Score-gate may rank verification opportunities, but it must not output final launch, production, or media spend decisions.

## Effect Evaluation

Pass when:

- Every `opportunityCards[]` item has a base score.
- Every `opportunityCards[]` item has a client-adjusted score when client overlay is available.
- `clientAdjustedGateDecision=null` when overlay is unavailable.
- `clientAdjustedGateDecision` exists only when policy or enterprise data is available.
- `rankedOpportunityCards[]` count matches `opportunityCards[]` count.
- `opportunity_score_list.html` exists and uses score bands plus explanations.
- Validator passes.
- No base gate contains `noEnterpriseFit`.
