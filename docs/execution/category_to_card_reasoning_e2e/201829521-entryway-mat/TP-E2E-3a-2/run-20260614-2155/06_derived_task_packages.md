# Derived Task Packages

## TP-E2E-3a-3：Scene Candidate Assembler

Priority: P1 blocking before formal opportunity generation.

Source: TP-E2E-3a-2 generated lane atoms plus `docs/opportunity-reasoning-machine-v2.md`.

Goal:

- Assemble lane atoms into complete scene candidates.
- Enforce the six-dimensional scene definition:
  `人群/角色 × 任务/触发时刻 × 使用情境 × 约束条件 × 期望结果 × 顾虑/证明标准`.
- Keep incomplete scenes as `hypothesis` or `data_needed`.

Outputs:

```text
strategy/scene_candidate_matrix.json
strategy/scene_candidate_review_report.md
```

Acceptance:

- Every scene candidate has all six dimensions or explicit missing fields.
- Each dimension traces back to lane/evidence/finding/persona refs.
- No single lane label is treated as a complete scene.
- Context/proxy-only scene support is not treated as validated demand.

## TP-E2E-3a-4：Opportunity Standard Gate

Priority: P1 blocking before opportunity cards.

Source: `scene_candidate_matrix.json`, `insight_findings.json`, shelf/own/keyword facts, and action candidate seeds.

Goal:

- Apply the v2 opportunity definition:
  `已验证需求 × 趋势/增长信号 × 当前供给承接缺口 × 我方可执行性 × 可验证动作`.
- Separate true opportunity candidates from scene hypotheses and补证任务.

Outputs:

```text
opportunity/opportunity_standard_gate.json
opportunity/opportunity_standard_gate_report.md
```

Acceptance:

- Every opportunity candidate has the five required factors or explicit blockers.
- Trend/keyword/persona cannot pass the gate without verified demand.
- Supply gap and own feasibility are independently traced.
- Verifiable action must be present before entering P2 action evaluation.

## TP-E2E-3a-5：Emergent Lane Human Review + Promotion Plan

Priority: P1 after scene/opportunity standardization.

Source: TP-E2E-3a-2 generated `strategy/emergent_lane_candidates.json` and `strategy/lane_taxonomy_merge_suggestions.json`, plus TP-E2E-3a-3 scene assembly results.

Goal:

- Review every emergent lane candidate.
- Decide `accept / merge / rename / reject / defer`.
- Write a separate promotion plan without mutating stable taxonomy directly.

Outputs:

```text
strategy/emergent_lane_human_review_decisions.json
strategy/emergent_lane_promotion_plan.md
```

Acceptance:

- Every `laneCandidateId` has a review decision.
- Rejected/deferred candidates include reason.
- No context/proxy-only candidate is promoted as direct demand.
- Promotion explains whether the lane helps a scene dimension, opportunity factor, or only recall/diagnostics.

## TP-E2E-3a-2a：Category-specific Generic Persona Term Filter

Priority: P1 cleanup.

Source: TP-E2E-3a-2 gap review.

Goal:

- Filter or downgrade generic persona-history terms that are weakly related to entryway mats.
- Examples from this run: `不自然`、`厚重`、`油`、`贵`.

Outputs:

```text
strategy/emergent_lane_term_filter_report.md
strategy/emergent_lane_candidates_refined.json
```

Acceptance:

- Generic context-only problem terms either map to entryway-specific proof standards or are rejected/deferred.
- Direct-supported and proxy-only candidates remain traceable.

## TP-E2E-3a-6：Opportunity Optimizer Consumption Of Reviewed Emergent Lanes

Priority: P1 after human review.

Goal:

- Let opportunity discovery consume accepted emergent lanes as an overlay, not raw unreviewed candidates.
- Preserve `dataBoundary` in opportunity candidate reasoning.

Acceptance:

- Unreviewed candidates are not consumed by formal opportunity generation.
- Context/proxy-only lanes cannot alone validate an opportunity.
