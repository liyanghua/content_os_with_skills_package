# Result Artifacts

## Code

- `skills/core/opportunity-reasoning-report/scripts/build_business_brief.py`
  - direct P2 action candidate rendering。
  - P2 action quality readiness filtering。
  - product catalog enrichment。
  - readability report phase/sourceRefs/legacy metric。

## Tests

- `tests/test_tp_p2_5_business_brief_action_readiness.py`
  - 新增 direct P2 rendering 合同。
- `tests/test_business_brief_contract.py`
  - 从 legacy status 文案断言改为 P2 readiness/source/validation contract。

## Generated Artifacts

| Artifact | sha256 |
|---|---|
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/business_brief.json` | `090fe6b2e6f435f8c6f06728bb8faff02037151f603cb1ffa758adacd2ff15dc` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/business_brief.html` | `1703758293b00b9f28a0c394512cabd9a52a4883804eb75ba34e65d87bb850e5` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/business_brief_readability_report.json` | `0bfc239dfa64bd85f72057174a5047576cec38748b63846b48398e3b27c45b2b` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/action_candidate_matrix.json` | `c5235b48539d7542138b7d552d0f002fd4b7660e1bbdd0dd6359eb4fd56e7951` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/action_quality_report.json` | `3d4e8299906603d74ea6958db94b3086bde968e84aaceb1a809b8476efeefb06` |
| `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/eval/run_eval_report.json` | `496ba505a5fcb70cef1e62ab5966f1c87533df035d16ea01a5f2f4dca34982c0` |

## Business Brief Output Summary

- HTML path: `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/business_brief.html`
- 可见 validated opportunity：`opportunity_001`
- 可见动作卡数量：3
- 可见动作卡：
  - `opportunity_001::modify_product`
  - `opportunity_001::detail_page_builder`
  - `opportunity_001::main_image_spec`
- 顶层 JSON 保留 P2 action cards：15，用于机器反查；HTML/MD 只渲染已验证机会组中的动作卡。
