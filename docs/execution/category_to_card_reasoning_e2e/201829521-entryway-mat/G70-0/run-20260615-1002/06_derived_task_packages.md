# Derived Task Packages

## G70-1: Canonical Opportunity Score Contract

Priority: P0 blocking.

Source:

- G70-0 baseline shows formal opportunity score is 0.
- Existing reports have candidate-like high scores and business conclusion score 36 in different surfaces.

Acceptance:

- Standard gate, score list and brief share canonical score/status.
- `data_needed` opportunities cannot be counted as formal even when diagnostic score-like fields are high.

## G70-5: Action-Specific Evidence Tightening

Priority: P1 blocking for final goal.

Source:

- `visibleActionCardsWithSpecificCauseAnalysis = 1`
- `actionSpecificityRate = 0.3333`
- `actionEvidenceOverlapRate = 0.6667`

Acceptance:

- At least 3 visible actions have distinct action-specific rationale and evidence bundles.
- Visible action evidence overlap falls to `<= 0.10`.
