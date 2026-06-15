# Execution Process

1. 新增红灯测试 `tests/test_opportunity_insight_report.py`，验证 report builder 缺失时失败。
2. 新增 `build_opportunity_insight_report.py` 和 `validate_opportunity_insight_report.py`。
3. 注册 `opportunity-reasoning-report` 的 manifest 和 SKILL 文档。
4. 在真实 entryway-mat artifact root 上生成 JSON/MD/HTML 报告。
5. 发现首版低分口径取了所有 optimizer opportunities 的最低分，导致显示 33 分；修正为优先解释 `validatedOpportunities`，恢复为 36 分。
6. 运行测试和 validator。

关键命令：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_opportunity_insight_report.py -q
python3 skills/core/opportunity-reasoning-report/scripts/build_opportunity_insight_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/validate_opportunity_insight_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```
