# TP-P1-6 Derived Task Packages

## Summary

本轮新增或延续 4 个后续任务包，不塞进 TP-P1-6。

| Task ID | Title | Source gap | Priority | Blocking P2 | Acceptance |
|---|---|---|---|---|---|
| `TP-P1-6a` | lane specificity cleanup | 多个机会共享过宽的人群/场景 lane | P1-high | optional | 每个 validated opportunity 的 `laneSummary` 只保留本机会证据命中的 lane；品类背景 lane 进入 context，不进入 identity |
| `TP-P1-5c` | legacy recall anchor downgrade policy | `opportunity_001` 自有已覆盖仍 validated | P1-high | optional | 自有已覆盖且无新增 lane 的旧机会降级为承接优化或 duplicate |
| `TP-P1-5a` | lane-first score-gate alignment | `qualifiedOpportunityRate` 仍是 optimizer readiness 代理口径 | P1-high | no | lane-first opportunities 有 score gate 对齐分数或明确 score unavailable reason |
| `TP-P2-1` | action-evaluation skill skeleton | P1 已输出 action intents，需要 P2 计算动作卡 | P2-next | yes | action-evaluation manifest/loaders pass，并定义 action candidate matrix 输出口径 |

## Notes

- `TP-P1-6a` 是否先做，取决于用户对当前 lane 解释的可接受度。
- P2 可以先启动，但动作卡质量会受 lane 过宽和 legacy anchor 未降级影响。
