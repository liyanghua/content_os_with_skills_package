# Gap To Target

## Gap 1: Candidate is readable, but not a formal opportunity

Current:

```text
score: 36
visibleThreshold: 70
validatedOpportunities in brief: 0
candidateOpportunities in brief: 1
```

Interpretation:

- TP-E2E-3h fixed readability and explanation.
- It intentionally did not change the formal opportunity threshold.
- The current opportunity remains a proof-needed candidate.

## Gap 2: Score quality issue remains

The score is 36 because the score gate uses `baseWeightedScore=0.3628`. The business explanation now exposes:

- demand strength: 36
- trend: 67
- content potential: 72
- shelf fit: 60
- competition gap: 58
- visual consistency: 60
- data quality: 70
- execution feasibility: 74

Main blockers:

- target category keyword endpoint empty; trend uses proxy
- missing demand signal
- missing trend signal
- missing visual proof
- missing shelf fit proof

## Gap 3: Freshness still fails

Current:

```text
inputFreshnessPass: false
staleArtifactCount: 11
```

TP-E2E-3h allows optimizer context rendering when score gate points to optimizer, but it does not clean freshness. That must remain visible as an eval gap.

## Gap 4: Action cards still need tightening

Current:

```text
actionSpecificityRate: 0.3333
actionEvidenceOverlapRate: 0.6667
```

This remains TP-E2E-3i.

