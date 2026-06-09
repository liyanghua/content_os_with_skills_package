# Training Sample Schema

训练样本用于后续行业模型 / 策略模型。

## SupervisedSample

```json
{
  "sampleId": "string",
  "inputContext": {},
  "expectedOutput": {},
  "artifactType": "insight_report|opportunity_card|score_gate|review_decision",
  "sourceTaskId": "string",
  "humanReviewLabel": "string|null",
  "experimentOutcome": "string|null"
}
```

## PreferencePair

```json
{
  "pairId": "string",
  "inputContext": {},
  "chosen": {},
  "rejected": {},
  "preferenceReason": "string",
  "sourceReviewId": "string|null"
}
```

## 生成规则

- 只有经过评估或实验反馈的产物才能进入训练集。
- 原始私有数据不直接进入样本，必要时做引用或脱敏。
- 保留 gate 和失败样本，避免模型只学习正例。