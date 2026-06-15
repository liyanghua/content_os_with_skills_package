# 03 Evaluation Report

## Status

`blocked`

## Metrics

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `authContractDocumented` | `true` | `true` | pass |
| `dataApiHeaderAuthPresent` | `true` before rerun | `false` | blocked |
| `rawSecretLeakageCount` | `0` | `0` | pass |
| `readyForE2E3` | `true` | `false` | blocked |

## Validation

Commands run:

```bash
python3 -m json.tool projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json
python3 -m json.tool projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json
python3 -m json.tool projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json
python3 -m json.tool projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/category_runtime_config_check.json
rg -n "ZICHEN_APP_CODE_KEY|ZICHEN_APP_CODE|tenant_user_query_plus_ca_headers|x-ca-appCode" projects/entryway-mat/opportunity_tasks/e2e_201829521 docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/run-20260612-1712
rg -n "<raw secret patterns>" projects/entryway-mat docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat
```

Result:

- JSON parses successfully.
- Auth env key refs are present.
- Raw secret values were not found in artifacts.
