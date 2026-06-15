# 05 Next Steps

## Recommendation

Stop here for review, as requested.

## If Accepted

Proceed to `TP-P1-2`: build `insight/normalized_fact_matrix.json` from EvidencePack 2.0.

Important starting assumptions for TP-P1-2:

- Treat `evidence/evidence_pack.json` as the only fact boundary.
- Use `signalRole`, `proofPower` and `joinKeys` directly from EvidencePack.
- Do not reclassify fact truth in the matrix builder.
- Keep `missingJoinKeyCount=0` as the key acceptance metric.

## If Not Accepted

Recommended corrections before TP-P1-2:

1. Adjust any disputed `signalRole` mapping rule in `skills/shared/contracts/evidence_pack.py`.
2. Rebuild WIG EvidencePack.
3. Re-run the EvidencePack contract tests.

## Manual Review Pointers

Start from:

- `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/evidence/evidence_quality_report.json`
- `quality.semanticCoverage`
- first 3 evidence blocks in `evidence/evidence_pack.json`
- tests added in `tests/test_evidence_pack_mapping.py`
