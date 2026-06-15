# Gap To Target

## Blocking Gaps

1. 正式机会为 0。
   - `formalOpportunityCount = 0`
   - `maxFormalOpportunityScore = 0`
   - `businessBriefVisibleOpportunityCount = 0`

2. 动作卡专属依据不足。
   - `visibleActionCardsWithSpecificCauseAnalysis = 1`
   - `actionSpecificityRate = 0.3333`
   - `actionEvidenceOverlapRate = 0.6667`

## Non-Blocking Positives

- 可见动作卡数量已有 3 张。
- 动作目标对象覆盖率和验证指标覆盖率已经达标。
- 旧假发类目词泄露为 0。

## Root Cause Direction

下一步不应先改 brief 文案，而应先修 canonical score/status 合约，确认标准机会门、score list 和 brief 对“正式机会”的解释一致。
