# Evaluation Report

Commands run:

```bash
content-os/.venv/bin/python -m pytest tests/test_tp_p2_5_business_brief_action_readiness.py tests/test_business_brief_contract.py -q
content-os/.venv/bin/python skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

Results:

- TP-P2-5/business brief tests: passed.
- Business brief validator: passed.
- Visible action card section contains no `data_needed / blocked`.
- Visible action card section contains no standalone action leakage.
- `business_brief_readability_report.overallPass = true`.

