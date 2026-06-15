# Next Steps

## Recommended Review

1. 打开或刷新：
   - `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/business_brief.html`
2. 重点检查“可立即行动”：
   - 是否只看到 validated opportunity 下的 3 张动作卡。
   - 每张动作卡是否有明确行动依据、对象、验证指标和停止条件。
   - 是否不再出现 legacy fallback 状态或抽象动作依据。

## Suggested Follow-up

1. 进入动作卡质量收紧任务：
   - 把 `actionSpecificityRate` 从 `0.7333` 提升到目标阈值。
   - 收紧 `action_ready` 判定，避免证据不足的动作过早标为 ready。

2. 处理评估命名与口径：
   - 区分 P2 action candidate 数量和 brief HTML 可见动作卡数量。
   - 避免 L2 把 `action_quality_report` 的 15 张候选误读成业务简报可见 15 张。

3. 回到 P1 / L2 遗留：
   - 修复 `ownCoverageFalseOpportunityCount=1`。
   - 补齐 `task_brief` artifact 或调整 L0 coverage 口径。

## Stop Point

按用户要求，本轮执行到 TP-P2-5a 后停下，等待人工审核 business brief 效果，再决定是否继续下一轮。
