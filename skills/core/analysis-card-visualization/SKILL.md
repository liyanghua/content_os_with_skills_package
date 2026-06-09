---
name: analysis-card-visualization
description: "Use when turning demand, trend, visual, shelf, or other reasoning outputs into traceable HTML insight cards for Hermes review, social-style presentation, or stakeholder-friendly analysis previews."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, visualization, review]
    related_skills: [demand-analysis, trend-insight, visual-demand-probe, shelf-fit-analysis, insight-report]
---

# Analysis Card Visualization

## Overview

This skill converts specialist reasoning outputs into user-friendly HTML insight cards.

It is a presentation and review layer. It may polish wording, compress phrasing, and make findings easier to inspect, but it must not create new demand, trend, visual, shelf, scoring, ranking, or final business conclusions.

V1 supports `demand-analysis`, `trend-insight`, `visual-demand-probe`, and `shelf-fit-analysis` output. The card schema keeps `analysisType` so the same pattern can later support `insight-report` aggregation.

## When to Use

Use when the user asks to:

- generate demand insight cards from `demand_signals.json`
- generate trend insight cards from `trend_signals.json`
- turn reasoning results into Xiaohongshu-style HTML cards
- create a visual review surface for Hermes validation
- prepare stakeholder-friendly cards while keeping evidence traceability

Do not use when:

- no reasoning output exists
- the user wants raw collection preview only; use `collection-visualization`
- the user wants final opportunity scoring, ranking, or gate decisions
- the request would require inventing evidence or business claims

Hard rule: 不得生成机会评分、排序、最终商业决策。

## Inputs

```text
artifactRoot required
stage demand|trend|visual|shelf|all|auto optional, default auto
style xiaohongshu|executive|audit optional, default xiaohongshu
locale optional, default zh-CN
strict optional
```

## Input Discovery

When the user provides only `artifactRoot`, discover inputs from:

```text
{artifactRoot}/reasoning/demand_signals.json
{artifactRoot}/evidence/evidence_pack.json
{artifactRoot}/strategy/resolved_parameter_pack.json
```

When `stage=auto`, inspect in this order:

```text
reasoning/demand_signals.json
reasoning/trend_signals.json
reasoning/visual_hypotheses.json
reasoning/shelf_fit_report.json
```

V1 renders `demand`, `trend`, `visual`, and `shelf`. `stage=all` is reserved for later insight-report aggregation.

Minimal Hermes prompt:

```text
/analysis-card-visualization
为刘海片 g1_insight_validation 生成需求洞察卡片。
artifactRoot=projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

## Preflight

Before rendering cards:

- If `{artifactRoot}/reasoning/demand_signals.json` is missing, stop and say to run `demand-analysis`.
- For `stage=trend`, if `{artifactRoot}/reasoning/trend_signals.json` is missing, stop and say to run `trend-insight`.
- For `stage=visual`, if `{artifactRoot}/reasoning/visual_hypotheses.json` is missing, stop and say to run `visual-demand-probe`.
- For `stage=shelf`, if `{artifactRoot}/reasoning/shelf_fit_report.json` is missing, stop and say to run `shelf-fit-analysis`.
- If `{artifactRoot}/evidence/evidence_pack.json` is missing, stop and say to run `evidence-pack`.
- If `demand-analysis` validation fails, default to an audit card with visible warnings; with `--strict`, fail the run.
- If `trend-insight` validation fails, default to an audit card with visible warnings; with `--strict`, fail the run.
- If `visual-demand-probe` validation fails, default to an audit card with visible warnings; with `--strict`, fail the run.
- If `shelf-fit-analysis` validation fails, default to an audit card with visible warnings; with `--strict`, fail the run.
- If `qualityEval.overallPass=false`, do not render strong conclusion wording. Use pending-review wording.
- If a `supportingEvidenceId` cannot be traced to EvidencePack, set `evidenceTraceFailed` on that card.
- Missing evidence can be displayed as a gap, but never as verified proof.

## Output Contract

Write outputs under the same `artifactRoot`:

```text
{artifactRoot}/visualization/analysis_signal_cards.json
{artifactRoot}/visualization/analysis_signal_cards.html
{artifactRoot}/visualization/analysis_signal_cards_report.md
```

Use `templates/analysis_signal_cards.json`. Populate:

```text
inputRefs
preflight
analysisType
styleProfile
cards
evidenceTrace
qualityEval
```

Each card must include:

```text
cardId
analysisType
sourceSignalId
headline
subheadline
displayCopy
customer
scenario
painOrJob
desiredOutcome
objections
signalStrength
confidence
supportingEvidenceIds
evidenceBadges
evidenceQuotes
voiceOfCustomer
missingEvidence
guardrailWarnings
sourceArtifactRefs
```

Quick start:

```bash
python skills/core/analysis-card-visualization/scripts/build_analysis_signal_cards.py \
  --artifact-root <artifactRoot> \
  --stage demand \
  --style xiaohongshu \
  --locale zh-CN
```

## Business Display Contract

The HTML front stage is for business reading. JSON and collapsed audit details preserve engineering traceability.

The visible card should lead with:

```text
核心发现
业务解读
用户是谁
典型场景
真实痛点
期待结果
用户原声
购买顾虑
待补证据
```

Do not place `signalId`, `confidence`, `supportingEvidenceIds`, `preflight`, or quality score in the primary card view. Keep trace ids inside collapsed audit details and JSON.

For `stage=trend`, the visible card should lead with:

```text
核心趋势
业务含义
变化方向
生命周期
扩散依据
趋势证据片段
饱和/反证
待补证据
```

For `stage=visual`, the visible card should lead with:

```text
视觉承诺
看见了什么
证明方式
业务含义
为什么还不是需求
需要补的需求证据
视觉证据图
视觉证据片段
证明缺口
```

For `stage=shelf`, the visible card should lead with:

```text
货架承接判断
承接方向
自有市场表现
真实竞品对比
我们能否承接
差异化机会
同质化风险
价格带/SKU/主图/评价/链接
货架证据片段
企业缺口
修复建议
```

## Evidence Snippet Contract

- Populate `voiceOfCustomer` from EvidencePack `rawExcerpt`, then `facts.content`, then other existing raw text fields.
- Display original user snippets as `用户原声`.
- Keep evidence ids as light audit refs, not the main visible message.
- Do not display `commentEvidence` or other internal evidence type names as business language.
- Do not paraphrase missing evidence into a quote.
- For `stage=trend`, populate `trendEvidence` from EvidencePack `rawExcerpt`, `facts.goodsName`, `facts.sellingPoint`, `facts.keyword`, and MoM/YoY velocity facts.
- For `stage=visual`, populate `mediaAssets` from visual reasoning `visualEvidenceAssets` when present; otherwise derive them only from EvidencePack media fields on the supporting evidence ids.
- Supported visual media fields are `facts.coverUrl`, `facts.mainImageUrl`, `facts.imageUrl`, `facts.videoFirstFrameUrl`, `facts.firstFrameUrl`, `facts.thumbnailUrl`, and `facts.posterUrl`.
- Render visual media as `视觉证据图` with image labels such as `视频封面`, `商品主图`, or `视频首帧`. If no traceable image exists, show a missing-image notice; never use a placeholder or fabricated image.
- For `stage=visual`, populate `visualEvidence` text snippets from EvidencePack `rawExcerpt`, `facts.title`, `facts.desc`, and image/proof fields as secondary context.
- For `stage=shelf`, populate `shelfEvidence` from EvidencePack `rawExcerpt`, `facts.goodsName`, `facts.sellingPoint`, `facts.priceBand`, `facts.sku`, `facts.review`, `facts.link`, and main image fields.
- For `stage=shelf`, display `ownMarketPerformance` separately from `competitorComparison`; never render own brand/shop evidence as "竞品".

## I18n Contract

- Read visible HTML labels from `templates/i18n/<locale>.json`.
- Use `zh-CN` by default.
- If the requested locale file does not exist, fall back to `zh-CN`.
- Keep business labels out of the renderer logic where a locale key exists.

## LLM 修饰边界

Allowed:

- polish headlines and subtitles
- compress long reasoning into scannable card copy
- translate signal fields into user-friendly Chinese business language
- select short evidence excerpts that already exist in EvidencePack

Not allowed:

- add a new pain point, target group, scene, evidence id, or strength level
- turn `weak` or `hypothesis` into verified demand
- turn visual/content/shelf popularity into real demand
- turn competitor shelf fit into own product fit without differentiation evidence
- hide `missingEvidence`, `classificationRisk`, or active gates
- generate opportunity score, priority, ranking, or final decision

Every card must be traceable through `sourceSignalId + supportingEvidenceIds`.

## Rendering Style

The default `xiaohongshu` style uses social-card proportions and polished visual hierarchy:

```text
maximum 2 columns on desktop
1 column on mobile
natural card height for long business content
short headline and subtitle
user voice snippets
missing evidence and guardrail footer
```

This is still an operational review surface, not a landing page or marketing site.

## Effect Evaluation

Populate `qualityEval` with:

```text
cardsReadable
headlineLengthPass
subheadlineLengthPass
evidenceRefsValid
evidenceQuotesGrounded
unverifiedSignalsLabeled
noOpportunityScore
```

Recommended pass criteria:

- Each card has a headline, customer, scenario, pain or job, desired outcome, and at least one evidence id.
- Headline length is <= 28 Chinese characters where possible.
- Subtitle length is <= 60 Chinese characters where possible.
- All evidence quotes come from EvidencePack.
- Weak or hypothesis signals are visibly marked as pending validation.
- Output contains no opportunity score, ranking, priority, or final gate decision.

## Hermes Usage Pattern

When activated, Hermes should:

1. Resolve `artifactRoot` from the user prompt or current opportunity task context.
2. Run the build script with `--stage demand` unless the user requests another stage.
3. If strict validation fails, report the preflight issue and required previous skill.
4. Return card count, preflight status, quality status, and the HTML path.
5. Do not paste the full JSON into chat.

## Verification Checklist

- [ ] User can provide only `artifactRoot`.
- [ ] Demand cards cite `sourceSignalId` and evidence ids.
- [ ] Trend cards cite `sourceSignalId` and trend evidence ids.
- [ ] Visual cards cite `sourceSignalId` and visual evidence ids.
- [ ] Shelf cards cite `sourceSignalId`, shelf evidence ids, and competitive differentiation fields.
- [ ] HTML renders immediately from local file.
- [ ] Desktop layout uses at most 2 columns and mobile layout uses 1 column.
- [ ] Visible cards use business language and original user snippets.
- [ ] Locale falls back to `zh-CN` when requested labels are unavailable.
- [ ] Failed validation appears as an audit warning or strict failure.
- [ ] Weak or hypothesis signals are not styled as verified demand.
- [ ] No opportunity score, ranking, priority, or final business decision is produced.

## References

- `templates/analysis_signal_cards.json`
- `templates/analysis_signal_cards.html`
- `templates/i18n/zh-CN.json`
- `scripts/build_analysis_signal_cards.py`
