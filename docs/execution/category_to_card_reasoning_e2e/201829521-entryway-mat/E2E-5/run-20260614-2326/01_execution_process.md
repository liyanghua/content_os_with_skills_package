# E2E-5 Execution Process

## Implementation

本轮复用并执行新增 exporter / validator：

- `skills/core/opportunity-reasoning-canvas/scripts/export_open_llm_wiki_project.py`
- `skills/core/opportunity-reasoning-canvas/scripts/validate_open_llm_wiki_export.py`
- `tests/test_open_llm_wiki_export.py`

Exporter 采用 export-only 模式，不修改机会卡、动作卡或评分产物。

## Key Decisions

- 标准项目目录固定为 `<artifact-root>/open_llm_wiki_project/`。
- Content OS artifact 原样复制到 `raw/content_os_artifacts/`，通过 manifest 和 `artifact_index.md` 暴露 sourceRef。
- `purpose.md` 和 `wiki/overview.md` 只写业务安全摘要，不展开 raw 用户 ID、tenant runtime ID、token 或用户主页。
- `SchemaProfile.yaml / ExpertGuidanceProfile.yaml / EvaluationProfile.yaml / StrategyProfile.yaml` 先生成最小可用 profile，供 E2E-6 ingest 使用。

## Commands

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_open_llm_wiki_export.py -q
```

结果：`1 passed in 0.08s`

```bash
python3 skills/core/opportunity-reasoning-canvas/scripts/export_open_llm_wiki_project.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

结果：`wrote projects/entryway-mat/opportunity_tasks/e2e_201829521/open_llm_wiki_project`

```bash
python3 skills/core/opportunity-reasoning-canvas/scripts/validate_open_llm_wiki_export.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

结果：`ok: open_llm_wiki export valid`

## Notes

E2E-5 成功导出当前快照，但它不解决 E2E-4 遗留的 `rawTraceCoverageRate = 0.8113`。这个缺口已继续保留为后续 trace uplift 任务，不阻塞 open_llm_wiki export。
