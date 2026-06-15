# Execution Process

## Root Cause

入户地垫链路已有企业自有商品池 raw：

`shelf/probe/raw/dataapi_shelf_dim_ind_goods_m.json`

但重建前 `normalized_fact_matrix.json` 中：

- `ownCoverageFacts = 0`
- `competitorFacts = 1508`

说明问题不是没有自有商品数据，而是自有商品池没有进入 EvidencePack 2.0 的统一事实边界。同时，同一个 `goodsId` 可能既在租户商品池，也在市场榜单/价格带里，旧逻辑会把它继续计入竞品事实。

## TDD

新增红灯测试：

- `test_entryway_mat_dataapi_plan_uses_top300_competitor_table`
- `test_dim_ind_goods_probe_is_promoted_to_own_coverage_evidence`
- `test_dataapi_top300_manifest_is_promoted_to_monthly_top_goods_evidence`
- `test_normalized_fact_matrix_excludes_own_goods_from_competitor_facts`

红灯确认后实现：

- 修改 `shelf_collection_plan_dataapi_v2.json`：`monthly_top_goods` 指向 `/data/ads_rpt_category_top300_analysis`，使用 `statist_date`。
- 修改 `build_shelf_evidence_candidates.py`：DataAPI tool 可通过 `legacyToolName` 或 top300 endpoint 命中 monthly top mapper；补 `commodity / main_image_url` 映射。
- 修改 `run_shelf_collection.py`：monthly period 支持 `statist_date`。
- 修改 `build_evidence_pack.py`：从 `shelf/probe/shelf_data_completeness_probe.json` 发现 `dataapi.shelf.dim_ind_goods_m`，读取 raw 并生成 `enterpriseEvidence / own_product`。
- 修改 `build_normalized_fact_matrix.py`：先收集 `ownCoverage` goodsId，再从 `competitorFacts` 排除同 goodsId 的 shelf evidence，并输出 `ownGoodsExcludedFromCompetitorCount`。

## Rebuild

已执行本地重建：

- `build_shelf_evidence_candidates.py`
- `build_evidence_pack.py`
- `build_normalized_fact_matrix.py`
- `build_opportunity_vector_optimizer.py`
- `build_action_evaluation.py`
- `build_opportunity_standard_gate.py`
- `build_opportunity_insight_report.py`
- `build_e2e_business_brief.py`
- `build_runtime_card_artifacts.py`
- `export_open_llm_wiki_project.py`

## Network Attempt

尝试用更新后的采集计划 live 重跑 shelf collection，但外部执行授权被环境侧拦截，未发生真实 DataAPI 请求。本轮没有伪造 top300 raw；执行包将此记录为 gap。
