# 01 Execution Process

## Summary

本轮把反向证据覆盖率从分散实现收口为 shared helper。`opportunity-vector-optimizer` 在 vector matrix、optimization result、quality report 三处写出同一组 reverse coverage 字段；`run_eval_report` 重新从 vector matrix 计算 canonical rate，并与 optimizer/vector matrix 输出做一致性检查。

## Implementation Notes

- `compute_reverse_coverage(items)` 按 L2 spec §2.5 计算：
  - 分母：`shouldHaveReverseSet`
  - 分子：`shouldHaveReverseSet` 中已挂 `reverseEvidence` 值或 refs 的机会
- `shouldHaveReverseSet` 触发条件：
  - 含自有覆盖信号
  - 含 proxy/trend/shelf 信号但缺 direct demand
  - 高分且动作涉及新品、改品、链接裂变、放大等投入
- `reverseEvidenceAttachedRate` 保留为 legacy alias，实际值与 `reverseEvidenceCoverageRate` 相同。
- `diff_against_baseline.py` 新增 `reverseCoverageConsistencyPass`，用于 TP-P0-3 验收。
- 重跑 optimizer 后，TP-P0-2 freshness gate 检出 business brief stale；随后重跑 `build_business_brief.py` 恢复 WIG freshness。

## Changed Areas

| Area | File or artifact | Change summary |
|---|---|---|
| Shared helper | `skills/shared/eval/reverse_coverage.py` | 新增 canonical reverse coverage helper |
| Eval schema | `skills/shared/eval/metrics_schema.py` | 增加 canonical reverse coverage 字段和 consistency 字段 |
| Run eval | `skills/shared/eval/scripts/build_run_eval_report.py` | 从 vector matrix 计算 canonical rate，并检查 optimizer/vector matrix 是否一致 |
| Baseline diff | `skills/shared/eval/scripts/diff_against_baseline.py` | 输出 `reverseCoverageConsistencyPass` |
| Optimizer contract | `skills/shared/contracts/opportunity_optimization_result.py` | 补 reverse coverage metrics 字段 |
| Optimizer builder | `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | vector matrix、optimization result、quality report 共用 shared helper |
| Tests | `tests/test_reverse_coverage_helper.py` | 覆盖 helper、run eval、baseline diff |
| Real WIG artifacts | `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/...` | 重建 optimizer、business brief、eval report |

## Commands Run

| Command | Purpose | Result |
|---|---|---|
| `content-os/.venv/bin/python -m pytest tests/test_reverse_coverage_helper.py -q` | helper focused tests | `4 passed` |
| `content-os/.venv/bin/python -m py_compile ...` | syntax check | pass |
| `content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation` | WIG 真实数据重建 optimizer | pass |
| `content-os/.venv/bin/python -m pytest tests/test_reverse_coverage_helper.py tests/test_opportunity_vector_optimizer.py -q` | optimizer + helper regression | `12 passed` |
| `content-os/.venv/bin/python skills/core/opportunity-reasoning-report/scripts/build_business_brief.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation` | 恢复 downstream freshness | pass |
| `content-os/.venv/bin/python -m pytest tests/test_reverse_coverage_helper.py tests/test_opportunity_vector_optimizer.py tests/test_run_eval_freshness_gate.py tests/test_lineage_contract.py -q` | P0 focused regression | `20 passed` |
| `content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation --fixture-id wig` | WIG 真实数据 eval | freshness pass, reverse consistency pass, overall non-scope false |
| `content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/kids-desk-mat/opportunity_tasks/opp-20260528-001 --fixture-id children_desk_mat` | regression sample eval | freshness pass, reverse consistency pass, overall non-scope false |
| `content-os/.venv/bin/python skills/shared/eval/scripts/diff_against_baseline.py --current-report projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json --baseline-dir skills/shared/eval/golden_baselines/wig` | TP-P0-3 consistency verify | `reverseCoverageConsistencyPass=true` |

## Issues Encountered

| Issue | Cause | Resolution |
|---|---|---|
| 初次 patch 把 `reverse_metrics` 放到没有 `vectors` 的函数里 | patch context 命中过早位置 | 移除错误位置，只在 `build_opportunity_vector_matrix()` 与 `build_optimization_result()` 中计算 |
| `run_eval_report` 读不到 vector matrix | `ARTIFACT_PATHS` 没注册 `opportunity_vector_matrix` | 补充 artifact registry 和 freshness registry |
| 重跑 optimizer 后 WIG freshness 变 false | business brief lineage 仍指向旧 optimizer artifacts | 重跑 `build_business_brief.py` 恢复 downstream freshness |
| `diff_against_baseline` 首次输出 consistency 为 null | current report 尚未暴露或 diff 未读到字段 | 补 `reverseCoverageConsistencyPass` 字段并重新生成 eval report |

## Decisions Made

- 主验收使用 WIG 真实 artifact root；synthetic tests 只用于覆盖缺反向证据、proxy-only、scale action 等异常分支。
- `reverseEvidenceAttachedRate` 暂时保留为 legacy alias，避免下游报告和历史 baseline 立即断裂。
- children_desk_mat 继续作为 partial regression sample，不作为本轮业务质量主验收对象。
