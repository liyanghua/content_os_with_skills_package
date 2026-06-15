# Result Artifacts

## Code Artifacts

- `skills/core/data-collection/scripts/collect_xhs_content_tikhub.py`
- `skills/core/content-category-aggregation/scripts/build_content_category_candidates.py`
- `skills/core/data-collection/scripts/validate_mediacrawler_manifest.py`
- `skills/core/data-collection/skill_manifest.json`
- `skills/core/content-category-aggregation/skill_manifest.json`
- `skills/core/data-collection/SKILL.md`
- `skills/core/content-category-aggregation/SKILL.md`
- `tests/test_xhs_content_collection_tikhub.py`

## Expected Runtime Artifacts

Not generated in this run because live network collection was blocked by sandbox approval:

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/xhs_content_notes_2026-06-14.jsonl`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/xhs_note_comments_2026-06-14.jsonl`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/xhs_content_raw_manifest.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/category/category_content_manifest.json`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/category/content_evidence_candidates.json`

## Contract Behavior Proven By Tests

- Fake TikHub XHS notes/comments produce raw JSONL files and a valid raw manifest.
- TikHub raw notes/comments map to `contentEvidence / engagementEvidence / commentEvidence`.
- `commentEvidence` enters EvidencePack as `signalRole=verifiedDemand`, `proofPower=direct`.
