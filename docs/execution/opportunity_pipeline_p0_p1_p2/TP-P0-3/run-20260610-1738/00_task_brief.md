# 00 Task Brief

## Metadata

- Task ID: `TP-P0-3`
- Task name: reverseEvidenceCoverageRate canonical helper
- Run ID: `run-20260610-1738`
- Status: passed
- Owner: Codex
- Started at: `2026-06-10T17:38:23+0800`
- Completed at: `2026-06-10T18:18:37+0800`
- Roadmap ref: `docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P0-3`

## Goal

把 `reverseEvidenceCoverageRate` 收口为单一计算口径，避免同一轮里 `run_eval_report` 与 `opportunity-vector-optimizer` 给出不同的反向证据覆盖率。

本轮核心目标：

- 新增 `skills/shared/eval/reverse_coverage.py`
- `build_run_eval_report.py` 与 `build_opportunity_vector_optimizer.py` 都从 shared helper 计算
- `diff_against_baseline.py` 输出 `reverseCoverageConsistencyPass`
- WIG 真实 artifact root 上 `run_eval_report.reverseEvidenceCoverageRate == optimizer.reverseEvidenceCoverageRate`

## Scope

允许修改：

- `skills/shared/eval/reverse_coverage.py`
- `skills/shared/eval/metrics_schema.py`
- `skills/shared/eval/scripts/build_run_eval_report.py`
- `skills/shared/eval/scripts/diff_against_baseline.py`
- `skills/shared/contracts/opportunity_optimization_result.py`
- `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py`
- `tests/test_reverse_coverage_helper.py`

允许生成：

- WIG optimizer artifacts
- WIG business brief artifacts，用于恢复 freshness
- WIG / children_desk_mat `eval/run_eval_report.json`

## Inputs

- L2 spec §2.5 canonical formula
- TP-P0-1 lineage artifacts
- TP-P0-2 freshness gate
- WIG 真实 artifact root：`projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation`
- children_desk_mat 回归样本：`projects/kids-desk-mat/opportunity_tasks/opp-20260528-001`

## Outputs

- `compute_reverse_coverage(items)` shared helper
- `reverseEvidenceCoverageRate`
- `reverseEvidenceShouldHaveCount`
- `reverseEvidenceAttachedCount`
- `reverseEvidenceMissingCount`
- `reverseCoverageConsistencyPass`
- legacy alias `reverseEvidenceAttachedRate`

## Target Metrics

| Metric | Target | Source |
|---|---:|---|
| WIG `reverseCoverageConsistencyPass` | `true` | roadmap TP-P0-3 |
| WIG run eval vs optimizer reverse coverage diff | `0` | roadmap TP-P0-3 |
| WIG `inputFreshnessPass` after rebuild | `true` | TP-P0-2 gate must remain healthy |

## Verification Commands

```bash
content-os/.venv/bin/python -m pytest \
  tests/test_reverse_coverage_helper.py \
  tests/test_opportunity_vector_optimizer.py \
  tests/test_run_eval_freshness_gate.py \
  tests/test_lineage_contract.py \
  -q

content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/core/opportunity-reasoning-report/scripts/build_business_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation \
  --fixture-id wig

content-os/.venv/bin/python skills/shared/eval/scripts/diff_against_baseline.py \
  --current-report projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json \
  --baseline-dir skills/shared/eval/golden_baselines/wig
```

## Out Of Scope

- 不修复 WIG 的重复机会率、own coverage false opportunity 等 L2 红灯。
- 不推进 TP-P0-4 baseline promote。
- 不改机会发现、动作卡、business brief 的业务逻辑。
- 不清理所有历史文档里的 legacy `reverseEvidenceAttachedRate` 表述，本轮只保证运行口径一致。
