# Result Artifacts

Status: `partial_pass`

## Changed Code

- `skills/core/data-collection/scripts/reconcile_xhs_manifests.py`
- `skills/core/data-collection/skill_manifest.json`
- `skills/core/social-persona-segments/scripts/build_social_persona_segments.py`
- `tests/test_data_collection_optional_runtime_contract.py`
- `tests/test_social_persona_segments.py`
- `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md`

## Generated Artifacts

| Artifact | Generated At | SHA-256 |
|---|---|---|
| `collection/raw_data_manifest.json` | `2026-06-14 13:35:05` | `63485a6a48ac5fad51a87b717dd68944108e1dc61c88e58cc3b4d214e5169b85` |
| `insight/social_persona_segments.json` | `2026-06-14 13:38:29` | `89ade7fd8cc0d76661866ffd54e3f63d4c82b435dc34d0c239c39a95a410d984` |
| `evidence/evidence_pack.json` | `2026-06-14 13:39:07` | `98788ff45f651ae7d92288a9d4c952062ca0283ecb2adaa828906c44cfe81910` |
| `insight/normalized_fact_matrix.json` | `2026-06-14 13:39:18` | `576cd0b7ccb83d3608b125707c9bebc6c8ba89a61812d27ecf048db18b70259c` |
| `insight/insight_findings.json` | `2026-06-14 13:40:15` | `b0da4c71bbfd803abd148a0c4ab7e2223e990223b5740fc5d9b205cd2fd0178f` |
| `insight/opportunity_optimization_result.json` | `2026-06-14 13:40:15` | `50c90540ce999f60666d7d6e08129cbdcedae4192175de8a0a68606f8aad9c2b` |
| `opportunity/action_quality_report.json` | `2026-06-14 13:40:48` | `c956925c4f0e33cba7aa7b138f048d929868a6e7843a7111ce58db061a230908` |
| `opportunity/business_brief.json` | `2026-06-14 13:41:04` | `0e9f3feaaf2f1023c1e1ad0b9c9326e533c61fbc835fccbb3d492634dce71b2a` |
| `eval/run_eval_report.json` | `2026-06-14 13:42:24` | `c2160659ac6bed348fac7e14f7b29893e303cea52ab85d2710ca35885e91711f` |

## Raw Manifest Summary

```json
{
  "overallStatus": "completed",
  "quality": {
    "sourceCount": 2,
    "contentCommentSourcePresent": true,
    "personaSourcePresent": true,
    "contentCommentPersonaUnified": true
  },
  "sourceIds": ["xhs_content_tikhub", "xhs_persona_tikhub"]
}
```

## Persona Summary

```json
{
  "segmentCount": 1,
  "sampleUserCount": 62,
  "sampledHistoryNoteCount": 396,
  "filteredMerchantCount": 13,
  "filteredOutOfWindowCount": 530,
  "filteredLowRelevanceCount": 1179
}
```

## P1/P2 Summary

```json
{
  "evidenceBlockCount": 1654,
  "socialPersonaEvidenceCount": 3,
  "demandFacts": 36,
  "audienceFacts": 3,
  "scenarioFacts": 1,
  "validatedOpportunities": 1,
  "candidateOpportunities": 7,
  "actionCandidateCount": 3,
  "actionReadyOpportunityRate": 1.0
}
```
