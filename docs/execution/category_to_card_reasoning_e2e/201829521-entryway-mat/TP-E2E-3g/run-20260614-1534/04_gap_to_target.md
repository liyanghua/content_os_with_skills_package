# Gap To Target

## Gap 1: Formal opportunity still hidden

Current:

```text
opportunityId: lane_opportunity_purchase_entry
score: 36
visible threshold: 70
visibleInBusinessBrief: false
hiddenReason: score_below_threshold
```

Why:

- P1 generated one validated optimizer opportunity.
- Score gate maps `optimizationScore=0.3628` to 36.
- The business brief policy hides opportunities below 70.

Impact:

- `business_brief.html` still shows no formal opportunity card.
- This is not a validator failure after TP-E2E-3g.
- This is a scoring/calibration/rendering policy issue for TP-E2E-3h or a scoring follow-up.

## Gap 2: P1/P2 artifacts are present but brief formal rendering is still thin

Current:

- `opportunity_optimization_result.json` contains lane summary and action intents.
- `action_quality_report.json` contains action readiness.
- `business_brief.html` renders action cards but no visible formal opportunity because of score threshold.

Impact:

- Business reviewer cannot see why the low-score candidate exists unless reading JSON.
- Needs a candidate/low-score explanation panel or direct P1/P2 formal rendering decision.

## Gap 3: Action specificity is below target

Current:

```text
actionSpecificityRate: 0.3333
actionEvidenceOverlapRate: 0.6667
```

Impact:

- Action cards are executable but still reuse too much opportunity-level evidence.
- This matches the previously defined TP-E2E-3i.

## Gap 4: Freshness report fails

Current:

```text
inputFreshnessPass: false
staleArtifactCount: 11
overallPass: false
```

Causes include:

- `evaluation/opportunity_quality_report.json` stale against `opportunity/score_gate_result.json`
- `insight/lane_evidence_matrix.json` stale against `opportunity/score_gate_result.json`
- `insight/lane_opportunity_candidates.json` stale against `opportunity/score_gate_result.json`
- `insight/opportunity_optimization_result.json` stale against `opportunity/score_gate_result.json`
- `insight/opportunity_vector_matrix.json` stale against `opportunity/score_gate_result.json`
- `strategy/category_profile.json` missing lineage

Impact:

- The E2E run should not be promoted as a clean baseline yet.
- A full rebuild/freshness reconciliation task is needed after TP-E2E-3h/3i or before formal baseline promotion.

