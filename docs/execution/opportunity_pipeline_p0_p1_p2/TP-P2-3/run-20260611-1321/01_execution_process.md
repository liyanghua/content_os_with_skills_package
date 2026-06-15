# TP-P2-3 Execution Process

## RED

先扩展 `tests/test_action_evaluation_skill_contract.py`，新增 TP-P2-3 期望：

- `skill_manifest.json` 声明 `opportunity/action_quality_report.json` 和 `.md`。
- builder 在已有 `action_candidate_matrix.json` 时生成质量报告。
- quality report 输出 `readiness`。
- readiness 能区分：
  - `action_ready`
  - `proof_ready`
  - `data_needed`
  - `blocked`
- 输出核心指标：
  - `actionReadyOpportunityRate`
  - `actionSpecificityRate`
  - `targetObjectSpecificityRate`
  - `validationMetricCoverageRate`
  - `missingDataExplicitRate`
  - `reusedRationaleRate`
  - `standaloneActionLeakageCount`
  - `actionEvidenceOverlapRate`

RED 结果：

```text
FAILED tests/test_action_evaluation_skill_contract.py
原因：
- manifest 未声明 action_quality_report。
- builder 未生成 action_quality_report.json/md。
- status 仍未标记 actionQualityReport=true。
```

## Implementation

修改 `skills/reasoning/action-evaluation/scripts/build_action_evaluation.py`：

- 新增 `build_action_quality_report()`。
- 新增 `render_action_quality_markdown()`。
- 读取 `action_candidate_matrix.json` 后生成 JSON/MD 报告。
- 按动作卡计算 readiness。
- 按 `opportunityIdentityKey` 去重计算 `actionReadyOpportunityRate`。
- 计算 action-specific、target object、验证指标、补数、复用依据、standalone leakage、evidence overlap 指标。
- `action_candidate_matrix.json` 继续不写最终 `readiness`，最终 readiness 只写入 quality report。
- status phase 在 quality report 可用时切到 `TP-P2-3-action-quality-report`。

修改 `skills/reasoning/action-evaluation/scripts/validate_action_evaluation.py`：

- 校验 `action_quality_report.json`。
- 校验 readiness 枚举。
- 校验 `action_ready` 必须有动作证据、目标对象、验证指标和退出条件。
- 校验 `proof_ready/data_needed/blocked` 必须显式写出补数清单或缺证任务。
- 校验 `action_quality_report.md` 存在且含关键指标。

修改 skill contract：

- `skill_manifest.json` 声明 `ActionQualityReport`。
- `SKILL.md` 增加 TP-P2-3 输出和指标说明。
- `openclaw.yaml` produces 增加 `ActionQualityReport`。
- `skills/shared/schemas.md` 增加 `ActionQualityReport` schema 摘要。

## GREEN

单测通过：

```text
tests/test_action_evaluation_skill_contract.py: 5 passed
```

真实 g1 构建通过：

```text
OK wrote opportunity/action_quality_report.json
OK wrote opportunity/action_quality_report.md
actionReadyOpportunityRate=1.0
phase=TP-P2-3-action-quality-report
```

真实 g1 validator 通过：

```text
overallPass=True phase=TP-P2-3-action-quality-report actionReadyOpportunityRate=1.0
```

## Notes

本轮把 `TP-P2-3c-action-specific-evidence-separation` 的诊断先纳入了质量报告：输出 `actionEvidenceOverlapRate`，并对 overlap 动作标记 `actionSpecificityStatus=needs_action_specific_proof`。
