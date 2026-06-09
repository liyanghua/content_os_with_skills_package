---
name: opportunity-card
description: "Use when converting validated insights and action hypotheses into business-ready opportunity cards with evidence references and experiment actions."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, opportunity-card]
    related_skills: [insight-report, opportunity-score-gate]
---

# Opportunity Card

## Overview

This skill is now a compatibility renderer for candidate opportunity cards. It can still render legacy opportunity action directions, but the main chain expects `insight-report` to generate candidate cards directly.

```text
What is the opportunity?
Why is it worth looking at?
Which action path should be tested first?
What evidence supports it?
```

It does not perform final scoring or gate decisions.

## When to Use

Use when the user explicitly wants the candidate opportunity card HTML/JSON rendered under `opportunity/`, or when a legacy flow still needs `opportunity/opportunity_cards.json`.

Do not use when insights are not evidence-backed or when action directions are missing.

## Input Discovery

When the user provides only `artifactRoot`, Hermes should first read:

- `{artifactRoot}/insight/candidate_opportunity_cards.json`

Legacy fallback reads:

- `{artifactRoot}/reasoning/opportunity_directions.json`
- `{artifactRoot}/insight/insight_report.json`
- `{artifactRoot}/metrics/metric_matrix.json`
- `{artifactRoot}/strategy/resolved_parameter_pack.json`

If candidate cards exist, do not run `opportunity-translation`.

## Preflight

- Missing candidate cards in new chain: ask to rerun `insight-report`.
- Missing opportunity directions in legacy mode: stop and ask to run `opportunity-translation`.
- Failed opportunity translation quality: do not render strong action cards.
- Missing insight or metrics: render only audit warnings, not business-ready cards.
- `enterpriseActionMode=ka_default_validation`: make the validation boundary visible.

## Opportunity Theme Granularity

One visible opportunity card represents one `candidateOpportunityCards[]` item from `insight-report`.

```text
card = independently scoreable opportunity theme
sections inside the card = action paths
```

Do not create separate top-level cards for product optimization, new product validation, content validation, shelf repair, SKUs, or channels unless upstream candidate generation has produced a separate opportunity theme with its own evidence chain.

## Action Path Display

The visible card must show these sections in business language:

New chain:

- 候选机会总览
- 关键指标支撑
- 证据与事实链
- 初步验证路径
- 风险与缺口

Legacy chain:

- 通用机会判断
- 客户适配判断
- 推荐动作路径
- 现有自有商品怎么优化
- 是否需要开新品 / 新 SKU
- 内容营销怎么验证
- 货架需要补什么
- 不建议立即做什么

Cards package candidate opportunity fields or legacy action paths. They do not invent new actions.

Client adaptation must be visibly separated from generic opportunity judgement. If no customer policy is provided, show “未提供客户策略，当前为通用品类机会判断。” If no usable enterprise data is provided, show “未提供可用企业自有数据，暂不判断该企业承接能力。” Do not present either absence as a risk.

## Outputs

```text
opportunity/opportunity_cards.json
opportunity/opportunity_cards.html
```

## Output Contract

Each card contains:

- `themeId`
- `primaryActionPath`
- `recommendedPathOrder`
- `displaySummary`
- `metricSupport`
- `evidenceFactChain`
- `actionPathDisplay`
- `riskAndDoNotDo`
- `genericOpportunityJudgement`
- `clientAdaptationJudgement`
- `opportunityJudgement`
- `ownProductOptimization`
- `newProductOrSku`
- `contentMarketingValidation`
- `shelfRepair`
- `doNotDoYet`
- `traceRefs`

## Guardrails

- Do not invent evidence.
- Keep opportunity wording actionable, not report-like.
- Mark weak shelf or enterprise fit clearly.
- Include experiment actions, not only conclusions.
- Do not assign priority without score + gate.
- Do not output score, ranking, priority, or final gate decision in this skill.
- Do not label own brand as competitor.
- Do not show engineering ids in the main HTML view.
- Do not treat missing client policy or missing enterprise data as an opportunity-card risk; display it only as client adaptation status.

## Effect Evaluation

Hermes should run:

```bash
python skills/core/opportunity-card/scripts/build_opportunity_cards.py --artifact-root <artifactRoot>
python skills/core/opportunity-card/scripts/validate_opportunity_card.py --artifact-root <artifactRoot>
```

Pass conditions:

- HTML and JSON are generated under `{artifactRoot}/opportunity/`.
- New-chain visible card includes candidate summary, metrics, fact chain, initial validation paths, and risks.
- Legacy visible card includes generic opportunity judgement, client adaptation judgement, own-product optimization, new product/SKU, content validation, shelf repair, and do-not-do sections.
- Cards do not contain scoring/ranking/priority/final decision wording.
- Cards do not contain `竞品天空树` or expose raw engineering ids as primary copy.
- `opportunityCards[]` count matches `candidateOpportunityCards[]` when new-chain candidate cards are available.

## Verification Checklist

- [ ] Each card cites evidence ids.
- [ ] Each card has a concrete experiment action.
- [ ] Risk gates are listed as candidates.
- [ ] Enterprise fit is not assumed.
- [ ] No final ranking is produced.
- [ ] `build_opportunity_cards.py` and `validate_opportunity_card.py` complete successfully.
