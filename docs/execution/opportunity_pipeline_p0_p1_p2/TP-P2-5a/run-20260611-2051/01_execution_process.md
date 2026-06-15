# Execution Process

## Implementation

1. 在 `build_business_brief.py` 中增加 direct P2 action rendering：
   - 读取 `opportunity/action_candidate_matrix.json`。
   - 读取 `opportunity/action_quality_report.json`。
   - 按 `actionId` 优先、`(opportunityId, actionType)` 兼容索引匹配 quality action。
   - 仅渲染 `action_ready / proof_ready` 为业务动作卡。

2. 增加 P2 动作卡构建字段：
   - `actionId`
   - `actionType`
   - `actionReadiness`
   - `readinessSource`
   - `validationMetric`
   - `exitCriteria`
   - `dataRequirements`
   - `analysisNeeded`
   - `executionBoundary`

3. 加入商品对象补齐：
   - 从 `targetObjects / benchmarkObjects` 读取 `goodsId`。
   - 用 `shelf/raw/own_goods.json`、`weekly_top_goods.json`、`monthly_top_goods.json` 补商品标题、首图、销售额、价格、角色。

4. 优化链接裂变动作表达：
   - `link_fission` 的 `targetScopeLabel` 显式写为 `链接测试组：...`。
   - 保留业务可读的 `链接裂变方案` 和 `链接裂变做法`。

5. 增加 readability report：
   - phase 改为 `TP-P2-5a-direct-p2-action-rendering`。
   - sourceRefs 增加 `actionQualityReportRef` 和 `actionCandidateMatrixRef`。
   - 输出 `legacyNoActionQualityMatchCount`。

## Tests

先写并验证失败的合同：

- `test_business_brief_renders_visible_actions_directly_from_p2_action_candidates`
  - 初始失败：可见动作卡缺少 direct P2 字段，且 readability report phase/sourceRefs 不符合 TP-P2-5a。

修复后通过：

- `tests/test_tp_p2_5_business_brief_action_readiness.py`
- `tests/test_business_brief_contract.py`

## Commands Run

```bash
content-os/.venv/bin/python -m pytest tests/test_tp_p2_5_business_brief_action_readiness.py tests/test_business_brief_contract.py -q
content-os/.venv/bin/python skills/reasoning/action-evaluation/scripts/build_action_evaluation.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
content-os/.venv/bin/python skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
content-os/.venv/bin/python skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
content-os/.venv/bin/python skills/core/opportunity-reasoning-report/scripts/build_business_brief.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
content-os/.venv/bin/python skills/core/opportunity-reasoning-report/scripts/validate_business_brief.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation --fixture-id wig_g1
```
