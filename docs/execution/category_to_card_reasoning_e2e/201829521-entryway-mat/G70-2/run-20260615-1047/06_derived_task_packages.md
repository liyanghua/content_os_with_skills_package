# Derived Task Packages

## G70-5a: Action Target Role Split

优先级：P0 for final goal

来源：G70-2 发现 proof gap 文本被 business brief 渲染为 `targetProducts`。

验收：

- proof gap 不进入 `targetProducts`。
- 自有商品进入 `ownProductTargets`。
- 竞品商品进入 `benchmarkTargets`。
- 内容笔记进入 `contentAssetTargets` 或 `referenceEvidence`。

## G70-5b: Action-Specific Rationale Builder

优先级：P0 for final goal

来源：G70 audit 仍显示 `visibleActionCardsWithSpecificCauseAnalysis=1`。

验收：

- 三张可见动作卡的行动依据互不相同。
- 每张动作卡依据都引用动作专属 evidence refs。
- `actionEvidenceOverlapRate <= 0.10`。

## G70-6a: L2 BriefQuality E2E Schema Adapter

优先级：P1

来源：`run_eval_report.L2.briefQuality.actionCardCount=0`，但 E2E `business_brief.json` 已有 3 张 actionCards。

验收：

- L2 briefQuality 支持 `briefMode=e2e_direct_p1_p2`。
- `briefQuality.actionCardCount` 正确读取 E2E action cards。
