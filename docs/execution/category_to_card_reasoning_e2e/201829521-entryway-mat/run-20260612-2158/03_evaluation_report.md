# Evaluation Report

## 测试

### RED

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_dataapi_keyword_runner_contract.py -q
```

结果：

```text
1 failed
FileNotFoundError: run_dataapi_keyword_collection.py
```

### GREEN + 回归

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_dataapi_keyword_runner_contract.py \
  tests/test_shelf_collection_runner_contract.py -q
```

结果：

```text
11 passed
```

### Skill loader checks

```bash
python3 skills/adapters/validate_skill_manifests.py
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check
```

结果：

```text
ok: 43 manifests validated
ok (check); drift=0
ok (check); drift=0
```

## 指标

| 指标 | 目标 | 实际 | 状态 |
|---|---:|---:|---|
| `keywordRunnerImplemented` | true | true | pass |
| `keywordToolCatalogCoverageRate` | >= 0.80 | 1.0 synthetic | pass |
| `keywordRawFileCount` | > 0 或 gap | >= 5 synthetic | pass |
| `configuredKeywordMetricFetchCoverageRate` | >= 0.80 或 gap | 1.0 synthetic | pass |
| `mustCollectKeywordMetricCoverageRate` | >= 0.80 或 gap | 1.0 synthetic | pass |
| `keywordRankingTraceCoverageRate` | 1.0 | 1.0 synthetic | pass |
| `keywordProxyBoundaryPass` | true | true | pass |
| `rawSecretLeakageCount` | 0 | 0 synthetic | pass |
| `sampleDataSubstitutionCount` | 0 | 0 | pass |

## 状态判断

本轮状态：`partial_pass`。

原因：runner 和合同测试已通过，但没有在本轮默认调用真实 DataAPI，避免未经确认覆盖当前 `trigger_keyword_plan.json` 和消耗接口。live 采集后才可升级为 `passed`。
