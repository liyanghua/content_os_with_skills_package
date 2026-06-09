# Framework Acceptance — EvidencePack Post-Layer Analysis

Use this when verifying the Content OS opportunity discovery framework is structurally complete before running any opportunity analysis. Protocol and asset checks only — no business conclusions.

## Acceptance Checks

### 1. Skill Count

Expected: **24 skills** across `core/` + `reasoning/` + `strategy/` + `sandbox/` + `memory/` + `industry-opportunity-brain`.

```text
core: collection-visualization, content-category-aggregation, data-collection,
      evidence-pack, insight-report, opportunity-card, opportunity-score-gate,
      shelf-market-intelligence
reasoning: demand-analysis, opportunity-translation, shelf-fit-analysis,
           trend-insight, visual-demand-probe
strategy: enterprise-data-fusion, enterprise-strategy-calibration,
          parameter-pack-management, strategy-auto-research
sandbox: opportunity-sandbox-generation, project-review-sandbox, sandbox-event-stream
memory: experiment-feedback, industry-memory, training-dataset-builder
root: industry-opportunity-brain
```

### 2. Shared Strategy Protocols

Must exist under `skills/shared/`:

| File | Role |
|------|------|
| `analysis_strategy.md` | Weight resolution + trace requirements |
| `parameter_pack.md` | Pack layers, fallbackPolicy, usage rules |
| `category_profile.md` | 4 taxonomy definitions + migration rules |
| `enterprise_strategy.md` | Calibration targets + Fit results + guardrails |
| `cross_industry_enterprise_onboarding.md` | Acceptance criteria for new industry/enterprise |

### 3. parameter-pack-management Runtime Artifacts

Template `resolved_parameter_pack.json` must contain:
- `resolvedDimensionWeights` (9 fields + riskGate)
- `resolvedFactWeights`
- `activeGates`
- `resolutionTrace`
- `fallbackFlags.{categoryStrategyFallback, enterpriseStrategyMissing, evidenceMappingFallback}`
- `missingStrategyInputs`

Template `analysis_strategy_trace.json` must contain:
- `strategyRefs.{baseIndustryPackRef, categoryPackRef, enterpriseStrategyRef}`
- `fallbackFlags`
- `appliedOverrides`
- `reasoningConsumers` = 4 reasoning skills
- `downstreamConsumers` = insight-report + opportunity-score-gate

### 4. Reasoning Skills — Field-Level Consumption

Each reasoning skill must declare `ResolvedParameterPack` in its `## Inputs` block and list specific consumed fields under `## Consumed Strategy Fields`:

| Skill | dimensionWeights | factWeights | activeGates |
|-------|-----------------|-------------|-------------|
| `demand-analysis` | — | explicitPain, purchaseIntent, commentRepetition, transactionEvidence, reviewProof | noDemandEvidence, visualOnlyClaim |
| `trend-insight` | trendStrength | contentHotspot, competitorPattern, priceBandMovement, lifecycleEvidence | weakDataQuality |
| `visual-demand-probe` | visualConsistency | visualPromise, beforeAfterProof, realPersonTryOn, closeUpDetailProof, proofAssetCapability | visualOnlyClaim, promiseProofGap |
| `shelf-fit-analysis` | shelfFit, ownProductFit | ownProductCoverage, priceBandCapability, reviewProof, proofAssetCapability | noShelfFit, noEnterpriseFit, promiseProofGap |

### 5. Raw Field Isolation (Dangerous Patterns)

Scan each reasoning skill SKILL.md for hardcoded industry or raw-data access:

```python
import re
dangerous_patterns = [
    r"刘海", r"假发", r"wig", r"bangs", r"hairpiece",  # hardcoded category
    r"raw_field", r"raw_data\.", r"\.raw\b",           # raw field access
    r"jsonl", r"MediaCrawler", r"crawler",              # platform-specific
    r"categoryName\s*[=:>]",                            # hardcoded category binding
    r"hard.?coded", r"hardcode",                        # explicit hardcoding
]
# All 4 reasoning skills should return zero matches.
```

### 6. insight-report — Summarization Boundary

Must have a `## Consumption Boundary` section declaring:
- Only summarizes `DemandSignal[]` + `TrendSignal[]` + `VisualDemandHypothesis[]` + `ShelfFitReport`
- "不要绕过 [reasoning skill] 直接判断 [domain]" for each of the 4 reasoning skills
- Does not produce final opportunity cards, rankings, or gate decisions
- Declares `ResolvedParameterPack` and optionally `AnalysisStrategyTrace` as inputs

### 7. opportunity-score-gate — Strategy Field Consumption

Must declare consumption of:
- `resolvedDimensionWeights.{all 9 scoring dimensions}` (used for weightedScore)
- `activeGates` (used for gateDecisions)
- `ResolvedParameterPack` (declared in Inputs + Guardrails)

Gate rules must include: high numeric score cannot bypass blocking gate.

### 8. New Industry / Enterprise Onboarding

**New industry** replaces only:
```text
IndustryDefaultParameterPack (optional)
CategoryProfile
CategoryBestParameterPack
EvidenceMapping
```
EvidenceMapping lives in `core/evidence-pack/scripts/build_evidence_pack.py` via `USABLE_FOR` dict and `core/evidence-pack/references/content_evidence_mapping.md`.

**New enterprise** replaces only:
```text
EnterpriseEvidencePack (from enterprise-data-fusion)
EnterpriseOpportunityStrategy (from enterprise-strategy-calibration)
```

Stable chain (DO NOT modify on onboarding):
```text
evidence-pack → demand-analysis → trend-insight → visual-demand-probe
→ shelf-fit-analysis → insight-report → opportunity-translation
→ opportunity-card → opportunity-score-gate
```

### 9. Fallback Mechanisms

**Missing CategoryBestParameterPack:**
```text
parameter-pack-management sets fallbackFlags.categoryStrategyFallback = true
→ resolutionTrace records "carried through industry default unchanged"
→ ResolvedParameterPack uses IndustryDefaultParameterPack.dimensionWeights
→ AnalysisStrategyTrace.fallbackFlags propagates to downstream consumers
```

**Missing EnterpriseOpportunityStrategy:**
```text
parameter-pack-management sets fallbackFlags.enterpriseStrategyMissing = true
→ missingStrategyInputs += ["EnterpriseOpportunityStrategy"]
→ shelf-fit-analysis: enterprise fit = "unknown" (not "fit")
→ score-gate: noEnterpriseFit gate can trigger → decision downgrades to evaluate/observe
→ never outputs "企业可承接"
```

## Verification Procedure

1. Count SKILL.md files under `skills/` root → expect 24.
2. `os.path.isfile` check for all 5 shared protocol files.
3. Grep each reasoning skill for `ResolvedParameterPack` count ≥ 2 + field-level terms.
4. Run dangerous pattern regex on all 4 reasoning skill SKILL.md files → expect 0 matches.
5. Read insight-report, confirm Consumption Boundary section exists with 4 "不要绕过" declarations.
6. Read opportunity-score-gate, confirm `resolvedDimensionWeights` and `activeGates` in Consumed Strategy Fields.
7. Read `cross_industry_enterprise_onboarding.md` Acceptance Criteria section — all 7 criteria must be declarable from the asset chain above.
