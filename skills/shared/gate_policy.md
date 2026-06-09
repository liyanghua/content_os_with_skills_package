# Gate Policy

Gate 是准入门槛，不是普通加减分。

在新机会链路中，gate 分三层：

```text
activeGates = resolved parameter pack 中启用的检查项
candidateTriggeredGateFacts = evaluation matrix 中记录的候选触发事实
triggeredGates = score-gate 将两者匹配后确认触发的 gate
```

`activeGates` 不能直接当作 `triggeredGates`。

## 基础 gate

| Gate | 触发条件 | 决策影响 |
| --- | --- | --- |
| `noDemandEvidence` | 没有评论、问大家、搜索、成交、客服等真实需求证据 | 不能 `initiate`，最多 `observe/evaluate` |
| `weakDataQuality` | 数据覆盖低、来源不可追溯、关键字段缺失 | 降级为 `observe` 或 `evaluate` |
| `visualOnlyClaim` | 仅靠视觉承诺推断需求 | 不能高分推荐，必须补需求验证 |
| `noShelfFit` | 商品、价格、主图、SKU 无法承接 | 不能 `initiate`，进入改造或验证 |
| `noEnterpriseFit` | 企业无货品、供应链或内容能力承接 | 对企业策略降级 |
| `complianceRisk` | 存在合规、夸大、敏感表达风险 | `blocked` 或人工确认 |
| `promiseProofGap` | 视觉/卖点承诺无法被商品或内容证明 | `evaluate` 或 `blocked` |

## Track Boundary

- `baseGateDecision` 只使用通用品类/行业证据质量和 base dimension facts。
- `clientAdjustedGateDecision` 才能使用客户策略、企业自有商品、企业能力、企业约束和企业机会策略。
- `noEnterpriseFit` 只能进入 client-adjusted track，不能进入 base gate。
- 缺客户策略或企业数据是 overlay 状态，不是通用机会风险。

## GateDecision

```json
{
  "opportunityId": "string",
  "decision": "initiate|evaluate|observe|ignore|blocked",
  "triggeredGates": [],
  "blockingReasons": [],
  "requiredEvidence": [],
  "humanReviewRequired": true,
  "decisionBoundary": "验证建议，不是最终商业立项或投放决策"
}
```

## 人工确认点

- 数据缺口影响结论时。
- 机会被 `blocked` 但用户仍想推进时。
- 企业策略与行业策略冲突时。
- 视觉承诺无法被商品证明时。
