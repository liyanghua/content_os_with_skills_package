# Task Brief

Task: `TP-E2E-3f-c - Manifest Reconciliation`

Status: `partial_pass`

Roadmap ref: `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md#TP-E2E-3f-c`

## Goal

把 XHS 内容/评论 manifest 与 XHS 作者画像 manifest 合并成统一 `collection/raw_data_manifest.json`，并从 `build_social_persona_segments.py` 开始重建后半段链路，验证画像、人群和场景是否进入可计算层。

## Inputs

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/xhs_content_raw_manifest.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json` before reconciliation
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/xhs_content_notes_2026-06-14.jsonl`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/xhs_note_comments_2026-06-14.jsonl`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/xhs_search_notes_2026-06-14.jsonl`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/xhs_user_info_2026-06-14.jsonl`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/xhs_user_posted_notes_2026-06-14.jsonl`

## Outputs

- `collection/raw_data_manifest.json`
- `insight/social_persona_segments.json`
- `evidence/evidence_pack.json`
- `insight/normalized_fact_matrix.json`
- `insight/insight_findings.json`
- `insight/opportunity_optimization_result.json`
- `opportunity/score_gate_result.json`
- `opportunity/action_candidate_matrix.json`
- `opportunity/action_quality_report.json`
- `opportunity/business_brief.{json,md,html}`
- `eval/run_eval_report.json`

## Target Metrics

| Metric | Target |
|---|---|
| `contentCommentSourcePresent` | `true` |
| `personaSourcePresent` | `true` |
| `contentCommentPersonaUnified` | `true` |
| `rawManifestValidationPass` | `true` |
| `socialPersonaSegmentCount` | `> 0` |
| `sampleUserCount` | `> 0` |
| `sampledHistoryNoteCount` | `>= 8` |
| `socialPersonaEvidenceCount` | `> 0` |
| `audienceFactsCount` | `> 0` |
| `scenarioFactsCount` | `> 0` |
| `personaEvidenceDemandStrengthLeakageCount` | `= 0` |

## Scope Boundary

This run does not fix category-aware business brief validation, old wig proof-standard fallbacks, action specificity tightening, or direct P2-only business brief rendering. Those are recorded as derived follow-up tasks.
