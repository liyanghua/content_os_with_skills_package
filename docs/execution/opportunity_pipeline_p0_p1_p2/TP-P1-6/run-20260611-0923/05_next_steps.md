# TP-P1-6 Next Steps

## Recommendation

Stop here for user review.

P1 阶段的代码链路已经形成：

```text
EvidencePack 2.0
→ normalized_fact_matrix
→ insight_findings
→ lane-first opportunity discovery
→ opportunityIdentityKey
→ verifiableActionCandidates
```

## Before P2

建议先审核：

- 5 个 validated opportunities 是否都应进入 P2。
- `opportunity_001` 是否应继续作为 validated opportunity，还是降级为承接优化/反向证据。
- 当前 lane 归因是否过宽，是否需要在 P2 前追加一个 lane specificity 修正任务。
- `verifiableActionCandidates[]` 的动作类型组合是否符合业务理解。

## If Approved

进入 P2：

`TP-P2-1：action-evaluation skill 骨架`

P2 的第一步不应直接改 business brief，而是先建立动作卡独立评估层。

## If Not Approved

建议优先拆出：

- `TP-P1-6a`：lane specificity cleanup
- `TP-P1-5c`：legacy recall anchor downgrade policy
- `TP-P1-5a`：lane-first score-gate alignment
