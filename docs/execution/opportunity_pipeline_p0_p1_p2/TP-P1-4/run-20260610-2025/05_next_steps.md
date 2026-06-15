# 05 Next Steps

## Recommended Next Step

进入 `TP-P1-5：lane-first opportunity discovery + identityKey`。

TP-P1-5 的重点不是再生成 findings，而是消费本轮新增的：

```text
insight/normalized_fact_matrix.json
insight/insight_findings.json
insight/lane_evidence_matrix.json
strategy/lane_taxonomy_resolved.json
```

用它们生成 lane-first opportunity candidates，并定义稳定的 `opportunityIdentityKey`。

## TP-P1-5 Entry Checks

进入 TP-P1-5 前建议确认：

```bash
jq '{purchaseBarriers:(.purchaseBarriers|length), keywordDemandSignals:(.keywordDemandSignals|length), quality:.quality}' \
  projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/insight_findings.json

jq '.lineage.upstream' \
  projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/insight_findings.json
```

预期：

- `purchaseBarriers = 6`
- `keywordDemandSignals = 5`
- upstream 指向 `insight/normalized_fact_matrix.json`

## Suggested TP-P1-5 Test First

先写 failing tests：

- 同一 `demandCluster` 但 audience/scenario/style 无差异时合并为 duplicate。
- 不同 `scenario/persona` 且有 direct/context 支撑时生成 distinct opportunity。
- proxy-only finding 不能进入 validated opportunity。
- `opportunityIdentityKey` 包含：

```text
demandCluster + audienceLane + scenarioLane + hairTypeLane + craftLane + styleLane + shelfGap + ownCoverage
```

## Do Not Do Yet

- 不提前接 business brief。
- 不生成完整 action card。
- 不让 `insight_findings` 直接改 score gate。
- 不删除 legacy candidate card fallback。

## Review Request

请先审核本轮 TP-P1-4 的执行包和 `insight_findings.json` 结构。审核通过后再进入 TP-P1-5。
