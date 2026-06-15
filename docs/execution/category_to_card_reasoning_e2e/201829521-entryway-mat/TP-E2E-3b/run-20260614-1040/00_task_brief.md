# Task Brief

Task: `TP-E2E-3b - Entryway Content Direct Demand Collection`

Artifact root:

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521
```

## Goal

补充入户地垫内容侧 direct demand evidence：采集 XHS/DY 内容、评论、负向表达和用户场景，并映射到统一 content/comment evidence protocol，让后续 EvidencePack、Findings、Opportunity Optimizer 能判断哪些候选机会可以进入正式机会。

## Scope

- XHS：基于 TikHub `app_v2` 端点采集搜索笔记与笔记评论，并输出可被 Content OS 消费的 content/comment candidates。
- DY：沿用 MediaCrawler 路径；若当前 runtime 或登录态不可用，记录 gap，不用 XHS 结果替代 DY。
- 重跑 E2E-3 正向链路，比较 `directDemandFactCount`、`purchaseBarriers`、`validatedOpportunityCount`、`oldCategoryTermLeakageCount`。

## Inputs

- `strategy/category_profile.json`
- `strategy/trigger_keyword_plan.json`
- `collection/raw_data_manifest.json`
- TikHub runtime config from `content-os/.env`
- Existing shelf and keyword artifacts under the artifact root

## Outputs

- `collection/xhs_content_notes_*.jsonl`
- `collection/xhs_note_comments_*.jsonl`
- `category/category_content_manifest.json`
- `category/content_evidence_candidates.json`
- `category/category_content_quality_report.json`
- Updated `evidence/evidence_pack.json`
- Updated `insight/normalized_fact_matrix.json`
- Updated `insight/insight_findings.json`
- Updated `insight/opportunity_optimization_result.json`
- Updated `opportunity/business_brief.*`
- Updated `eval/run_eval_report.json`

## Target Metrics

| Metric | Target |
|---|---:|
| `directDemandFactCount` | `> 0` if comments collected |
| `commentEvidenceCount` | `> 0` if comments collected |
| `scenarioPreferences` | populated when text supports scenarios |
| `purchaseBarriers` | populated when negative/concern terms exist |
| `oldCategoryTermLeakageCount` | `0` |
| `standaloneActionLeakageCount` | `0` |

## Boundaries

- Comment text can become direct demand only when traceable to `contentId/commentId/channel`.
- XHS historical notes and persona data remain context, not direct demand.
- Shelf, keyword and engagement metrics remain proxy/context.
- No fabricated DY data; failed or unavailable DY collection is a recorded gap.
