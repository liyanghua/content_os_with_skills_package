# 00 Task Brief

## Metadata

- Task ID: TP-P1-4a-1
- Task name: 需求词抽取清洗与业务词优先级
- Run ID: run-20260610-2042
- Status: passed
- Owner: Codex
- Started at: 2026-06-10T20:26:00+0800
- Completed at: 2026-06-10T20:42:00+0800
- Roadmap ref: `docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P1-4`
- Derived from: `docs/execution/opportunity_pipeline_p0_p1_p2/TP-P1-4/run-20260610-2025/06_derived_task_packages.md#TP-P1-4a-1`

## Goal

修复 `demandConcentrations` 抽取表情/语气 token 的问题，让需求集中点稳定输出业务需求词、痛点词和任务词，避免 TP-P1-5 的 `demandCluster / painJob / opportunityIdentityKey` 被噪声词牵引。

## Scope

本轮只处理 TP-P1-4a-1：

- 新增情绪/表情/语气停用词表。
- 新增业务需求词优先词表。
- `demandConcentration` 输出：
  - `businessDemandTerms[]`
  - `filteredNoiseTerms[]`
  - `termEvidenceStats[]`
- 新增测试覆盖“表情词高频但不得进入需求 summary”。
- WIG g1 真实产物重建 `insight/insight_findings.json`。

## Inputs

- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/normalized_fact_matrix.json`
- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/insight_findings.json`
- `docs/execution/opportunity_pipeline_p0_p1_p2/TP-P1-4/run-20260610-2025/06_derived_task_packages.md`
- `docs/specs/implementation_roadmap_p0_p1_p2.md`

## Outputs

- Updated `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py`
- Updated `tests/test_insight_findings.py`
- Updated `skills/shared/schemas.md`
- Rebuilt `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/insight_findings.json`
- Rebuilt optimizer downstream JSON touched by build:
  - `insight/opportunity_optimization_result.json`
  - `insight/opportunity_vector_matrix.json`
  - `insight/lane_evidence_matrix.json`
  - `insight/lane_opportunity_candidates.json`
  - `evaluation/opportunity_quality_report.json`
  - `evaluation/opportunity_quality_report.html`

## Target Metrics

| Metric | Target | Source |
|---|---:|---|
| `demandSummaryNoiseLeakageCount` | `0` | `demandConcentrations[0].summary` |
| `businessDemandTermsCount` | `>= 3` | `demandConcentrations[0].businessDemandTerms` |
| `filteredNoiseTermsCount` | `> 0` | `demandConcentrations[0].filteredNoiseTerms` |
| `termEvidenceStatsCount` | `> 0` | `demandConcentrations[0].termEvidenceStats` |
| WIG purchase barriers | `>= 1` | `insight_findings.json` |
| WIG keyword signals | `>= 3` | `insight_findings.json` |
| optimizer validated opportunities | no regression | `opportunity_optimization_result.json` |

## Verification Commands

```bash
content-os/.venv/bin/python -m pytest \
  tests/test_insight_findings.py \
  tests/test_normalized_fact_matrix.py \
  tests/test_opportunity_vector_optimizer.py -q

content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

jq '.demandConcentrations[0] | {summary,businessDemandTerms,filteredNoiseTerms,termEvidenceStats:(.termEvidenceStats[0:3])}' \
  projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/insight_findings.json

content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
```

## Out Of Scope

- 不实现 TP-P1-5 lane-first discovery。
- 不改变 score gate。
- 不生成 action card。
- 不改 business brief 表达层。
- 不做完整中文分词/LLM 语义抽取；本轮先用可解释规则和业务词优先级完成前置清洗。
