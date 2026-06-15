# TP-P2-3 Result Artifacts

## Changed Files

| File | Purpose | SHA-256 |
|---|---|---|
| `skills/reasoning/action-evaluation/scripts/build_action_evaluation.py` | 生成 action quality report | `70c484ea0eba133c8fa81cdf9b090233ab0a0ac48d15e3b7e67296df8f03dffa` |
| `skills/reasoning/action-evaluation/scripts/validate_action_evaluation.py` | 校验 action quality report | `b139e18c62509691c39a2c65c9163ffc31f1159bac9c3072bd7dd85c0ed3e4f8` |
| `skills/reasoning/action-evaluation/skill_manifest.json` | 声明 `ActionQualityReport` | `8c8fe8a34fce913d1845a9c32804b4e2a902dae344b19e86d7dfbb5ec52a7f7f` |
| `skills/reasoning/action-evaluation/SKILL.md` | 增加 TP-P2-3 报告说明 | `7fb9f209c35422776662c714ea651a8924166f7c92c4a69e20b9b4a00ff80f98` |
| `skills/reasoning/action-evaluation/openclaw.yaml` | produces 增加 `ActionQualityReport` | `f577d3ea7bf6e9e115e98dd3fa0a8253b9e6884fe3fd90d78906437f531bc367` |
| `skills/shared/schemas.md` | 增加 `ActionQualityReport` schema | `e7530df9fa7cb7630fa4c261f55bd83e335d672b2535e01d595c321a67e88011` |
| `tests/test_action_evaluation_skill_contract.py` | TP-P2-3 合同测试 | `e1b8edb3200dd83b19000765fb0f2f4bb242a516cd9ff28cac457212564a6f3b` |

## Generated Artifacts

| Artifact | SHA-256 |
|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/action_candidate_matrix.json` | `0ce5223089dc5d3ffa2d827cc6a71e86b8e05894b3d1bdb56a383c36df89d5a3` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/action_evaluation_status.json` | `d4aff5c96e8df433ab1663fb940a0bfad3a306b9ee63161e60089805ec638203` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/action_quality_report.json` | `0370227da1bb92ab8dc54c7a2d4d17895e4ceef2392e10bb710a11f0f2b62fb4` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/action_quality_report.md` | `38f27019103022173bdeb2a21bbed81535d7aa96c9261720cdf937cd2b8c3c13` |

## WIG Summary

| Field | Value |
|---|---:|
| `actionCandidateCount` | 15 |
| `visibleActionCardCount` | 15 |
| `distinctOpportunityCount` | 5 |
| `actionReadyOpportunityCount` | 5 |
| `readinessFinalized` | true |

## WIG Metrics

| Metric | Value | Roadmap Target | Status |
|---|---:|---:|---|
| `actionReadyOpportunityRate` | 1.0 | `>= 0.70` | passed |
| `actionSpecificityRate` | 0.7333 | `>= 0.70` | passed |
| `targetObjectSpecificityRate` | 1.0 | diagnostic | recorded |
| `validationMetricCoverageRate` | 1.0 | diagnostic | recorded |
| `missingDataExplicitRate` | 0.0 | diagnostic | recorded |
| `reusedRationaleRate` | 0.0 | `<= 0.30` | passed |
| `standaloneActionLeakageCount` | 0 | `= 0` | passed |
| `actionEvidenceOverlapRate` | 0.2667 | diagnostic | recorded |

## Readiness Distribution

| Readiness | Count |
|---|---:|
| `action_ready` | 15 |
| `proof_ready` | 0 |
| `data_needed` | 0 |
| `blocked` | 0 |

## Diagnostics

- `overlapActions`: 4
- `dataNeededActions`: 0
- `quality.overallPass`: true

解释：WIG 目前所有动作都被判为 `action_ready`，说明结构字段齐备；但 `actionEvidenceOverlapRate=0.2667` 暴露出 4 张动作卡仍需要补动作专属证据，后续 TP-P2-3c/TP-P2-5 应继续优化。
