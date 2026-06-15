# 01 Execution Process

## Summary

本轮新增共享 lineage helper，并在 7 个关键 builder 的主 JSON 输出前注入 `lineage.upstream[]`。实现保持薄层，不改变业务计算、评分、排序、GAP 或 brief 表达逻辑。

## Implementation Notes

- 新增 `skills/shared/contracts/lineage.py`，提供 `build_lineage()` 和 `with_lineage()`。
- lineage 上游项包含 `path / sha256 / generatedAt / artifactType`。
- `path` 优先相对 artifact root 输出，方便后续 freshness gate 比对。
- 不存在的 optional upstream 会被跳过，不写假 ref。
- 7 个 builder 顶部加入 repo root 到 `sys.path`，保证直接运行脚本时可导入 `skills.shared.contracts.lineage`。

## Changed Areas

| Area | File or artifact | Change summary |
|---|---|---|
| shared contract | `skills/shared/contracts/lineage.py` | 新增 lineage dataclass/helper |
| evidence pack | `skills/core/evidence-pack/scripts/build_evidence_pack.py` | `evidence_pack.json` 和 quality report 注入 lineage |
| persona | `skills/core/social-persona-segments/scripts/build_social_persona_segments.py` | `social_persona_segments.json` 注入 lineage |
| optimizer | `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | optimizer 输出 JSON 注入 lineage |
| score gate | `skills/core/opportunity-score-gate/scripts/build_score_gate_result.py` | `score_gate_result.json` 和 score list JSON 注入 lineage |
| blueprint | `skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py` | `execution_blueprint.json` 注入 lineage |
| action plan | `skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py` | `opportunity_action_plan.json` 注入 lineage |
| business brief | `skills/core/opportunity-reasoning-report/scripts/build_business_brief.py` | `business_brief.json` 注入 lineage |
| tests | `tests/test_lineage_contract.py` | 新增 helper 和 builder 接入测试 |

## Commands Run

| Command | Purpose | Result |
|---|---|---|
| `content-os/.venv/bin/python -m pytest tests/test_lineage_contract.py -q` | focused lineage tests | pass, 3 passed |
| `content-os/.venv/bin/python -m py_compile ...` | syntax check for touched scripts | pass |
| `build_evidence_pack.py --artifact-root ...` | rebuild EvidencePack | pass, 3740 blocks |
| `build_social_persona_segments.py --artifact-root ...` | rebuild persona | pass |
| `build_score_gate_result.py --artifact-root ...` | rebuild score gate | pass, overallPass=True |
| `build_opportunity_vector_optimizer.py --artifact-root ...` | rebuild optimizer | pass, validated=1 duplicateVariants=2 |
| `build_execution_blueprint.py --artifact-root ...` | rebuild blueprint | pass, 3 blueprints |
| `build_opportunity_action_plan.py --artifact-root ...` | rebuild action plan | pass, ready=9 blocked=10 skipped=0 |
| `build_business_brief.py --artifact-root ...` | rebuild business brief | pass |
| lineage coverage Python check | verify 7 main JSONs have upstream refs | pass, 1.0000 |
| `build_run_eval_report.py --artifact-root ... --fixture-id wig` | current eval smoke | completed, overallPass=False |

## Issues Encountered

| Issue | Cause | Resolution |
|---|---|---|
| bare `pytest` not found | shell does not expose pytest command | used `content-os/.venv/bin/python -m pytest` |
| broad business brief regression failed | existing fixture expectation hard-codes `缺视觉证据 ×2`; rebuilt g1 action plan now has `缺视觉证据 ×3` | recorded as non-blocking gap for TP-P0-1, not expanded into this task |
| run_eval_report `overallPass=False` | existing L2 issues remain; TP-P0-2 freshness gate not implemented yet | recorded as expected downstream gap |

## Decisions Made

- TP-P0-1 only guarantees主 JSON lineage coverage, not every HTML/MD/rendered report.
- Optional upstream files are skipped rather than recorded as empty refs.
- Broad business brief text drift is not fixed in TP-P0-1 to avoid scope creep.
