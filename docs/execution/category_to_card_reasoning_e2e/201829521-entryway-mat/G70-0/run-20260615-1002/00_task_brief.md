# G70-0 Task Brief

## Task

Baseline Goal Audit and Canonical Metric Probe.

## Goal

新增一个目标审计器，让每轮入户地垫链路重建后都能判断是否达到：

- 至少 1 张正式机会卡。
- 正式机会最高分 `>70`。
- 至少 3 张可见动作卡。
- 3 张动作卡都有动作专属原因分析、目标对象、证据、验证指标和退出条件。
- 旧假发类目词泄露为 0。

## Scope

本轮只新增审计脚本、测试和 baseline 报告，不改机会生成、动作生成或 brief 渲染逻辑。

## Inputs

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/opportunity_standard_gate.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/action_quality_report.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.html`

## Outputs

- `skills/shared/eval/scripts/build_goal_70_action_audit.py`
- `tests/test_entryway_goal_70_action_audit.py`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/evaluation/goal_70_action_audit.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/evaluation/goal_70_action_audit.md`

## Acceptance

审计器在 synthetic pass fixture 上通过，在当前真实入户地垫 artifact root 上明确报告未达标：

- `formalOpportunityCount=0`
- `maxFormalOpportunityScore=0`
- `visibleActionCardCount=3`
- `visibleActionCardsWithSpecificCauseAnalysis=1`
- `actionSpecificityRate=0.3333`
- `actionEvidenceOverlapRate=0.6667`
- `oldCategoryTermLeakageCount=0`
