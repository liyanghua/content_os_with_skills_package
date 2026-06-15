# 05 Next Steps

## Recommended Next Step

```text
manual_review
```

## Next Actions

| Action | Owner | Blocking | Notes |
|---|---|---|---|
| 审核 TP-P0-1 lineage 写入和执行包 | user | yes | 通过后再进入 TP-P0-2 |
| 决定是否接受 `partial_pass` | user | yes | 主指标已达成，但 broad regression 有 1 个非目标失败 |
| 如需全回归绿灯，先执行 TP-P0-1a | Codex | optional | 修复/更新 blockedTodos 视觉缺口数量断言 |

## Dependency Decision

建议：人工审核通过后，可进入 `TP-P0-2：freshness gate 与 L2 schema 字段`。

条件：接受当前 `partial_pass`，并把 business brief 文案漂移作为派生任务处理。

## Follow-up Verification

TP-P0-2 应复用本轮新增的 `lineage.upstream[]`，并新增：

```text
inputFreshnessPass
staleArtifactCount
staleArtifacts[]
```
