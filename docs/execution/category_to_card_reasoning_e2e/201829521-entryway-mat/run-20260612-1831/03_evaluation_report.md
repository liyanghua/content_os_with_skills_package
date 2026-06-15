# 03 Evaluation Report

## Test Result

```text
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_shelf_collection_runner_contract.py -q
......                                                                   [100%]
6 passed in 0.07s
```

## Metrics

From `shelf/raw_shelf_manifest.json`:

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `categoryTreeCategoryValidated` | true | true | pass |
| `shelfEndpointFamilyValid` | true | true | pass |
| `dataApiEndpointFamilyValid` | true | true | pass |
| `dataApiHeaderAuthPresent` | true | true | pass |
| `rawSecretLeakageCount` | 0 | 0 | pass |
| `dataApiRawFileCount` | >0 or real API gap | 0 | gap |
| `firstPassInterfaceCoverageRate` | 1.0 or real API gap | 0.0 | gap |
| `configuredToolCoverageRate` | 1.0 | 0.0 | gap |
| `unsupportedConfiguredToolCount` | 0 | 0 | pass |
| `catalogTraceCoverageRate` | 1.0 | 1.0 | pass |

## Live Run Result

The runner attempted 7 enabled DataAPI tools:

```text
dataapi.growth.monthly_top_goods
dataapi.growth.monthly_speed_goods
dataapi.growth.weekly_top_goods
dataapi.growth.weekly_speed_goods
dataapi.growth.price_band_summary
dataapi.growth.industry_keywords_7d
dataapi.growth.price_band_goods
```

All first six failed with:

```text
Operation not permitted
```

The dependent `price_band_goods` failed because `price_band_summary` raw was unavailable.

## Interpretation

Adapter contract is implemented and validated by tests. Live data collection is not validated in this Codex environment because network execution was blocked before reaching the DataAPI service.
