# cross-tenant invariants

跑两次（tenant_a / tenant_b），断言：

```text
I1  代码不变
    git diff --name-only HEAD -- content_os/skills/**/*.py
    必须为空（smoke 自身不修改代码）

I2  blueprint scenario 数 / handoff 数 / execution skill 数完全一致
    bp.blueprints[].scenarios.length     a == b
    ap.opportunityHandoffs[].executionHandoffs.length   a == b
    set(execution/*.json filenames)      a == b

I3  七剑客 brief 顶层 schema 等价
    set(brief.json keys)                 a == b
    set(scenario.keys)                   a == b（按 scenarioRef 对齐）

I4  scenarioRef 完整可反查
    每个 brief.scenarios[].scenarioRef 必须能在同 run 的 blueprint 中解析到 (blueprintId, scenarioId)
    每个 ap.executionHandoffs[].scenarioRef 同上（除 opportunity-level）

I5  代码层硬编码隔离
    rg "sky_tree|tenant_a|tenant_b" content_os/skills/**/*.py    必须为空
    （fixtures/* 与 templates/* 不算）

I6  blocked handoff 必须带 reasons
    任何 status=="blocked" 的条目都满足 blockedReasons[] 非空

I7  validators 全 overallPass=True
    blueprint / action-plan / 七剑客 7 个 validator 必须打印 overallPass: True
```

I3 检查的是"运行时 schema 一致性"，不是值一致性。两个 tenant 的产物**值**会因为 enterpriseId 注入而不同（这是预期的），但 schema 必须相同。