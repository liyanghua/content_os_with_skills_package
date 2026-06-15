# TP-E2E-3a-3 Task Brief

## Task

`TP-E2E-3a-3：Scene Candidate Assembler`

## Objective

把 `TP-E2E-3a-2` 生成的 lane atoms 组装为符合 `docs/opportunity-reasoning-machine-v2.md` 定义的六维场景候选。

场景定义：

```text
场景 = 人群/角色
     × 任务/触发时刻
     × 使用情境
     × 约束条件
     × 期望结果
     × 顾虑/证明标准
```

## Inputs

- `strategy/emergent_lane_candidates.json`
- `strategy/lane_taxonomy_merge_suggestions.json`
- `insight/audience_persona_groups.json`
- `insight/insight_findings.json`
- `insight/normalized_fact_matrix.json`
- `strategy/category_profile.json`
- `strategy/lane_taxonomy_resolved.json`

## Outputs

- `strategy/scene_candidate_matrix.json`
- `strategy/scene_candidate_review_report.md`
- Builder / validator scripts
- Tests

## Acceptance

- Every scene candidate has six scene dimensions or explicit missing fields.
- Every dimension has trace refs to lane/evidence/finding/persona/fact where available.
- No single lane label is treated as a complete scene.
- Context/proxy-only support is not treated as validated demand.
- No opportunity five-factor gate is run in this task.

## Non-Goals

- Do not generate opportunity cards.
- Do not score opportunities.
- Do not modify `lane_taxonomy_resolved.json`.
- Do not modify business brief, action cards, or P2 artifacts.
