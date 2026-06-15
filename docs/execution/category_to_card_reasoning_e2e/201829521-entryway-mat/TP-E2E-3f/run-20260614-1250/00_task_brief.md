# Task Brief

Task: `TP-E2E-3f - XHS Author Persona Collection And Downstream Rebuild`

Status: `blocked`

Roadmap ref: `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md#TP-E2E-3f`

## Goal

补齐入户地垫 XHS 作者画像 raw：在已有 XHS 内容/评论采集基础上，对搜索笔记作者采集 `get_user_info` 与 `get_user_posted_notes`，生成 `social_persona_segments.json`，并从 EvidencePack 开始重建后续链路，让人群画像和场景结构进入可计算层。

## Inputs

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/category_profile.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/trigger_keyword_plan.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/xhs_content_notes_*.jsonl`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/xhs_note_comments_*.jsonl`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json`
- `/Users/yichen/Desktop/OntologyBrain/content_os/content-os/.env` with `TIKHUB_API_KEY`

## Outputs

- `collection/xhs_user_info_*.jsonl`
- `collection/xhs_user_posted_notes_*.jsonl`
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
| `selectedAuthorCount` | `> 0` |
| `userInfoSuccessCount` | `> 0` |
| `postedNotesSuccessCount` | `> 0` |
| `socialPersonaSegmentCount` | `> 0` or explicit filtered/no-data gap |
| `sampleUserCount` | `> 0` |
| `sampledHistoryNoteCount` | `>= 8` for minimally useful persona sample |
| `socialPersonaEvidenceCount` | `> 0` |
| `audienceFactsCount` | `> 0` |
| `scenarioFactsCount` | `> 0` |
| `personaEvidenceDemandStrengthLeakageCount` | `= 0` |
| `oldCategoryTermLeakageCount` | `= 0` |

## Scope

This task only adds XHS author persona raw and rebuilds downstream artifacts. It does not solve the low-score validated opportunity visibility rule; that remains `TP-E2E-3h`.

## Current Run Outcome

本轮在 Codex 沙箱内执行到 XHS 作者画像采集步骤，但 `search_notes` 三个关键词全部因 DNS/network 解析失败而未选出作者；网络权限升级请求被审批后端拒绝。因此本 run 未进入 persona segments 和后续 P1/P2 重建。
