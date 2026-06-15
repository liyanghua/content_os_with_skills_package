# 01 Execution Process

## Summary

本轮把 TP-P0-2 的 freshness gate 落到 `run_eval_report`：报告现在可以独立回答“当前 L2 指标是否基于最新上游 artifact”。实现通过 `lineage.upstream[]` 递归检查上游 path、sha256 和 mtime。

## Implementation Notes

- `inputFreshnessPass/staleArtifactCount/staleArtifacts` 放在 `RunEvalReport` 顶层。原因：freshness 是前置门槛，不属于某一个 L0/L1/L2 子指标。
- 新增 `Freshness` verdict，并放在 verdicts 第一项。freshness 失败时，`overallPass=false`，同时 `staleArtifacts` 给出具体原因。
- freshness 只检查已存在的关键 lineage-aware artifacts。未来产物如 `normalized_fact_matrix`、`insight_findings`、`action_quality_report` 若不存在，不会导致当前 fixture 误判 stale。
- 检查逻辑递归跟随 upstream lineage；若上游 artifact 自身也带 lineage，会继续检查上游的上游。
- 判断项包括 JSON 可读、存在非空 `lineage.upstream[]`、upstream path 存在、sha256 匹配、downstream mtime 不早于 upstream mtime。

## Changed Areas

| Area | File or artifact | Change summary |
|---|---|---|
| Schema | `skills/shared/eval/metrics_schema.py` | `RunEvalReport` 新增 `inputFreshnessPass/staleArtifactCount/staleArtifacts` |
| Eval builder | `skills/shared/eval/scripts/build_run_eval_report.py` | 新增 freshness artifact 枚举、递归检查 helper、`Freshness` verdict |
| Tests | `tests/test_run_eval_freshness_gate.py` | 新增 5 个 focused tests |
| WIG eval | `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json` | 重新生成，freshness pass |
| Children eval | `projects/kids-desk-mat/opportunity_tasks/opp-20260528-001/eval/run_eval_report.json` | 重新生成，freshness pass |

## Commands Run

| Command | Purpose | Result |
|---|---|---|
| `content-os/.venv/bin/python -m py_compile skills/shared/eval/metrics_schema.py skills/shared/eval/scripts/build_run_eval_report.py tests/test_run_eval_freshness_gate.py` | 语法检查 | pass |
| `content-os/.venv/bin/python -m pytest tests/test_run_eval_freshness_gate.py -q` | focused freshness tests | `5 passed` |
| `content-os/.venv/bin/python -m pytest tests/test_run_eval_freshness_gate.py tests/test_lineage_contract.py -q` | P0-1 + P0-2 focused regression | `8 passed` |
| `content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation --fixture-id wig` | WIG freshness fixture validation | pass, `overallPass=False` due non-scope L0/L2 |
| `content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/kids-desk-mat/opportunity_tasks/opp-20260528-001 --fixture-id children_desk_mat` | children_desk_mat freshness fixture validation | pass, `overallPass=False` due non-scope L0/L1/L2 |

## Issues Encountered

| Issue | Cause | Resolution |
|---|---|---|
| 初版 focused test 认为 `evidence_pack.json` 可作为无 lineage 的上游 | TP-P0-1 已把 `evidence_pack` 也定义为关键 lineage artifact，因此无 lineage 的 evidence_pack 应该 stale | 将 test fixture 改为 `raw_manifest -> evidence_pack -> business_brief` 三段真实链路 |
| `overallPass=false` 容易误读为 TP-P0-2 失败 | 当前整体报告仍包含 L0/L1/L2 旧红灯 | 在执行文档中单独记录 freshness 指标已通过，overall 旧红灯不属于本 TP |

## Decisions Made

- 不把缺失的未来 P1/P2 artifacts 判为 freshness fail，避免 children_desk_mat 这类 partial fixture 被未来产物误伤。
- 不在本轮实现 NorthStar `not_available` 聚合字段，因为当前 schema 尚无 NorthStar 聚合节点；先以顶层 freshness 字段和 `Freshness` verdict 形成 gate。
- 不修复 WIG 的 L0/L2 红灯，它们会进入 TP-P0-3、TP-P0-4 或后续 P1/P2。
