# Result Artifacts

## Code And Config

- `skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py`
- `skills/core/shelf-market-intelligence/scripts/build_shelf_evidence_candidates.py`
- `skills/core/evidence-pack/scripts/build_evidence_pack.py`
- `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py`
- `tests/test_shelf_collection_runner_contract.py`
- `tests/test_evidence_pack_mapping.py`
- `tests/test_normalized_fact_matrix.py`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json`

## Generated Artifacts

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_evidence_candidates.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/evidence/evidence_pack.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/evidence/evidence_quality_report.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/normalized_fact_matrix.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/insight_findings.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/opportunity_optimization_result.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/action_candidate_matrix.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/action_quality_report.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/opportunity_standard_gate.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/opportunity_insight_report.html`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.html`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/reasoning/card_reasoning_quality_report.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/open_llm_wiki_project/`

## Key Artifact Values

Shelf candidates:

- `candidateCount = 2502`
- `dataapi.growth.monthly_top_goods.candidateCount = 300`
- `dataapi.growth.price_band_goods.candidateCount = 1508`

EvidencePack:

- `evidenceCount = 2645`
- `enterpriseEvidence = 2`
- `ownGoodsSupplementCount = 2`
- `semanticCoverage.fieldCoverageRate = 1.0`
- `semanticCoverage.missingJoinKeyCount = 0`

Normalized matrix:

- `factRowCount = 2645`
- `ownCoverageFacts = 2`
- `competitorFacts = 2488`
- `ownGoodsExcludedFromCompetitorCount = 9`

Own goods now bound:

- `896924077268`
- `983239253951`
