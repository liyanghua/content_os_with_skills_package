# Execution Process

## 实施摘要

本轮按 TDD 执行，先新增红灯测试，再实现 proof binder。

关键实现：

- 在 `build_shelf_evidence_candidates.py` 中新增入口地垫 proof standards：
  - 防滑、吸水、刮泥除尘、尺寸适配、门缝高度、易清洁、材质、颜值风格。
- 新增 `own_competitor_proof_matrix.json`：
  - 对比自有商品池和竞品/top 商品文本中的 proof standard 命中。
  - 过滤自有商品，避免把自有 top 商品当作竞品。
  - 对 competitor 强覆盖、own 弱覆盖或未覆盖的项生成 proof gap。
- 将 proof gap 追加为 `gapEvidence / own_competitor_proof_gap` candidate。
- 扩展 EvidencePack 语义映射：
  - `own_competitor_proof_gap -> reverseEvidence / reverse`。
  - joinKeys 增加 `proofKey`。
- normalized matrix 增加 proof gap 文本字段，使 `proofLabel/gapReason` 进入可计算 textTerms。
- 修复真实链路问题：
  - `raw_shelf_manifest` 不含自有商品时，从 probe 的 `dim_ind_goods_m` 补入 own product candidates。
  - EvidencePack 的 expected shelf candidates 不再把 probe own goods 误算为 raw supplement。
- 修复验证工具：
  - `validate_e2e_business_brief.py` 支持正式机会 brief，而不是写死 validatedOpportunities 必须为空。
  - `build_goal_70_action_audit.py` 支持 E2E brief 的 `opportunityGroups.validatedOpportunities` dict 路径。

## 执行命令

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_shelf_evidence_candidates_full_contract.py tests/test_evidence_pack_mapping.py tests/test_normalized_fact_matrix.py tests/test_e2e_business_brief_direct_renderer.py tests/test_entryway_goal_70_action_audit.py -q
```

结果：`41 passed`

```bash
python3 skills/core/shelf-market-intelligence/scripts/build_shelf_evidence_candidates.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/evidence-pack/scripts/build_evidence_pack.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/reasoning/action-evaluation/scripts/build_action_evaluation.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_opportunity_insight_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

结果：全部成功写出目标产物。

```bash
python3 skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_standard_gate.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/validate_opportunity_insight_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/validate_e2e_business_brief.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

结果：全部通过。

```bash
python3 skills/shared/eval/scripts/build_goal_70_action_audit.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

结果：exit code `1`，符合预期；正式机会指标已通过，但动作专属指标仍失败。

```bash
python3 skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 --fixture-id entryway_mat_201829521
```

结果：`overallPass=False`，L2 机会质量改善，动作和旧 briefQuality 仍未完成。
