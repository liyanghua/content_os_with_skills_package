# Gap To Target

Passed:

- Brief consumes `action_quality_report`.
- `data_needed / blocked` actions are filtered from visible action-card section.
- Hidden actions can be converted into material todos.
- Standalone action leakage is guarded.

Remaining gaps:

- 3 rendered brief action cards are still `legacy_no_action_quality_match`; they are retained for compatibility because old reasoning-card action titles do not fully match P2 action types.
- `business_brief.json` still retains 16 top-level action cards for machine/backward compatibility; HTML/MD visible section renders 6 action cards.
- Full eval `overallPass=false` remains due to non-P2 gaps: `L0.artifactCoverageRate=0.9091` and `ownCoverageFalseOpportunityCount=1`.

