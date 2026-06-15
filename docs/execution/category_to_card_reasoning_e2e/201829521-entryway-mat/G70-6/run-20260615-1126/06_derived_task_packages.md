# G70-6 Derived Task Packages

## G70-7: Final End-to-End Rebuild and Review Package

Priority: P0 if user wants a final packaged review before marking the goal complete.

Acceptance:

- Re-run final validators.
- Capture screenshots or human-readable links for business brief and opportunity insight report.
- Confirm `goal_70_action_audit.status=passed`.
- Confirm `run_eval_report.overallPass=true`.

## G70-8: Opportunity Score Spread And Ranking

Priority: P1 after active goal.

Acceptance:

- Formal opportunities are ranked with distinguishable scores.
- Report explains why the top opportunity is stronger than lower candidates.

## G70-10: Remove Persona/Evidence Freshness Cycle

Priority: P1 architecture cleanup.

Acceptance:

- `social_persona_segments_clean` no longer consumes the same `evidence_pack` that later consumes it.
- Freshness no longer needs a nonblocking exception for this feedback edge.

