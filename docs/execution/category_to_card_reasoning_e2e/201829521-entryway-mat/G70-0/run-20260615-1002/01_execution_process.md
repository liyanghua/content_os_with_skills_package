# Execution Process

## What Changed

新增 `build_goal_70_action_audit.py`，读取标准机会门、动作质量报告和业务简报，输出目标审计 JSON/MD。

新增 `tests/test_entryway_goal_70_action_audit.py`，覆盖三类行为：

- synthetic 达标链路应通过。
- synthetic 不达标链路应指出缺正式机会、动作依据不足和旧类目词泄露。
- CLI 输出文件应写入 `evaluation/goal_70_action_audit.json` 和 `.md`。

## TDD Trace

先写测试，再运行失败：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_entryway_goal_70_action_audit.py -q
```

失败原因符合预期：

```text
ModuleNotFoundError: No module named 'skills.shared.eval.scripts.build_goal_70_action_audit'
```

随后实现最小脚本，再运行同一测试通过：

```text
3 passed in 0.02s
```

## Real Baseline Run

运行真实入户地垫 artifact root：

```bash
python3 skills/shared/eval/scripts/build_goal_70_action_audit.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

命令返回 exit code `1`，这是当前 baseline 的预期结果，因为目标尚未达成。脚本已写出审计产物。

## Design Notes

- `formalOpportunityCount` 只统计标准门中正式/eligible 的机会，不把 `data_needed` 候选当正式机会。
- `maxFormalOpportunityScore` 只从正式机会中取最高 canonical/score 值；没有正式机会时为 0。
- `visibleActionCardsWithSpecificCauseAnalysis` 从 business brief 的可见动作卡判断，要求动作状态为 `action_specific`，且具备 rationale、target、validation metric、exit criteria 和动作证据/依据。
- 旧类目词泄露同时扫描 `business_brief.json` 和 `business_brief.html`。
