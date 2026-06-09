# Shelf Subskill Split Policy

## Current Phase

Keep one runtime skill:

```text
shelf-market-intelligence
```

Use references and templates to describe the sub-dimensions before splitting them into independent skills.

## Future Subskills

Split only after real API fixtures are stable across at least two categories.

```text
shelf-competition-analysis
shelf-price-band-analysis
shelf-keyword-demand-analysis
shelf-own-product-fit
```

## Split Criteria

### shelf-competition-analysis

Split when:

```text
monthly_top_goods and weekly_top_goods both have stable raw fixtures
monthly_speed_goods and weekly_speed_goods can be compared by category/date
selling_point and goods_keywords clustering rules are reusable across categories
```

Boundary:

```text
prepare competitor facts and competitive structure
no final opportunity judgment
```

### shelf-price-band-analysis

Split when:

```text
price_band_summary is stable for multiple categories
price_band_goods can be queried for custom min/max price ranges
price band gaps can be represented without inventing demand
```

Boundary:

```text
prepare price-band structure and shelf coverage facts
no pricing recommendation as final business decision
```

### shelf-keyword-demand-analysis

Split when:

```text
keyword seeds can come from CategoryProfile or content collection outputs
keyword × price band queries produce usable goods lists
outputs can be marked as demand proxy, not verified demand
```

Boundary:

```text
prepare keyword shelf-demand proxy
final demand validation remains in demand-analysis
```

### shelf-own-product-fit

Split when:

```text
own_goods and own_goods_metrics_nd are stable
own shop/brand matching is reliable
own product metrics can be compared with competitor price bands and keywords
```

Boundary:

```text
prepare own-product fit facts and gaps
final shelf fit reasoning remains in shelf-fit-analysis after EvidencePack
```

## Required Contract for Every Future Subskill

Each subskill must output:

```text
snapshot json
candidate evidence json or candidate section
quality/gap report
sourceRef for every derived fact
```

Each subskill must avoid:

```text
OpportunityCard
OpportunityScore
GateDecision
final demand conclusion
uncited claim
hardcoded category logic
```

## Recommended Evolution

```text
Phase 1: shelf-market-intelligence only
Phase 2: add reusable scripts for shelf_evidence_candidates
Phase 3: split competition and price-band analysis
Phase 4: split keyword-demand proxy and own-product fit
Phase 5: connect all shelf evidence candidates into evidence-pack validation
```