# Derived Task Packages

## TP-P2-6a：Action Evidence Overlap Reduction

- priority: P1
- source: `actionEvidenceOverlapRate = 0.2667`
- goal: ensure action-specific evidence refs are not copied from opportunity evidence when the action needs its own object/metric/proof evidence.
- acceptance: `actionEvidenceOverlapRate <= 0.10` and `actionSpecificityRate >= 0.85`.

## TP-P2-6b：Data-needed Fixture Coverage

- priority: P2
- source: `missingDataExplicitRate = 0.0` is uninformative on g1 because all actions are ready.
- goal: add or preserve a fixture with `proof_ready/data_needed/blocked` actions to exercise missing-data reporting.
- acceptance: eval report demonstrates non-zero denominator for `missingDataExplicitRate` in synthetic fixture.

