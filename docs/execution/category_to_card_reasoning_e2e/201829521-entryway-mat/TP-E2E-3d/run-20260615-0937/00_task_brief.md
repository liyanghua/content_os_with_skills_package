# TP-E2E-3d Task Brief

Task: `TP-E2E-3d：Own/Competitor Proof Gap Binder`

Run: `run-20260615-0937`

Category: `入户地垫 / 201829521 / 家居饰品`

## Scope

本轮只解决自有商品和竞品证明绑定问题：

- 竞品表切换到 DataAPI `/data/ads_rpt_category_top300_analysis`。
- EvidencePack 摄入 `dim_ind_goods_m` 租户商品池，生成 `enterpriseEvidence / own_product / ownCoverage`。
- normalized fact matrix 把同一 `goodsId` 的自有商品从 `competitorFacts` 排除。
- 重建后续链路，观察机会与动作卡变化。

## Inputs

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/evidence/evidence_pack.json`

## Target Outputs

- `shelf/shelf_evidence_candidates.json`
- `evidence/evidence_pack.json`
- `insight/normalized_fact_matrix.json`
- `insight/insight_findings.json`
- `insight/opportunity_optimization_result.json`
- `opportunity/action_candidate_matrix.json`
- `opportunity/action_quality_report.json`
- `opportunity/opportunity_standard_gate.json`
- `opportunity/opportunity_insight_report.html`
- `opportunity/business_brief.html`

## Acceptance

- `ownCoverageFacts > 0`
- `enterpriseEvidence > 0`
- `ownGoodsExcludedFromCompetitorCount > 0`
- action candidate target objects include real own `goodsId`
- validators pass for optimizer, action evaluation, standard gate, insight report, business brief, runtime cards and open_llm_wiki export

## Non-goals

- 不解决动作专属依据过宽问题；该问题进入 `TP-E2E-3i`。
- 不人工制造正式机会；标准门槛仍按真实数据和规则输出。
- 不在网络授权失败时伪造 top300 live raw。
