# Evidence Taxonomy

## 证据类型

| 类型 | 业务用途 | 主要限制 |
| --- | --- | --- |
| `contentEvidence` | 判断内容种草、表达、热点 | 不能单独证明真实需求 |
| `engagementEvidence` | 判断传播和互动强度 | 互动高不等于购买强 |
| `commentEvidence` | 判断真实需求、痛点、疑虑 | 样本可能偏极端 |
| `productEvidence` | 判断竞品、SKU、主图、价格、评价 | 需要区分卖点和真实成交 |
| `shelfEvidence` | 判断货架承接、链接结构、组合 | 不能替代用户需求证据 |
| `visualEvidence` | 判断视觉承诺和证明方式 | 只能产生需求假设 |
| `enterpriseEvidence` | 判断自有商品、能力、历史实验 | 只对特定企业有效 |
| `riskEvidence` | 判断合规、夸大承诺、证据缺口 | gate 优先级高于普通评分 |

## EvidenceBlock

```json
{
  "evidenceId": "string",
  "type": "contentEvidence|engagementEvidence|commentEvidence|productEvidence|shelfEvidence|visualEvidence|enterpriseEvidence|riskEvidence",
  "source": "string",
  "sourceRef": "string",
  "capturedAt": "ISO-8601",
  "claim": "string",
  "rawExcerpt": "string|null",
  "metrics": {},
  "confidence": "low|medium|high",
  "usableFor": ["demandStrength", "trendStrength", "contentPotential", "shelfFit", "ownProductFit", "visualConsistency", "riskGate"],
  "limitations": []
}
```

## 证据使用规则

- 所有洞察、机会卡、评分和 gate 都必须引用 `evidenceId`。
- 视觉证据不能单独支持 `demandStrength=high`。
- 内容热度不能单独支持 `initiate`。
- 低质量证据必须进入 `knownGaps`，不能被隐藏。

## usableFor 分类边界

EvidenceBlock 的 `usableFor` 是证据可服务的判断维度，不是结论强弱。

| 维度 | 可支持证据 | 禁止升级 |
| --- | --- | --- |
| `demandStrength` | `commentEvidence` 中的真实痛点、购买意图、反复提问 | `contentEvidence`、`engagementEvidence`、`shelfEvidence`、`productEvidence` 不能因热度、销量或排名静默升级为真实需求 |
| `trendStrength` | `monthly_speed_goods`、`weekly_speed_goods`、含 `salesRevenueMoM`/`salesRevenueYoY` 的增速事实、`keyword_price_demand_proxy` 价格带代理信号 | 趋势代理只能说明方向变化，不能替代 `demandStrength` |
| `contentPotential` | 内容表达、互动热度、关键词代理、种草素材 | 互动高不等于购买需求 |
| `shelfFit` | 竞品商品、货架结构、价格带、SKU 承接 | 货架可承接不等于用户已验证需求 |
| `ownProductFit` | 自有商品、供应链、素材和执行能力 | 只对特定企业有效，不能写回品类默认需求 |
| `visualConsistency` | 主图、模特、场景、视觉承诺和证明方式 | 视觉承诺必须经过需求或证明证据验证 |
| `riskGate` | 合规、夸大承诺、证明缺口、质量风险 | gate 优先级高于普通评分 |
