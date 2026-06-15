# Shelf Data Completeness Probe

- 类目：入户地垫 / 201829521
- 生成时间：2026-06-14T01:38:42.015767+00:00
- 边界：本报告只判断接口可用性，不生成机会卡、动作卡或评分。

## Summary

| Metric | Value |
|---|---:|
| `probeRunnerImplemented` | True |
| `candidateEndpointCount` | 34 |
| `probeAttemptCoverageRate` | 1.0 |
| `availableEndpointCount` | 9 |
| `emptyEndpointCount` | 14 |
| `parameterErrorEndpointCount` | 10 |
| `apiErrorEndpointCount` | 1 |
| `failedEndpointCount` | 0 |
| `skippedMissingDependencyCount` | 0 |
| `gapReasonCoverageRate` | 1.0 |
| `downstreamRoleCoverageRate` | 1.0 |
| `nonDataEndpointUrlCalibrationCoverageRate` | 1.0 |
| `parameterErrorMisclassifiedCount` | 0 |
| `apiErrorMisclassifiedCount` | 0 |
| `ownGoodsSeedResolved` | True |
| `ownGoodsMarketGoodsMixingCount` | 1 |
| `probeStatusTaxonomyCoverageRate` | 1.0 |
| `sampleDataSubstitutionCount` | 0 |
| `rawSecretLeakageCount` | 0 |

## Endpoint Matrix

| Group | Tool | Status | Records | Role | Stage |
|---|---|---:|---:|---|---|
| category_metric_context | `dataapi.shelf.category_analysis_y` | parameter_error | 0 | category_context | now |
| category_metric_context | `dataapi.shelf.category_analysis_m` | available | 1 | category_context | now |
| category_metric_context | `dataapi.shelf.category_growth_stats_y` | parameter_error | 0 | category_context | next_phase |
| category_metric_context | `dataapi.shelf.page_module_metric_d` | empty_data | 0 | metric_availability | now |
| category_metric_context | `dataapi.shelf.data_source_cate_trade_d` | available | 1 | metric_availability | now |
| competition_benchmark | `dataapi.shelf.competition_pattern_analysis_v3` | available | 2 | competitor_benchmark | now |
| competition_benchmark | `dataapi.shelf.shop_competition_pattern_analysis_v3` | available | 2000 | competitor_benchmark | now |
| competition_benchmark | `dataapi.shelf.ads_cust_competition_pattern_m` | available | 2 | own_competition_position | now |
| competition_benchmark | `dataapi.shelf.dim_ind_goods_m` | available | 2 | competitor_goods_dimension | next_phase |
| competition_benchmark | `dataapi.shelf.ads_shop_analysis_m` | parameter_error | 0 | shop_competition_structure | next_phase |
| competition_benchmark | `dataapi.shelf.category_top300_analysis` | empty_data | 0 | top_goods_structure | now |
| own_goods_operation | `dataapi.shelf.goods_list_by_user_ids` | parameter_error | 0 | own_goods_inventory | now |
| own_goods_operation | `dataapi.shelf.agent_dim_goods_shop_basic_all` | empty_data | 0 | own_goods_inventory | now |
| own_goods_operation | `dataapi.shelf.mature_plan_agg_nd` | empty_data | 0 | own_operation_metrics | now |
| own_goods_operation | `dataapi.shelf.goods_fact_item_summary_d` | parameter_error | 0 | own_operation_metrics | now |
| own_goods_operation | `dataapi.shelf.agent_goods_id_fact_item_summary_d` | empty_data | 0 | own_operation_metrics | now |
| own_goods_operation | `dataapi.shelf.goods_fact_item_summary_nd` | empty_data | 0 | own_operation_metrics | next_phase |
| own_goods_operation | `dataapi.shelf.goods_task_cm` | empty_data | 0 | own_operation_metrics | now |
| own_goods_operation | `dataapi.shelf.goods_task_cw` | empty_data | 0 | own_operation_metrics | now |
| product_proof | `dataapi.shelf.get_main_image_info` | available | 6 | visual_proof | action_phase |
| product_proof | `dataapi.shelf.main_detail_analysis` | available | 1 | detail_page_proof | action_phase |
| product_proof | `dataapi.shelf.ecommerce_visual_analysis_m` | parameter_error | 0 | visual_proof | action_phase |
| product_proof | `dataapi.shelf.goods_visual_analysis_m` | empty_data | 0 | visual_proof | action_phase |
| product_proof | `dataapi.shelf.ec_goods_visual_analysis_m` | empty_data | 0 | visual_proof | action_phase |
| review_question | `dataapi.shelf.positive_comment_data` | empty_data | 0 | review_positive_evidence | action_phase |
| review_question | `dataapi.shelf.product_comment_content2` | parameter_error | 0 | purchase_barrier_review | action_phase |
| review_question | `dataapi.shelf.product_question_content2` | parameter_error | 0 | purchase_barrier_question | action_phase |
| review_question | `dataapi.shelf.taotian_comment_keywords` | empty_data | 0 | review_keyword_evidence | action_phase |
| traffic_link_validation | `dataapi.shelf.ads_ad_flow_goods_7d` | empty_data | 0 | traffic_validation | action_phase |
| traffic_link_validation | `dataapi.shelf.ads_ad_flow_plan_goods_promotion_7d` | api_error | 0 | traffic_validation | action_phase |
| traffic_link_validation | `dataapi.shelf.ads_ad_flow_plan_goods_keyword_7d` | available | 2 | traffic_validation | action_phase |
| traffic_link_validation | `dataapi.shelf.goods_ad_data_summary` | empty_data | 0 | traffic_validation | action_phase |
| traffic_link_validation | `dataapi.shelf.goods_wxt_goods_ad_data_sr` | parameter_error | 0 | traffic_validation | action_phase |
| traffic_link_validation | `dataapi.shelf.goods_promotion_paid_metrics_summary_d` | parameter_error | 0 | traffic_validation | action_phase |

## Gaps

- `dataapi.shelf.category_analysis_y`: Request parameter error Required parameters:business_date Does not exist
- `dataapi.shelf.category_growth_stats_y`: Request parameter error Required parameters:business_date Does not exist
- `dataapi.shelf.page_module_metric_d`: Response contains no data.result rows.
- `dataapi.shelf.ads_shop_analysis_m`: Request parameter error Required parameters:business_date Does not exist
- `dataapi.shelf.category_top300_analysis`: Response contains no data.result rows.
- `dataapi.shelf.goods_list_by_user_ids`: Request parameter error Required parameters:userIdList Does not exist
- `dataapi.shelf.agent_dim_goods_shop_basic_all`: Response contains no data.result rows.
- `dataapi.shelf.mature_plan_agg_nd`: Response contains no data.result rows.
- `dataapi.shelf.goods_fact_item_summary_d`: Request parameter error Required parameters:userIdList Does not exist
- `dataapi.shelf.agent_goods_id_fact_item_summary_d`: Response contains no data.result rows.
- `dataapi.shelf.goods_fact_item_summary_nd`: 返回示例为空对象；返回字段说明为空; Response contains no data.result rows.
- `dataapi.shelf.goods_task_cm`: Response contains no data.result rows.
- `dataapi.shelf.goods_task_cw`: Response contains no data.result rows.
- `dataapi.shelf.ecommerce_visual_analysis_m`: 返回示例为空对象; Request parameter error Required parameters:top_type Does not exist
- `dataapi.shelf.goods_visual_analysis_m`: 返回示例为空对象；返回字段说明为空; Response contains no data.result rows.
- `dataapi.shelf.ec_goods_visual_analysis_m`: 返回示例为空对象; Response contains no data.result rows.
- `dataapi.shelf.positive_comment_data`: Response contains no data.result rows.
- `dataapi.shelf.product_comment_content2`: Request parameter error Required parameters:goods_id_list Does not exist
- `dataapi.shelf.product_question_content2`: Request parameter error Required parameters:goods_id_list Does not exist
- `dataapi.shelf.taotian_comment_keywords`: Response contains no data.result rows.
- `dataapi.shelf.ads_ad_flow_goods_7d`: Response contains no data.result rows.
- `dataapi.shelf.ads_ad_flow_plan_goods_promotion_7d`: Non-JSON response for cust/ads_ad_flow_plan_goods_promotion_7d (status=200, contentType=application/cbor): responseHead='�dcodea1cmsgxMRequest processing failed; nested exception is java.lang.NullPointerExceptionddata��'
- `dataapi.shelf.goods_ad_data_summary`: Response contains no data.result rows.
- `dataapi.shelf.goods_wxt_goods_ad_data_sr`: Request parameter error Required parameters:statist_date Does not exist
- `dataapi.shelf.goods_promotion_paid_metrics_summary_d`: Request parameter error Required parameters:goods_id Does not exist
