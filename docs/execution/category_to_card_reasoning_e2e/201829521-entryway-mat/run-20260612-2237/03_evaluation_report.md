# Evaluation Report

## 测试

### RED

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_data_completeness_probe_contract.py -q
```

结果：

```text
1 failed
FileNotFoundError: probe_shelf_data_completeness.py
```

### GREEN + 回归

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_data_completeness_probe_contract.py \
  tests/test_dataapi_keyword_runner_contract.py \
  tests/test_shelf_collection_runner_contract.py -q
```

结果：

```text
12 passed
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
| `probeRunnerImplemented` | true | true | pass |
| `candidateEndpointCount` | >= 20 | 33 synthetic | pass |
| `probeAttemptCoverageRate` | >= 0.80 | 1.0 synthetic | pass |
| `gapReasonCoverageRate` | 1.0 | 1.0 synthetic | pass |
| `downstreamRoleCoverageRate` | 1.0 | 1.0 synthetic | pass |
| `rawSecretLeakageCount` | 0 | 0 synthetic | pass |
| `sampleDataSubstitutionCount` | 0 | 0 | pass |

## 状态判断

本轮状态：`partial_pass`。

原因：probe runner 和 synthetic contract 已通过，但没有在本轮默认调用真实 DataAPI。live probe 后才能确认当前租户/类目真实接口可用性。
