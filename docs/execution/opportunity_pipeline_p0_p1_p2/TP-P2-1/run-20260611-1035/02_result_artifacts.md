# TP-P2-1 Result Artifacts

## Skill Files

| Path | SHA256 |
|---|---|
| `skills/reasoning/action-evaluation/skill_manifest.json` | `4139d74181140758a425082325563ab3e3e97e55a49585d4ae14e4e033a548d9` |
| `skills/reasoning/action-evaluation/SKILL.md` | `7abb14af9feab853f9f24c598d58955e467ae87ffad9d54ba9f620e30d1bb551` |
| `skills/reasoning/action-evaluation/openclaw.yaml` | `0428eb3ef0f845eb9dfbe93a0986479d83b3bad27def6500d38ea081c48639f0` |
| `skills/reasoning/action-evaluation/scripts/build_action_evaluation.py` | `43bedb7327e750bed518110b60d76affa810280a76beab2bd8813e0545cd8b0c` |
| `skills/reasoning/action-evaluation/scripts/validate_action_evaluation.py` | `b2697e57492d3146c8be27c83ad7798accdde53c0974660535e14365f88a16a6` |
| `skills/reasoning/action-evaluation/templates/action_evaluation_status.json` | `9fe43c19f046ec06fd6680573926bfdac82532a056b2a4aacb6b8cc071dbb58f` |

## Generated WIG Artifact

| Path | SHA256 |
|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/action_evaluation_status.json` | `a789633b8977b81f5582125e846662ad676b2f1c85ecb25fbbf47b201a3f4be9` |

## Status Summary

```json
{
  "phase": "TP-P2-1-skeleton",
  "skeletonReady": true,
  "inputPresence": {
    "opportunityOptimizationResultRef": true,
    "evidencePackRef": true,
    "normalizedFactMatrixRef": true,
    "scoreGateResultRef": true
  },
  "outputsAvailable": {
    "actionCandidateMatrix": false,
    "actionQualityReport": false
  }
}
```

## Contract Note

`skills/shared/schemas.md` now contains `ActionEvaluationStatus`.
