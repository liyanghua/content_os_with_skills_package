# Derived Task Packages

## TP-P2-5a：Direct P2 Action Rendering

- priority: P1
- source: TP-P2-5 readability warning
- goal: render business brief action cards from P2 action candidates/quality records instead of legacy canvas cards where possible.
- acceptance: rendered action cards with `legacy_no_action_quality_match` reduced to 0.

## TP-L0-coverage-task-brief

- priority: P1
- source: run eval L0 red flag
- goal: provide or register `task_brief.json` for g1 artifact root so `artifactCoverageRate` can reach 1.0.
- acceptance: `L0.artifactCoverageRate = 1.0`.

## TP-P1-own-coverage-false-opportunity

- priority: P1
- source: run eval L2 red flag
- goal: reduce `ownCoverageFalseOpportunityCount` from 1 to 0 by tightening opportunity validation around self-coverage reverse evidence.
- acceptance: `ownCoverageFalseOpportunityCount = 0`.

