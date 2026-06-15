# TP-P2-1 Derived Task Packages

## Summary

No unexpected derived tasks were discovered. The planned next tasks remain valid.

| Task ID | Title | Source gap | Priority | Blocking | Acceptance |
|---|---|---|---|---|---|
| `TP-P2-2` | action_candidate_matrix 产物 | Skeleton exists but no action candidates | P2-next | true | `opportunity/action_candidate_matrix.json` exists and contains action candidates for P1 action intents |
| `TP-P2-3` | action_quality_report 产物 | No readiness/quality metrics | P2-next | true after P2-2 | `action_quality_report.json/md` exists and reports readiness + key metrics |
| `TP-P2-6` | L2 actionExecutability 接入 | Eval cannot read P2 metrics yet | P2-later | true after P2-3 | L2 contains actionExecutability sublayer |

## Notes

Existing P1 derived tasks still matter:

- `TP-P1-6a`: lane specificity cleanup
- `TP-P1-5c`: legacy recall anchor downgrade policy

They are not blockers for TP-P2-2, but they may affect action candidate quality.
