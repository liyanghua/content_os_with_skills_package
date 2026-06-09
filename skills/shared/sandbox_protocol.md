# Sandbox Protocol

沙盘把机会生成和立项评审过程变成可观察、可质询、可复盘的事件流。

## SandboxEvent

```json
{
  "eventId": "string",
  "sessionId": "string",
  "taskId": "string",
  "eventType": "seed_generated|roles_created|discussion_started|argument_raised|risk_challenged|consensus_updated|report_generated|decision_finalized",
  "role": "string|null",
  "payload": {},
  "evidenceRefs": [],
  "createdAt": "ISO-8601"
}
```

## ReviewDecision

```json
{
  "sessionId": "string",
  "opportunityId": "string",
  "decision": "approve_experiment|needs_more_evidence|revise_card|reject|blocked",
  "reasons": [],
  "riskList": [],
  "nextActions": [],
  "evidenceRefs": []
}
```

## 规则

- 沙盘不是表演，必须产生质疑、修正和共识。
- 每个关键判断都应绑定证据或明确标记为假设。
- 评审结果要能回流到行业记忆和策略参数。