---
name: metric-matrix
description: "Use when consolidating content engagement, market competitor, and own-product operating metrics into a reusable observed metric matrix before insight reporting or opportunity translation."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, metrics]
    related_skills: [collection-visualization, shelf-market-intelligence, parameter-pack-management, insight-report]
---

# Metric Matrix

## Overview

This skill builds an observed metric matrix for business review. It keeps content engagement, market competition, and own-product operating metrics separate from strategy weights.

It does not infer demand, create opportunity scores, rank opportunities, or make final decisions.

## Input Discovery

Minimal Hermes prompt:

```text
/metric-matrix
artifactRoot=projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

Discover inputs in order:

```text
{artifactRoot}/strategy/resolved_parameter_pack.json
{artifactRoot}/collection/collection_visual_cards.json
content-os/collection/collection_visual_cards.json fallback
{artifactRoot}/shelf/raw/ optional
shelf/raw/ fallback
```

Optional overrides:

```text
--collection-dir
--shelf-dir
```

## Preflight

- Read `resolved_parameter_pack.enterpriseIdentity` before market aggregation.
- Check content engagement cards, monthly market data, and own-product metric rows.
- Missing sources become explicit gaps; do not fabricate values.
- Invalid own-product dates are excluded from trend aggregation and recorded as warnings.
- Keep strategy weights out of the metric matrix.

## Ownership Resolution

Resolve market ownership with brand-first rules:

- Matching own `brand_name` means own market performance.
- Non-own `brand_name` plus matching own shop means `ownershipConflict`; exclude from strong own and competitor aggregation.
- Blank `brand_name` plus matching own shop may be used as an own fallback with lower confidence.
- Only rows remaining after own and conflict exclusion may enter true competitor metrics.
- Missing `enterpriseIdentity` means `ownershipUnknown`; competitor metrics require review.

## Output Contract

Run:

```bash
python skills/core/metric-matrix/scripts/build_metric_matrix.py --artifact-root <artifactRoot>
python skills/core/metric-matrix/scripts/validate_metric_matrix.py --artifact-root <artifactRoot>
```

Write:

```text
{artifactRoot}/metrics/metric_matrix.json
{artifactRoot}/metrics/metric_matrix_report.md
{artifactRoot}/metrics/metric_eval.json
```

`metric_matrix.json` contains:

```text
contentEngagement
marketCompetition
ownProductPerformance
dataQuality
qualityEval
```

## Effect Evaluation

- Content metrics preserve likes, collections, comments, shares, interactions, and top content.
- Market metrics separate own market performance, true competitors, growth, price bands, and ownership conflicts.
- Own-product metrics preserve visitors, search visitors, views, sales, buyers, conversion, refunds, UV value, and top goods.
- Each reusable metric keeps source refs and quality status.
- No strategy weight, demand conclusion, opportunity score, ranking priority, or final decision is emitted.

## Insight Report Handoff

`insight-report` may auto-run this skill when `{artifactRoot}/metrics/metric_matrix.json` is missing. The HTML metric card is rendered by `insight-report`; this skill only emits JSON, Markdown, and evaluation artifacts.

