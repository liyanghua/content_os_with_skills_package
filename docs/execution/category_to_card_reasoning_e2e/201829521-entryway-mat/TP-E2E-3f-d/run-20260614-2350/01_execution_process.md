# TP-E2E-3f-d Execution Process

## Changes

修改 `skills/core/evidence-pack/scripts/build_evidence_pack.py`：

- 新增 `relative_artifact_path()`，用于记录实际 persona 输入 artifact。
- `persona_candidates_from_doc()` 的 `sourceRef.rawPath` 不再硬编码为 `insight/social_persona_segments.json`。
- `personaIngest.sourceRef` 改为实际输入路径。
- `resolve_artifact_args()` 在 artifact-root 模式下按以下顺序选择 persona：
  1. `insight/social_persona_segments_clean.json`
  2. `insight/social_persona_segments.json`
  3. `content-os/insight/social_persona_segments_clean.json`
  4. `content-os/insight/social_persona_segments.json`

## Test-first Evidence

新增测试：

```text
tests/test_evidence_pack_mapping.py::test_artifact_root_prefers_clean_social_persona_segments
```

红灯结果：旧逻辑选择了 `insight/social_persona_segments.json`，未选择 clean 文件。

绿灯结果：测试通过，完整 `tests/test_evidence_pack_mapping.py` 通过。

## Rebuild Commands

```bash
python3 skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

## Important Note

本任务只修复画像污染和 clean persona 消费路径，不解决动作卡 target object、raw trace 或自有/竞品证明绑定问题。
