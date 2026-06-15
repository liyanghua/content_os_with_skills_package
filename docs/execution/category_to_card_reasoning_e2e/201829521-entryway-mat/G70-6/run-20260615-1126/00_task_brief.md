# G70-6 Task Brief

## Task

G70-6: L2 Adapter and Freshness Reconciliation

## Goal

让共享 L2 eval 能识别入户地垫 E2E `business_brief.json` 和 P2 `action_quality_report.json`，并让 `run_eval_report` 在当前链路下准确反映 freshness、L0、L1、L2 结果。

## Inputs

- `opportunity/business_brief.json`
- `opportunity/action_quality_report.json`
- `opportunity/opportunity_standard_gate.json`
- `evidence/evidence_pack.json`
- `insight/social_persona_segments_clean.json`
- `insight/opportunity_optimization_result.json`

## Target Metrics

- `eval/run_eval_report.json.overallPass == true`
- `inputFreshnessPass == true`
- `staleArtifactCount == 0`
- `L2.briefQuality.actionCardCount >= 3`
- `L2.briefQuality.allActionsHaveStatus == 1.0`
- `L2.actionExecutability.actionSpecificityRate == 1.0`
- `L2.actionExecutability.actionEvidenceOverlapRate == 0.0`

## Scope

本轮只改 eval adapter 和 freshness 分类，不改机会生成、动作生成、业务简报渲染逻辑。

