# 00 Task Brief

Task: `E2E-0 + E2E-1`  
Run: `run-20260612-1439`  
Category: `入户地垫 / 201829521`  
Industry: `家居饰品 / home_decor`  
Status: `partial_pass`

## Objective

按 `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md` 和 `docs/specs/implementation_roadmap_p0_p1_p2.md` 的执行包机制，完成新品类端到端流程的前两步：

- `E2E-0`：输入与边界确认
- `E2E-1`：类目配置与采集计划

本轮不执行真实 DataAPI 调用，不进入 raw 采集，不跑 P0/P1/P2 正向链路。

## Scope

In scope:

- 创建新品类 artifact root。
- 检查 `.env` 中租户运行配置是否存在，不展示值。
- 生成 onboarding brief。
- 生成 category runtime config check。
- 生成 manual boundary notes。
- 生成 category profile 草案。
- 生成 trigger keyword plan 和 ranking report 草案。
- 生成 DataAPI capability matrix 和 gap report。
- 生成 shelf collection plan 草案。
- 生成 lane taxonomy 草案和 gap report。
- 生成执行文档包。

Out of scope:

- 调用 DataAPI。
- 采集 XHS / DY / shelf raw。
- 生成 EvidencePack。
- 生成机会卡、动作卡或 business brief。
- 导出 open_llm_wiki project。

## Inputs

- `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md`
- `docs/specs/category_onboarding_adaptation_task_plan.md`
- `docs/specs/implementation_roadmap_p0_p1_p2.md`
- `content-os/.env` key presence check

## Outputs

Artifact root:

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Execution package:

```text
docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/run-20260612-1439
```

## Target Metrics

| Metric | Target |
|---|---|
| `categoryIdentityPresent` | `true` |
| `tenantRuntimeConfigPresent` | `true` |
| `businessGoalDefined` | `true` |
| `forbiddenClaimListPresent` | `true` |
| `categoryProfileRequiredFieldCoverageRate` | `>= 0.90` |
| `triggerKeywordPlanCoverageRate` | `>= 0.90` |
| `oldCategoryTermLeakageCount` | `= 0` |

Known not available this run:

- `mustCollectKeywordMetricCoverageRate`
- `inputFreshnessPass`
- `qualifiedOpportunityRate`
- `actionSpecificityRate`
- `semanticUnitCoverageRate`
- `taskIndexActionMatchRate`

## Acceptance

This run passes only as `partial_pass` because:

- E2E-0 minimal inputs are bootstrapped.
- E2E-1 draft configuration artifacts exist.
- DataAPI calls and human boundary approval remain pending.
