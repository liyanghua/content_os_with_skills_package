# 02 Result Artifacts

## Code Artifacts

| Path | Summary |
|---|---|
| `skills/core/evidence-pack/scripts/build_evidence_pack.py` | 新增 persona 摄入、candidate 生成、quality 统计和 lineage upstream |
| `skills/shared/contracts/evidence_pack.py` | `socialPersonaEvidence` 按 `semanticRole` 映射 signalRole |
| `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | optimizer 改为从 EvidencePack persona blocks 聚合 lane support |
| `skills/core/opportunity-vector-optimizer/SKILL.md` | 更新 persona 消费边界说明 |

## Test Artifacts

| Path | Summary |
|---|---|
| `tests/test_evidence_pack_mapping.py` | 新增 persona 入 EvidencePack 的 contract test |
| `tests/test_normalized_fact_matrix.py` | 新增 persona facts 进入 matrix 的 contract test |
| `tests/test_opportunity_vector_optimizer.py` | 更新 optimizer persona test 为 EvidencePack 输入 |

## Generated WIG Artifacts

| Path | Key result |
|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evidence/evidence_pack.json` | `socialPersonaEvidence=3` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evidence/evidence_quality_report.json` | `personaSegmentCount=1`、`personaEvidenceBlockCount=3` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/normalized_fact_matrix.json` | `factRowCount=3743`、`personaFactCount=3` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/lane_evidence_matrix.json` | `personaBackedAudienceLaneCount=3`、`personaBackedScenarioLaneCount=4` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/lane_opportunity_candidates.json` | lane candidates rebuilt from updated lane matrix |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_vector_matrix.json` | vectors rebuilt with EvidencePack persona support refs |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_optimization_result.json` | `validated=1`、`duplicateVariants=2` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evaluation/opportunity_quality_report.json` | quality report rebuilt |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evaluation/opportunity_quality_report.html` | HTML report rebuilt |

## Artifact Hashes

| Path | SHA256 |
|---|---|
| `skills/core/evidence-pack/scripts/build_evidence_pack.py` | `644ebd83107b61bfc43763945e6b08a94435cecee988a6af96bb8ed945921359` |
| `skills/shared/contracts/evidence_pack.py` | `55a0a4cd4e399c98302496c18c683e2e5ed1099e30dd88132ca043e75436df6f` |
| `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | `a9d014919b4f551b3adac280e9f6a46dd4aab92154b26803bdc46239cc37d012` |
| `skills/core/opportunity-vector-optimizer/SKILL.md` | `b9a8a26c24ae0e03d1743752ea24b78010db6220ffddaba14ff28ac2d67837ae` |
| `tests/test_evidence_pack_mapping.py` | `8b42376958a8568a85cbb47a33c7781fb96ae8cfd7b363438e1e43b1cfa2cc5b` |
| `tests/test_normalized_fact_matrix.py` | `a4cb87309e03baf11c68697ac351f03f8e9c29d5e2f6323af158b5ed26797b10` |
| `tests/test_opportunity_vector_optimizer.py` | `5158bd1671923d150c42f6218473a67f38cf95faaed325a16888911e00472fc9` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evidence/evidence_pack.json` | `af481952a3b901d135f73ce57212e590bd31005f8944b0879465ea8625f7efe5` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evidence/evidence_quality_report.json` | `14bca065728969ac05364ebde946b958b783846c976ae754f1a345e18a438f2c` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/normalized_fact_matrix.json` | `4ff9d4b1390ce8125de54306a2982dc809ca1ec9f8dc56ce8531518302b6b67e` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/lane_evidence_matrix.json` | `4091594ad26ec3e7ff5209fff8013d9473c2a87dfe31c57fb61c3136af6afef2` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/lane_opportunity_candidates.json` | `b66c8ce8d0ced2bd896529ebb3e611f2ce77eb08f360effecf81ce98e5f52736` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_vector_matrix.json` | `c562f6c6d96b092abcf090fd058edf877ccdf215693a2b7ab0050d91eb5defdd` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/opportunity_optimization_result.json` | `d9bc3e7beb6d81108c1304be9d83ba4d1379d1328220a1befa32a5ad70cf97e4` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evaluation/opportunity_quality_report.json` | `c67826f4e999f92427e07cc380490e9d4cd047f473a5442471baf9549014f227` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evaluation/opportunity_quality_report.html` | `96da1bedff0f37a13c5c7ee4b4e672402367eb49db771d320bdfcb7194a05668` |
