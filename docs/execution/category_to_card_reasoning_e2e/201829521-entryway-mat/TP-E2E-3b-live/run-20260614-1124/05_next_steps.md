# Next Steps

## Recommended Review

Open:

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.html
```

Review focus:

- 是否接受当前唯一 validated opportunity 是“购买入口/链接承接”。
- 3 张动作卡是否业务上有意义：
  - 链接分流测试
  - 标题与首屏表达优化
  - 内容种草脚本
- 链接裂变方案是否已经从假发词切换到入户地垫词、价格、证明图、人群、场景和卖点。

## Suggested Next Task Order

1. `TP-E2E-3g：Category-aware Business Brief Validator`
   - 让 validator 消费 `category_profile.proofStandards`，不再硬编码 wig proof tasks。

2. `TP-E2E-3h：Direct P1/P2 Opportunity Brief Rendering`
   - brief 机会卡直接消费 `opportunity_optimization_result / laneSummary / insight_findings`，不再依赖 legacy reasoning card report。
   - 目标：validated optimizer opportunity 能输出完整机会主题、痛点、需求证据、场景、人群、机会框架。

3. `TP-E2E-3i：Action-specific Evidence Tightening`
   - 收紧 title/content actions 的 action-specific evidence。
   - 目标：`actionSpecificityRate >= 0.70`，`actionEvidenceOverlapRate` 下降。

4. `TP-E2E-3j：Freshness Lineage Repair`
   - 修复 `category_profile.json:missing_lineage` 和 optimizer/score-gate 的 freshness dependency 方向。
   - 目标：`inputFreshnessPass=true`。

5. `TP-E2E-3k：DY Content Gap Closure`
   - 补 DY 内容/评论或明确 DY 暂不可用 gap。
   - 目标：跨渠道 direct demand 或明确渠道边界。

## Stop Point

按用户要求，本轮执行到这里停止，等待审核后再进入下一任务。
