---
name: report-taste-adapter
description: "Use after insight-report to convert evidence-grounded insight outputs into a clearer business-reading Markdown report and a restrained Dashboard-previewable HTML artifact without changing judgement, evidence strength, or opportunity boundaries."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, insight, taste]
    related_skills: [insight-report, evidence-pack]
---

# Report Taste Adapter

## Overview

This skill adapts an `insight-report` output into a business-readable report package with stronger narrative hierarchy and a Dashboard-friendly HTML artifact.

It is a presentation and synthesis layer. It does not change evidence, confidence, judgement boundaries, scoring, ranking, or gates.

## When to Use

Use after `insight-report` has produced an evidence-grounded report or equivalent structured insight notes.

Use when the user needs:

- a less templated business-reading version of an insight report
- a Markdown report suitable for strategy review
- an HTML artifact suitable for Dashboard right-side preview
- clearer separation of facts, hypotheses, gaps, and next-step gates

Do not use when:

- there is no evidence-backed insight material
- the user asks for opportunity cards, rankings, or scores
- the task is raw evidence normalization
- the task is frontend landing page redesign unrelated to insight reporting

## Inputs

```text
insight/insight_report.md
insight/insight_eval.json optional
EvidencePack optional
DemandSignal[] optional
TrendSignal[] optional
VisualDemandHypothesis[] optional
ShelfFitReport optional
source refs optional
```

## Outputs

```text
insight/insight_report_taste.md
insight/insight_report_artifact.html
```

## Output Contract

The adapter must preserve traceability:

```text
one judgement -> evidence id or signal id refs
one hypothesis -> explicit hypothesis label and confidence boundary
one data gap -> missing evidence type and downstream decision impact
one next step -> collect more evidence, enter opportunity-card, or pause
```

The adapter may improve:

```text
section order
headlines
summary phrasing
information hierarchy
card grouping
HTML layout
visual density
```

The adapter must not change:

```text
facts
confidence
evidence ids
signal ids
business judgement strength
opportunity score
ranking
gate decision
```

## Recommended Taste Skills

Use taste-skill references selectively:

```text
design-taste-frontend: anti-template taste baseline
minimalist-ui: restrained document-style layout
full-output-enforcement: complete artifact output discipline
```

Avoid using unrelated visual styles by default:

```text
brutalist-skill
imagegen-frontend-web
imagegen-frontend-mobile
image-to-code-skill
```

## Report Structure

```text
1. 一句话判断
2. 本轮证据覆盖范围
3. 关键发现 3-5 条
4. 需求信号 / 趋势信号 / 视觉假设 / 货架承接
5. 证据强度矩阵
6. 缺口和风险
7. 下一步建议：补采集 / 进入 opportunity-card / 暂停
```

## Artifact Structure

```text
Top: report title, task metadata, evidence state
Left: table of contents and evidence levels
Main: insight cards, evidence citations, risk notes
Right: metrics, gaps, next gate
Footer: source refs and generation time
```

## Guardrails

- Every judgement must cite evidence ids or signal ids.
- Never convert visual hypotheses into verified demand unless demand evidence exists.
- Never hide low confidence behind polished language.
- Never create opportunity rankings.
- Never replace `opportunity-card` or `opportunity-score-gate`.
- Never remove source refs to make the report cleaner.
- Use plain business language; avoid generic AI words such as “赋能”, “深度洞察”, “全面升级”, and “综上所述”.
- HTML must be static, self-contained, and preview-safe.
- Markdown must not rely on executable HTML.

## Verification Checklist

- [ ] `insight_report_taste.md` exists.
- [ ] `insight_report_artifact.html` exists.
- [ ] Every judgement has evidence or signal refs.
- [ ] Facts, hypotheses, and gaps are separated.
- [ ] HTML artifact is static and self-contained.
- [ ] No opportunity ranking is produced.
- [ ] Next step stays within collect more evidence, enter opportunity-card, or pause.