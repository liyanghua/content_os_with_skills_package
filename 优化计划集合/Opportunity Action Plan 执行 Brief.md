# Opportunity Action Plan 执行 Brief 颗粒度升级计划

## Summary

把 `/opportunity-action-plan` 从“动作方向建议”升级为“证据约束下的执行 Brief”。

目标不是只说“重写首屏卖点、补主图、拆详情页”，而是直接回答：

- 首屏卖点具体怎么写？
- 卖点是什么，不能说什么？
- 主图 / 短视频前后对比拍什么？
- 近景细节拍哪些部位或工艺？
- 真实使用场景是什么？
- 详情页四块分别放什么内容？
- 用什么指标判断这次优化是否有效？

默认采用：**deterministic 事实抽取 + Hermes/LLM 证据约束润色**。  
脚本负责抽取事实、生成结构化 brief 和边界；Hermes/LLM 只做表达加工，不能新增证据、改变 score-gate 结论或升级结论强度。

## Key Changes

- 升级 `opportunity-action-plan` 输出协议：
  - 每条 action 新增 `executionBrief`。
  - `executionBrief` 包含：
    - `targetUserAndScene`：目标人群、使用场景、痛点。
    - `sellingPointBrief`：核心卖点、辅助卖点、不可声称内容。
    - `heroCopyDrafts`：首屏标题、首屏副标题、短卖点 bullet 草案。
    - `heroVisualBrief`：主图拍摄主题、前后对比内容、近景细节、真实场景。
    - `shortVideoBrief`：视频 hook、镜头顺序、证明动作、评论引导。
    - `detailPageModules`：卖点证明、材质/结构说明、顾虑回答、评价证明四块具体内容。
    - `reviewAndQaProofPlan`：需要收集哪些评价、问大家、买家秀证据。
    - `validationPlan`：验证指标、观察窗口、成功/失败判断。
    - `claimBoundaries`：哪些还只是视觉假设、趋势假设、承接缺口，不能写成确定承诺。
    - `traceRefs`：来源 insight、dimension facts、metric refs、evidence refs、client policy refs。

- 增加执行 brief 生成层：
  - 先从 `candidate_opportunity_cards.json`、`opportunity_evaluation_matrix.json`、`insight_report.json`、`metric_matrix.json`、`resolved_parameter_pack.json` 抽取可用事实。
  - 对刘海片这类机会，至少能抽取：
    - 关键词：`高颅顶 / 遮白发 / 裸感 / 无边 / 轻薄 / 自然`
    - 现有自有商品承接点：`免发网 / 蓬松 / 遮白发`
    - 缺口：未突出 `薄到透明 / 轻薄网底 / 自然无感`，缺少主图工艺可视化、评价证明和真实试戴反馈。
  - 如果事实不足，不生成具体文案，改为输出“需要补充的信息”。

- Hermes/LLM 润色规则：
  - LLM 输入只包含结构化事实、缺口、边界和客户策略命中。
  - LLM 输出只允许生成“草案级表达”，不能写成最终上线文案。
  - 必须保留证据引用和 claim boundary。
  - 不得使用绝对化、医疗化、功效化、无法证明的表达。
  - 不得把自有品牌写成竞品。
  - LLM 不可用时，回退 deterministic brief，质量标记为 `copyPolishFallback=true`。

- HTML 展示升级：
  - `opportunity_action_plan.html` 每个 action 展示为执行 brief 卡片。
  - 主视图固定展示：
    - `卖点怎么写`
    - `主图/短视频怎么拍`
    - `详情页怎么改`
    - `评价和问大家补什么`
    - `怎么验证有效`
    - `不能越界说什么`
  - 工程字段、evidence id、dimension id 只放折叠追溯，不作为主文案。

## Implementation Changes

- 在 `build_opportunity_action_plan.py` 中新增三步：
  - `extract_execution_context()`：从机会卡、评估矩阵、核心洞察、指标矩阵、自有商品、客户策略中抽取执行上下文。
  - `build_execution_brief()`：生成结构化 brief，包括卖点、视觉证明、详情页模块、评价证明和验证指标。
  - `polish_execution_brief_with_hermes()`：可选调用 Hermes/LLM 做表达润色；失败时保留规则版。

- 示例输出方向：
  - 首屏卖点不再是“围绕机会标题重写卖点”，而是类似：
    - 标题草案：`遮白发也能有高颅顶，不厚重不假发感`
    - 副标题草案：`轻薄网底贴合发缝，补发量、遮白发、修饰头顶扁塌`
    - 卖点 bullet：`高颅顶视觉 / 遮白发发缝 / 裸感无边 / 轻薄透气`
  - 主图 brief 不再是“做前后对比”，而是说明：
    - 前图：头顶扁塌、发缝白发暴露、发量稀疏视角。
    - 后图：佩戴后头顶高度、发缝遮盖、边缘自然衔接。
    - 近景：网底厚薄、边缘贴合、发丝密度、发色过渡、夹子/固定结构。
    - 场景：通勤出门、近距离社交、拍照、风吹/低头等自然场景。
  - 详情页四块要给出内容：
    - 卖点证明：前后对比、局部近景、真实佩戴效果。
    - 材质/结构：网底、发丝、边缘、固定方式。
    - 顾虑回答：会不会假、闷不闷、掉不掉、色差、白发遮盖是否自然。
    - 评价证明：买家秀、问大家、关键词评价和反例解释。

- 更新 validator：
  - 每个 high/medium 或指定机会的 action 必须有 `executionBrief`。
  - `heroCopyDrafts`、`heroVisualBrief`、`detailPageModules` 至少三组非空。
  - 每组 brief 必须引用 source facts 或 evidence refs。
  - 不允许出现最终立项、立即量产、大规模投放、绝对化效果承诺。
  - 不允许出现 `竞品天空树`。
  - 如果事实不足仍生成强文案，validator 失败。
  - 如果 LLM 润色版本改变结论强度，validator 失败。

- 更新 `SKILL.md`：
  - 新增 `Execution Brief Contract`。
  - 新增 `Copy Polish Boundary`。
  - 新增 `Hero Visual Brief Contract`。
  - 新增 `Detail Page Module Contract`。
  - 明确 Hermes 最短用法仍是：
    ```text
    /opportunity-action-plan
    artifactRoot=projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
    opportunityId=opportunity_001
    ```

## Test Plan

- 正向测试：
  - 刘海片 `opportunity_001` 生成 execution brief。
  - `ownProductOptimizationAction` 包含具体首屏文案草案、主图前后对比、近景细节、真实场景、详情页四模块。
  - `contentMarketingValidationAction` 包含 3 条内容脚本方向、hook、镜头、评论引导和验证指标。
  - `shelfRepairAction` 包含主图、详情页、评价、问大家的具体补证计划。
  - HTML 展示 `卖点怎么写 / 主图/短视频怎么拍 / 详情页怎么改 / 怎么验证有效`。

- 反向测试：
  - 删除关键 facts 后，不生成强文案，只输出“需要补充的信息”。
  - LLM 输出包含绝对化承诺或最终上线决策时 validator 失败。
  - 视觉-only 机会不得生成“需求已成立”的商品改造文案。
  - `竞品天空树`、`weightedScore`、`supportingEvidenceIds` 不出现在 HTML 主视图。

- Hermes 验收：
  - 运行 `/opportunity-action-plan artifactRoot=... opportunityId=opportunity_001`。
  - 返回 `overallPass=true`。
  - `opportunity_action_plan.html` 中每个动作都从“方向建议”升级为“执行 brief”。
  - score band、gate、排序保持不变。

## Assumptions

- 行动方案仍然是验证方案，不是最终上线稿、立项书或投放方案。
- Hermes/LLM 只做证据约束润色，不创造新事实。
- v1 先覆盖商品改造、内容验证、货架修复和链接裂变；新品验证也输出 brief，但明确是概念验证，不是正式开品。
- 证据不足时宁可输出缺口，不输出漂亮但无法证明的文案。
