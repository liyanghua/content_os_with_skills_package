# Execution Process

1. 新增红灯测试 `tests/test_runtime_card_artifacts.py`。
2. 新增 runtime card builder：
   - `build_runtime_card_artifacts.py`
   - `validate_runtime_card_artifacts.py`
3. 注册 `opportunity-reasoning-canvas` skill manifest 和 SKILL 文档。
4. 在真实 entryway-mat artifact root 上生成 runtime cards、graph、mapping、quality report。
5. 运行单测和真实 validator。

关键命令：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_runtime_card_artifacts.py -q
python3 skills/core/opportunity-reasoning-canvas/scripts/build_runtime_card_artifacts.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-canvas/scripts/validate_runtime_card_artifacts.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```
