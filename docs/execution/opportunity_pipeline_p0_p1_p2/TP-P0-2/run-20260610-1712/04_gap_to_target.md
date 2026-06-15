# 04 Gap To Target

## Summary

本轮 TP-P0-2 目标无阻塞差距：freshness gate 已在两个 fixture 上通过。

剩余差距均为非本 TP 范围，记录在此防止误读。

## Gaps

| Gap | Expected | Actual | Cause | Blocking |
|---|---|---|---|---|
| `overallPass=false` | 本轮只要求 freshness pass | WIG/children overall 仍 false | L0/L1/L2 旧问题仍存在 | no |
| NorthStar `not_available` 聚合字段未接入 | freshness 失败时 NorthStar 不出有效结论 | 当前以顶层 `inputFreshnessPass` + `Freshness` verdict 表达 gate | 当前 schema 尚无 NorthStar 聚合节点 | no |

## Root Cause

- WIG 的 `overallPass=false` 来自 L0 artifact coverage、quality eval pass rate、L2 duplicate/own coverage 红灯。
- children_desk_mat 的 `overallPass=false` 来自 partial fixture 缺大部分 Class-A artifacts、schema conformance 为空、没有 validated opportunity。
- NorthStar 聚合字段会在后续 L2 first-principle/action executability 产物稳定后更自然接入；本轮先落 gate 字段和 verdict。

## Impact

不影响 TP-P0-2 验收。TP-P0-3 可以继续做 reverse coverage canonical helper；TP-P0-4 再统一处理 P0 阶段整体回归与 baseline。

## Mitigation

- 继续按 roadmap 执行 TP-P0-3，不在 TP-P0-2 中扩大到 reverse coverage 或 L2 业务质量修复。
- 在 TP-P0-4 阶段统一判断是否需要提升 children_desk_mat fixture coverage 或调整 partial fixture 口径。
- 后续引入 NorthStar 聚合节点时，复用本轮 `inputFreshnessPass=false` 作为 `not_available` 触发条件。
