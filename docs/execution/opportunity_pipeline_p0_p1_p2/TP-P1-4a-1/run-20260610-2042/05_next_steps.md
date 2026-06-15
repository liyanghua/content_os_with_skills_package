# 05 Next Steps

## Recommended Next Step

进入 `TP-P1-5：lane-first opportunity discovery + identityKey`。

当前 TP-P1-5 可以消费：

```text
insight_findings.demandConcentrations[].businessDemandTerms
insight_findings.demandConcentrations[].termEvidenceStats
insight_findings.purchaseBarriers[]
insight_findings.scenarioPreferences[]
insight_findings.audienceProfileSignals[]
lane_evidence_matrix
normalized_fact_matrix
```

## TP-P1-5 Suggested Use

建议 TP-P1-5 不直接使用 `summary` 字符串做候选，而是使用：

- `businessDemandTerms[]`：作为 demand cluster / pain job 的候选词。
- `termEvidenceStats[]`：作为需求强度、证据量和解释字段。
- `purchaseBarriers[]`：作为 pain job 和 reverse/missing proof 的来源。
- `scenarioPreferences[]`：作为 scenario lane support。
- `audienceProfileSignals[]`：作为 audience lane support。

## Pre-flight Check Before TP-P1-5

```bash
jq '.demandConcentrations[0] | {summary,businessDemandTerms,filteredNoiseTerms,termEvidenceStats:(.termEvidenceStats[0:3])}' \
  projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/insight_findings.json
```

Expected:

- summary 不含 `流泪/黑脸/捂脸/泪奔/黄脸祈祷`
- `businessDemandTerms` 至少 3 个
- `filteredNoiseTerms` 非空
- `termEvidenceStats` 非空

## Optional Follow-up

`TP-P1-4a` 仍可作为后续增强任务，继续做：

- TF-IDF / IDF 排序
- 需求词分桶
- cross-channel term stats
- XHS persona distribution 深度消费
