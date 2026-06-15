# 01 Execution Process

## Summary

This run implemented EvidencePack 2.0 semantic fields through a shared contract mapper and connected it to `build_evidence_pack.py`.

The implementation followed a red-green TDD loop:

1. Added failing tests for direct/proxy/reverse semantic mapping.
2. Added failing tests for XHS persona context mapping boundaries.
3. Added failing tests for `semanticCoverage` closure.
4. Implemented the minimal mapper and contract registry integration.
5. Rebuilt the WIG EvidencePack and verified full field coverage.

## Red Test

Command:

```bash
content-os/.venv/bin/python -m pytest tests/test_evidence_pack_mapping.py -q
```

Expected failure before implementation:

```text
3 failed, 14 passed
KeyError: 'entityType'
KeyError: 'semanticCoverage'
```

This confirmed the tests were checking new TP-P1-1 behavior rather than existing behavior.

## Implementation

Created `skills/shared/contracts/evidence_pack.py` with:

- canonical `SIGNAL_ROLES`
- canonical `PROOF_POWERS`
- `semantic_identity(...)`
- `join_keys_for(...)`
- `semantic_fields_for_block(...)`
- `semantic_coverage(...)`
- `EvidencePack` contract dataclass

Updated `skills/core/evidence-pack/scripts/build_evidence_pack.py`:

- calls `semantic_fields_for_block(...)` from `normalize_candidate(...)`
- adds `semanticCoverage` to both `evidence_pack.json` and `evidence_quality_report.json`
- preserves v1 fields and raw `facts`

Updated `skills/shared/contracts/__init__.py`:

- registers `evidence_pack` for L1 schema validation.

## WIG Rebuild

Command:

```bash
content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

Output:

```text
evidenceBlockCount=3740
byType={'commentEvidence': 242, 'contentEvidence': 14, 'engagementEvidence': 19, 'enterpriseEvidence': 186, 'shelfEvidence': 3279}
```

## Important Boundary

This TP only updates the fact boundary. After rebuilding `evidence_pack.json`, downstream artifacts that depend on it should be considered stale until the following TP tasks rebuild their derived outputs.
