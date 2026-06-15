# Gap To Target

## Blocking Gaps

1. No direct demand evidence.
   - Current `directDemandFactCount=0`.
   - All `1513` facts are shelf/keyword proxy.
   - Impact: `validatedOpportunityCount=0`, `qualifiedOpportunityRate=0.0`, no action cards.

2. Missing content/comment/persona raw for entryway mat.
   - No XHS/DY comments, user expressions, negative expressions, content scenes, or persona segments are available.
   - Impact: demand, scenario, purchase barrier and content-script actions cannot be validated.

3. Legacy blueprint/action-plan path still depends on old reasoning signals.
   - `build_execution_blueprint.py` requires `reasoning/demand_signals.json`.
   - Current P2 action evaluation works without it, but legacy action-plan artifact remains absent.
   - Impact: `artifactCoverageRate=0.6364`; business brief can render, but action-plan legacy output is not available.

4. Freshness and schema gaps.
   - `inputFreshnessPass=false` due `strategy/category_profile.json:missing_lineage`.
   - `evidence_pack` contract reports `missing_required:taskId`.
   - Impact: L0/L1 verdicts are red even though E2E-3 generated downstream artifacts.

## Non-Blocking Improvements Achieved

- Old category term leakage removed from `insight_findings`, lane taxonomy, lane candidates, optimizer result and business brief.
- Failed legacy candidate cards no longer pollute lane-first candidates.
- Score gate now degrades to `optimizer_gap` instead of crashing when legacy resolved pack is missing.
- Business brief does not invent opportunities or actions when no validated opportunity exists.
- Business brief validator now accepts `optimizer_gap` output as a valid gap-only report while keeping full-opportunity validation strict.
