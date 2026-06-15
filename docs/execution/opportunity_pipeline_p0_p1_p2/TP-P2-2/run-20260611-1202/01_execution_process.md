# TP-P2-2 Execution Process

## RED

先扩展 `tests/test_action_evaluation_skill_contract.py`，要求 builder 在存在 P1 action intents 时生成 `opportunity/action_candidate_matrix.json`，并断言：

- 矩阵包含 action candidate。
- 每张候选动作卡有 `targetObjects`。
- 每张候选动作卡有 `actionEvidenceBundle.opportunityEvidenceRefs`。
- 每张候选动作卡有 `actionEvidenceBundle.actionSpecificEvidenceRefs`。
- 每张候选动作卡没有最终 `readiness`。
- `readinessSeed` 从 P1 intent 保留。
- `validationMetric.intent` 和 `exitCriteria.intent` 存在。

RED 结果：

```text
FAILED tests/test_action_evaluation_skill_contract.py
原因：action_candidate_matrix.json 尚未生成。
```

本轮中途又补了一个状态文件断言：当 matrix 已生成时，`action_evaluation_status.json` 不能继续展示 `skeleton only` 文案。

RED 结果：

```text
FAILED tests/test_action_evaluation_skill_contract.py
原因：status warning 仍为 TP-P2-1 skeleton only。
```

## Implementation

修改 `skills/reasoning/action-evaluation/scripts/build_action_evaluation.py`：

- 新增 action type 到证据 role 的映射。
- 从 `OpportunityOptimizationResult.validatedOpportunities[].verifiableActionCandidates[]` 生成 action candidate。
- 从 `normalized_fact_matrix.factRows[]` 和 `evidence_pack.evidenceBlocks[]` 绑定动作所需证据。
- `opportunityEvidenceRefs` 只保留事实和 evidence 引用，不用 lane key 冒充证据。
- `actionSpecificEvidenceRefs` 按 action type 和 required evidence roles 匹配。
- `targetObjects` 优先来自自有承接、弱项和 metric facts。
- `benchmarkObjects` 优先来自竞品、货架 gap 和 shelf facts。
- `reverseEvidenceRefs` 来自 reverse evidence 和 own coverage weakness。
- 缺项进入 `missingProofTasks`。
- `validationMetric` / `exitCriteria` 只保存 intent，不做最终评估。
- `executionBoundary` 明确本阶段只做 candidate matrix，最终 readiness 留给 TP-P2-3。
- `action_evaluation_status.json` 在 matrix 可用时改为 TP-P2-2 状态文案。

修改 `skills/reasoning/action-evaluation/scripts/validate_action_evaluation.py`：

- 校验 `action_candidate_matrix.json` 的 action 字段完整性。
- 校验 `actionEvidenceBundle` 六段字段完整性。
- 校验 TP-P2-2 中不得出现最终 `readiness`。
- 校验 `actionEvidenceBundleCompleteRate` 声明值和实际值一致。
- 校验 `readinessFinalized=false`。

修改 skill 元数据：

- `skills/reasoning/action-evaluation/skill_manifest.json` 声明 `ActionCandidateMatrix`。
- `skills/reasoning/action-evaluation/SKILL.md` 记录 TP-P2-2 边界。
- `skills/reasoning/action-evaluation/openclaw.yaml` 补充输出声明。
- `skills/shared/schemas.md` 增加 `ActionCandidateMatrix` 摘要。

## GREEN

单测通过：

```text
tests/test_action_evaluation_skill_contract.py: 4 passed
```

真实 g1 构建通过：

```text
OK wrote opportunity/action_evaluation_status.json
OK wrote opportunity/action_candidate_matrix.json
actionEvidenceBundleCompleteRate=1.0
phase=TP-P2-2-action-candidate-matrix skeletonReady=True
```

真实 g1 验证通过：

```text
overallPass=True phase=TP-P2-2-action-candidate-matrix actionEvidenceBundleCompleteRate=1.0
```

## Notes

本轮没有把 `readinessSeed` 升级为最终 `readiness`。这是刻意保留的边界：TP-P2-3 才会根据证据完整度、对象明确度、验证指标和缺数情况计算 `action_ready / proof_ready / data_needed / blocked`。
