# Shelf Candidate Normalization

## Input

```text
shelf/shelf_evidence_candidates.json
```

## Mapping

Shelf candidates already contain `evidenceType`, `subType`, `facts`, `sourceRef`, `confidence`, and `limitations`.

`evidence-pack` preserves those fields and adds:

```text
evidenceId
source
categoryRef
usableFor
```

## Default usableFor

```text
shelfEvidence -> shelfFit
productEvidence -> shelfFit
engagementEvidence -> contentPotential
enterpriseEvidence -> ownProductFit
riskEvidence -> riskGate
```

Subtype and fact-level extensions:

```text
monthly_speed_goods -> shelfFit + trendStrength
weekly_speed_goods -> shelfFit + trendStrength
facts.salesRevenueMoM / facts.salesRevenueYoY present -> add trendStrength
keyword_price_demand_proxy -> contentPotential + trendStrength
```

## Rules

- Do not convert shelf revenue or rank into demand judgment.
- Preserve sourceRef endpoint, rawPath, recordIndex, requestParams, categoryId, and period.
- Keep keyword price demand as proxy evidence only.
- `keyword_price_demand_proxy`, speed goods, shelf revenue, rank, and price-band facts must not add `demandStrength`.
