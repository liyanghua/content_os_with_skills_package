# 04 Gap To Target

## Summary

本轮 TP-P1-3 目标已达成，没有阻塞后续 TP-P1-4 的缺口。

## Remaining Gaps

| Gap | Blocking | Reason | Suggested handling |
|---|---|---|---|
| persona 摄入仍是一 segment 拆三 block | no | 当前足以区分 audience/scenario/expression；更细的 per-lane block 会增加 artifact 体积 | 后续如 P1-4 需要 per-lane TF/IDF，可拆 TP-P1-3a |
| normalized matrix 仍是一 evidence block 一 row | no | 延续 TP-P1-2 的计算视图设计 | P1-4 中 insight findings 可基于 `dimensionDistributions` 继续展开 |
| business brief 尚未消费 persona 摘要 | no | 本轮不改表达层 | 等 P1-4/P1-5 形成 findings/opportunity vector 后再进入表达层 |
| `social_persona_segments.json` 仍作为 evidence-pack 输入存在 | no | 这是画像 builder 的正式产物；限制是 optimizer 不直接读取 | 保持，且由 EvidencePack lineage 记录 upstream |

## Risks

- `social_persona_segments.json` 中的 `dimensionDistributions` 很大，摄入 EvidencePack 会显著增加 `evidence_pack.json` diff 体积。
- persona block 是 context support，如果后续 scoring 没有严格看 `proofPower=context`，仍可能被误读为需求强度。当前 tests 已覆盖不进入 `demandStrength`。

## Impact On Next TP

TP-P1-4 可以直接从 EvidencePack/normalized matrix 消费 persona facts，不需要直接读取 persona artifact。下一步应在 `insight_findings` 中明确消费：

- `dimensionDistributions.coreNeeds[].tfIdfScore`
- `dimensionDistributions.scenes[].tfIdfScore`
- `dimensionDistributions.purchaseBarriers[]`
- `audienceProfileDistribution`
- `negativeExpressionStats`
