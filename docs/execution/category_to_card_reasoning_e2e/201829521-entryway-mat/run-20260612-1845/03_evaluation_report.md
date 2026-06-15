# 03 Evaluation Report

## Tests

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_shelf_collection_runner_contract.py -q
........                                                                 [100%]
8 passed in 0.08s
```

## Manifest Result

| Tool | Status | recordCount |
|---|---:|---:|
| `dataapi.growth.monthly_top_goods` | success | 300 |
| `dataapi.growth.monthly_speed_goods` | success | 383 |
| `dataapi.growth.weekly_top_goods` | success | 0 |
| `dataapi.growth.weekly_speed_goods` | failed | 0 |
| `dataapi.growth.price_band_summary` | success | 6 |
| `dataapi.growth.industry_keywords_7d` | success | 0 |
| `dataapi.growth.price_band_goods` | partial | 669 |

## Quality

```text
dataApiRawFileCount = 21
configuredToolCoverageRate = 0.7143
unsupportedConfiguredToolCount = 0
catalogTraceCoverageRate = 1.0
```
