# Execution Process

## TDD

先新增失败测试：

- `tests/test_opportunity_standard_gate.py`
  - 验证 `data_needed` entry 的 `diagnosticFiveFactorScore=90` 时，`canonicalScore=69`，且 `formalOpportunityEligible=false`。
- `tests/test_opportunity_insight_report.py`
  - 验证 insight report 从 standard gate 继承 canonical fields。
- `tests/test_e2e_business_brief_direct_renderer.py`
  - 验证 business brief 和 score list 使用 canonical score。

红灯结果：

```text
3 failed, 2 passed
KeyError: 'diagnosticFiveFactorScore'
assert 36 == 69
assert 80 == 69
```

## Implementation

修改 `build_opportunity_standard_gate.py`：

- 新增 `diagnosticFiveFactorScore`：`fiveFactorPassScore * 100`。
- 新增 `canonicalScore`：正式机会可用诊断分；`data_needed` 上限为 69；`scene_hypothesis` 上限为 39。
- 新增 `formalOpportunityEligible`：仅当所有五因子均 pass 且无 blocking factor。
- 新增 `blockingFactors`：记录未 pass 的因子及 missing task。
- 新增 `scoreContributors`：记录每个因子的 status 和 points。

修改 `build_opportunity_insight_report.py`：

- `opportunityCandidates[]` 透传 canonical fields。
- `scoreExplanation.lowestVisibleScore` 改为 canonical score 口径。
- 新增 `canonicalMaxScore / formalMaxScore / scoreSource / blockingFactors`。

修改 `build_e2e_business_brief.py`：

- conclusion 和 candidate score 改用 canonical score。
- candidate 不再默认 `visibleInBusinessBrief=true`。
- 新增 canonical `opportunity_score_list.json/html` 输出。

## Rebuild

依次重建：

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_opportunity_insight_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/shared/eval/scripts/build_goal_70_action_audit.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

审计命令 exit code 为 `1`，符合预期：G70 总目标仍未达成。
