# Evaluation Report

## TP-P2-5a Metrics

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `legacyNoActionQualityMatchCount` | 0 | 0 | pass |
| `blockedOrDataNeededInActionCardsCount` | 0 | 0 | pass |
| `standaloneActionLeakageCount` | 0 | 0 | pass |
| `visibleActionCardCount` | >0 | 3 | pass |
| `jsonActionCardCount` | informative | 15 | pass |

## Readability Report

```json
{
  "overallPass": true,
  "visibleActionCardCount": 3,
  "jsonActionCardCount": 15,
  "hiddenActionCardCount": 0,
  "legacyNoActionQualityMatchCount": 0,
  "blockedOrDataNeededInActionCardsCount": 0,
  "standaloneActionLeakageCount": 0,
  "actionReadinessDistribution": {
    "action_ready": 3
  }
}
```

## Action Quality Metrics

```json
{
  "actionReadyOpportunityRate": 1.0,
  "actionSpecificityRate": 0.7333,
  "targetObjectSpecificityRate": 1.0,
  "validationMetricCoverageRate": 1.0,
  "missingDataExplicitRate": 0.0,
  "reusedRationaleRate": 0.0,
  "standaloneActionLeakageCount": 0,
  "actionEvidenceOverlapRate": 0.2667
}
```

## Verification

```bash
content-os/.venv/bin/python -m pytest tests/test_action_evaluation_skill_contract.py tests/test_tp_p2_4_action_blueprint_plan.py tests/test_business_brief_contract.py tests/test_tp_p2_5_business_brief_action_readiness.py tests/test_opportunity_l2_business_quality_eval.py -q
# 15 passed

content-os/.venv/bin/python skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
# OK business brief contract valid

content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
# ok: 43 manifests validated

content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
# ok (check); drift=0

content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
# ok (check); drift=0

git diff --check
# no output
```

## Run Eval

`eval/run_eval_report.json` 仍为 `overallPass=false`，但不是本轮 direct P2 rendering 目标失败：

- Freshness：pass，`inputFreshnessPass=true`，`staleArtifactCount=0`
- L1：pass
- L0：fail，`artifactCoverageRate=0.9091<1.0`
- L2：fail，`ownCoverageFalseOpportunityCount=1>0`
