# Result Artifacts

## 代码改动

- `skills/core/shelf-market-intelligence/scripts/build_shelf_evidence_candidates.py`
- `skills/shared/contracts/evidence_pack.py`
- `skills/core/evidence-pack/scripts/build_evidence_pack.py`
- `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py`
- `skills/core/opportunity-reasoning-report/scripts/validate_e2e_business_brief.py`
- `skills/shared/eval/scripts/build_goal_70_action_audit.py`
- `tests/test_shelf_evidence_candidates_full_contract.py`
- `tests/test_evidence_pack_mapping.py`
- `tests/test_normalized_fact_matrix.py`
- `tests/test_e2e_business_brief_direct_renderer.py`
- `tests/test_entryway_goal_70_action_audit.py`

## 关键业务产物

| Artifact | SHA256 |
| --- | --- |
| `shelf/own_competitor_proof_matrix.json` | `e5e2aabab1e4300a8e8f3d5420f239d740c3213b64eba51ccaca4443290862b7` |
| `shelf/shelf_evidence_candidates.json` | `048ab623a5d5cce29387558c538da5921d9f43bac880e73437adaa1fad3f8028` |
| `evidence/evidence_pack.json` | `deebd5954d47b611da23d7014d5dbd689ac514271f36392e2b6a6d95ba48747b` |
| `insight/normalized_fact_matrix.json` | `ea32b486d3dbfcc876cad7e481a04b1b7241f736166a3b3e8e8a54b849e02328` |
| `insight/insight_findings.json` | `c177af900770522228771da32f0965656e022184b159e36aabff3cd5545eb0c8` |
| `opportunity/opportunity_standard_gate.json` | `c10f6650509d2bbc73df0d043335f57cf11cd9bd87d2639f1141ca545dffbe5d` |
| `opportunity/business_brief.json` | `726e77d3cfb5d33631cba340c42b1e21c674b1c75111167dd04ee5d06e9a9f7e` |
| `evaluation/goal_70_action_audit.json` | `cdb33991e70f498590f42ec6e98be17a5a0ad34c978be0df173823748cbb56bb` |
| `eval/run_eval_report.json` | `8a026dc92707e8d6dd6e422166f59d3519d5a5b0e263c7958cd91a15bc8608f1` |

## 关键结果摘要

- `own_competitor_proof_matrix.quality.ownGoodsCount = 2`
- `own_competitor_proof_matrix.quality.competitorBenchmarkCount = 120`
- `own_competitor_proof_matrix.quality.proofGapCount = 8`
- `normalized_fact_matrix.quality.reverseEvidenceCount = 8`
- `opportunity_standard_gate.quality.opportunityCandidateCount = 10`
- `opportunity_standard_gate.quality.dataNeededCount = 0`
- `opportunity_standard_gate.opportunityGateEntries[0].canonicalScore = 100`
- `opportunity_standard_gate.opportunityGateEntries[0].formalOpportunityEligible = true`
- `goal_70_action_audit.formalOpportunityCount = 10`
- `goal_70_action_audit.maxFormalOpportunityScore = 100`
- `goal_70_action_audit.businessBriefVisibleOpportunityCount = 10`
