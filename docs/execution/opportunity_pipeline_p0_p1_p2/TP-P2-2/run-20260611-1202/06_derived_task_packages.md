# TP-P2-2 Derived Task Packages

## Derived Tasks

| Task | Priority | Source | Blocks |
|---|---|---|---|
| `TP-P2-3` | P2 blocking | TP-P2-2 已产出 candidate matrix，但没有最终 readiness | TP-P2-4 / TP-P2-5 / TP-P2-6 |
| `TP-P2-3a-object-labeling` | P2 follow-up | `targetObjects` 和 `benchmarkObjects` 目前多为 goodsId/evidence ref，可读性不足 | 不阻塞 TP-P2-3，影响 brief |
| `TP-P2-3b-detail-page-proof-depth` | P2 follow-up | `detail_page_builder` 需要判断是否具备自有/竞品 9 图拆解 | 不阻塞 TP-P2-3，影响 action_ready |
| `TP-P2-3c-action-specific-evidence-separation` | P2 follow-up | 4/15 张动作候选卡存在 `opportunityEvidenceRefs` 与 `actionSpecificEvidenceRefs` 交集；字段已分开，但动作专属依据仍可能复用机会依据 | 不阻塞 TP-P2-3，必须纳入 `actionSpecificityRate` / `reusedRationaleRate` 根因诊断 |

## Notes

本轮没有新拆 P0/P1 级阻塞任务。候选矩阵的主要缺口都属于 TP-P2-3 的质量评估范围，或 TP-P2-5 的业务表达范围。

`TP-P2-3c` 的验收建议：

- 新增或输出 `actionEvidenceOverlapRate = count(actions where opportunityEvidenceRefs ∩ actionSpecificEvidenceRefs ≠ ∅) / actionCandidateCount`。
- 对有交集的动作卡，在 `action_quality_report.md` 中列出 `actionId / actionType / overlapRefs / recommendedFix`。
- `actionSpecificityRate` 不能只看 `actionSpecificEvidenceRefs` 非空；如果专属证据主要复用机会证据，需要降权或标记 `needs_action_specific_proof`。
- `title_optimizer` 应优先绑定标题、搜索词、竞品标题、点击/加购/成交等证据；`content_script` 应优先绑定用户原话、评论场景、镜头素材、CTA/购买入口反馈等证据。
