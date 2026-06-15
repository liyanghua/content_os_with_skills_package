# TP-P1-6 Result Artifacts

## Code Files

- `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py`
- `skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py`
- `skills/shared/eval/metrics_schema.py`
- `skills/shared/eval/scripts/build_run_eval_report.py`
- `skills/shared/contracts/opportunity_optimization_result.py`
- `tests/test_opportunity_vector_optimizer.py`
- `tests/test_opportunity_l2_business_quality_eval.py`

## Generated Artifacts

Artifact root:

`projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation`

Generated or updated:

- `insight/opportunity_vector_matrix.json`
- `insight/opportunity_optimization_result.json`
- `evaluation/opportunity_quality_report.json`
- `evaluation/opportunity_quality_report.html`
- `eval/run_eval_report.json`

## Hashes

| Artifact | SHA256 |
|---|---|
| `insight/opportunity_optimization_result.json` | `75df545bb2f6c0f45ed3e0ff47f1eeb848e8c8b63c7f20a4e05c6937e62eb9b1` |
| `insight/opportunity_vector_matrix.json` | `ff4da234c3e8d5e389a6b2426e694fc09f884b51c77fa294af776941c89de79c` |
| `eval/run_eval_report.json` | `113caf53d150496bc99f94e0d0c3c1f9ac569420c81be5ab8c3a4519922615a7` |

## Opportunity Output Summary

| Opportunity | demandBucket | Action intents |
|---|---|---|
| `lane_opportunity_purchase_entry` | `purchase_entry` | `link_fission`, `title_optimizer`, `content_script` |
| `lane_opportunity_price_barrier` | `price_barrier` | `title_optimizer`, `link_fission`, `detail_page_builder` |
| `lane_opportunity_naturalness_quality` | `naturalness_quality` | `main_image_spec`, `detail_page_builder`, `content_script` |
| `lane_opportunity_hair_problem` | `hair_problem` | `main_image_spec`, `detail_page_builder`, `link_fission` |
| `opportunity_001` | `legacy_recall_anchor` | `modify_product`, `detail_page_builder`, `main_image_spec` |

## Visual List

P1 机会卡可视化列表：

`docs/execution/opportunity_pipeline_p0_p1_p2/P1_opportunity_cards_visual.html`
