# TP-E2E-3a-1 Task Brief

## Task

`TP-E2E-3a-1：XHS Persona Relevance Cleanup`

## Objective

把已采集的 XHS 作者画像和历史笔记先清洗成可被机会发现消费的人群/场景 context，过滤旧类目污染、低相关画像项和商家/官方账号残留，并输出可审计的 relevance report。

## Inputs

- `collection/raw_data_manifest.json`
- `collection/xhs_user_info_*.jsonl`
- `collection/xhs_user_posted_notes_*.jsonl`
- `insight/social_persona_segments.json`
- `strategy/category_profile.json`
- `strategy/trigger_keyword_plan.json`
- `strategy/lane_taxonomy_resolved.json`
- `evidence/evidence_pack.json`

## Outputs

- `insight/social_persona_segments_clean.json`
- `insight/social_persona_relevance_report.json`
- `insight/social_persona_relevance_report.md`
- Updated social persona skill script/tests if needed

## Acceptance

- `personaRawAvailable = true`
- `personaJoinKeyCoverageRate >= 0.90`
- `oldCategoryPersonaLeakageCount = 0`
- `personaDemandStrengthLeakageCount = 0`
- 输出 `categoryRelevantUserRate`
- 输出 `categoryRelevantHistoryNoteRate`
- 输出 `merchantFilteredCount`
- 清洗后的 persona 只保留 `audienceLaneSupport / scenarioPreference / contentExpressionPreference`，不生成需求强度。

## Non-Goals

- 不重新调用 TikHub。
- 不修改原始 `social_persona_segments.json`。
- 不生成 emergent lane candidates；该动作属于 `TP-E2E-3a-2`。
- 不改 score gate、business brief 或正式机会阈值。

## Scope Note

本仓库当前已有大量连续 E2E 未提交改动；为保留入户地垫真实产物上下文，本轮在当前 workspace 小范围增量执行，不创建新 worktree。
