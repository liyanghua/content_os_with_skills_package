# Gap To Target

## Gap Summary

The TP meets its mechanical acceptance metrics, but the output is not yet ready to be consumed as stable lane taxonomy without human review.

## Alignment With Opportunity Reasoning Machine v2

According to `docs/opportunity-reasoning-machine-v2.md`, a scene and an opportunity both have stricter standards:

```text
场景 = 人群/角色
     × 任务/触发时刻
     × 使用情境
     × 约束条件
     × 期望结果
     × 顾虑/证明标准

机会 = 已验证需求
     × 趋势/增长信号
     × 当前供给承接缺口
     × 我方可执行性
     × 可验证动作
```

Therefore the current emergent lane candidates are atomic materials only. They are not scene cards and they are not opportunity cards.

Examples:

| current candidate | actual role under v2 |
|---|---|
| `新家装修/玄关软装用户` | 人群/角色 |
| `雨雪湿鞋吸水场景` | 任务/触发时刻 + 使用情境 |
| `色差问题/顾虑` | 顾虑/证明标准 |
| `关键词代理：入户地垫` | 趋势/增长 proxy, not demand |
| `购买入口/链接询问需求` | direct demand clue, but not a full opportunity |

Before opportunity generation, the system must first assemble complete scene candidates and then apply the opportunity standard gate.

## Gaps

| gap | type | impact | blocking |
|---|---|---|---|
| `context_only` candidates dominate: 14 / 21 | evidence boundary | Good for audience/scenario context, insufficient for validated opportunity proof | not blocking for this TP; blocking for promotion |
| Several context-only problem terms are generic: `不自然`、`厚重`、`油`、`贵` | category relevance | These likely come from persona history or broad home content, not necessarily entryway mat direct demand | not blocking for this TP; requires cleanup before promotion |
| Direct-supported lane rate is low: `0.0952` | demand proof | Only 2 candidates have direct evidence support | not blocking for this TP; affects later opportunity readiness |
| No automatic merge/promotion decision | governance | Prevents accidental overwrite of stable lane taxonomy | expected by design |
| No complete six-dimensional scene assembly yet | reasoning standard | Lane labels cannot directly guide title/main image/detail/SKU/action decisions | blocking before formal opportunity generation |
| No five-factor opportunity standard gate yet | reasoning standard | Candidate labels cannot become opportunities without demand, trend, supply gap, own feasibility, and verifiable action | blocking before formal opportunity generation |

## Why This Is Acceptable For TP-E2E-3a-2

This task is a candidate builder, not a stable lane taxonomy writer. The target is to expose traceable data-driven candidates and classify their evidence boundary. The builder correctly keeps proxy/context-only candidates out of direct demand status and requires human review for every candidate.

## Must Not Do In This TP

- Do not edit `strategy/lane_taxonomy_resolved.json`.
- Do not rerun opportunity generation using these candidates as accepted lanes.
- Do not treat a lane, persona group, keyword, or single demand clue as a complete scene or opportunity.
- Do not lower score gate thresholds to force opportunities.
- Do not treat XHS persona groups as direct demand evidence.
