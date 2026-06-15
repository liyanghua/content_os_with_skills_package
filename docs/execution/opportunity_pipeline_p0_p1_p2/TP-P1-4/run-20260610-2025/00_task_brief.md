# 00 Task Brief

## Metadata

- Task ID: TP-P1-4
- Task name: insight_findings 产物
- Run ID: run-20260610-2025
- Status: passed
- Owner: Codex
- Started at: 2026-06-10T19:31:00+0800
- Completed at: 2026-06-10T20:25:00+0800
- Roadmap ref: `docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P1-4`

## Goal

从 `insight/normalized_fact_matrix.json` 生成机器可读洞察产物 `insight/insight_findings.json`，为 TP-P1-5 的 lane-first opportunity discovery 提供结构化 finding。

本轮必须保持边界：

- keyword/shelf 只进入 proxy finding，不进入 direct demand。
- 不输出 opportunity score。
- 不输出 action card。
- 不改变现有机会分组逻辑。

## Scope

本轮只处理 TP-P1-4：

- 在 `opportunity-vector-optimizer` 内新增 `discover_findings(matrix)` 子流程。
- 让 optimizer 输出 `insight/insight_findings.json`。
- 给 normalized fact row 增加 `factPayload`，便于后续从矩阵消费结构化画像/关键词字段，不再绕回 raw/persona 文件。
- 更新 optimizer validator、skill manifest、OpenClaw descriptor 和 shared schema。
- 新增合同测试 `tests/test_insight_findings.py`。
- 在 WIG g1 真实 artifact root 上重建 normalized matrix 和 optimizer 产物。

## Inputs

- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/normalized_fact_matrix.json`
- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evidence/evidence_pack.json`
- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/candidate_opportunity_cards.json`
- `docs/specs/implementation_roadmap_p0_p1_p2.md`
- `docs/specs/unified_evidence_model_p1_design.md`

## Outputs

- Updated `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py`
- Updated `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py`
- Updated `skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py`
- Updated `skills/core/opportunity-vector-optimizer/skill_manifest.json`
- Updated `skills/core/opportunity-vector-optimizer/openclaw.yaml`
- Updated `skills/core/opportunity-vector-optimizer/SKILL.md`
- Updated `skills/shared/schemas.md`
- Added `tests/test_insight_findings.py`
- Generated `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/insight_findings.json`
- Rebuilt WIG optimizer artifacts:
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
| `wig.insightFindings.purchaseBarrierCount` | `>= 1` | `insight/insight_findings.json.quality` |
| `wig.insightFindings.keywordDemandSignalCount` | `>= 3` | `insight/insight_findings.json.quality` |
| `keywordProxyBoundaryPass` | `true` | keyword finding `proxyOnly=true` and absent from direct demand findings |
| `opportunityScoreLeakageCount` | `0` | `insight/insight_findings.json` |
| `actionCardLeakageCount` | `0` | `insight/insight_findings.json` |
| optimizer validated opportunities | no regression | `insight/opportunity_optimization_result.json` |

## Verification Commands

```bash
content-os/.venv/bin/python -m pytest tests/test_insight_findings.py -q

content-os/.venv/bin/python -m pytest \
  tests/test_insight_findings.py \
  tests/test_normalized_fact_matrix.py \
  tests/test_opportunity_vector_optimizer.py -q

content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

jq '{purchaseBarriers:(.purchaseBarriers | length), keywordDemandSignals:(.keywordDemandSignals | length), quality:.quality}' \
  projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/insight_findings.json

content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
```

## Out Of Scope

- 不实施 TP-P1-5 lane-first candidate generation。
- 不让 `insight_findings.json` 改写机会分数、机会分组或 action plan。
- 不改 business brief 渲染。
- 不新增独立 `insight-report` skill。
- 不从 raw/persona artifact 旁路读取画像；画像结构化字段通过 normalized matrix 的 `factPayload` 消费。
