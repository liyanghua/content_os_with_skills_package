# Result Artifacts

## Code

- `skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py`
- `skills/core/opportunity-reasoning-report/scripts/build_business_brief.py`
- `tests/test_business_brief_contract.py`

## Generated Artifacts

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.md`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.html`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief_readability_report.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief_readability_report.md`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/eval/run_eval_report.json`

## Artifact Hashes

```text
96976f0b86f58aa4d72f2afe86279ca009ff27cbe74de47a460590530eb1bc21  opportunity/business_brief.json
6fd95022c19637551cebf9e28fe45f01a3fa44e915351e960a5935068859883e  opportunity/business_brief.md
af6d543ecd826ebf065970deb99bbfc3d6d6da9153e76927ad2832dfc77b861d  opportunity/business_brief.html
4f00fd883ac167402130b900256ccc0a1d2fe61bd9e05800e9db36d761dc51af  opportunity/business_brief_readability_report.json
557f0da0f71b93c87bb3f166fadb5c231a95961dc0b6fb77d8b0cefc0ddc82ea  eval/run_eval_report.json
```

## Brief Visibility State

```text
optimizer_validated: 1
optimizer_candidates: 7
score_ranked: 1
brief_conclusions: 1
brief_actions: 3
brief.validatedOpportunities: 0
brief.candidateOpportunities: 1
visible score threshold: 70
current opportunity score: 36
hiddenReason: score_below_threshold
```

## Category Leakage Scan

Checked `business_brief.json`, `business_brief.md`, `business_brief.html` for:

```text
刘海 / 假发 / 高颅顶 / 遮白发 / 真人试戴 / 发缝 / 网底 / 厚薄/透气孔
```

Result:

```text
no_hits
```

