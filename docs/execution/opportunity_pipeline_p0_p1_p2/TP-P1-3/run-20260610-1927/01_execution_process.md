# 01 Execution Process

## Summary

本轮按 TDD 执行。先新增失败测试，确认当前实现中 persona 未进入 EvidencePack、normalized matrix 中 `personaFactCount=0`、optimizer 仍依赖 persona side-load。随后将 persona 摄入逻辑移入 EvidencePack，并修改 optimizer 只从 `evidence/evidence_pack.json` 的 `socialPersonaEvidence` blocks 聚合 lane support。

## Implementation Notes

- EvidencePack builder 自动发现 `--artifact-root/insight/social_persona_segments.json`。
- 每个 persona segment 拆成 3 个 aggregate evidence block：
  - `audienceLaneSupport`
  - `scenarioPreference`
  - `contentExpressionPreference`
- `proofPower` 固定为 `context`，不进入 `demandStrength`。
- persona block 的 `joinKeys` 包含 `segmentId`、`laneKey`、`channel=xhs`。
- optimizer 的 `lane_evidence_matrix.personaEvidence[]` 现在来自 EvidencePack blocks，并用 evidenceId 作为 support ref。
- optimizer 的 lineage upstream 不再包含 persona artifact。
- `opportunity-vector-optimizer/SKILL.md` 改为说明 persona 必须先通过 EvidencePack 进入 optimizer。

## Changed Areas

| Area | File or artifact | Change summary |
|---|---|---|
| EvidencePack builder | `skills/core/evidence-pack/scripts/build_evidence_pack.py` | 新增 persona candidate 生成、CLI 参数、自动摄入、quality 统计、lineage upstream |
| Semantic contract | `skills/shared/contracts/evidence_pack.py` | `socialPersonaEvidence` 支持按 `semanticRole` 映射到三类 signalRole |
| Optimizer | `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | 删除 persona artifact side-load，改从 EvidencePack persona blocks 聚合 lane support |
| Optimizer skill docs | `skills/core/opportunity-vector-optimizer/SKILL.md` | 明确 optimizer 不直接消费 persona artifact |
| Tests | `tests/test_evidence_pack_mapping.py` | 覆盖 persona 入 EvidencePack 的 3 类 aggregate blocks |
| Tests | `tests/test_normalized_fact_matrix.py` | 覆盖 EvidencePack persona facts 进入 audience/scenario facts |
| Tests | `tests/test_opportunity_vector_optimizer.py` | 覆盖 optimizer 通过 EvidencePack persona blocks 获得 audience/scenario lanes |
| WIG artifacts | `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/...` | 重建 EvidencePack、normalized matrix、optimizer outputs |

## Commands Run

| Command | Purpose | Result |
|---|---|---|
| `content-os/.venv/bin/python -m pytest tests/test_evidence_pack_mapping.py::test_build_pack_ingests_social_persona_segments_as_aggregate_evidence -q` | RED: persona 未进入 EvidencePack | failed as expected: `len(persona_blocks) == 0` |
| `content-os/.venv/bin/python -m pytest tests/test_normalized_fact_matrix.py::test_normalized_fact_matrix_groups_persona_ingested_by_evidence_pack -q` | RED: matrix 未看到 persona facts | failed as expected: `personaFactCount == 0` |
| `content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py::test_optimizer_uses_evidence_pack_persona_blocks_for_audience_lanes -q` | RED: optimizer 未从 EvidencePack persona blocks 读 support | failed as expected: `socialPersonaSegmentCount == 0` |
| `python3 -m py_compile ...` | 语法检查 | pass |
| `content-os/.venv/bin/python -m pytest tests/test_evidence_pack_mapping.py tests/test_normalized_fact_matrix.py -q` | evidence/matrix 回归 | `22 passed` |
| `content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py -q` | optimizer 回归 | `8 passed` |
| `rg '_load_persona\|social_persona_segments\.json' skills/core/opportunity-vector-optimizer \| wc -l` | side-load 静态验收 | `0` |
| `content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_evidence_pack.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation` | 重建 WIG EvidencePack | pass, `socialPersonaEvidence=3` |
| `content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation` | 重建 WIG normalized matrix | pass, `missingJoinKeyCount=0` |
| `content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation` | 重建 WIG optimizer outputs | pass, `validated=1 duplicateVariants=2` |
| `content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py` | manifest 校验 | `ok: 42 manifests validated` |
| `content-os/.venv/bin/python skills/adapters/hermes_loader.py --check` | Hermes loader 校验 | `ok (check); drift=0` |
| `content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check` | OpenClaw loader 校验 | `ok (check); drift=0` |

## Issues Encountered

| Issue | Cause | Resolution |
|---|---|---|
| 根目录 `python3` 环境无 pytest | `.venv` 指向 Python 3.14 且未安装 pytest | 使用既有 `content-os/.venv/bin/python` 执行测试 |
| `validate_pack` 会误伤 artifact path 中的 `insight` | 禁词检查原来扫完整 evidence block，包括 source path | 将禁词检查收窄到业务可见 text 字段 |
| matrix 测试期望裸 segmentId | 现有 `entityIndex` 约定是 `entityType:value` | 调整为 `userPersona:persona_commute_hair_volume` |

## Decisions Made

- 保持 `social_persona_segments.json` 作为画像 builder 的输出，但 optimizer 不直接读取它。
- EvidencePack 摄入 3 个 block 而不是 1 个 block，便于下游按 signalRole 分组。
- persona 的 `proofPower=context`，防止被误算为 direct demand。
- 不在本轮修改 `evidence_pack_report.html` 的 persona 展示逻辑，因为 TP-P1-3 目标是事实边界收口。
