# Result Artifacts

## Code / Test Changes

| File | Change |
|---|---|
| `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | Category-aware entryway demand buckets, proof slots, action intent wording, failed legacy card ignore gate |
| `skills/core/opportunity-score-gate/scripts/build_score_gate_result.py` | Added optimizer gap fallback when legacy resolved pack is missing |
| `skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py` | Updated lane label validation from `发性/问题` to generic `问题` |
| `tests/test_insight_findings.py` | Added entryway visual proof standard regression |
| `tests/test_opportunity_vector_optimizer.py` | Added entryway demand bucket / legacy ignore regression; updated lane display label from `发性/问题` to `问题` |
| `tests/test_opportunity_score_gate_contract.py` | Added optimizer gap score-gate fallback regression |
| `tests/test_business_brief_contract.py` | Updated expected lane display label to `问题` |

## Generated Artifacts

| Artifact | Status | SHA256 |
|---|---|---|
| `evidence/evidence_pack.json` | generated | `6faf19c5c7a391ca53e06fff4ab7e7e63d9d07dd0e746876c3a714ad2e1e9786` |
| `insight/normalized_fact_matrix.json` | generated | `df447671e277634a6390da928e004e6f6c3078fc1406d7e70dc7b988002afa5a` |
| `insight/insight_findings.json` | generated | see lineage |
| `insight/lane_opportunity_candidates.json` | generated | see lineage |
| `insight/opportunity_optimization_result.json` | generated | `332093dd72546291ef8be582bae6e7957bcd93dc1ff3261e33396671831a4f2a` |
| `opportunity/score_gate_result.json` | generated gap-only | `4fc7f4676c8c03dac9182669336f53aeeaf45809fab45d20763d7a2ac647361e` |
| `opportunity/action_candidate_matrix.json` | generated empty matrix | see lineage |
| `opportunity/action_quality_report.json` | generated | `4c1e05f3e2939de7c2e4bbca3d2204bc97437b5e6cae181aae21b5c944d5e58b` |
| `opportunity/business_brief.html` | generated empty/gap brief | `e7fe8044c145c33983e9a81ad685b4fb2c408eaf9f9c76aec0f835b6de1fc944` |
| `eval/run_eval_report.json` | generated | `2cde373f15bf6ae34775213545a919d91b5d5f5af4870937ce3283ac233d5361` |

## Candidate Opportunity List

These are lane-first candidates, not validated opportunities:

| Opportunity ID | Demand Bucket | Score | Status |
|---|---|---:|---|
| `lane_opportunity_purchase_entry` | `purchase_entry` | `0.3328` | needs proof |
| `lane_opportunity_price_barrier` | `price_barrier` | `0.3328` | needs proof |
| `lane_opportunity_anti_slip_safety` | `anti_slip_safety` | `0.3328` | needs proof |
| `lane_opportunity_water_absorption` | `water_absorption` | `0.3328` | needs proof |
| `lane_opportunity_mud_scraping_clean` | `mud_scraping_clean` | `0.3328` | needs proof |
| `lane_opportunity_door_clearance_size` | `door_clearance_size` | `0.3328` | needs proof |
| `lane_opportunity_easy_clean` | `easy_clean` | `0.3328` | needs proof |
| `lane_opportunity_visual_proof` | `visual_proof` | `0.3328` | needs proof |

All 8 candidates are proxy-only and therefore hidden from formal business brief opportunity/action sections.
