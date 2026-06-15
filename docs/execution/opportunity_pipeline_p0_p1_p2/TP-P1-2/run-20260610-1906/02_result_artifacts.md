# 02 Result Artifacts

## Code Artifacts

| Artifact | SHA-256 | Notes |
|---|---|---|
| `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py` | `a563b6931e878b1ed589a534d4d8bbcc4d63efdb51774d1341ddf217414a4c75` | new matrix builder |
| `skills/core/evidence-pack/SKILL.md` | `1aa243449641334e7060a6ae909ad094e6bced3cb6a38403f27a413a6ea2ec1a` | documents matrix build command and guardrails |
| `tests/test_normalized_fact_matrix.py` | `91b72b482aff69e9b68241ae8e17d07adc1ce6ee558b27ec2e1dcb45d4e46f46` | new contract tests |

## Generated WIG Artifact

| Artifact | SHA-256 | Notes |
|---|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/normalized_fact_matrix.json` | `ba2299cd933bcc2dd9a519db77341004379e9807ab4b4172484c1e91636c1938` | 3740 fact rows, `missingJoinKeyCount=0` |

## Matrix Shape

Top-level fields:

```text
schemaVersion
taskId
skillName
createdAt
inputRefs
categoryProfile
factRows
factGroups
entityIndex
laneTermIndex
proofPowerSummary
signalRoleSummary
quality
lineage
```

## WIG Group Counts

```json
{
  "demandFacts": 242,
  "audienceFacts": 0,
  "scenarioFacts": 0,
  "keywordProxyFacts": 5,
  "shelfFacts": 3279,
  "competitorFacts": 3279,
  "ownCoverageFacts": 46,
  "reverseEvidenceFacts": 140,
  "dataGapFacts": 0
}
```

## Lineage

```text
lineage.upstream[0].path = evidence/evidence_pack.json
```
