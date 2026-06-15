# Derived Task Packages

## TP-E2E-3a-4：Opportunity Standard Gate

Priority: P1 blocking before opportunity card generation.

Source:

- `strategy/scene_candidate_matrix.json`
- `strategy/emergent_lane_candidates.json`
- `insight/insight_findings.json`
- shelf/own facts and data gaps
- action candidate seeds

Goal:

- Apply the v2 opportunity definition:
  `已验证需求 × 趋势/增长信号 × 当前供给承接缺口 × 我方可执行性 × 可验证动作`.
- Separate scene hypotheses from opportunity candidates.
- Prevent broad scene support from being misread as formal opportunity proof.

Outputs:

```text
opportunity/opportunity_standard_gate.json
opportunity/opportunity_standard_gate_report.md
```

Acceptance:

- Every scene has five opportunity-factor statuses.
- Trend/keyword/persona cannot pass the gate without verified demand.
- Supply gap and own feasibility are independently traced.
- Verifiable action must be present before entering P2 action evaluation.

## TP-E2E-3a-3a：Scene-Specific Demand Refiner

Priority: P1 quality improvement.

Source: TP-E2E-3a-3 gap review.

Goal:

- Re-link demand evidence to scene-specific terms instead of attaching the same broad demand concentration to every scene.
- Distinguish “scene has direct demand” from “scene has persona/context plus broad category demand”.

Outputs:

```text
strategy/scene_specific_demand_linkage_report.md
strategy/scene_candidate_matrix_refined.json
```

Acceptance:

- Each scene has direct demand refs only when demand text or comments mention matching trigger/context/problem terms.
- Non-specific direct demand remains category-level support, not scene-level support.

## TP-E2E-3a-3b：Scene Diversity Deduplication

Priority: P1 quality improvement.

Goal:

- Merge or downgrade scenes that differ only by audience label but share identical trigger, context, constraints, outcome, and proof standard.

Outputs:

```text
strategy/scene_diversity_report.md
strategy/scene_candidate_clusters.json
```

Acceptance:

- Distinct scenes differ in at least two meaningful dimensions or have materially different evidence/market/action implications.
