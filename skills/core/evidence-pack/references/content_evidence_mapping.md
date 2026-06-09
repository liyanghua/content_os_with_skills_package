# Content Evidence Mapping

## Input

```text
category/content_evidence_candidates.json
```

## Mapping

| Candidate evidenceType | EvidenceBlock type | usableFor |
| --- | --- | --- |
| `contentEvidence` | `contentEvidence` | `contentPotential`, `visualConsistency` |
| `engagementEvidence` | `engagementEvidence` | `contentPotential` |
| `commentEvidence` | `commentEvidence` | `demandStrength` |

## Rules

- Keep candidate facts as facts.
- Preserve `categoryRef` and `sourceRef`.
- Comment evidence is raw user expression, not final demand judgment.
- Engagement evidence cannot verify demand alone.
- `contentEvidence` and `engagementEvidence` must not receive `demandStrength` unless they have first been converted into explicit `commentEvidence` with traceable user demand text.
- Shelf-side `keyword_price_demand_proxy` may add `trendStrength` because it carries price-band movement signals, but it remains proxy evidence and must not become `demandStrength`.
