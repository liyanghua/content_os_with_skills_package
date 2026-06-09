# Evaluation

每个核心产物都必须可评估。

## 通用评估记录

```json
{
  "evalId": "string",
  "taskId": "string",
  "artifactType": "collection|evidence|insight|opportunity_card|score_gate|strategy|sandbox",
  "artifactRef": "string",
  "scores": {},
  "failures": [],
  "reviewRequired": false
}
```

## 评估维度

| 产物 | 重点 |
| --- | --- |
| CollectionPlan | 数据源覆盖、参数完整、可执行性 |
| EvidencePack | 可追溯性、去重、证据类型覆盖、缺口暴露 |
| InsightReport | 是否有证据、是否区分事实与假设、是否业务可读 |
| OpportunityCard | 是否可行动、是否引用证据、是否有实验动作 |
| ScoreGateResult | 权重来源、gate 触发合理性、排序可解释性 |
| StrategyPack | 参数依据、适用范围、失败模式 |
| SandboxReview | 质疑是否充分、共识是否可复盘 |

## 硬失败

- 无证据洞察。
- 视觉直接等同需求。
- 评分无权重来源。
- gate 被忽略。
- 企业策略被硬编码进 skill。