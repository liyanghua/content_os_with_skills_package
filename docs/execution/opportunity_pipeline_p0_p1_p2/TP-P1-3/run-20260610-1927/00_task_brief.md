# 00 Task Brief

## Metadata

- Task ID: TP-P1-3
- Task name: persona 摄入到 evidence-pack
- Run ID: run-20260610-1927
- Status: passed
- Owner: Codex
- Started at: 2026-06-10T19:04:00+0800
- Completed at: 2026-06-10T19:27:44+0800
- Roadmap ref: `docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P1-3`

## Goal

将 XHS 用户画像从 optimizer 的旁路输入收口到 EvidencePack 统一事实边界：`insight/social_persona_segments.json` 先被 evidence-pack 摄入为 `socialPersonaEvidence` aggregate blocks，再由 normalized matrix 和 opportunity-vector-optimizer 通过 EvidencePack 消费。

## Scope

本轮只处理 TP-P1-3：

- EvidencePack 摄入 `insight/social_persona_segments.json`。
- persona segment 拆成三类 aggregate evidence：`audienceLaneSupport`、`scenarioPreference`、`contentExpressionPreference`。
- `normalized_fact_matrix.json` 能看到 persona facts，并进入 audience/scenario 分组。
- `opportunity-vector-optimizer` 不再直接读取 persona artifact。
- WIG g1 真实 artifact 重建到 optimizer 产物。

## Inputs

- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/social_persona_segments.json`
- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evidence/evidence_pack.json`
- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/strategy/category_profile.json`
- `docs/specs/implementation_roadmap_p0_p1_p2.md`

## Outputs

- Updated `skills/core/evidence-pack/scripts/build_evidence_pack.py`
- Updated `skills/shared/contracts/evidence_pack.py`
- Updated `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py`
- Updated `skills/core/opportunity-vector-optimizer/SKILL.md`
- Updated tests:
  - `tests/test_evidence_pack_mapping.py`
  - `tests/test_normalized_fact_matrix.py`
  - `tests/test_opportunity_vector_optimizer.py`
- Rebuilt WIG artifacts:
  - `evidence/evidence_pack.json`
  - `evidence/evidence_quality_report.json`
  - `insight/normalized_fact_matrix.json`
  - `insight/lane_evidence_matrix.json`
  - `insight/lane_opportunity_candidates.json`
  - `insight/opportunity_vector_matrix.json`
  - `insight/opportunity_optimization_result.json`
  - `evaluation/opportunity_quality_report.json`
  - `evaluation/opportunity_quality_report.html`

## Target Metrics

| Metric | Target | Source |
|---|---:|---|
| `vectorOptimizerPersonaSideloadCount` | `0` | `rg '_load_persona\|social_persona_segments\.json' skills/core/opportunity-vector-optimizer \| wc -l` |
| `personaEvidenceBlockCount` | `>= 3` | `evidence/evidence_pack.json.quality.personaIngest` |
| `personaFactCount` | `>= 3` | `insight/normalized_fact_matrix.json.quality` |
| `missingJoinKeyCount` | `0` | `insight/normalized_fact_matrix.json.quality` |
| optimizer validated opportunities | no regression | `insight/opportunity_optimization_result.json` |

## Verification Commands

```bash
content-os/.venv/bin/python -m pytest \
  tests/test_evidence_pack_mapping.py \
  tests/test_normalized_fact_matrix.py \
  tests/test_opportunity_vector_optimizer.py -q

rg '_load_persona|social_persona_segments\.json' skills/core/opportunity-vector-optimizer | wc -l

content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
```

## Out Of Scope

- 不改 XHS 画像采集实现。
- 不改 `social_persona_segments.json` builder 的画像聚合逻辑。
- 不实施 TP-P1-4 `insight_findings`。
- 不让 persona 进入 `demandStrength` 或 direct demand。
- 不改 business brief 表达层。
