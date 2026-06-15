# TP-E2E-4a Evaluation Report

## Tests

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_runtime_card_artifacts.py::test_runtime_card_raw_trace_counts_card_source_refs -q
```

Result:

```text
1 passed
```

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_runtime_card_artifacts.py -q
```

Result:

```text
2 passed
```

## Metrics

| Metric | Before | Target | Actual | Status |
|---|---:|---:|---:|---|
| `rawTraceCoverageRate` | `0.8113` | `>= 0.90` | `1.0` | pass |
| `cardTraceCoverageRate` | `1.0` | `>= 0.95` | `1.0` | pass |
| `wikiRuleCoverageRate` | `1.0` | `>= 0.90` | `1.0` | pass |
| `unsupportedClaimCount` | `0` | `0` | `0` | pass |
| `proxyMisuseViolationCount` | `0` | `0` | `0` | pass |
| `categoryRuleLeakageCount` | `0` | `0` | `0` | pass |

## Validator

```text
ok: runtime card artifacts valid
```
