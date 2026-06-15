# Evaluation Report

## Tests

Focused test:

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_business_brief_contract.py -k "low_score_candidate_and_score_explanation" -q
```

Result:

```text
1 passed, 7 deselected
```

Full business brief contract:

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_business_brief_contract.py -q
```

Result:

```text
8 passed
```

Real entryway validator:

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Result:

```text
OK business brief contract valid
```

## Run Eval

`projects/entryway-mat/opportunity_tasks/e2e_201829521/eval/run_eval_report.json`

```text
overallPass: false
inputFreshnessPass: false
staleArtifactCount: 11
L2.opportunityQuality.validatedOpportunityCount: 1
L2.opportunityQuality.candidateOpportunityCount: 7
L2.opportunityQuality.qualifiedOpportunityRate: 0.125
L2.opportunityQuality.distinctOpportunityRate: 1.0
L2.briefQuality.available: true
L2.briefQuality.hasConclusionCard: true
L2.briefQuality.actionCardCount: 3
L2.actionExecutability.actionReadyOpportunityRate: 1.0
L2.actionExecutability.actionSpecificityRate: 0.3333
L2.actionExecutability.actionEvidenceOverlapRate: 0.6667
```

## Acceptance Result

Status: `partial_pass`

Passed:

- Low-score candidate is visible in business brief.
- The candidate explains why score is 36.
- The brief uses score gate and optimizer trace without changing score.
- No old category term leakage.
- Validator and tests pass.

Still not passed:

- Formal visible opportunity count remains 0 because `36 < 70`.
- Full run `overallPass=false` due freshness and L0 coverage.
- Action specificity remains below target.

