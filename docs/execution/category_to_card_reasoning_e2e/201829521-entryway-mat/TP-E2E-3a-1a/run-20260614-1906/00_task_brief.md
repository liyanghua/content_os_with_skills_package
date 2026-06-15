# TP-E2E-3a-1a Task Brief

## Task

`TP-E2E-3a-1a：Category-aware Persona Label Rebuild`

## Objective

在 TP-E2E-3a-1 清洗层基础上，从 XHS 作者历史笔记 raw 中按入户地垫类目重建 `coreNeeds/scenes/purchaseBarriers`，避免上游 `social_persona_segments.json` 的旧假发词表导致画像结构过薄。

## Inputs

- `collection/raw_data_manifest.json`
- `collection/xhs_user_posted_notes_*.jsonl`
- `insight/social_persona_segments.json`
- `strategy/category_profile.json`
- `strategy/trigger_keyword_plan.json`
- `strategy/lane_taxonomy_resolved.json`

## Outputs

- Updated `build_xhs_persona_relevance_cleanup.py`
- Updated `social_persona_segments_clean.json`
- Updated `social_persona_relevance_report.json/md`

## Acceptance

- `oldCategoryPersonaLeakageCount = 0`
- `personaDemandStrengthLeakageCount = 0`
- `cleanCoreNeeds` or `cleanScenes` is non-empty for entryway when raw supports it.
- `categoryRelevantHistoryNoteRate` improves from TP-E2E-3a-1 baseline `0.0202`, or report explains why raw is weak.
- Rebuilt labels are marked as category-aware raw-derived context, not demand proof.

## Non-Goals

- 不重新采集 XHS。
- 不修改 `social_persona_segments.json`。
- 不生成 emergent lane candidates。
- 不改变 score gate 或 brief。
