# Execution Process

1. 新增红灯测试 `tests/test_opportunity_standard_gate.py`，先验证缺少 builder 时失败。
2. 新增 `build_opportunity_standard_gate.py` 和 `validate_opportunity_standard_gate.py`。
3. 首轮真实验证失败：`ownFeasibility` 在只有动作目标对象、缺自有覆盖 finding 时没有 trace refs。
4. 新增回归测试 `test_partial_own_feasibility_keeps_action_trace_when_own_findings_missing`，确认该问题红灯复现。
5. 修复 `ownFeasibility`：把 action id 和 target object refs 写入 trace/fact refs。
6. 更新 `opportunity-vector-optimizer` 的 `SKILL.md` 和 `skill_manifest.json`，注册 gate 输出和脚本。
7. 在 entryway-mat artifact root 上生成真实 gate，并运行 validator。

关键命令：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_opportunity_standard_gate.py -q
python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_standard_gate.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```
