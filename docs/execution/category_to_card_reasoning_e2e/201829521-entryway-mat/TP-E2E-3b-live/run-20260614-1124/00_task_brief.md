# Task Brief

Task: `TP-E2E-3b-live - Entryway Content Direct Demand Collection`

Artifact root:

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521
```

## Goal

验收用户本机已跑通的 XHS TikHub 内容/评论采集，并把内容侧 direct demand evidence 接入 E2E-3 正向链路，观察机会卡、动作卡和业务简报质量是否改善。

## Inputs

- `collection/xhs_content_raw_manifest.json`
- `collection/xhs_content_notes_2026-06-14.jsonl`
- `collection/xhs_note_comments_2026-06-14.jsonl`
- `category/content_evidence_candidates.json`
- `strategy/category_profile.json`
- `strategy/lane_taxonomy_resolved.json`
- 既有 shelf / keyword raw artifacts

## Target Metrics

| Metric | Target |
|---|---:|
| `directDemandFactCount` | `> 0` |
| `commentEvidenceCount` | `> 0` |
| `validatedOpportunityCount` | `> 0` if direct demand supports lane |
| `actionReadyOpportunityRate` | `> 0` |
| `oldCategoryTermLeakageCount` | `0` |
| `standaloneActionLeakageCount` | `0` |

## Scope

- 验证 XHS 搜索笔记和评论 raw 文件状态。
- 重建 EvidencePack、normalized fact matrix、insight findings、opportunity optimizer、score gate、action quality、business brief、L2 eval。
- 修复本轮暴露的两个阻塞级表达/交接问题：
  - score gate 在 optimizer 已有 validated opportunity 时不应继续输出 `optimizer_gap`。
  - business brief 的链接裂变和素材补证模板不得泄露假发类目词。

## Boundaries

- 不新增 DY 采集；DY 缺口继续作为 gap。
- 不伪造评论、用户画像、交易或退款数据。
- 不改变 optimizer 的机会评分事实和 P2 readiness 计算口径。
- brief validator 仍有 legacy/wig-specific 规则，本轮只记录差距，不扩大为完整 validator 泛化。
