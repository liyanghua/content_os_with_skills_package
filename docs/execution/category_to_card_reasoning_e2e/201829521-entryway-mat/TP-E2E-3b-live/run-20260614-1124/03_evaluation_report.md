# Evaluation Report

Status: `partial_pass`

## Collection

| Metric | Actual |
|---|---:|
| XHS content notes | 51 |
| XHS comments | 36 |
| XHS search failures | 0 |
| XHS comment failures | 0 |
| Content candidate count | 138 |
| Comment evidence candidates | 36 |

## Evidence And Findings

| Metric | Actual |
|---|---:|
| `evidenceBlockCount` | 1651 |
| `commentEvidence` | 36 |
| `contentEvidence` | 51 |
| `engagementEvidence` | 56 |
| `shelfEvidence` | 1508 |
| `directDemandFactCount` | 36 |
| `missingJoinKeyCount` | 0 |
| `purchaseBarriers` | 1 |
| `negativeExpressionFindings` | 1 |
| `keywordDemandSignals` | 5 |

## Opportunity

| Metric | Actual |
|---|---:|
| `opportunityCount` | 8 |
| `validatedOpportunityCount` | 1 |
| `candidateOpportunityCount` | 7 |
| `qualifiedOpportunityRate` | 0.125 |
| `distinctOpportunityRate` | 1.0 |
| `reverseEvidenceCoverageRate` | 1.0 |
| `proxyOnlyCandidateCount` | 7 |

Validated opportunity:

```text
lane_opportunity_purchase_entry
title: 购买入口需求：链接
optimizationScore: 0.3628
businessReadiness: validated
```

## Score Gate

| Metric | Actual |
|---|---|
| `scoreProfile.inputMode` | `optimizer_validated` |
| `rankedOpportunityCount` | 1 |
| `qualityEval.overallPass` | true |
| Top score band | low |
| Top base weighted score | 0.3628 |

Note: score gate currently uses `optimizer_validated` fallback because legacy `resolved_parameter_pack.json` is missing.

## Action Quality

| Metric | Actual |
|---|---:|
| `actionCandidateCount` | 3 |
| `visibleActionCardCount` | 3 |
| `actionReadyOpportunityRate` | 1.0 |
| `actionSpecificityRate` | 0.3333 |
| `targetObjectSpecificityRate` | 1.0 |
| `validationMetricCoverageRate` | 1.0 |
| `standaloneActionLeakageCount` | 0 |
| `actionEvidenceOverlapRate` | 0.6667 |

`action_quality_report.quality.overallPass=false` because `actionSpecificityRate < 0.70`。

## Business Brief

| Check | Result |
|---|---|
| `business_brief.html/md/json` generated | pass |
| Visible action cards | 3 |
| Old category term leakage | pass |
| `validate_business_brief.py` | fail |
| `run_eval_report.overallPass` | false |

Validator failure categories:

- Missing legacy refs: `reasoning_card_report`, `opportunity_action_plan`, `execution_blueprint`, `canvas_view`, `resolved_parameter_pack`。
- Category-specific validator still requires wig proof tasks such as `真人试戴前后对比` and `发缝/网底近景`。
- Opportunity detail/framework remains thin because direct P1/P2 brief rendering still depends on legacy reasoning card chains.

## Verification Commands

Passed:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_xhs_content_collection_tikhub.py \
  tests/test_opportunity_score_gate_contract.py \
  tests/test_business_brief_contract.py \
  tests/test_action_evaluation_skill_contract.py \
  tests/test_opportunity_l2_business_quality_eval.py \
  -q

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
```

Observed output:

```text
26 passed in 4.66s
ok: 43 manifests validated
ok (check); drift=0
ok (check); drift=0
```

Failed:

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Result: 36 issues, see `04_gap_to_target.md`.
