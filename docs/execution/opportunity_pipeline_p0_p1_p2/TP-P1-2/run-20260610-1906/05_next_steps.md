# 05 Next Steps

## Recommendation

Stop here for review, as requested.

## If Accepted

Proceed according to the roadmap:

- `TP-P1-3`: persona ingestion into EvidencePack, or
- `TP-P1-4`: `insight_findings.json`, if persona ingestion is intentionally deferred.

Given current gaps, the stronger next step is `TP-P1-3`, because WIG matrix currently has:

```text
personaFactCount = 0
audienceFacts = 0
scenarioFacts = 0
```

## If Not Accepted

Recommended corrections:

1. Adjust fact group mapping in `build_normalized_fact_matrix.py`.
2. Rebuild WIG matrix.
3. Re-run `tests/test_normalized_fact_matrix.py`.

## Manual Review Pointers

Start from:

- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/normalized_fact_matrix.json`
- `quality`
- `factGroups`
- first 3 `factRows`
- `lineage.upstream`
