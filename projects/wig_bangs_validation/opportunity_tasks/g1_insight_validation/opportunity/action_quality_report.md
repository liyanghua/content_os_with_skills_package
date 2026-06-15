# Action Quality Report

## Summary

- phase: `TP-P2-3-action-quality-report`
- actionCandidateCount: `15`
- visibleActionCardCount: `15`
- distinctOpportunityCount: `5`

## Metrics

| Metric | Value |
|---|---:|
| `actionReadyOpportunityRate` | `1.0` |
| `actionSpecificityRate` | `0.7333` |
| `targetObjectSpecificityRate` | `1.0` |
| `validationMetricCoverageRate` | `1.0` |
| `missingDataExplicitRate` | `0.0` |
| `reusedRationaleRate` | `0.0` |
| `standaloneActionLeakageCount` | `0` |
| `actionEvidenceOverlapRate` | `0.2667` |

## Readiness Distribution

| Readiness | Count |
|---|---:|
| `action_ready` | `15` |
| `proof_ready` | `0` |
| `data_needed` | `0` |
| `blocked` | `0` |

## Actions

| Action | Type | Readiness | Specificity | Hidden Reason |
|---|---|---|---|---|
| `lane_opportunity_purchase_entry::link_fission` | `link_fission` | `action_ready` | `action_specific` | `` |
| `lane_opportunity_purchase_entry::title_optimizer` | `title_optimizer` | `action_ready` | `needs_action_specific_proof` | `` |
| `lane_opportunity_purchase_entry::content_script` | `content_script` | `action_ready` | `needs_action_specific_proof` | `` |
| `lane_opportunity_price_barrier::title_optimizer` | `title_optimizer` | `action_ready` | `needs_action_specific_proof` | `` |
| `lane_opportunity_price_barrier::link_fission` | `link_fission` | `action_ready` | `action_specific` | `` |
| `lane_opportunity_price_barrier::detail_page_builder` | `detail_page_builder` | `action_ready` | `action_specific` | `` |
| `lane_opportunity_naturalness_quality::main_image_spec` | `main_image_spec` | `action_ready` | `action_specific` | `` |
| `lane_opportunity_naturalness_quality::detail_page_builder` | `detail_page_builder` | `action_ready` | `action_specific` | `` |
| `lane_opportunity_naturalness_quality::content_script` | `content_script` | `action_ready` | `needs_action_specific_proof` | `` |
| `lane_opportunity_hair_problem::main_image_spec` | `main_image_spec` | `action_ready` | `action_specific` | `` |
| `lane_opportunity_hair_problem::detail_page_builder` | `detail_page_builder` | `action_ready` | `action_specific` | `` |
| `lane_opportunity_hair_problem::link_fission` | `link_fission` | `action_ready` | `action_specific` | `` |
| `opportunity_001::modify_product` | `modify_product` | `action_ready` | `action_specific` | `` |
| `opportunity_001::detail_page_builder` | `detail_page_builder` | `action_ready` | `action_specific` | `` |
| `opportunity_001::main_image_spec` | `main_image_spec` | `action_ready` | `action_specific` | `` |

## Evidence Overlap Diagnostics

| Action | Type | Overlap Refs | Recommended Fix |
|---|---|---|---|
| `lane_opportunity_purchase_entry::title_optimizer` | `title_optimizer` | `ev_00003, ev_00004, ev_00005, ev_00006, ev_00007, ev_00008, ev_00009, ev_00010` | 补动作专属证据，避免用机会依据替代动作依据 |
| `lane_opportunity_purchase_entry::content_script` | `content_script` | `ev_00003, ev_00004, ev_00005, ev_00006, ev_00007, ev_00008, ev_00009, ev_00010` | 补动作专属证据，避免用机会依据替代动作依据 |
| `lane_opportunity_price_barrier::title_optimizer` | `title_optimizer` | `ev_00003, ev_00004, ev_00005, ev_00006, ev_00007, ev_00008, ev_00009, ev_00010` | 补动作专属证据，避免用机会依据替代动作依据 |
| `lane_opportunity_naturalness_quality::content_script` | `content_script` | `ev_00003, ev_00004, ev_00005, ev_00006, ev_00007, ev_00008, ev_00009, ev_00010` | 补动作专属证据，避免用机会依据替代动作依据 |
