# Gap To Target

## TP-P2-5a Target

本轮目标已达到：

- `legacyNoActionQualityMatchCount=0`
- HTML/MD 可见动作卡均来自 `action_quality_report`
- 可见动作卡均含 `actionId/actionType/readinessSource`

## Remaining Gaps

1. `business_brief.json` 顶层 `actionCards` 保留 15 张 P2 动作卡，但 HTML/MD 只渲染 validated opportunity 的 3 张。
   - 这是当前“机器反查 vs 可见正文”的设计结果。
   - 风险：后续使用顶层 `actionCards` 做“可见动作数”统计时，可能与 HTML 可见数量混淆。

2. `actionSpecificityRate=0.7333`
   - 说明仍有部分动作卡虽然可执行，但 action-specific evidence bundle 还不够独立。
   - 这不是 TP-P2-5a 的渲染目标，但会影响动作卡质量上限。

3. `run_eval_report.overallPass=false`
   - L0 缺 `task_brief`，导致 `artifactCoverageRate=0.9091<1.0`。
   - L2 仍有 `ownCoverageFalseOpportunityCount=1>0`。
   - 两者属于前序机会层 / artifact coverage 问题，不阻塞本轮 direct P2 rendering 验收。

## Blocking Assessment

不阻塞 TP-P2-5a 审核。

建议在进入下一轮前确认：

- 是否接受 `business_brief.json` 顶层保留全部 P2 action cards。
- 是否需要把 L2 的 `visibleActionCardCount` 改名或拆分为 `p2ActionCandidateCount` 与 `briefVisibleActionCardCount`。
