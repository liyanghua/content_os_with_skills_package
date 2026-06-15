# Evaluation Report

## Tests

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_insight_findings.py tests/test_opportunity_vector_optimizer.py -q

Result: 17 passed
```

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_opportunity_score_gate_contract.py -q

Result: 9 passed
```

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_business_brief_contract.py -q

Result: 4 passed
```

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

Result: OK business brief contract valid
```

## E2E Metrics

| Metric | Actual | Interpretation |
|---|---:|---|
| `factRowCount` | `1513` | EvidencePack to fact matrix is populated |
| `shelfFactCount` | `1508` | Main available data source is shelf proxy |
| `keywordProxyFactCount` | `5` | Keyword proxy exists |
| `directDemandFactCount` | `0` | No user direct demand evidence yet |
| `proxyOnlyFactCount` | `1513` | All facts are proxy-only |
| `candidateOpportunityCount` | `8` | Lane-first candidates generated |
| `validatedOpportunityCount` | `0` | Correctly blocked due no direct demand |
| `qualifiedOpportunityRate` | `0.0` | No formal opportunity can be accepted |
| `distinctOpportunityRate` | `1.0` | 8 candidates are structurally distinct |
| `reverseEvidenceCoverageRate` | `1.0` | Every candidate carries reverse/gap evidence |
| `legacyCardDerivedCandidateRate` | `0.0` | Failed legacy candidate card ignored |
| `actionCandidateCount` | `0` | No validated opportunity, so no formal actions |
| `actionReadyOpportunityRate` | `0.0` | Expected under no validated opportunity |
| `standaloneActionLeakageCount` | `0` | No unbound action leaked |
| `oldCategoryTermLeakageCount` | `0` | No forbidden old wig/bangs terms in key outputs |

## Run Eval

`eval/run_eval_report.json` result:

- `inputFreshnessPass=false`
- `artifactCoverageRate=0.6364`
- `schemaConformanceRate=0.8333`
- `validatedOpportunityCount=0`
- `briefQuality.actionCardCount=0`
- `actionExecutability.actionReadyOpportunityRate=0.0`

This is a correct partial run: the chain can produce artifacts and quality explanations, but current raw data cannot support formal opportunity/action cards.

## Business Brief Contract Interpretation

- `business_brief` 当前为 `optimizer_gap` 模式：没有正式机会、没有动作卡、没有评级依据。
- validator 已按 gap-only 合同验收：允许空正式卡片，但不允许伪造卡片、不允许工程字段泄露。
- 这不代表机会质量达标；它代表“无直接需求证据，所以不产出正式机会/动作”的状态被正确表达和验证。
