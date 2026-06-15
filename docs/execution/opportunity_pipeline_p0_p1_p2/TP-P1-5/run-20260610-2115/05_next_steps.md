# 05 Next Steps

## Recommended Next Step

```text
manual_review
```

本轮 TP-P1-5 已完成，建议先由用户审核 lane-first discovery 输出，再进入 `TP-P1-6：verifiableActionCandidates 内生`。

## Next Actions

| Action | Owner | Blocking | Notes |
|---|---|---|---|
| 审核 `lane_opportunity_candidates.json` 中 5 个需求分桶是否符合业务理解 | User | true | 重点看 `purchase_entry / price_barrier / naturalness_quality / hair_problem / visual_proof` |
| 审核 5 个 validated opportunities 是否应该全部进入后续动作意图 | User + Codex | true | 特别是 `opportunity_001` 作为 legacy recall anchor 是否应降级 |
| 进入 `TP-P1-6` | Codex | false | 为每个 validated opportunity 生成 `verifiableActionCandidates[]` |
| 后续重跑 business brief | Codex | false | 不在 TP-P1-5 做，避免扩大范围 |

## Dependency Decision

允许进入 TP-P1-6，但需要人工确认：

- 需求分桶是否合理。
- `opportunity_001` 是否应继续作为正式机会，还是作为自有已覆盖的反向证据/承接优化方向。
- `visual_proof` 是否应保持 `candidate_needs_proof`。

## Follow-up Verification

下一轮建议先看：

```bash
jq '.demandClassification.buckets[] | {bucketId,label,matchedTerms,proxyOnly}' \
  projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/lane_opportunity_candidates.json

jq '.validatedOpportunities[] | {opportunityId,demandBucket,sourceMode,opportunityIdentityKey}' \
  projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_optimization_result.json
```
