# TP-E2E-4a Execution Process

## Change

修改 `skills/core/opportunity-reasoning-canvas/scripts/build_runtime_card_artifacts.py`：

- 旧口径：只把 `card_source_mapping.mappings[].sourceRef` 计入 raw traced card。
- 新口径：把 mappings sourceRef 与 `business_object_cards.cards[].sourceRefs` 取并集。

这样 scene/opportunity/action 卡即使没有 evidence/fact refs，也可通过 artifact-level sourceRef 回溯。

## Test-first Evidence

新增测试：

```text
tests/test_runtime_card_artifacts.py::test_runtime_card_raw_trace_counts_card_source_refs
```

红灯：`rawTraceCoverageRate = 0.5`

绿灯：`rawTraceCoverageRate = 1.0`

## Rebuild

```bash
python3 skills/core/opportunity-reasoning-canvas/scripts/build_runtime_card_artifacts.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/opportunity-reasoning-canvas/scripts/validate_runtime_card_artifacts.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Validator result:

```text
ok: runtime card artifacts valid
```
