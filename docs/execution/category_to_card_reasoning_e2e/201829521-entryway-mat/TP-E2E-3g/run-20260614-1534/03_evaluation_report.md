# Evaluation Report

## Test Results

### New focused tests

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_business_brief_contract.py -k "category_low_score_hidden or old_category_term_leakage" -q
```

Result:

```text
2 passed, 5 deselected
```

### Business brief contract tests

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_business_brief_contract.py -q
```

Result:

```text
7 passed
```

### Real entryway business brief validation

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Result:

```text
OK business brief contract valid: projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.json
```

## L2 / Run Eval Snapshot

`projects/entryway-mat/opportunity_tasks/e2e_201829521/eval/run_eval_report.json`

```text
overallPass: false
inputFreshnessPass: false
staleArtifactCount: 11
L1.schemaConformanceRate: 1.0
L2.opportunityQuality.validatedOpportunityCount: 1
L2.opportunityQuality.candidateOpportunityCount: 7
L2.opportunityQuality.qualifiedOpportunityRate: 0.125
L2.opportunityQuality.distinctOpportunityRate: 1.0
L2.opportunityQuality.reverseEvidenceCoverageRate: 1.0
L2.actionExecutability.actionReadyOpportunityRate: 1.0
L2.actionExecutability.actionSpecificityRate: 0.3333
L2.actionExecutability.actionEvidenceOverlapRate: 0.6667
```

## Opportunity Chain Diagnosis

| Layer | Current State | Interpretation |
|---|---|---|
| Raw manifest | content/comment/persona sources are present | raw collection is not the immediate blocker |
| EvidencePack | 1654 evidence blocks | fact boundary is populated |
| Normalized fact matrix | 36 demand facts, 3 audience facts, 1 scenario fact, 1508 shelf facts | facts are entering the calculable layer |
| Insight findings | 24 findings, including demand, scenario, audience, barriers, negative expressions, keyword and shelf findings | findings are present |
| Optimizer | 1 validated opportunity + 7 candidates | P1 opportunity generation is not empty |
| Score gate | 1 low-band ranked opportunity, score 0.3628 | visible business score is low |
| Business brief | score 36, hidden below threshold 70 | formal opportunity section is empty by policy |
| Action quality | 3 action-ready cards, specificity 0.3333 | actions exist but need specificity tightening |

## Acceptance Result

Status: `partial_pass`

Passed:

- Category-aware validator works for entryway-mat.
- Old category term leakage is blocking.
- Business brief regenerated without wig proof leakage.
- Validator now distinguishes low-score hidden candidates from missing opportunities.

Not passed:

- The final visible `business_brief.html` still has no formal opportunity card because the only opportunity is score 36 and below the 70 visible threshold.
- `overallPass=false` remains due freshness/stale artifacts and broader L0 coverage issues.
- Action specificity remains below target.

