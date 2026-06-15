# TP-E2E-3a-2 Task Brief

## Task

`TP-E2E-3a-2：Emergent Lane Candidate Builder`

## Objective

基于 clean persona、direct content/comment demand、keyword proxy、shelf proxy 和 reverse evidence，生成可人工审核的 data-driven emergent lane candidates。该任务只产出候选和审核建议，不修改稳定 `lane_taxonomy_resolved.json`，不生成正式机会卡，不改 score gate。

## Inputs

- `evidence/evidence_pack.json`
- `insight/normalized_fact_matrix.json`
- `insight/insight_findings.json`
- `insight/social_persona_segments_clean.json`
- `insight/social_persona_relevance_report.json`
- `insight/audience_persona_groups.json`
- `strategy/category_profile.json`
- `strategy/trigger_keyword_plan.json`
- `strategy/lane_taxonomy_resolved.json`

## Outputs

- `strategy/emergent_lane_candidates.json`
- `strategy/emergent_lane_review_report.md`
- `strategy/lane_taxonomy_merge_suggestions.json`
- `strategy/lane_taxonomy_gap_report.md`
- Builder / validator scripts
- Tests

## Acceptance

- `emergentLaneCandidateCount >= 1` or explicit no-data gap.
- `emergentLaneTraceCoverageRate >= 0.90`.
- `candidateEvidenceGroundingRate >= 0.90`.
- `candidateWithoutEvidenceCount = 0`.
- `oldCategoryLaneLeakageCount = 0`.
- `emergentLaneHumanReviewRequiredRate = 1.0`.
- Proxy/context-only candidates remain review-only and cannot become validated opportunities in this task.

## Non-Goals

- Do not modify `lane_taxonomy_resolved.json`.
- Do not generate opportunity cards.
- Do not modify score gate, business brief, action cards, or P2 artifacts.
