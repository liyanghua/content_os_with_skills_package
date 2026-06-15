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
insight findings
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
→ NormalizedFactMatrix
→ InsightFindings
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

Content-side user persona output can strengthen audience and scenario lane calculation only after it has been ingested into EvidencePack as `socialPersonaEvidence` aggregate blocks. The optimizer must consume persona support through `evidence/evidence_pack.json`, not by side-loading persona artifacts.

Persona history is not verified demand evidence. It may support:

- audience lanes, such as 发量焦虑用户、遮白发用户、年轻风格尝鲜用户、通勤效率用户
- scenario preferences, such as 通勤快速出门、职场近景、旅行拍照、婚礼约会, only when actually present in notes/comments
- content expression preferences, such as 教程、测评、真人前后对比、购买入口询问

It must not support `demandStrength` directly. The optimizer should record sample size, account filtering, Top N/time-window selection, confidence, and persona data gaps so the business brief can distinguish “已有人群画像支持” from “待补人群画像”.

## Emergent Lane Candidate Builder

For new categories, the optimizer can produce review-only data-driven lane
candidates before the stable taxonomy is updated. This is path B in the category
onboarding flow:

```text
Evidence/Finding/Persona Context
→ strategy/emergent_lane_candidates.json
→ human review
→ later merge/promotion task
→ strategy/lane_taxonomy_resolved.json
```

The emergent lane builder consumes:

```text
evidence/evidence_pack.json
insight/normalized_fact_matrix.json
insight/insight_findings.json
insight/social_persona_segments_clean.json
insight/social_persona_relevance_report.json
insight/audience_persona_groups.json
strategy/category_profile.json
strategy/trigger_keyword_plan.json
strategy/lane_taxonomy_resolved.json
```

It outputs:

```text
strategy/emergent_lane_candidates.json
strategy/emergent_lane_review_report.md
strategy/lane_taxonomy_merge_suggestions.json
strategy/lane_taxonomy_gap_report.md
```

Every candidate must use:

```text
sourceMode = data_driven_emergent_lane
needsHumanReview = true
reviewStatus = needs_human_review
```

Guardrails:

- This builder does not modify `lane_taxonomy_resolved.json`.
- It does not generate formal opportunities, score gates, action cards, or business brief content.
- Persona-derived lanes are `context_only`; keyword-derived lanes are `proxy_only`.
- `demandStrength` must not appear in the output.
- Old category terms are blocking contamination and must be dropped or reported before promotion.

Run:

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/build_emergent_lane_candidates.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Validate:

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/validate_emergent_lane_candidates.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

## Scene Candidate Assembler

After emergent lane atoms are generated, the optimizer can assemble review-only
scene candidates using the six-dimensional definition from
`docs/opportunity-reasoning-machine-v2.md`:

```text
场景 = 人群/角色
     × 任务/触发时刻
     × 使用情境
     × 约束条件
     × 期望结果
     × 顾虑/证明标准
```

This layer consumes lane atoms, audience persona groups, and insight findings. It
outputs complete or partial scene candidates, but it does not evaluate the
five-factor opportunity standard.

Outputs:

```text
strategy/scene_candidate_matrix.json
strategy/scene_candidate_review_report.md
```

Guardrails:

- A single lane label must not be treated as a complete scene.
- Every scene dimension must either have a value with trace refs or an explicit missing reason.
- Persona-derived dimensions remain context-only.
- Keyword-derived dimensions remain proxy-only.
- `opportunityGateStatus` must remain `not_evaluated_in_this_task`.
- This step must not write opportunity score, score band, action readiness, or business brief content.

Run:

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/build_scene_candidate_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Validate:

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/validate_scene_candidate_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

## Opportunity Standard Gate

After scene candidates are assembled, the optimizer can evaluate each scene
against the Content OS opportunity definition from
`docs/opportunity-reasoning-machine-v2.md`:

```text
机会 = 已验证需求
     × 趋势/增长信号
     × 当前供给承接缺口
     × 我方可执行性
     × 可验证动作
```

This layer is a gate, not a renderer. It can mark a scene as
`opportunity_candidate`, `data_needed`, `scene_hypothesis`, or `blocked`, and it
must explain which factor is missing.

Outputs:

```text
opportunity/opportunity_standard_gate.json
opportunity/opportunity_standard_gate_report.md
```

Guardrails:

- A complete scene is not automatically an opportunity.
- Persona, keyword, trend, shelf, or engagement proxy signals cannot verify demand alone.
- `verifiedDemand` must be direct evidence; if it is only category-level, the entry is `data_needed`.
- `trendGrowthSignal` may use proxy proof, but only for the “why now” factor.
- `supplyCarryGap`, `ownFeasibility`, and `verifiableAction` must have traceable refs.
- This step does not change score, action readiness, or business brief content.

Run:

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Validate:

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_standard_gate.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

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
