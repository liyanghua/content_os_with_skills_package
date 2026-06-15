# Evaluation Report

Status: `partial_pass`

## Tests

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_data_collection_optional_runtime_contract.py \
  tests/test_xhs_content_collection_tikhub.py \
  tests/test_social_persona_segments.py \
  tests/test_action_evaluation_skill_contract.py \
  tests/test_tp_p2_5_business_brief_action_readiness.py \
  -q

Result: 28 passed
```

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
Result: ok: 43 manifests validated

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
Result: ok (check); drift=0

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
Result: ok (check); drift=0
```

## Manifest Acceptance

| Metric | Actual | Status |
|---|---:|---|
| `contentCommentSourcePresent` | `true` | pass |
| `personaSourcePresent` | `true` | pass |
| `contentCommentPersonaUnified` | `true` | pass |
| `rawManifestValidationPass` | `true` | pass |
| `recordCountCorrections` | `1` | pass |

## Persona And Fact Layer

| Metric | Actual | Status |
|---|---:|---|
| `socialPersonaSegmentCount` | `1` | pass |
| `sampleUserCount` | `62` | pass |
| `sampledHistoryNoteCount` | `396` | pass |
| `filteredMerchantCount` | `13` | pass |
| `socialPersonaEvidenceCount` | `3` | pass |
| `audienceFactsCount` | `3` | pass |
| `scenarioFactsCount` | `1` | pass |
| `directDemandFactCount` | `36` | pass |
| `personaEvidenceDemandStrengthLeakageCount` | `0` | pass |

## Opportunity And Action Layer

| Metric | Actual | Status |
|---|---:|---|
| `validatedOpportunityCount` | `1` | pass |
| `candidateOpportunityCount` | `7` | pass |
| `qualifiedOpportunityRate` | `0.125` | partial |
| `distinctOpportunityRate` | `1.0` | pass |
| `actionCandidateCount` | `3` | pass |
| `actionReadyOpportunityRate` | `1.0` | pass |
| `actionSpecificityRate` | `0.3333` | fail |
| `targetObjectSpecificityRate` | `1.0` | pass |
| `validationMetricCoverageRate` | `1.0` | pass |
| `standaloneActionLeakageCount` | `0` | pass |

## L2 Eval

`eval/run_eval_report.json` was generated with:

```text
fixtureId=entryway_mat_201829521
overallPass=false
inputFreshnessPass=false
```

Important L2 values:

- `L2.opportunityQuality.validatedOpportunityCount = 1`
- `L2.opportunityQuality.candidateOpportunityCount = 7`
- `L2.opportunityQuality.distinctOpportunityRate = 1.0`
- `L2.actionExecutability.actionReadyOpportunityRate = 1.0`
- `L2.actionExecutability.actionSpecificityRate = 0.3333`
- `L2.actionExecutability.actionEvidenceOverlapRate = 0.6667`

## Business Brief Validation

Generated:

- `opportunity/business_brief.json`
- `opportunity/business_brief.md`
- `opportunity/business_brief.html`
- `opportunity/business_brief_readability_report.json`

`validate_business_brief.py` still fails for this new category. Failure categories:

- Missing legacy refs: `reasoning_card_report`, `opportunity_action_plan`, `execution_blueprint`, `canvas_view`, `resolved_parameter_pack`.
- Validator still contains wig proof-standard expectations such as `真人试戴前后对比` and `发缝/网底近景`.
- Opportunity framework/detail is still thin because category-aware direct P1/P2 brief rendering is not complete.

Visible `business_brief.md/html` did not contain old wig terms in the quick leakage scan, but `business_brief.json` still contains fallback material todo text with `真人试戴/发缝/网底`.
