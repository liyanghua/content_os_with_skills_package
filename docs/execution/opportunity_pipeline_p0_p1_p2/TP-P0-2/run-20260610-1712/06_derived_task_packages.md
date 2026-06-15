# 06 Derived Task Packages

## Summary

本轮没有发现阻塞 TP-P0-2 的新任务包。

有一个非阻塞后续点：NorthStar 聚合字段落地后，需要把 `inputFreshnessPass=false` 显式映射为 `not_available`。当前 roadmap 后续 TP 会继续补动作和机会主指标，因此不单独拆 blocking task。

## Derived Tasks

| Task ID | Title | Source gap | Priority | Blocking | Acceptance |
|---|---|---|---|---|---|
| future-l2-northstar-freshness-gate | NorthStar 聚合字段接入 freshness not_available | TP-P0-2 gap: 当前只有顶层 freshness gate，无 NorthStar 聚合节点 | P2 | no | 当 L2 first-principle/action executability 聚合字段存在时，`inputFreshnessPass=false` 会让主结论标记 `not_available` |

## Notes

- 派生任务必须说明来源 run 和来源 gap。
- 派生任务不能替代当前 TP 的验收结论。
- 若派生任务阻塞后续 TP，必须在 `05_next_steps.md` 同步说明。
