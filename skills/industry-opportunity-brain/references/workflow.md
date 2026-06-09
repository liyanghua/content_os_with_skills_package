# Workflow

## 主链路

```text
BusinessQuestion
→ task brief
→ onboarding (tenant_manifest + category_profile, 一次性)
→ collection
→ collection preview optional
→ content category aggregation
→ evidence
→ specialist reasoning (demand / trend / visual / shelf-fit)
→ insight
→ opportunity card
→ score + gate
→ execution blueprint (pointers + render-map enums)
→ action plan handoff (executionHandoffs[])
→ execution/七剑客 (title / image / detail / video / content / link-fission / new-product)
→ review / experiment / observe
```

## 阶段状态

```text
task_created
brief_confirmed
onboarding
collection
collection_preview
evidence
insight
opportunity
scoring
blueprint
action_plan
execution
review
done
blocked
```

## 编排原则

- 先确认业务问题，再进入采集。
- 接入新企业/新品类前，先完成 onboarding：tenant_manifest 与 category_profile 都齐了再进入主链路。
- 真实采集完成后，如需查看原始内容、评论、缺口或 JSONL 卡片化结果，先进入 `collection-visualization`。
- 没有证据包，不生成洞察报告。
- 没有洞察报告，不生成机会卡。
- 没有评分和 gate，不给最终优先级。
- 没有 `execution_blueprint.json`，不进 action-plan 与 execution 七剑客。
- 没有对应 `executionHandoffs[]` ready 条目，不直接 force-run execution skill。
- 蓝图和 action-plan 都不写文案；文案是 execution 七剑客阶段的事。
- 企业策略只作为 `tenant_manifest.json` 输入，不写死在 skill。
- 品类 taxonomy 只作为 `category_profile.json` 输入，不写死在 skill。
- 数据缺口、弱证据、materialGaps、blockedReasons 必须显式暴露给人工。