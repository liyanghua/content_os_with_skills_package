# Evaluation Report

## 测试

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_collection_runner_contract.py::test_default_post_json_reports_non_json_response_context -q
```

结果：

```text
1 passed
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_collection_runner_contract.py -q
```

结果：

```text
10 passed
```

## Skill loader checks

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
| `weeklyTopGoodsRecovered` | true | true | pass |
| `weeklySpeedEndpointResolved` | true | false | pending |
| `nonJsonFailureDiagnosticCoverage` | 1.0 | 1.0 | pass |

