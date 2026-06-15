# 02 Result Artifacts

## Code Artifacts

| Artifact | SHA-256 | Notes |
|---|---|---|
| `skills/shared/contracts/evidence_pack.py` | `ceab3416d81952ab87e6b6eb8af45e7bbaba4bde0619a9fb2a23a8c1b8628ca3` | new EvidencePack 2.0 contract and mapper |
| `skills/shared/contracts/__init__.py` | `f2fad3dfddbeac84cbd20e43db5bf388270d75e070a6ee6de798d5c9ea5b3674` | registers `evidence_pack` contract |
| `skills/core/evidence-pack/scripts/build_evidence_pack.py` | `62f26c54c471f2701d62e1315ed5550dbd8546f2399c5c130be98cffb8227866` | adds semantic fields and semantic coverage |
| `tests/test_evidence_pack_mapping.py` | `334382112c17a051d729bd455643eb5ac9b4ee75a36e48993f05a32047df5a9c` | adds TP-P1-1 contract tests |

## Generated WIG Artifacts

| Artifact | SHA-256 | Notes |
|---|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evidence/evidence_pack.json` | `c0c9772c0d7d0a3c6d4f44a0d54b4c9a96b8fcb1b349208e8fc89fb6dab80c8a` | rebuilt with 3740 semantic blocks |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evidence/evidence_quality_report.json` | `5e30f77371481cb1a45df3d55ba46984442b06ac0fdd987cef123b6532515fc3` | includes matching `semanticCoverage` |

## Sample Semantic Block

Example comment evidence:

```json
{
  "entityType": "comment",
  "factType": "text",
  "signalRole": "verifiedDemand",
  "proofPower": "direct",
  "joinKeys": {
    "contentId": "7579211336841138542",
    "commentId": "7579234446751433509",
    "categoryId": "50023285",
    "channel": "dy"
  }
}
```

Example keyword evidence:

```json
{
  "entityType": "keyword",
  "factType": "metric",
  "signalRole": "trendProxy",
  "proofPower": "proxy"
}
```

Example own product performance evidence:

```json
{
  "entityType": "metric",
  "factType": "metric",
  "signalRole": "reverseEvidence",
  "proofPower": "reverse"
}
```
