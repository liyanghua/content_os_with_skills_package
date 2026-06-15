# 00 Task Brief

## Metadata

- Task ID: `TP-P0-2`
- Task name: freshness gate 与 L2 schema 字段
- Run ID: `run-20260610-1712`
- Status: passed
- Owner: Codex
- Started at: `2026-06-10T17:12:00+0800`
- Completed at: `2026-06-10T17:24:12+0800`
- Roadmap ref: `docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P0-2`

## Goal

让 `run_eval_report` 能判断关键下游 artifact 是否消费了当前上游 artifact，并把 freshness 作为 L2 前置门槛字段写入报告。

本轮只解决 freshness gate：

- 新增 `inputFreshnessPass`
- 新增 `staleArtifactCount`
- 新增 `staleArtifacts`
- 在 verdict 中新增 `Freshness` 层

## Scope

允许修改：

- `skills/shared/eval/metrics_schema.py`
- `skills/shared/eval/scripts/build_run_eval_report.py`
- `tests/test_run_eval_freshness_gate.py`

允许生成：

- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json`
- `projects/kids-desk-mat/opportunity_tasks/opp-20260528-001/eval/run_eval_report.json`

## Inputs

- TP-P0-1 产出的 `lineage.upstream[]`
- g1 WIG artifact root
- children_desk_mat artifact root

## Outputs

- `RunEvalReport` schema 新增 freshness 字段。
- `build_run_eval_report.py` 新增 `_compute_input_freshness(root)`。
- focused contract tests 覆盖 freshness pass、sha mismatch、missing lineage、optional future artifacts skip。
- 两个 fixture 的 `run_eval_report.json` 均写入 freshness 字段。

## Target Metrics

| Metric | Target | Source |
|---|---:|---|
| `inputFreshnessPass` | `true` for WIG and children_desk_mat | roadmap TP-P0-2 |
| `staleArtifactCount` | `0` for WIG and children_desk_mat | roadmap TP-P0-2 |

## Verification Commands

```bash
content-os/.venv/bin/python -m py_compile \
  skills/shared/eval/metrics_schema.py \
  skills/shared/eval/scripts/build_run_eval_report.py \
  tests/test_run_eval_freshness_gate.py

content-os/.venv/bin/python -m pytest \
  tests/test_run_eval_freshness_gate.py \
  tests/test_lineage_contract.py \
  -q

content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation \
  --fixture-id wig

content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/kids-desk-mat/opportunity_tasks/opp-20260528-001 \
  --fixture-id children_desk_mat
```

## Out Of Scope

- 不修复 WIG 既有 L0/L2 红灯。
- 不实现 TP-P0-3 reverse coverage 单源 helper。
- 不更新 golden baseline。
- 不修改机会卡、动作卡或 business brief 业务逻辑。
