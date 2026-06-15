# Next Steps

## Recommended Review

Before entering opportunity generation, manually review:

1. Which `merge` suggestions should be accepted into stable lane taxonomy.
2. Whether `色差问题/顾虑` should become a new problem lane or stay as a visual/quality proof gap.
3. Whether generic persona-derived terms such as `不自然`、`厚重`、`油`、`贵` should be filtered, remapped, or kept as low-confidence context.
4. Whether `购买入口/链接询问需求` belongs in lane taxonomy or should be handled later as an action/readiness signal.
5. Which lane atoms can be assembled into complete six-dimensional scenes:
   `人群/角色 × 任务/触发时刻 × 使用情境 × 约束条件 × 期望结果 × 顾虑/证明标准`.
6. Which assembled scenes can pass the opportunity standard:
   `已验证需求 × 趋势/增长信号 × 当前供给承接缺口 × 我方可执行性 × 可验证动作`.

## Candidate Promotion Rule

Only candidates that pass human review should move into a later merge/promotion task. Promotion should preserve:

- original `laneCandidateId`
- source evidence/fact/finding/persona refs
- `dataBoundary`
- reason for promotion or rejection

## Suggested Next Tasks

Do not jump from emergent lanes directly to opportunity generation. Proceed in this order:

```text
TP-E2E-3a-3：Scene Candidate Assembler
```

Then:

```text
TP-E2E-3a-4：Opportunity Standard Gate
```

Then, after scene/opportunity standards are explicit:

```text
TP-E2E-3a-5：Emergent Lane Human Review + Promotion Plan
```

If you want to continue data cleanup before scene assembly, prioritize:

```text
TP-E2E-3a-2a：Category-specific Generic Persona Term Filter
```
