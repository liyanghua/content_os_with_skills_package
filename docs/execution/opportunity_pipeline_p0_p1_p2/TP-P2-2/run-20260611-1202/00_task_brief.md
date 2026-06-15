# TP-P2-2 Task Brief

## Task

`TP-P2-2：action_candidate_matrix 产物`

## Goal

实现 `action-evaluation` 的第一段计算：把 P1 机会内生的 `verifiableActionCandidates[]` 转成可被 P2 评估的 `opportunity/action_candidate_matrix.json`。

本轮只生成动作候选矩阵，不计算最终 `readiness`，最终动作质量报告留给 TP-P2-3。

## Roadmap Reference

`docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P2-2`

## Inputs

- `insight/opportunity_optimization_result.json`
- `evidence/evidence_pack.json`
- `insight/normalized_fact_matrix.json`
- `opportunity/score_gate_result.json`

## Outputs

- `opportunity/action_candidate_matrix.json`
- `opportunity/action_evaluation_status.json`

## Required Fields

每个 action candidate 至少包含：

- `actionId`
- `opportunityId`
- `actionType`
- `targetObjects`
- `benchmarkObjects`
- `actionEvidenceBundle`
- `dataRequirements`
- `analysisNeeded`
- `executionBoundary`
- `validationMetric`
- `exitCriteria`
- `readinessSeed`

`actionEvidenceBundle` 至少包含：

- `opportunityEvidenceRefs`
- `actionSpecificEvidenceRefs`
- `targetObjectRefs`
- `benchmarkObjectRefs`
- `reverseEvidenceRefs`
- `missingProofTasks`

## Target Metric

| Metric | Target |
|---|---:|
| `actionEvidenceBundleCompleteRate` | `>= 0.90` |

计算口径：

```bash
jq '[.actions[].actionEvidenceBundle | (.opportunityEvidenceRefs|length>0) and (.actionSpecificEvidenceRefs|length>0)] | (map(select(.))|length) / length' opportunity/action_candidate_matrix.json
```

## Scope Boundary

- TP-P2-2 只负责动作候选、对象、证据束、补数项和验证意图绑定。
- TP-P2-2 不生成最终 `readiness`。
- TP-P2-2 不生成 `action_quality_report.json/md`。
- TP-P2-2 不改业务简报展示。
