# 02 Result Artifacts

## Summary

本轮新增 lineage helper、测试和 7 个 builder 的主 JSON lineage 写入。g1 真实产物已重建并含 upstream refs。

## Code Artifacts

| Path | Change type | Notes |
|---|---|---|
| `skills/shared/contracts/lineage.py` | create | shared lineage dataclass/helper |
| `tests/test_lineage_contract.py` | create/update | helper contract and 7-builder static coverage |
| `skills/core/evidence-pack/scripts/build_evidence_pack.py` | modify | EvidencePack lineage |
| `skills/core/social-persona-segments/scripts/build_social_persona_segments.py` | modify | persona lineage |
| `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | modify | optimizer artifacts lineage |
| `skills/core/opportunity-score-gate/scripts/build_score_gate_result.py` | modify | score gate lineage |
| `skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py` | modify | blueprint lineage |
| `skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py` | modify | action plan lineage |
| `skills/core/opportunity-reasoning-report/scripts/build_business_brief.py` | modify | business brief lineage |

## Data / Report Artifacts

| Path | Artifact type | Hash | Notes |
|---|---|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evidence/evidence_pack.json` | evidence pack | `1e8429966194339ddfa093c66548387c8da4173a64f0aff7494e6b3bacb79ec0` | upstream refs: 4 |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/social_persona_segments.json` | persona | `d1a8be6afb536968500c4c67a26a847ac4a043acb81b2b667532259e936dbcf9` | upstream refs: 2 |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_optimization_result.json` | optimizer result | `e7d77d1d4020d6ac0364824c6bfc2a5d75703ac7f3897fea3b839f1fb215128c` | upstream refs: 7 |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/score_gate_result.json` | score gate | `c3304ea84d72d7f51e837619b0a6a49fd52ca5fdb3d7310d696a101a0f2284ee` | upstream refs: 4 |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/blueprints/execution_blueprint.json` | blueprint | `d3b03465f1125d39e1e3bddcdc9cbaf6a2d5e0199e22f30bdef913f9c962cdaf` | upstream refs: 11 |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/opportunity_action_plan.json` | action plan | `29dc34b4e598e05c02495a265ee5acbfe6991f75f40ea24bd6292945bd9cff62` | upstream refs: 7 |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/business_brief.json` | business brief | `c64ab1467891800008465564dfa9ffe3111b63bc5e4481f2c2f2edcf433c20ae` | upstream refs: 14 |

## Key Output Snapshot

```text
evidence/evidence_pack.json upstream=4
insight/social_persona_segments.json upstream=2
insight/opportunity_optimization_result.json upstream=7
opportunity/score_gate_result.json upstream=4
blueprints/execution_blueprint.json upstream=11
opportunity/opportunity_action_plan.json upstream=7
opportunity/business_brief.json upstream=14
lineageBlockCoverageRate=1.0000
```

## Artifact Integrity Notes

大型 g1 JSON/HTML/MD 产物未复制到执行包；仅记录路径、hash 和关键摘要。
