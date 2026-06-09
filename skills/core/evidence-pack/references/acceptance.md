# Evidence Pack Acceptance Verification

## When to Run Framework Acceptance (Not Build Acceptance)

Framework acceptance is a **structural readiness check** — it verifies whether an EvidencePack can feed the full analysis pipeline (strategy resolution → 4 reasoning skills → scoring) without actually running the pipeline. Use it before generating real business outputs.

Trigger: user asks to "verify framework acceptance", "validate the pack can support reasoning", or "acceptance check before analysis".

## 10-Checkpoint Verification Methodology

### Checkpoint 1: CategoryRef Presence
- Check top-level: `categoryProfile` (not `categoryRef`) at pack root
- Check per-block: every block must have internal `categoryRef { categoryId, categoryName }`

### Checkpoint 2: Traceability Fields
- Every block must have `sourceRef` (singular) or `sourceRefs` (plural)
- Every block must have `categoryRef`
- Acceptable: `sourceRef` with `collectionTaskId` + `rawPath` + `rawLine`

### Checkpoint 3: Evidence Dimension Coverage
Map all blocks' `usableFor` values against the required strategy dimensions:
```
demandStrength, trendStrength, contentPotential, shelfFit,
ownProductFit, visualConsistency, riskGate
```
- Any dimension with 0 blocks = blocking gap for its consuming reasoning skill
- Speed/velocity evidence with MoM/YoY data should be tagged for `trendStrength`, not just `shelfFit`
- Report dimension counts as a coverage matrix

### Checkpoint 4: ResolvedParameterPack Input Readiness
Verify that the 4 layers can be assembled:
- `IndustryDefaultParameterPack` — from protocol definition
- `CategoryProfile` — from pack's `categoryProfile`
- `CategoryBestParameterPack` — from protocol example or instantiated file
- `EnterpriseOpportunityStrategy` — may be absent (triggers fallback, not blocker)
- Check `categoryProfile` has `industryId` for explicit industry pack association

### Checkpoint 5: AnalysisStrategyTrace Input Readiness
Verify all trace fields can be populated:
- `strategyRefs`, `fallbackFlags`, `appliedOverrides`, `activeGates`, `missingStrategyInputs`, `reasoningConsumers`, `downstreamConsumers`
- Missing enterprise strategy → `enterpriseStrategyMissing=true` in fallbackFlags and `["EnterpriseOpportunityStrategy"]` in missingStrategyInputs

### Checkpoint 6: Reasoning Output Template Compatibility
All 4 reasoning templates must have:
- `strategyRef` (with resolvedPackId, categoryProfileRef, enterpriseStrategyRef)
- `appliedFactWeights` (object)
- `activeGates` (array)

Templates: `demand_signals.json`, `trend_signals.json`, `visual_hypotheses.json`, `shelf_fit_report.json`

### Checkpoint 7: Engagement → Demand Isolation
Triple-layer verification:
1. **Evidence classification**: `engagementEvidence.usableFor` must NOT contain `demandStrength`
2. **Limitations text**: must explicitly say engagement is not demand
3. **ParameterPack policy**: CategoryBest should cap `contentEngagement` without comment support and list it in `doNotOverweight`

### Checkpoint 8: Visual Promise → Verified Demand Isolation
Triple-layer verification:
1. **Evidence classification**: `contentEvidence.usableFor` must NOT contain `demandStrength`
2. **Template structure**: `visual_hypotheses.json` uses `status: unverified|partially_supported|validated_by_demand_evidence`
3. **Gate**: `promiseProofGap` in active gates

### Checkpoint 9: Shelf Fit → Demand Strength Isolation
Triple-layer verification:
1. **Evidence classification**: `shelfEvidence.usableFor` must NOT contain `demandStrength`
2. **Template fields**: `shelf_fit_report.json` separates `competitorShelfFit`, `ownShelfFit`, `priceBandFit`, `skuFit`
3. **Gate**: `noShelfFit` and `noDemandEvidence` are independent gates

### Checkpoint 10: Gap Report
Produce a structured gap list:
- 🔴 Blocking gaps (must fix before full pipeline runs)
- 🟡 Suggested improvements (non-blocking)
- 🟢 Confirmed-pass dimensions

## Triple-Isolation Verification Pattern

For isolation checks (checkpoints 7–9), always verify across THREE layers:

```
Layer 1: Evidence classification (usableFor values)
Layer 2: Limitations text (explicit prose constraints)
Layer 3: ParameterPack strategy (factWeight caps, doNotOverweight lists, gate rules)
```

A dimension isolation is only confirmed safe when ALL three layers agree. If any layer is missing, flag as a medium-severity gap even if the other two are present.

## Report Output Format

Write the acceptance report to:
```
evidence/reports/evidence_pack_acceptance_report_{categoryId}.md
```

Report structure:
1. Summary table (pass/fail/conditional for each checkpoint)
2. Evidence distribution table (by type × subType × usableFor)
3. Dimension coverage matrix
4. Isolation verification matrix (for checkpoints 7–9)
5. Gap list with severity + fix recommendation
6. Decision recommendation (proceed now, fix-then-proceed, or degrade-and-proceed)
