# Gap Impact Map

`gap_impact_map.json` is the join key between reasoning materialGaps and downstream
executionSkill handoffs. It exists so that `qualityEval` in `opportunity-action-plan`
(and `opportunity-execution-blueprint`) is derived from real gap → handoff facts
instead of being hardcoded or scored arbitrarily.

## Inputs to the join

```text
opportunity_action_plan.json
├── materialGapsRollup[]           ← gapType + severity + opportunityId
└── opportunityHandoffs[].executionHandoffs[]   ← handoffId + executionSkill + status

shared/gap_type_labels.json       ← severityHint per gapType (default severity)
shared/gap_impact_map.json        ← rules[gapType].{blocks,degrades}[]
```

## Output of the join

For every `(opportunity, gap, executionHandoff)` triple where the gap's rule lists
the handoff's executionSkill (or `"*"`), emit one edge:

```text
gapImpactGraph[] = {
  opportunityId, gapType, severity,
  handoffId, executionSkill, mode: blocks|degrades,
  handoffStatus: ready|blocked|skipped
}
```

Inverse index for renderers:

```text
handoffGapIndex[handoffId] = [{gapType, severity, mode}, ...]
```

## qualityEval derivation

| condition                                                    | bucket  |
| ------------------------------------------------------------ | ------- |
| severity=high AND mode=blocks AND handoff.status=blocked     | issue   |
| severity=high AND mode=blocks AND handoff.status≠blocked     | warning |
| severity=high AND mode=degrades                              | warning |
| severity=medium AND mode=blocks                              | warning |
| severity=medium AND mode=degrades                            | (skip)  |
| severity=low                                                 | (skip)  |

```text
issueCount   = |issues|
warningCount = |warnings|
score        = max(0, 100 - 25 * issueCount - 5 * warningCount)
overallPass  = issueCount == 0
```

A `"*"` impact target expands to every executionSkill present in the opportunity's
executionHandoffs list (i.e. routing already filtered, so blueprint-level coverage
is honored).

## Adding a new gapType

1. Append to `gap_type_labels.json` with `zh` / `en` / `severityHint`.
2. Append to `gap_impact_map.json#rules` with `blocks[]` / `degrades[]`. Use `"*"`
   when every executionSkill is affected (rare; reserve for routing/gate failures).
3. Update reasoning emitters (`build_execution_blueprint.collect_material_gaps`)
   to actually produce the new gapType.
4. Re-run `validate_opportunity_action_plan.py --strict`; the validator will
   reject any gapType that has labels but no impact rule, and vice-versa.