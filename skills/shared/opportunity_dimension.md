# Opportunity Dimensions

机会判断不是热度排序，而是证据、承接、企业适配和风险共同作用。

在新链路中，维度事实先沉淀到 `insight/opportunity_evaluation_matrix.json`，再由 `opportunity-score-gate` 套用权重和 gate。也就是说：

```text
candidate opportunity card = 业务机会主题
opportunity evaluation matrix = 可评分维度事实
score-gate = 权重、gate、排序和解释
action-plan = 入选机会的执行方案
```

`numericHint` 只能表达某个维度事实的强弱，不是最终机会分。

| 维度 | 含义 | 主要证据 |
| --- | --- | --- |
| `demandStrength` | 用户是否存在明确需求或痛点 | 评论、问大家、搜索、成交、客服 |
| `trendStrength` | 市场方向是否正在扩散 | 内容热点、竞品共性、风格/工艺、价格带 |
| `contentPotential` | 内容是否能讲清机会并带来互动 | 封面、标题、hook、互动率、收藏、评论 |
| `shelfFit` | 商品和货架是否能承接购买意图 | SKU、价格、主图、评价、链接结构 |
| `ownProductFit` | 企业现有能力是否能快速承接 | 自有商品、库存、价格带、供应链 |
| `competitionGap` | 是否存在可进入空间 | 竞品密度、同质化程度、差异点 |
| `visualConsistency` | 内容、竞品、自有商品视觉承诺是否一致 | 封面、首帧、主图、视觉证明 |
| `dataQuality` | 证据是否充分、可信、可追溯 | 覆盖、来源、缺口、可复核性 |
| `executionFeasibility` | 企业能否低成本验证 | 货品、内容、预算、团队能力 |
| `riskGate` | 是否存在不应推进的风险 | 合规、夸大承诺、承接断层、证据缺口 |

## Dimension Fact Contract

每个维度事实至少包含：

```json
{
  "level": "strong|medium|weak|unknown|unavailable",
  "numericHint": 0.0,
  "businessReason": "业务可读原因",
  "supportingFactRefs": [],
  "supportingEvidenceIds": [],
  "gaps": [],
  "qualityStatus": "supported|partial|gap|unknown|unavailable"
}
```

规则：

- 强维度必须有事实或证据引用。
- 弱维度必须说明缺口。
- `visualConsistency` 可以增强观点，但不能单独证明 `demandStrength`。
- `ownProductFit`、`enterpriseCapabilityFit`、`constraintRisk` 属于客户 overlay；缺企业数据时应为 `unknown/unavailable`，不得拖低 base track。
- `clientPolicyFit` 缺策略时应为 `unavailable`，不得拖低通用品类机会。

## 推荐决策

```text
initiate   可立项 / 可实验
evaluate   需要补充验证
observe    进入观察池
ignore     暂不处理
blocked    被 gate 阻断
```

这些决策标签只用于 score-gate 的验证建议，不代表最终商业立项、量产或投放决策。
