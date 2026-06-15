# 机会动作卡 — g1_insight_validation

生成时间：2026-06-11T12:48:04.385280+00:00

机会数：5
执行链状态：可执行
可执行动作：15；需补证据：0；暂不执行：0

[查看完整机会推理卡片报告](reasoning_card_report.html)

## 机会动作卡

### 机会 opportunity_001

- 评分档位：medium
- 建议路径：action_candidate_matrix
- 适用方向：货架承接=是；内容种草=否
- 下一步：可直接进入执行：新品验证方案, 详情页模块, 主图方案

#### 证据覆盖

| 维度 | 覆盖状态 | 覆盖说明 |
|------|----------|----------|
| 需求痛点 | 证据部分覆盖 | 信号/指标 0；证据 58；评分事实 0 |
| 趋势变化 | 缺少证据 | 信号/指标 0；证据 0；评分事实 0 |
| 视觉证明 | 证据部分覆盖 | 信号/指标 0；证据 58；评分事实 0 |
| 关键指标 | 证据部分覆盖 | 信号/指标 0；证据 58；评分事实 0 |
| 货架承接 | 证据部分覆盖 | 信号/指标 0；证据 58；评分事实 0 |

#### 动作与证据依赖

| 状态 | 优先级 | 动作项 | 场景 | 证据依赖 | 需补证据 |
|------|--------|--------|------|----------|----------|
| 可执行 | P1 | 新品验证方案 | 货架承接 | 必须依赖：需求痛点, 货架承接, 关键指标；参考判断：趋势变化, 视觉证明 | — |
| 可执行 | P1 | 详情页模块 | 货架承接 | 必须依赖：需求痛点, 视觉证明, 货架承接；参考判断：关键指标 | — |
| 可执行 | P1 | 主图方案 | 货架承接 | 必须依赖：需求痛点, 视觉证明, 货架承接；参考判断：— | — |

### 证据链详情
<details>
<summary>展开技术溯源字段</summary>

- scoreSnapshotRef: `opportunity/score_gate_result.json#rankedOpportunityCards/0`
- fiveDimensionTraceRef: `blueprints/execution_blueprint.json#blueprints/blueprint_opportunity_001/sourceTrace/fiveDimensionTrace`
- sourceTrace.primarySignals: `{"demandSignalId": null, "visualPromiseId": null, "shelfFitSignalId": null}`

| handoffId | executionSkill | scenarioRef | traceCoverage | materialGapRefs |
|-----------|----------------|-------------|---------------|-----------------|
| `opportunity_001__opportunity_001_modify_product_1_shelf_side__new-product-validation` | `new-product-validation` | `blueprints/execution_blueprint.json#blueprint_opportunity_001/opportunity_001_modify_product_1_shelf_side` | `{"requiredDimensions": ["demand", "shelf", "metric"], "contextDimensions": ["trend", "visual"]}` | `[]` |
| `opportunity_001__opportunity_001_detail_page_builder_2_shelf_side__detail-page-builder` | `detail-page-builder` | `blueprints/execution_blueprint.json#blueprint_opportunity_001/opportunity_001_detail_page_builder_2_shelf_side` | `{"requiredDimensions": ["demand", "visual", "shelf"], "contextDimensions": ["metric"]}` | `[]` |
| `opportunity_001__opportunity_001_main_image_spec_3_shelf_side__main-image-spec` | `main-image-spec` | `blueprints/execution_blueprint.json#blueprint_opportunity_001/opportunity_001_main_image_spec_3_shelf_side` | `{"requiredDimensions": ["demand", "visual", "shelf"], "contextDimensions": []}` | `[]` |
</details>

### 机会 lane_opportunity_purchase_entry

- 评分档位：medium
- 建议路径：action_candidate_matrix
- 适用方向：货架承接=是；内容种草=是
- 下一步：可直接进入执行：链接分流方案, 标题与首屏文案, 内容脚本

#### 证据覆盖

| 维度 | 覆盖状态 | 覆盖说明 |
|------|----------|----------|
| 需求痛点 | 证据部分覆盖 | 信号/指标 0；证据 64；评分事实 0 |
| 趋势变化 | 缺少证据 | 信号/指标 0；证据 0；评分事实 0 |
| 视觉证明 | 证据部分覆盖 | 信号/指标 0；证据 64；评分事实 0 |
| 关键指标 | 证据部分覆盖 | 信号/指标 0；证据 64；评分事实 0 |
| 货架承接 | 证据部分覆盖 | 信号/指标 0；证据 64；评分事实 0 |

#### 动作与证据依赖

| 状态 | 优先级 | 动作项 | 场景 | 证据依赖 | 需补证据 |
|------|--------|--------|------|----------|----------|
| 可执行 | P1 | 链接分流方案 | 货架承接 | 必须依赖：需求痛点, 货架承接, 关键指标；参考判断：趋势变化 | — |
| 可执行 | P1 | 标题与首屏文案 | 货架承接 | 必须依赖：需求痛点；参考判断：趋势变化, 关键指标 | — |
| 可执行 | P1 | 内容脚本 | 内容种草 | 必须依赖：需求痛点, 视觉证明；参考判断：趋势变化, 关键指标 | — |

### 证据链详情
<details>
<summary>展开技术溯源字段</summary>

- scoreSnapshotRef: `opportunity/action_candidate_matrix.json#actions/0`
- fiveDimensionTraceRef: `blueprints/execution_blueprint.json#blueprints/blueprint_lane_opportunity_purchase_entry/sourceTrace/fiveDimensionTrace`
- sourceTrace.primarySignals: `{"demandSignalId": null, "visualPromiseId": null, "shelfFitSignalId": null}`

| handoffId | executionSkill | scenarioRef | traceCoverage | materialGapRefs |
|-----------|----------------|-------------|---------------|-----------------|
| `lane_opportunity_purchase_entry__lane_opportunity_purchase_entry_link_fission_1_shelf_side__link-fission-planner` | `link-fission-planner` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_purchase_entry/lane_opportunity_purchase_entry_link_fission_1_shelf_side` | `{"requiredDimensions": ["demand", "shelf", "metric"], "contextDimensions": ["trend"]}` | `[]` |
| `lane_opportunity_purchase_entry__lane_opportunity_purchase_entry_title_optimizer_2_shelf_side__title-optimizer` | `title-optimizer` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_purchase_entry/lane_opportunity_purchase_entry_title_optimizer_2_shelf_side` | `{"requiredDimensions": ["demand"], "contextDimensions": ["trend", "metric"]}` | `[]` |
| `lane_opportunity_purchase_entry__lane_opportunity_purchase_entry_content_script_3_content_side__content-script` | `content-script` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_purchase_entry/lane_opportunity_purchase_entry_content_script_3_content_side` | `{"requiredDimensions": ["demand", "visual"], "contextDimensions": ["trend", "metric"]}` | `[]` |
</details>

### 机会 lane_opportunity_price_barrier

- 评分档位：medium
- 建议路径：action_candidate_matrix
- 适用方向：货架承接=是；内容种草=否
- 下一步：可直接进入执行：标题与首屏文案, 链接分流方案, 详情页模块

#### 证据覆盖

| 维度 | 覆盖状态 | 覆盖说明 |
|------|----------|----------|
| 需求痛点 | 证据部分覆盖 | 信号/指标 0；证据 76；评分事实 0 |
| 趋势变化 | 缺少证据 | 信号/指标 0；证据 0；评分事实 0 |
| 视觉证明 | 证据部分覆盖 | 信号/指标 0；证据 76；评分事实 0 |
| 关键指标 | 证据部分覆盖 | 信号/指标 0；证据 76；评分事实 0 |
| 货架承接 | 证据部分覆盖 | 信号/指标 0；证据 76；评分事实 0 |

#### 动作与证据依赖

| 状态 | 优先级 | 动作项 | 场景 | 证据依赖 | 需补证据 |
|------|--------|--------|------|----------|----------|
| 可执行 | P1 | 标题与首屏文案 | 货架承接 | 必须依赖：需求痛点；参考判断：趋势变化, 关键指标 | — |
| 可执行 | P1 | 链接分流方案 | 货架承接 | 必须依赖：需求痛点, 货架承接, 关键指标；参考判断：趋势变化 | — |
| 可执行 | P1 | 详情页模块 | 货架承接 | 必须依赖：需求痛点, 视觉证明, 货架承接；参考判断：关键指标 | — |

### 证据链详情
<details>
<summary>展开技术溯源字段</summary>

- scoreSnapshotRef: `opportunity/action_candidate_matrix.json#actions/3`
- fiveDimensionTraceRef: `blueprints/execution_blueprint.json#blueprints/blueprint_lane_opportunity_price_barrier/sourceTrace/fiveDimensionTrace`
- sourceTrace.primarySignals: `{"demandSignalId": null, "visualPromiseId": null, "shelfFitSignalId": null}`

| handoffId | executionSkill | scenarioRef | traceCoverage | materialGapRefs |
|-----------|----------------|-------------|---------------|-----------------|
| `lane_opportunity_price_barrier__lane_opportunity_price_barrier_title_optimizer_1_shelf_side__title-optimizer` | `title-optimizer` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_price_barrier/lane_opportunity_price_barrier_title_optimizer_1_shelf_side` | `{"requiredDimensions": ["demand"], "contextDimensions": ["trend", "metric"]}` | `[]` |
| `lane_opportunity_price_barrier__lane_opportunity_price_barrier_link_fission_2_shelf_side__link-fission-planner` | `link-fission-planner` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_price_barrier/lane_opportunity_price_barrier_link_fission_2_shelf_side` | `{"requiredDimensions": ["demand", "shelf", "metric"], "contextDimensions": ["trend"]}` | `[]` |
| `lane_opportunity_price_barrier__lane_opportunity_price_barrier_detail_page_builder_3_shelf_side__detail-page-builder` | `detail-page-builder` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_price_barrier/lane_opportunity_price_barrier_detail_page_builder_3_shelf_side` | `{"requiredDimensions": ["demand", "visual", "shelf"], "contextDimensions": ["metric"]}` | `[]` |
</details>

### 机会 lane_opportunity_naturalness_quality

- 评分档位：medium
- 建议路径：action_candidate_matrix
- 适用方向：货架承接=是；内容种草=是
- 下一步：可直接进入执行：主图方案, 详情页模块, 内容脚本

#### 证据覆盖

| 维度 | 覆盖状态 | 覆盖说明 |
|------|----------|----------|
| 需求痛点 | 证据部分覆盖 | 信号/指标 0；证据 70；评分事实 0 |
| 趋势变化 | 缺少证据 | 信号/指标 0；证据 0；评分事实 0 |
| 视觉证明 | 证据部分覆盖 | 信号/指标 0；证据 70；评分事实 0 |
| 关键指标 | 证据部分覆盖 | 信号/指标 0；证据 70；评分事实 0 |
| 货架承接 | 证据部分覆盖 | 信号/指标 0；证据 70；评分事实 0 |

#### 动作与证据依赖

| 状态 | 优先级 | 动作项 | 场景 | 证据依赖 | 需补证据 |
|------|--------|--------|------|----------|----------|
| 可执行 | P1 | 主图方案 | 货架承接 | 必须依赖：需求痛点, 视觉证明, 货架承接；参考判断：— | — |
| 可执行 | P1 | 详情页模块 | 货架承接 | 必须依赖：需求痛点, 视觉证明, 货架承接；参考判断：关键指标 | — |
| 可执行 | P1 | 内容脚本 | 内容种草 | 必须依赖：需求痛点, 视觉证明；参考判断：趋势变化, 关键指标 | — |

### 证据链详情
<details>
<summary>展开技术溯源字段</summary>

- scoreSnapshotRef: `opportunity/action_candidate_matrix.json#actions/6`
- fiveDimensionTraceRef: `blueprints/execution_blueprint.json#blueprints/blueprint_lane_opportunity_naturalness_quality/sourceTrace/fiveDimensionTrace`
- sourceTrace.primarySignals: `{"demandSignalId": null, "visualPromiseId": null, "shelfFitSignalId": null}`

| handoffId | executionSkill | scenarioRef | traceCoverage | materialGapRefs |
|-----------|----------------|-------------|---------------|-----------------|
| `lane_opportunity_naturalness_quality__lane_opportunity_naturalness_quality_main_image_spec_1_shelf_side__main-image-spec` | `main-image-spec` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_naturalness_quality/lane_opportunity_naturalness_quality_main_image_spec_1_shelf_side` | `{"requiredDimensions": ["demand", "visual", "shelf"], "contextDimensions": []}` | `[]` |
| `lane_opportunity_naturalness_quality__lane_opportunity_naturalness_quality_detail_page_builder_2_shelf_side__detail-page-builder` | `detail-page-builder` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_naturalness_quality/lane_opportunity_naturalness_quality_detail_page_builder_2_shelf_side` | `{"requiredDimensions": ["demand", "visual", "shelf"], "contextDimensions": ["metric"]}` | `[]` |
| `lane_opportunity_naturalness_quality__lane_opportunity_naturalness_quality_content_script_3_content_side__content-script` | `content-script` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_naturalness_quality/lane_opportunity_naturalness_quality_content_script_3_content_side` | `{"requiredDimensions": ["demand", "visual"], "contextDimensions": ["trend", "metric"]}` | `[]` |
</details>

### 机会 lane_opportunity_hair_problem

- 评分档位：medium
- 建议路径：action_candidate_matrix
- 适用方向：货架承接=是；内容种草=否
- 下一步：可直接进入执行：主图方案, 详情页模块, 链接分流方案

#### 证据覆盖

| 维度 | 覆盖状态 | 覆盖说明 |
|------|----------|----------|
| 需求痛点 | 证据部分覆盖 | 信号/指标 0；证据 78；评分事实 0 |
| 趋势变化 | 缺少证据 | 信号/指标 0；证据 0；评分事实 0 |
| 视觉证明 | 证据部分覆盖 | 信号/指标 0；证据 78；评分事实 0 |
| 关键指标 | 证据部分覆盖 | 信号/指标 0；证据 78；评分事实 0 |
| 货架承接 | 证据部分覆盖 | 信号/指标 0；证据 78；评分事实 0 |

#### 动作与证据依赖

| 状态 | 优先级 | 动作项 | 场景 | 证据依赖 | 需补证据 |
|------|--------|--------|------|----------|----------|
| 可执行 | P1 | 主图方案 | 货架承接 | 必须依赖：需求痛点, 视觉证明, 货架承接；参考判断：— | — |
| 可执行 | P1 | 详情页模块 | 货架承接 | 必须依赖：需求痛点, 视觉证明, 货架承接；参考判断：关键指标 | — |
| 可执行 | P1 | 链接分流方案 | 货架承接 | 必须依赖：需求痛点, 货架承接, 关键指标；参考判断：趋势变化 | — |

### 证据链详情
<details>
<summary>展开技术溯源字段</summary>

- scoreSnapshotRef: `opportunity/action_candidate_matrix.json#actions/9`
- fiveDimensionTraceRef: `blueprints/execution_blueprint.json#blueprints/blueprint_lane_opportunity_hair_problem/sourceTrace/fiveDimensionTrace`
- sourceTrace.primarySignals: `{"demandSignalId": null, "visualPromiseId": null, "shelfFitSignalId": null}`

| handoffId | executionSkill | scenarioRef | traceCoverage | materialGapRefs |
|-----------|----------------|-------------|---------------|-----------------|
| `lane_opportunity_hair_problem__lane_opportunity_hair_problem_main_image_spec_1_shelf_side__main-image-spec` | `main-image-spec` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_hair_problem/lane_opportunity_hair_problem_main_image_spec_1_shelf_side` | `{"requiredDimensions": ["demand", "visual", "shelf"], "contextDimensions": []}` | `[]` |
| `lane_opportunity_hair_problem__lane_opportunity_hair_problem_detail_page_builder_2_shelf_side__detail-page-builder` | `detail-page-builder` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_hair_problem/lane_opportunity_hair_problem_detail_page_builder_2_shelf_side` | `{"requiredDimensions": ["demand", "visual", "shelf"], "contextDimensions": ["metric"]}` | `[]` |
| `lane_opportunity_hair_problem__lane_opportunity_hair_problem_link_fission_3_shelf_side__link-fission-planner` | `link-fission-planner` | `blueprints/execution_blueprint.json#blueprint_lane_opportunity_hair_problem/lane_opportunity_hair_problem_link_fission_3_shelf_side` | `{"requiredDimensions": ["demand", "shelf", "metric"], "contextDimensions": ["trend"]}` | `[]` |
</details>
