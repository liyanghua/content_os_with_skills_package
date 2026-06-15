# Evaluation Report

Commands run:

```bash
content-os/.venv/bin/python -m pytest tests/test_opportunity_l2_business_quality_eval.py -q
content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation --fixture-id wig_g1
```

Results:

- L2 action executability tests: passed.
- `inputFreshnessPass = true`
- `staleArtifactCount = 0`
- `actionExecutability.available = true`
- `standaloneActionLeakageCount = 0`
- Full eval `overallPass = false` due to non-P2 red flags:
  - `L0.artifactCoverageRate=0.9091<1.0`
  - `ownCoverageFalseOpportunityCount=1>0`

