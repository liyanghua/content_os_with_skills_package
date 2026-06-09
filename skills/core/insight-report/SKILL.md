---
name: insight-report
description: "Use when synthesizing demand, trend, visual, shelf, and enterprise-aware reasoning outputs into a business-readable report and card deck without creating final opportunity rankings."
version: 0.2.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, insight]
    related_skills: [evidence-pack, demand-analysis, trend-insight, visual-demand-probe, shelf-fit-analysis, report-taste-adapter, opportunity-translation, opportunity-card]
---

# Insight Report

## Overview

This skill turns the four specialist reasoning outputs into an evidence-grounded `InsightReport`, a professional `Insight Card Deck`, candidate opportunity cards, and an opportunity evaluation matrix.

It does not create final scores, rankings, priorities, or final gate decisions. Candidate opportunity cards and evaluation matrix facts are inputs for downstream `opportunity-score-gate`.

## When to Use

Use after `demand-analysis`, `trend-insight`, `visual-demand-probe`, and `shelf-fit-analysis` have produced validated outputs.

Do not use when there is no `EvidencePack`.

## Input Discovery

When the user provides only `artifactRoot`, read:

```text
{artifactRoot}/evidence/evidence_pack.json
{artifactRoot}/strategy/resolved_parameter_pack.json
{artifactRoot}/strategy/analysis_strategy_trace.json
{artifactRoot}/metrics/metric_matrix.json
{artifactRoot}/reasoning/demand_signals.json
{artifactRoot}/reasoning/trend_signals.json
{artifactRoot}/reasoning/visual_hypotheses.json
{artifactRoot}/reasoning/shelf_fit_report.json
```

Minimal prompt:

```text
/insight-report
artifactRoot=projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

## Preflight

- Missing EvidencePack: stop and ask to run `evidence-pack`.
- Missing ResolvedParameterPack: stop and ask to run `parameter-pack-management`.
- Missing reasoning output: stop in `--strict`; otherwise generate a gap card and mark quality as failed.
- Missing metric matrix: auto-run `metric-matrix`; if auto-build fails, continue in non-strict mode and show an indicator gap.
- Any source `qualityEval.overallPass=false`: do not generate strong cross-stage conclusions.
- Strategy fallback and active gates must be surfaced in the report and deck.

## Cross Insight Logic

`insight-report` only summarizes specialist reasoning outputs:

```text
不要绕过 demand-analysis 直接判断需求。
不要绕过 trend-insight 直接判断趋势。
不要绕过 visual-demand-probe 直接把视觉承诺当需求。
不要绕过 shelf-fit-analysis 直接判断企业承接。
```

Build `crossInsightCandidates`, then promote valid candidates into `insightThreads`.

Allowed `crossStagePattern` values:

```text
demand_trend_alignment
demand_visual_alignment
demand_shelf_fit
trend_shelf_commercialization
visual_shelf_consistency
full_chain_thread
gap_or_contradiction
```

Association rules:

- Shared evidence ids.
- Shared core terms across signal text such as scene, pain, selling point, price band, SKU, visual promise.
- Visual promise linked to a visual demand hypothesis.
- Shelf `opportunityDirectionRef` matching demand, trend, or visual text.
- Shelf `ownMarketPerformance` is rendered as own brand market validation, not competitor coverage.
- Shelf `competitorComparison` is the only source for true competitor wording.
- If no traceable relation exists, generate a gap card rather than a strong cross insight.

## Core Synthesis Contract

After building `insightThreads`, derive `coreSynthesis` from those threads and the four source reasoning outputs.

`coreSynthesis` must answer:

```text
关键洞察和核心观点是什么？
观点背后的事实和推理链是什么？
哪些内容仍是假设？
还缺什么证据？
```

Required fields:

```text
coreSummary
coreViewpoints
supportingLogic
visualEvidenceAssets
referenceFactsByStageTop5
riskAndGapSummary
```

Rules:

- Prefer a valid `full_chain_thread` for `coreSummary`.
- If no full chain exists, use the strongest cross insight but mark the summary as hypothesis / 待验证.
- Core viewpoints must cite `sourceThreadIds` and `supportingEvidenceIds`.
- `referenceFactsByStageTop5` must contain demand, trend, visual, and shelf groups. Each group keeps up to 5 snippets with `factText`, `sourceLabel`, `reasonUsed`, and `traceEvidenceId`.
- Do not bypass `demand-analysis`, `trend-insight`, `visual-demand-probe`, or `shelf-fit-analysis` to create new conclusions.

## Reasoning Logic Contract

`supportingLogic` must preserve the reasoning path:

```text
需求事实：用户、场景、痛点、期待结果。
趋势事实：变化方向、生命周期、速度或扩散依据。
视觉事实：视觉承诺、证明方式、为什么还不是需求。
货架事实：自有市场表现、真实竞品对比、差异化和承接缺口。
```

Cross validation methods must use only the existing allowed patterns:

```text
demand_trend_alignment
demand_visual_alignment
demand_shelf_fit
trend_shelf_commercialization
visual_shelf_consistency
full_chain_thread
gap_or_contradiction
```

If fewer than three source groups are available, write a gap instead of presenting a strong synthesis.

## Visual Evidence Contract

Insight cards may show images, but only as visual evidence:

- Image URLs must come from EvidencePack media fields or `visual_hypotheses.json.visualEvidenceAssets`.
- Supported media fields include `coverUrl`, `mainImageUrl`, `imageUrl`, `videoFirstFrameUrl`, `firstFrameUrl`, `thumbnailUrl`, and `posterUrl`.
- Images may support visual promise and presentation logic; they cannot prove real demand.
- If no traceable image exists, show a missing visual evidence gap. Do not fabricate placeholders.

## Output Contract

Run:

```bash
python skills/core/insight-report/scripts/build_insight_report.py --artifact-root <artifactRoot>
```

If `metrics/metric_matrix.json` is missing, the builder first runs:

```bash
python skills/core/metric-matrix/scripts/build_metric_matrix.py --artifact-root <artifactRoot>
```

Write:

```text
{artifactRoot}/insight/insight_report.json
{artifactRoot}/insight/insight_report.md
{artifactRoot}/insight/insight_card_deck.json
{artifactRoot}/insight/insight_card_deck.html
{artifactRoot}/insight/insight_eval.json
{artifactRoot}/insight/candidate_opportunity_cards.json
{artifactRoot}/insight/candidate_opportunity_cards.html
{artifactRoot}/insight/opportunity_evaluation_matrix.json
{artifactRoot}/insight/opportunity_evaluation_eval.json
```

Then validate:

```bash
python skills/core/insight-report/scripts/validate_insight_report.py --artifact-root <artifactRoot>
```

## Card Deck Contract

The deck is for business review:

- Top: one-line judgement, evidence coverage, source quality, active gates.
- Section 1: `关键洞察和核心观点`, merging what was found, the main viewpoint, business meaning, evidence strength, and 1-3 viewpoint details.
- Section 2: `关键指标概览`, showing content engagement, true competitor market metrics, and own-product operating metrics from `metric-matrix`.
- Section 3: `四类证据支持`, showing demand/trend/visual/shelf facts, business signal hints, cross-validation methods, and up to three evidence images per row.
- Section 4: `关键事实引用`, selecting up to 5 fact snippets from each of demand, trend, visual, and shelf.
- Section 5: `风险与缺口`, centralizing all gaps, risks, and non-upgradeable claims.
- The HTML presentation layer renders only these five cards. Full-chain, cross-insight, and source-summary details remain in JSON/Markdown for audit, not as extra visible deck cards.

Do not show `supportingEvidenceIds`, `sourceSignalId`, or other engineering fields in the main view. Keep ids in JSON and folded trace details.

## Candidate Opportunity Contract

`insight-report` also generates candidate opportunity cards directly from `insightThreads`.

Rules:

- One candidate card equals one independently scoreable opportunity theme.
- Themes use `resolved_parameter_pack.opportunityThemeTaxonomy` and `themeClusteringPolicy`.
- If taxonomy is missing, merge conservatively into one primary theme.
- Candidate cards may show initial validation paths such as `modify_existing_product`, `content_validation`, `shelf_repair`, and `new_product_validation`.
- Candidate cards must not output score, ranking, priority, final gate decision, or detailed execution plan.

Visible HTML sections:

```text
候选机会总览
关键指标支撑
证据与事实链
初步验证路径
风险与缺口
```

## Opportunity Evaluation Matrix Contract

`opportunity_evaluation_matrix.json` stores score-ready dimension facts without producing final scores.

Required base dimensions:

```text
demandStrength
trendStrength
contentPotential
visualConsistency
shelfFit
competitionGap
dataQuality
executionFeasibility
```

Optional client overlay dimensions:

```text
clientPolicyFit
ownProductFit
enterpriseCapabilityFit
constraintRisk
```

Each dimension fact must include `level`, `numericHint`, `businessReason`, `supportingFactRefs`, `supportingEvidenceIds`, `gaps`, and `qualityStatus`.

`numericHint` is only a dimension-strength input for score-gate; it is not an opportunity score.

## Four Card Display Contract

The visible cards in `insight_card_deck.html` must be exactly:

```text
1. 关键洞察和核心观点
2. 关键指标概览
3. 四类证据支持
4. 关键事实引用
5. 风险与缺口
```

Display rules:

- `关键洞察和核心观点` combines the former summary and viewpoint cards; it must not repeat risk/gap sections.
- `关键指标概览` has three business sections: `内容互动指标`, `市场与真实竞品指标`, and `自有商品指标`. It must not show strategy weights, opportunity scores, rankings, or final decisions.
- `四类证据支持` keeps detailed key facts for demand, trend, visual, and shelf, but turns signal ids into business hints such as `显式购买意愿` or `月环比增长`.
- Image evidence in `四类证据支持` uses a three-column grid on desktop and one column on mobile.
- `关键事实引用` displays `factText/sourceLabel/reasonUsed`; evidence ids stay in JSON only.
- `风险与缺口` is the only visible card that displays risks, missing evidence, hypothesis boundaries, and non-upgradeable claims.
- Risk gate codes remain unchanged in JSON for audit and downstream use, but HTML must localize them through i18n and render the business-facing label `需要关注的业务风险`.
- Visible cards must not show `下一步` or `查看证据追溯`; those remain in JSON/Markdown audit artifacts.

## Effect Evaluation

`qualityEval.overallPass=true` requires:

- All required inputs exist and source reasoning quality passes.
- `coreSynthesis.coreSummary` exists.
- At least one `coreViewpoint` exists and cites thread/evidence refs.
- `supportingLogic.sourceFacts` covers at least three source groups or records a gap.
- At least three `insightThreads` exist.
- Each thread cites at least one reasoning signal id.
- Strong cross-stage claims cite evidence ids.
- Visual-only claims remain hypotheses.
- Shelf enterprise gaps and competitor differentiation risks remain visible.
- Own brand/shop must never be labeled as competitor when `enterpriseIdentity` is present.
- No opportunity score, ranking, priority, or final gate decision appears.
- Candidate opportunity cards exist and cite insight threads/evidence.
- Opportunity evaluation matrix exists and covers every candidate opportunity.

## Downstream Handoff

`insight_report.json`, `candidate_opportunity_cards.json`, and `opportunity_evaluation_matrix.json` are the stable inputs for `opportunity-score-gate`.

`opportunity-translation` is deprecated as a required main-chain step. Detailed execution actions now belong after score-gate in `opportunity-action-plan`.

`report-taste-adapter` may improve Markdown/HTML expression, but must not change facts, evidence ids, confidence, judgement strength, scores, rankings, or gates.

## Guardrails

- Every insight must cite evidence ids or reasoning signal ids.
- Separate known facts, hypotheses, missing evidence, and risks.
- Hot content and visual promise do not become verified demand.
- Enterprise fit is unknown unless enterprise evidence or strategy exists.
- Use plain business language; avoid generic AI phrasing.

## Verification Checklist

- [ ] `insight_report.json` exists.
- [ ] `insight_report.md` exists.
- [ ] `insight_card_deck.json` exists.
- [ ] `insight_card_deck.html` exists.
- [ ] `insight_eval.json` exists.
- [ ] `candidate_opportunity_cards.json` exists.
- [ ] `opportunity_evaluation_matrix.json` exists.
- [ ] Each thread has signal refs.
- [ ] Visual hypotheses remain labeled.
- [ ] Missing evidence and active gates are visible.
- [ ] No ranking, priority, score, or final gate decision is produced.
