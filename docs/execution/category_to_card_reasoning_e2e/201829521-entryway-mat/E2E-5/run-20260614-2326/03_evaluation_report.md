# E2E-5 Evaluation Report

## Export Metrics

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `artifactExportCoverageRate` | `>= 0.95` | `1.0` | pass |
| `sourceRefCoverageRate` | `>= 0.95` | `1.0` | pass |
| `profileGenerationPass` | `true` | `true` | pass |
| `privacyRedactionPass` | `true` | `true` | pass |
| `contentOsSourceRefUriPass` | `true` | `true` | pass |

## Validator

```bash
python3 skills/core/opportunity-reasoning-canvas/scripts/validate_open_llm_wiki_export.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Result:

```text
ok: open_llm_wiki export valid
```

## Unit Test

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_open_llm_wiki_export.py -q
```

Result:

```text
1 passed in 0.08s
```

## Linked Business Quality Snapshot

| Item | Value |
|---|---:|
| 正式机会数 | `0` |
| 待补证机会候选数 | `10` |
| 动作卡数 | `3` |
| `actionReadyOpportunityRate` | `1.0` |
| `actionSpecificityRate` | `0.3333` |
| `cardTraceCoverageRate` | `1.0` |
| `rawTraceCoverageRate` | `0.8113` |
| `proxyMisuseViolationCount` | `0` |
| `unsupportedClaimCount` | `0` |

## Conclusion

E2E-5 export 通过验收，可以进入 E2E-6 open_llm_wiki ingest。当前业务结果仍是“无正式机会、10 个待补证机会候选”，这不是导出失败，而是 E2E-3 标准机会门控的结果。
