# TP-P2-1 Execution Process

## TDD Process

1. 新增 `tests/test_action_evaluation_skill_contract.py`。
2. 首次运行测试，观察 RED：
   - `skills/reasoning/action-evaluation/SKILL.md` 不存在。
   - `skill_manifest.json` 不存在。
   - builder script 不存在。
3. 创建 action-evaluation skill 骨架。
4. 在 `skills/shared/schemas.md` 增补 `ActionEvaluationStatus`。
5. 运行测试转 GREEN。
6. 在 WIG artifact root 上运行 skeleton builder 和 validator。
7. 运行 manifest / Hermes / OpenClaw 检查。

## Design Choices

### Why `skills/reasoning/action-evaluation`

Roadmap 要求该 skill 与 `opportunity-execution-blueprint` 同型，并且动作卡质量判断属于 P2 的洞察/推理层，不属于 business brief 表达层。

### Why `action_evaluation_status.json`

TP-P2-1 只是骨架。如果直接生成 `action_candidate_matrix.json` 或 `action_quality_report.json`，会越界进入 TP-P2-2 / TP-P2-3。

Status artifact 只表达：

- skeleton ready
- P1/P2 输入是否可见
- 后续预期输出
- 当前尚未生成 action matrix / quality report

### Boundary

本轮不实现：

- action intent 到 action candidate 的映射
- actionEvidenceBundle 绑定
- targetObjects / benchmarkObjects
- readiness
- action quality metrics
- business brief 渲染

这些分别属于 TP-P2-2、TP-P2-3 和 TP-P2-5。

## Files Added

- `skills/reasoning/action-evaluation/SKILL.md`
- `skills/reasoning/action-evaluation/skill_manifest.json`
- `skills/reasoning/action-evaluation/openclaw.yaml`
- `skills/reasoning/action-evaluation/scripts/build_action_evaluation.py`
- `skills/reasoning/action-evaluation/scripts/validate_action_evaluation.py`
- `skills/reasoning/action-evaluation/templates/action_evaluation_status.json`
- `tests/test_action_evaluation_skill_contract.py`

## Files Modified

- `skills/shared/schemas.md`
