# Result Artifacts

## Code Changes

- `skills/core/opportunity-score-gate/scripts/build_score_gate_result.py`
  - 增加 `optimizer_validated` fallback。
  - 保留 `optimizer_gap` 仅用于无 validated opportunity 的场景。
- `skills/core/opportunity-reasoning-report/scripts/build_business_brief.py`
  - 增加 category-profile-aware 链接裂变和材料补证渲染。
  - 入户地垫 brief 不再泄露假发类目词。
- `tests/test_opportunity_score_gate_contract.py`
  - 增加 optimizer validated fallback 回归测试。
- `tests/test_business_brief_contract.py`
  - 增加入户地垫类目渲染 helper 回归测试。

## Generated Artifacts

| Artifact | Summary | SHA256 |
|---|---|---|
| `collection/xhs_content_raw_manifest.json` | XHS notes/comments manifest | `27c4d133687beff97a1af9632daef9593d8c8ef593f3c0df990cf3551ea5d0b1` |
| `evidence/evidence_pack.json` | 1651 evidence blocks | `871dfe12d99d13c634a83af36a7fc0baf47bd6a51fefadbb51e799d0309cd9e3` |
| `insight/normalized_fact_matrix.json` | 1651 fact rows, 36 direct demand | `66c1414f15977f9e1577d53ed88bd54e3ba9f71363eef2f52a4160ec25a87610` |
| `insight/insight_findings.json` | 12 findings | `fa2f13d1f1c85c9a4d4676f0df8e1e04b330392eedea9372c2b006cf96d14274` |
| `insight/opportunity_optimization_result.json` | 1 validated, 7 candidate-needs-proof | `0f5f5ae997b37cb9f9196129bfc477f1c1a55e7520428742cec2cca5003ca4fe` |
| `opportunity/score_gate_result.json` | `optimizer_validated`, 1 ranked opportunity | `40b7ac9891c54deb59d041385258a2f33fd0353d7b8fa750020a1bb268aa8833` |
| `opportunity/action_quality_report.json` | 3 action candidates, 3 visible action cards | `9177e3ce1a92d54da251c54be4cf29f27d3bb1d5366540d777c70fb728c9e773` |
| `opportunity/business_brief.json` | 3 action cards, old category leakage removed | `e84ce6d30859b84e1b2ca1fa0f37e17ebd7ab993a10e2e406cb093f852ca13ac` |
| `eval/run_eval_report.json` | L0/L1/L2 eval, overall false | `348f97c7ff23842e6c74a9da594f821c170cdc024a38859c968e04e81724c807` |

## Human-Readable Outputs

- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.html`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.md`
- `projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/action_quality_report.md`

## Old Category Leakage Check

Command:

```bash
rg -n "刘海|假发|高颅顶|遮白发|发缝|白发|头皮|网底|真人试戴|真人证明|发性/问题" \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.md \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/opportunity/business_brief.html \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/opportunity_optimization_result.json \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/insight/insight_findings.json \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/lane_taxonomy_resolved.json
```

Result: no matches.
