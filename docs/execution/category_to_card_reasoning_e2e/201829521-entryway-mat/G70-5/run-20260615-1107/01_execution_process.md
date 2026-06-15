# G70-5 Execution Process

## Process

1. 读取 G70 计划，确认本轮只执行 `G70-5`。
2. 使用 TDD 先新增失败测试：
   - `title_optimizer` / `content_script` 不得把机会证据算作动作专属证据。
   - proof gap 不得作为 `targetProducts` 渲染。
3. 修改 `build_action_evaluation.py`：
   - 新增 action-type 专属证据优先级。
   - `actionSpecificEvidenceRefs` 排除 `opportunityEvidenceRefs`。
   - 拆分 `ownProductTargets`、`contentAssetTargets`、`benchmarkTargets`、`referenceEvidence`。
   - `targetObjects` 不再混入 proof gap。
   - 生成确定性的 `actionRationale`。
4. 修改 `build_e2e_business_brief.py`：
   - 优先消费 role-split 字段。
   - `targetProducts` 只渲染自有商品。
   - proof gap 渲染为 `referenceEvidence`。
   - 动作依据使用 `actionRationale`，不再默认用 `reasonFromOpportunity`。
5. 重建 P2 action、opportunity insight、business brief、goal audit、L2 eval。

## Key Decisions

- 保留旧字段 `targetObjects / benchmarkObjects / reasonFromOpportunity` 作为兼容字段。
- 新的业务表达优先使用 `ownProductTargets / contentAssetTargets / benchmarkTargets / referenceEvidence / actionRationale`。
- L2 `briefQuality.actionCardCount=0` 是 E2E brief schema adapter 问题，拆到 G70-6。

