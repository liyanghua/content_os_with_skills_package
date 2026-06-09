# Memory Schema

行业记忆用于沉淀类目知识、成功机会、失败案例、证据模式和策略演化。

## IndustryMemoryItem

```json
{
  "memoryId": "string",
  "memoryType": "category_knowledge|success_case|failure_case|evidence_pattern|strategy_evolution|risk_pattern",
  "categoryId": "string",
  "sceneId": "string|null",
  "claim": "string",
  "evidenceRefs": [],
  "strategyRefs": [],
  "outcome": "string|null",
  "validityWindow": "string|null",
  "confidence": "low|medium|high",
  "createdAt": "ISO-8601"
}
```

## 使用规则

- 记忆只保存可复用判断，不保存临时对话过程。
- 失败案例和风险模式与成功案例同等重要。
- 记忆必须有来源，不允许凭空沉淀。