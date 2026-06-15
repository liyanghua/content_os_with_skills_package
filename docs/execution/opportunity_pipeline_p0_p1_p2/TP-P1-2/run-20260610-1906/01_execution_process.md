# 01 Execution Process

## Summary

This run added a normalized fact matrix builder under the existing `evidence-pack` skill and generated the WIG `insight/normalized_fact_matrix.json`.

The implementation followed TDD:

1. Added failing tests for synthetic EvidencePack to matrix conversion.
2. Confirmed the tests failed because `build_normalized_fact_matrix.py` did not exist.
3. Implemented the builder CLI with `--artifact-root`.
4. Generated WIG matrix from real EvidencePack.
5. Ran tests and skill loader checks.

## Red Test

Command:

```bash
content-os/.venv/bin/python -m pytest tests/test_normalized_fact_matrix.py -q
```

Expected failure before implementation:

```text
3 failed
can't open file '.../skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py'
```

## Implementation

Created `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py`.

Main behavior:

- Reads `evidence/evidence_pack.json`.
- Emits one conservative `factRows[]` row per EvidencePack block.
- Builds derived groups:
  - `demandFacts`
  - `audienceFacts`
  - `scenarioFacts`
  - `keywordProxyFacts`
  - `shelfFacts`
  - `competitorFacts`
  - `ownCoverageFacts`
  - `reverseEvidenceFacts`
  - `dataGapFacts`
- Builds `entityIndex` and `laneTermIndex`.
- Writes `quality.missingJoinKeyCount`.
- Adds lineage to the source EvidencePack.

Updated `skills/core/evidence-pack/SKILL.md` with the matrix build command and guardrails.

## WIG Build

Command:

```bash
content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

Output:

```text
normalized fact matrix: projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/normalized_fact_matrix.json
factRowCount=3740 missingJoinKeyCount=0 directDemandFactCount=242 proxyOnlyFactCount=3298 reverseEvidenceCount=140
```

## Boundary

The matrix does not create new facts and does not reinterpret demand strength. For example:

- `verifiedDemand + direct` enters `demandFacts`.
- `keyword + proxy` enters `keywordProxyFacts`, not `demandFacts`.
- `reverseEvidence + reverse` enters `reverseEvidenceFacts`.
