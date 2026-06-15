# Next Steps

## Immediate

1. 用户在本地允许网络后，重跑 shelf collection，刷新 top300 raw：

```bash
python3 skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --manifest-output projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json \
  --timeout-sec 60
```

2. 刷新 raw 后，从 `build_shelf_evidence_candidates.py` 开始重建。

3. 补跑 `TP-E2E-3d-sku：Own Goods Driven Competitor SKU Binder`：
   - 输入：`ownGoodsIds = 896924077268,983239253951`
   - 接口：`POST /get_sku_info_pro?goods_id_list=${ownGoodsIdsCsv}`
   - 目标：生成自有商品驱动的竞品 SKU/规格/sku_info/销量占比参照，供动作卡绑定 benchmark objects。

4. 继续执行 `TP-E2E-3i：Action-specific Evidence Tightening`。

## Recommended Rebuild After Live Raw

```bash
python3 skills/core/shelf-market-intelligence/scripts/build_shelf_evidence_candidates.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/reasoning/action-evaluation/scripts/build_action_evaluation.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/opportunity-reasoning-report/scripts/build_opportunity_insight_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

## Decision

This run can be accepted as a partial pass for TP-E2E-3d because the code-level and local artifact-level own/competitor binder works. It should not be treated as final data acceptance until top300 live raw is refreshed.
