# 00 Task Brief

## Metadata

- Task ID: TP-P0-1
- Task name: lineage 契约与产物写入
- Run ID: run-20260610-1617
- Status: partial_pass
- Owner: Codex
- Started at: 2026-06-10T16:17:00+0800
- Completed at: 2026-06-10T16:51:09+0800
- Roadmap ref: `docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P0-1lineage-契约与产物写入`

## Goal

让 7 个关键 builder 的主 JSON 产物写入 `lineage.upstream[]`，为 TP-P0-2 的 freshness gate 提供输入。

## Scope

本轮只覆盖主 JSON 产物：

- `evidence/evidence_pack.json`
- `insight/social_persona_segments.json`
- `insight/opportunity_optimization_result.json`
- `opportunity/score_gate_result.json`
- `blueprints/execution_blueprint.json`
- `opportunity/opportunity_action_plan.json`
- `opportunity/business_brief.json`

HTML/MD 展示产物不强制写入 lineage。

## Inputs

- `docs/specs/implementation_roadmap_p0_p1_p2.md`
- g1 artifact root: `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation`
- 7 个 builder 当前读取的上游 artifact。

## Outputs

- `skills/shared/contracts/lineage.py`
- `tests/test_lineage_contract.py`
- 7 个 builder 主 JSON 写盘前注入 `lineage.upstream[]`
- g1 对应主 JSON 产物已重建

## Target Metrics

| Metric | Target | Source |
|---|---:|---|
| `lineageBlockCoverageRate` | `1.0` | roadmap TP-P0-1 |

## Verification Commands

```bash
content-os/.venv/bin/python -m pytest tests/test_lineage_contract.py -q
content-os/.venv/bin/python -m py_compile skills/shared/contracts/lineage.py ...
content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation --fixture-id wig
```

## Out Of Scope

- 不实现 freshness gate；这是 TP-P0-2。
- 不统一 reverseEvidenceCoverageRate；这是 TP-P0-3。
- 不调整业务简报 blockedTodos 文案。
- 不 promote golden baseline。
