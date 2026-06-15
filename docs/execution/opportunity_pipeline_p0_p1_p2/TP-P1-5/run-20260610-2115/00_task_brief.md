# 00 Task Brief

## Metadata

- Task ID: `TP-P1-5`
- Task name: lane-first opportunity discovery + identityKey
- Run ID: `run-20260610-2115`
- Status: `passed`
- Owner: Codex
- Started at: `2026-06-10T20:52:00+08:00`
- Roadmap ref: `docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P1-5`

## Goal

把 `opportunity-vector-optimizer` 的 Discover 阶段从“旧机会卡后处理”升级为“基于 lane space + insight findings 主动发现机会候选”，并让候选、向量、优化分组都带上 `opportunityIdentityKey`。

## Scope

本轮修改范围：

- `opportunity-vector-optimizer` 的 candidate generation / vector / optimization result。
- L2 eval report 对 TP-P1-5 指标的读取。
- WIG g1 artifact root 的 optimizer 相关产物。
- 合同测试与本轮执行文档包。

## Inputs

- `strategy/lane_taxonomy_resolved.json`
- `insight/lane_evidence_matrix.json`
- `insight/insight_findings.json`
- `insight/normalized_fact_matrix.json`
- 兼容输入：`insight/candidate_opportunity_cards.json`

## Outputs

- `insight/lane_opportunity_candidates.json`
- `insight/opportunity_vector_matrix.json`
- `insight/opportunity_optimization_result.json`
- `evaluation/opportunity_quality_report.json`
- `eval/run_eval_report.json`
- `tests/test_opportunity_vector_optimizer.py`
- `tests/test_opportunity_l2_business_quality_eval.py`

## Target Metrics

| Metric | Target | Source |
|---|---:|---|
| `validDistinctOpportunityCount` | `>= 2` | optimizer metrics |
| `distinctOpportunityRate` | `>= 0.70` | optimizer metrics |
| `legacyCardDerivedCandidateRate` | `<= 0.50` | lane candidates quality |
| `qualifiedOpportunityRate` | `>= 0.30` | optimizer metrics |

## Verification Commands

```bash
content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py tests/test_opportunity_l2_business_quality_eval.py tests/test_insight_findings.py tests/test_normalized_fact_matrix.py -q
content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation --fixture-id wig
content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
```

## Out Of Scope

- 不改 business brief 渲染。
- 不改 score-gate 的评分公式。
- 不生成完整动作卡。
- 不把 XHS persona 历史笔记直接当作 `demandStrength`。
- 不 promote golden baseline。
