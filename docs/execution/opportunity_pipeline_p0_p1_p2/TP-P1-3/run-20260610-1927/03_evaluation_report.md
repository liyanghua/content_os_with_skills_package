# 03 Evaluation Report

## Summary

本轮评估结论：`passed`。

TP-P1-3 的核心目标已经满足：optimizer 不再直接读取 persona artifact，`vectorOptimizerPersonaSideloadCount=0`。WIG EvidencePack 已新增 3 条 `socialPersonaEvidence`，normalized matrix 中 `personaFactCount=3`，且 `missingJoinKeyCount=0`。

## WIG EvidencePack Quality

```json
{
  "byType": {
    "commentEvidence": 242,
    "contentEvidence": 14,
    "engagementEvidence": 19,
    "enterpriseEvidence": 186,
    "shelfEvidence": 3279,
    "socialPersonaEvidence": 3
  },
  "personaIngest": {
    "segmentCount": 1,
    "evidenceBlockCount": 3,
    "sourceRef": "insight/social_persona_segments.json"
  }
}
```

## WIG Normalized Matrix Quality

```json
{
  "factRowCount": 3743,
  "missingJoinKeyCount": 0,
  "personaFactCount": 3,
  "directDemandFactCount": 242,
  "proxyOnlyFactCount": 3298,
  "reverseEvidenceCount": 140
}
```

## WIG Lane Matrix Persona Quality

```json
{
  "socialPersonaSegmentCount": 1,
  "personaEvidenceBlockCount": 3,
  "personaBackedAudienceLaneCount": 3,
  "personaBackedScenarioLaneCount": 4,
  "personaDataGapCount": 0
}
```

## Optimizer Output

```json
{
  "validated": 1,
  "duplicateVariants": 2,
  "candidate": 0,
  "visibleOpportunityCount": 1,
  "laneCandidateCount": 3,
  "proxyOnlyCandidateCount": 0,
  "validatedLaneCoverageRate": 0.3333,
  "duplicateByLaneOverlapRate": 0.6667
}
```

## Test Results

| Command | Expected | Actual | Status |
|---|---|---|---|
| `content-os/.venv/bin/python -m pytest tests/test_evidence_pack_mapping.py::test_build_pack_ingests_social_persona_segments_as_aggregate_evidence -q` before implementation | fail | `len(persona_blocks) == 0` | red confirmed |
| `content-os/.venv/bin/python -m pytest tests/test_normalized_fact_matrix.py::test_normalized_fact_matrix_groups_persona_ingested_by_evidence_pack -q` before implementation | fail | `personaFactCount == 0` | red confirmed |
| `content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py::test_optimizer_uses_evidence_pack_persona_blocks_for_audience_lanes -q` before implementation | fail | `socialPersonaSegmentCount == 0` | red confirmed |
| `content-os/.venv/bin/python -m pytest tests/test_evidence_pack_mapping.py tests/test_normalized_fact_matrix.py -q` | pass | `22 passed` | pass |
| `content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py -q` | pass | `8 passed` | pass |
| `rg '_load_persona\|social_persona_segments\.json' skills/core/opportunity-vector-optimizer \| wc -l` | `0` | `0` | pass |
| WIG EvidencePack build | pass | `evidenceBlockCount=3743`、`socialPersonaEvidence=3` | pass |
| WIG normalized matrix build | pass | `factRowCount=3743 missingJoinKeyCount=0` | pass |
| WIG optimizer build | pass | `validated=1 duplicateVariants=2` | pass |
| `content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py` | pass | `ok: 42 manifests validated` | pass |
| `content-os/.venv/bin/python skills/adapters/hermes_loader.py --check` | pass | `ok (check); drift=0` | pass |
| `content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check` | pass | `ok (check); drift=0` | pass |

## Acceptance

| Requirement | Status |
|---|---|
| persona segment 被摄入 EvidencePack | pass |
| EvidencePack 中存在 `audienceLaneSupport / scenarioPreference / contentExpressionPreference` 三类 block | pass |
| persona facts 不包含 `demandStrength` | pass |
| normalized matrix 识别 persona facts | pass |
| optimizer 不再直接读取 persona artifact | pass |
| WIG optimizer 输出不回退 | pass |
