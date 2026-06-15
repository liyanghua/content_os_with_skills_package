# 06 Derived Task Packages

## Summary

本轮发现 4 个后续任务，不塞进 TP-P1-5。

## Derived Tasks

| Task ID | Title | Source gap | Priority | Blocking | Acceptance |
|---|---|---|---|---|---|
| `TP-P1-5a` | lane-first score-gate alignment | `qualifiedOpportunityRate` 仍是 optimizer readiness 代理口径 | P1-high | false | lane-first opportunities 有 `score >= 70` 或明确 score unavailable reason |
| `TP-P1-5b` | demand bucket TF-IDF and channelStats | 需求分类仍偏规则 | P1-medium | false | bucket 输出 TF-IDF、user count、note count、channel distribution |
| `TP-P1-5c` | legacy recall anchor downgrade policy | `opportunity_001` 仍可作为正式机会 | P1-medium | false | 自有已覆盖且无新增 lane 的旧机会卡可降为 reverse evidence 或 duplicate |
| `TP-P1-6` | verifiableActionCandidates 内生 | validated opportunities 已变多，需要动作意图 | P1-next | true for P2 | 每个 validated opportunity 输出至少 1 个 `verifiableActionCandidates[]` |

## Notes

- `TP-P1-6` 是 roadmap 正式下一步。
- `TP-P1-5a` 建议在 score-gate 迁移前至少形成设计口径，否则 L2 的 strict qualified 口径会继续和 optimizer metrics 存在偏差。
