# Next Steps

## Recommended Next Task

Proceed to `TP-E2E-3h：Direct P1/P2 Opportunity Brief Rendering`.

Reason:

- The opportunity exists but is hidden by score threshold.
- A business reviewer still needs a readable low-score candidate explanation or a direct P1/P2 rendering path.
- TP-E2E-3h should decide how the brief displays `candidate_needs_proof` and score-below-threshold opportunities without mislabeling them as formal opportunities.

Suggested acceptance for TP-E2E-3h:

- `business_brief.html` clearly shows why there is no formal opportunity.
- Low-score candidate is visible in a dedicated candidate/proof-needed section, not as a formal opportunity.
- Candidate card displays lane summary, score reason, missing proof tasks and next proof actions.
- No old category term leakage.
- The rendering still honors `minVisibleOpportunityScore=70`.

## Parallel Follow-Up

Keep `TP-E2E-3i：Action-specific Evidence Tightening` queued.

Reason:

- Current `actionSpecificityRate = 0.3333`.
- Current `actionEvidenceOverlapRate = 0.6667`.
- The action cards are available, but not yet sufficiently action-specific.

## Baseline Guidance

Do not promote this run as the final entryway baseline yet:

- `overallPass=false`
- `inputFreshnessPass=false`
- formal visible opportunity count remains 0

After TP-E2E-3h and TP-E2E-3i, rerun full E2E and decide whether to create a clean category baseline.

