# Result Artifacts

## Code Artifacts

| Path | SHA256 |
| --- | --- |
| `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py` | `7c8a34bb48d8cb0a15021fc2fd124a6cf1cd5ee3c85d6b5438a28347987a79cd` |
| `skills/core/opportunity-reasoning-report/scripts/build_opportunity_insight_report.py` | `f214640f1019b4ff0f1f7349ab36820d47133b5656450f71d46b020ba24766fc` |
| `skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py` | `e04d107dc768ddbf8d20cf99f591794f1c2e1111834872a53a43333ca10d7e03` |
| `tests/test_opportunity_standard_gate.py` | `c4c61e94d43b875f20f46a747857fddb033ed0089ab5f63cc8b04b39cd593a38` |
| `tests/test_opportunity_insight_report.py` | `dbd03dffb3d0d32d049418c918def89706ccf203d0e06977554dfcf6bdae5b79` |
| `tests/test_e2e_business_brief_direct_renderer.py` | `9b1e5cc9dd77894672d6cf8ef55d215acc62560b745444b22f70585a0dc3c01e` |

## Generated Artifacts

| Path | SHA256 |
| --- | --- |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/opportunity_standard_gate.json` | `e5ac63b45ceaddf437f26c8a11e91de9225bf310f791281b1b5eaf78e952650b` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/opportunity_standard_gate_report.md` | `77cdd60e789856bd85b5ca45fb04aee94a0ce3d928ef014ea8ff7a869b264198` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/opportunity_insight_report.json` | `e7132afde756832e61f5836a42ddee887ce31825a928a862e7a01d670c8e8ab0` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/opportunity_insight_report.md` | `aba4bf8f3ac7fe8369c3aa86edbd0de6e297b1f516c63d25c58cdd89d7e7cca4` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/opportunity_insight_report.html` | `1a4607f77c07121e5c42be496b48fce165718aeed370229f7d6fb03489338fa0` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.json` | `61ff5d5b8568b1e2bdf777b9763b5041602227dc2430037fe32dd8494512e96a` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.md` | `8cd06bbcc332590176f1c28755a1e8929ac6fe4791d8e5705e4c8eb7326f3ec1` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.html` | `ff05f6dece397047aaa830827a18cb6fb26c066c49b7c5de3afecacbfa18cd9c` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/opportunity_score_list.json` | `5de9fdf5da1a2c1bf65ac34bb0cdbede7dc7e3e3e8ea1010d24c7cc6ae9b9bac` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/opportunity_score_list.html` | `cf341c14623e6d8322ee4ed831ed4e1a7d7c7e792fb7222c814feff496422c69` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/evaluation/goal_70_action_audit.json` | `b7153431e9fc24ede1d498c23ebef029cc5ad40b1ce8db5d1ef4ee83924a5f58` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/evaluation/goal_70_action_audit.md` | `946bc4c79febbab1cd962327ccb7bc7ae984ca909ee7dd278f75b976f41d4715` |

## Key Result

真实入户地垫首个 gate entry：

```text
diagnosticFiveFactorScore = 90
canonicalScore = 69
formalOpportunityEligible = false
blockingFactor = supplyCarryGap
```

这说明当前链路已经能解释：五因子“接近闭合”，但供给承接缺口仍未证明，所以不能包装成正式 `>70` 机会。
