# Evaluation Report

## 测试结果

| Command | Result |
|---|---|
| `PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_shelf_data_completeness_probe_contract.py tests/test_shelf_collection_runner_contract.py::test_default_post_json_resolves_non_data_endpoint_when_base_url_includes_data -q` | RED：3 failed as expected |
| `PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_shelf_data_completeness_probe_contract.py tests/test_shelf_collection_runner_contract.py tests/test_dataapi_keyword_runner_contract.py -q` | GREEN：14 passed |
| `python3 skills/adapters/validate_skill_manifests.py` | pass：ok: 43 manifests validated |
| `python3 skills/adapters/hermes_loader.py --check` | pass：ok (check); drift=0 |
| `python3 skills/adapters/openclaw_loader.py --check` | pass：ok (check); drift=0 |

## 指标评估

| Metric | Target | Actual | Status | Basis |
|---|---:|---:|---|---|
| `nonDataEndpointUrlCalibrationCoverageRate` | 1.0 | 1.0 | pass | synthetic contract |
| `parameterErrorMisclassifiedCount` | 0 | 0 | pass | synthetic contract |
| `apiErrorMisclassifiedCount` | 0 | 0 | pass | synthetic contract |
| `ownGoodsMarketGoodsMixingCount` | 0 | 0 | pass | synthetic contract |
| `probeStatusTaxonomyCoverageRate` | 1.0 | 1.0 | pass | synthetic contract |
| `rawSecretLeakageCount` | 0 | 0 | pass | existing probe contract |

## 关键验收点

- `Required parameters:userIdList` 不再归为普通 `empty_data`。
- CBOR/NullPointer/Non-JSON 响应归为 `api_error`。
- base URL 已含 `/data` 时，`../agent/...` 会解析到 API root，不再形成 `/data/agent/...`。
- own goods 缺失时，依赖型 probe 跳过，不使用 market top goods 代替。

