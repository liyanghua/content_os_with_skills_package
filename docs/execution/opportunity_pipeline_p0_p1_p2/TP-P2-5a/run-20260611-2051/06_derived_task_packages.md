# Derived Task Packages

## TP-P2-5b：Brief Visible Action Metrics Split

- 来源：TP-P2-5a 发现 `business_brief_readability_report.visibleActionCardCount=3`，但 L2 `actionExecutability.visibleActionCardCount=15`。
- 优先级：P1
- 目标：拆分指标命名和口径。
- 验收：
  - L2 输出 `p2ActionCandidateCount=15`。
  - L2 输出 `briefVisibleActionCardCount=3`。
  - 文档明确哪个指标用于业务简报可读性，哪个用于 P2 动作候选评估。

## TP-P2-6a：Action Readiness Tightening

- 来源：`action_quality_report` 中 15 张动作全部 `action_ready`，可能过于乐观。
- 优先级：P1
- 目标：收紧 `action_ready / proof_ready / data_needed` 判定。
- 验收：
  - 缺 9 图详情页拆解的详情页动作不得是 `action_ready`。
  - 缺链接列表或分流变量对象的 link_fission 不得是 `action_ready`。
  - `actionSpecificityRate` 提升或未达标原因可解释。

## TP-L2-OwnCoverage-1：Own Coverage False Opportunity Cleanup

- 来源：`run_eval_report` 仍有 `ownCoverageFalseOpportunityCount=1>0`。
- 优先级：P1
- 目标：避免自有已覆盖方向被包装成新机会。
- 验收：
  - `ownCoverageFalseOpportunityCount=0`。
  - 对应机会被降级为承接优化、变体或补数任务。
