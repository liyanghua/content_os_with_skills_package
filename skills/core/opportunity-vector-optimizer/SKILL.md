---
name: opportunity-vector-optimizer
description: "Use when converting multi-source evidence and candidate opportunity cards into lane tags, opportunity vectors, deduplicated opportunity groups, reverse evidence, and measurable quality reports."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, opportunity, optimization]
    related_skills: [evidence-pack, insight-report, opportunity-score-gate, opportunity-reasoning-report]
---

# Opportunity Vector Optimizer

## Overview

This skill is the deterministic middle layer between evidence/reasoning and the final business brief.

An opportunity is a vector, not a title. Titles are presentation labels only; they
must not be the sole basis for deduplication, scoring, or business readiness.

It does not collect data, infer new facts with an LLM, or change source evidence. It converts existing evidence, lane taxonomy, and optional candidate opportunity cards into:

```text
lane taxonomy
lane evidence matrix
lane opportunity candidates
opportunity vector matrix
opportunity optimization result
opportunity quality report
```

The canonical opportunity vector is:

```text
demand cluster x scenario/persona x pain/job x trend signal x keyword demand x visual promise x shelf coverage x competition gap x own coverage x verifiable action x reverse evidence
```

Each dimension should preserve value, score, confidence, supporting evidence,
counter evidence, missing proof, business reason, and signal role.

## Discovery Layer

The optimizer is a lane-driven opportunity discovery layer, not only a post-processor.

The target chain is:

```text
EvidencePack
→ LaneTaxonomyResolved
→ LaneEvidenceMatrix
→ LaneOpportunityCandidates
→ OpportunityVectorMatrix
→ OpportunityOptimizationResult
→ BusinessBriefReport
```

`candidateOpportunityCards` may be used as recall anchors, but they are not final
opportunities. A real opportunity must be expressible as a lane combination:

```text
audience lane + scenario lane + pain/job + trend signal + visual promise + shelf gap + own coverage + verifiable action + reverse evidence
```

If audience or scenario is missing, or if the candidate is supported only by
keyword, engagement, or shelf proxy evidence, it must be `candidate_needs_proof`.
Repeated candidates in the same demand cluster with no meaningful lane difference
must be merged into `duplicateVariants`.

## Guardrails

- Seed themes are recall anchors, not final opportunities.
- Lane taxonomy must distinguish audience, scenario, hair/problem, craft, and style. Terms such as 通勤、职场、旅行拍照、婚礼、遮白、防脱、快速出门 must be normalized into those lane groups before opportunity calculation.
- `scenarioPersona` must come from `audienceLanes + scenarioLanes`, not a copied demand thesis.
- `painJob` must be a task failure, worry, or customer job, not the same value as `demandCluster`.
- Keyword and shelf proxy evidence may support trend/content potential, but cannot verify demand.
- Engagement evidence is also a proxy signal unless linked to explicit user demand.
- Own product coverage is reverse evidence when the opportunity is phrased as a new keyword opportunity.
- Highly similar vectors should be merged or downgraded instead of rendered as parallel full opportunities.
- Duplicate variants should stay queryable in JSON but should not copy full action cards into the business brief.
- Competition gap means verifiable mismatch in proof, price, expression, craft, review, scenario, or persona; it does not simply mean nobody covers the theme.
- JSON keeps source references; business HTML should show business language only.

## Social Persona Signals

Optional `insight/social_persona_segments.json` can strengthen audience and scenario lane calculation. It is generated from content-side user profile and posted-note collection, such as XHS `search_notes`, `get_user_info`, and `get_user_posted_notes`.

Persona history is not verified demand evidence. It may support:

- audience lanes, such as 发量焦虑用户、遮白发用户、年轻风格尝鲜用户、通勤效率用户
- scenario preferences, such as 通勤快速出门、职场近景、旅行拍照、婚礼约会, only when actually present in notes/comments
- content expression preferences, such as 教程、测评、真人前后对比、购买入口询问

It must not support `demandStrength` directly. The optimizer should record sample size, account filtering, Top N/time-window selection, confidence, and persona data gaps so the business brief can distinguish “已有人群画像支持” from “待补人群画像”.

For the business-facing expression and quality-evaluation rules, see:

```text
docs/specs/opportunity_business_brief_spec.md
docs/specs/opportunity_vector_discovery_spec.md
```

## Command

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

Validate:

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```
