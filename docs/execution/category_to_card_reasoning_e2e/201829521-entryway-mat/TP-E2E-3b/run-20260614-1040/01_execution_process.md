# Execution Process

Status: `blocked`

## Planned Steps

1. Review existing data-collection, content aggregation and EvidencePack contracts.
2. Add tests for XHS TikHub content/comment collection and unified candidate mapping.
3. Implement the smallest collector/mapper changes needed for XHS comments to become `commentEvidence`.
4. Run a small live XHS collection for entryway mat trigger keywords.
5. Rebuild EvidencePack -> normalized facts -> findings -> optimizer -> score gate -> action evaluation -> business brief -> L2 eval.
6. Record DY runtime gap if MediaCrawler login/runtime is unavailable.

## Executed

1. Reviewed current contracts:
   - `data-collection` already had TikHub XHS persona collection, but no XHS content/comment collector.
   - `content-category-aggregation` only supported MediaCrawler visual cards; it did not support TikHub raw notes/comments.
   - `evidence-pack` already treats `commentEvidence` as `verifiedDemand/direct`; therefore the missing link was raw collection + candidate mapping.
2. Added `collect_xhs_content_tikhub.py`:
   - Uses TikHub `app_v2/search_notes`.
   - Uses TikHub `app_v2/get_note_comments`.
   - Writes `collection/xhs_content_notes_*.jsonl`, `collection/xhs_note_comments_*.jsonl`, `collection/xhs_content_raw_manifest.json`, `collection/xhs_content_data_gap_report.json`.
3. Extended `content-category-aggregation`:
   - Added `build_from_tikhub_xhs_manifest()`.
   - Added `--artifact-root` mode that reads `collection/xhs_content_raw_manifest.json` and `strategy/category_profile.json`.
   - Maps notes to `contentEvidence`, engagement metrics to `engagementEvidence`, comments to `commentEvidence`.
   - Preserves XHS `comment.user.red_id` as `sourceRef.commentUserRedId`.
4. Updated contracts:
   - `validate_mediacrawler_manifest.py` recognizes `tikhub_xhs_content_loader`.
   - `data-collection/skill_manifest.json` declares `collect_xhs_content_tikhub`.
   - `content-category-aggregation/skill_manifest.json` output path now points to `category/content_evidence_candidates.json`.
   - `data-collection/SKILL.md` and `content-category-aggregation/SKILL.md` document the XHS content/comment flow.

## Blocker

Live TikHub collection could not be executed from this sandbox. The escalated network command was rejected by the approval backend with a 503 settlement/pricing error before the script could call TikHub. This is an execution-environment blocker, not a collector test failure.

The blocked command was:

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/data-collection/scripts/collect_xhs_content_tikhub.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --keywords 入户地垫 门口地垫 玄关地垫 \
  --search-pages 1 \
  --comments-max-pages 1 \
  --max-comment-notes 10 \
  --time-filter 一周内 \
  --sort-type general \
  --date-label 2026-06-14
```
