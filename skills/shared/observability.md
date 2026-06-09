# Observability

每个 skill 都必须留下可观察产物，避免黑盒判断。

## 通用运行记录

```json
{
  "runId": "string",
  "skillName": "string",
  "taskId": "string",
  "startedAt": "ISO-8601",
  "finishedAt": "ISO-8601|null",
  "status": "running|succeeded|failed|blocked",
  "inputs": [],
  "outputs": [],
  "warnings": [],
  "humanReviewPoints": []
}
```

## 阶段产物

```text
collection_plan.json
raw_data_manifest.json
data_gap_report.json
evidence_pack.json
evidence_quality_report.json
insight_report.md
insight_eval.json
opportunity_cards.json
score_gate_result.json
```

## 可观察要求

- 输入路径明确。
- 输出路径明确。
- 数据缺口明确。
- 人工确认点明确。
- 失败原因明确。
- 不能吞掉低置信度和风险。