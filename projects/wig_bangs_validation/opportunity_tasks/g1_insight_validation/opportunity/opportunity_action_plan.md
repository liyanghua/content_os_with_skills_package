# 机会动作卡 — g1_insight_validation

生成时间：2026-06-07T14:22:00.672285+00:00

机会数：3  
执行链状态：存在执行阻断  
可执行动作：9  需补证据：10  暂不执行：0

[查看完整机会推理卡片报告](reasoning_card_report.html)

## 机会动作卡

### 机会 opportunity_001

- 评分档位：medium
- 建议路径：优化现有商品
- 适用方向：货架承接=是；内容种草=是
- 下一步：先补齐视觉承诺缺少可验证的证据素材，再推进主图方案。

#### 证据覆盖

| 维度 | 覆盖状态 | 覆盖说明 |
|------|----------|----------|
| 需求痛点 | 证据充分 | 信号/指标 1；证据 47；评分事实 1 |
| 趋势变化 | 证据充分 | 信号/指标 1；证据 10；评分事实 1 |
| 视觉证明 | 证据部分覆盖 | 信号/指标 1；证据 9；评分事实 1 |
| 关键指标 | 证据部分覆盖 | 信号/指标 1；证据 0；评分事实 4 |
| 货架承接 | 证据充分 | 信号/指标 1；证据 15；评分事实 1 |

#### 动作与证据依赖

| 状态 | 优先级 | 动作项 | 场景 | 证据依赖 | 需补证据 |
|------|--------|--------|------|----------|----------|
| 可执行 | P1 | 标题与首屏文案 | 内容与货架共用 | 必须依赖：需求痛点；参考判断：趋势变化, 关键指标 | — |
| 可执行 | P1 | 标题与首屏文案 | 内容与货架共用 | 必须依赖：需求痛点；参考判断：趋势变化, 关键指标 | — |
| 需补证据 | P1 | 主图方案 | 货架承接 | 必须依赖：需求痛点, 视觉证明, 货架承接；参考判断：— | 视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明；视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明 |
| 可执行 | P1 | 详情页模块 | 货架承接 | 必须依赖：需求痛点, 视觉证明, 货架承接；参考判断：关键指标 | 视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明；视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明 |
| 需补证据 | P1 | 短视频分镜 | 内容与货架共用 | 必须依赖：需求痛点, 视觉证明；参考判断：趋势变化, 关键指标 | 视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明；视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明 |
| 需补证据 | P1 | 短视频分镜 | 内容与货架共用 | 必须依赖：需求痛点, 视觉证明；参考判断：趋势变化, 关键指标 | 视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明；视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明 |
| 可执行 | P1 | 内容脚本 | 内容种草 | 必须依赖：需求痛点, 视觉证明；参考判断：趋势变化, 关键指标 | 视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明；视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明 |
| 可执行 | P1 | 链接分流方案 | 货架承接 | 必须依赖：需求痛点, 货架承接, 关键指标；参考判断：趋势变化 | 需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据 |
| 可执行 | P1 | 新品验证方案 | 内容与货架共用 | 必须依赖：需求痛点, 货架承接, 关键指标；参考判断：趋势变化, 视觉证明 | 需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据 |

### 证据链详情
<details>
<summary>展开技术溯源字段</summary>

- scoreSnapshotRef: `opportunity/score_gate_result.json#rankedOpportunityCards/0`
- fiveDimensionTraceRef: `blueprints/execution_blueprint.json#blueprints/blueprint_opportunity_001/sourceTrace/fiveDimensionTrace`
- sourceTrace.primarySignals: `{"demandSignalId": "ds_001", "visualPromiseId": "vp_001", "shelfFitSignalId": "sf_001"}`

| handoffId | executionSkill | scenarioRef | traceCoverage | materialGapRefs |
|-----------|----------------|-------------|---------------|-----------------|
| `opportunity_001__opportunity_001_shelf_side__title-optimizer` | `title-optimizer` | `blueprints/execution_blueprint.json#blueprint_opportunity_001/opportunity_001_shelf_side` | `{"requiredDimensions": ["demand"], "contextDimensions": ["trend", "metric"]}` | `[]` |
| `opportunity_001__opportunity_001_content_side__title-optimizer` | `title-optimizer` | `blueprints/execution_blueprint.json#blueprint_opportunity_001/opportunity_001_content_side` | `{"requiredDimensions": ["demand"], "contextDimensions": ["trend", "metric"]}` | `[]` |
| `opportunity_001__opportunity_001_shelf_side__main-image-spec` | `main-image-spec` | `blueprints/execution_blueprint.json#blueprint_opportunity_001/opportunity_001_shelf_side` | `{"requiredDimensions": ["demand", "visual", "shelf"], "contextDimensions": []}` | `[{"gapId": "opportunity_001__visual_proof_missing__b096b385", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[0]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}, {"gapId": "opportunity_001__visual_proof_missing__bb2efc68", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[1]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}]` |
| `opportunity_001__opportunity_001_shelf_side__detail-page-builder` | `detail-page-builder` | `blueprints/execution_blueprint.json#blueprint_opportunity_001/opportunity_001_shelf_side` | `{"requiredDimensions": ["demand", "visual", "shelf"], "contextDimensions": ["metric"]}` | `[{"gapId": "opportunity_001__visual_proof_missing__b096b385", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[0]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}, {"gapId": "opportunity_001__visual_proof_missing__bb2efc68", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[1]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}]` |
| `opportunity_001__opportunity_001_shelf_side__video-storyboard` | `video-storyboard` | `blueprints/execution_blueprint.json#blueprint_opportunity_001/opportunity_001_shelf_side` | `{"requiredDimensions": ["demand", "visual"], "contextDimensions": ["trend", "metric"]}` | `[{"gapId": "opportunity_001__visual_proof_missing__b096b385", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[0]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}, {"gapId": "opportunity_001__visual_proof_missing__bb2efc68", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[1]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}]` |
| `opportunity_001__opportunity_001_content_side__video-storyboard` | `video-storyboard` | `blueprints/execution_blueprint.json#blueprint_opportunity_001/opportunity_001_content_side` | `{"requiredDimensions": ["demand", "visual"], "contextDimensions": ["trend", "metric"]}` | `[{"gapId": "opportunity_001__visual_proof_missing__b096b385", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[0]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}, {"gapId": "opportunity_001__visual_proof_missing__bb2efc68", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[1]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}]` |
| `opportunity_001__opportunity_001_content_side__content-script` | `content-script` | `blueprints/execution_blueprint.json#blueprint_opportunity_001/opportunity_001_content_side` | `{"requiredDimensions": ["demand", "visual"], "contextDimensions": ["trend", "metric"]}` | `[{"gapId": "opportunity_001__visual_proof_missing__b096b385", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[0]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}, {"gapId": "opportunity_001__visual_proof_missing__bb2efc68", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[1]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}]` |
| `opportunity_001__opportunity_level__link-fission-planner` | `link-fission-planner` | `blueprints/execution_blueprint.json#blueprint_opportunity_001` | `{"requiredDimensions": ["demand", "shelf", "metric"], "contextDimensions": ["trend"]}` | `[{"gapId": "opportunity_001__demand_evidence_coverage_gap__acd557f4", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_001", "missingFieldPath": "demand_signals.demandGapReport[dg_001]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_001].severity=medium, upstream gapType=platform_coverage (non-blocking) -> degrade-only"}, {"gapId": "opportunity_001__demand_evidence_coverage_gap__f03499f3", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_002", "missingFieldPath": "demand_signals.demandGapReport[dg_002]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_002].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}, {"gapId": "opportunity_001__demand_evidence_coverage_gap__61ef4acf", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_003", "missingFieldPath": "demand_signals.demandGapReport[dg_003]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_003].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}]` |
| `opportunity_001__opportunity_level__new-product-validation` | `new-product-validation` | `blueprints/execution_blueprint.json#blueprint_opportunity_001` | `{"requiredDimensions": ["demand", "shelf", "metric"], "contextDimensions": ["trend", "visual"]}` | `[{"gapId": "opportunity_001__demand_evidence_coverage_gap__acd557f4", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_001", "missingFieldPath": "demand_signals.demandGapReport[dg_001]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_001].severity=medium, upstream gapType=platform_coverage (non-blocking) -> degrade-only"}, {"gapId": "opportunity_001__demand_evidence_coverage_gap__f03499f3", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_002", "missingFieldPath": "demand_signals.demandGapReport[dg_002]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_002].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}, {"gapId": "opportunity_001__demand_evidence_coverage_gap__61ef4acf", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_003", "missingFieldPath": "demand_signals.demandGapReport[dg_003]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_003].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}]` |
</details>

### 机会 opportunity_002

- 评分档位：medium
- 建议路径：优化现有商品
- 适用方向：货架承接=否；内容种草=是
- 下一步：先补齐视觉承诺信号未能绑定到候选机会卡证据链，再推进短视频分镜。

#### 证据覆盖

| 维度 | 覆盖状态 | 覆盖说明 |
|------|----------|----------|
| 需求痛点 | 证据充分 | 信号/指标 1；证据 47；评分事实 1 |
| 趋势变化 | 证据充分 | 信号/指标 1；证据 10；评分事实 1 |
| 视觉证明 | 缺少证据 | 信号/指标 0；证据 0；评分事实 1 |
| 关键指标 | 证据部分覆盖 | 信号/指标 1；证据 0；评分事实 4 |
| 货架承接 | 缺少证据 | 信号/指标 0；证据 0；评分事实 1 |

#### 动作与证据依赖

| 状态 | 优先级 | 动作项 | 场景 | 证据依赖 | 需补证据 |
|------|--------|--------|------|----------|----------|
| 可执行 | P1 | 标题与首屏文案 | 内容与货架共用 | 必须依赖：需求痛点；参考判断：趋势变化, 关键指标 | 视觉承诺信号未能绑定到候选机会卡证据链；严重度：高；来源：视觉证明 |
| 需补证据 | P1 | 短视频分镜 | 内容与货架共用 | 必须依赖：需求痛点, 视觉证明；参考判断：趋势变化, 关键指标 | 视觉承诺信号未能绑定到候选机会卡证据链；严重度：高；来源：视觉证明 |
| 需补证据 | P1 | 内容脚本 | 内容种草 | 必须依赖：需求痛点, 视觉证明；参考判断：趋势变化, 关键指标 | 视觉承诺信号未能绑定到候选机会卡证据链；严重度：高；来源：视觉证明 |
| 需补证据 | P1 | 链接分流方案 | 货架承接 | 必须依赖：需求痛点, 货架承接, 关键指标；参考判断：趋势变化 | 货架适配信号未能绑定到候选机会卡证据链；严重度：高；来源：货架承接；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据 |
| 需补证据 | P1 | 新品验证方案 | 内容与货架共用 | 必须依赖：需求痛点, 货架承接, 关键指标；参考判断：趋势变化, 视觉证明 | 货架适配信号未能绑定到候选机会卡证据链；严重度：高；来源：货架承接；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据 |

### 证据链详情
<details>
<summary>展开技术溯源字段</summary>

- scoreSnapshotRef: `opportunity/score_gate_result.json#rankedOpportunityCards/1`
- fiveDimensionTraceRef: `blueprints/execution_blueprint.json#blueprints/blueprint_opportunity_002/sourceTrace/fiveDimensionTrace`
- sourceTrace.primarySignals: `{"demandSignalId": "ds_001", "visualPromiseId": null, "shelfFitSignalId": null}`

| handoffId | executionSkill | scenarioRef | traceCoverage | materialGapRefs |
|-----------|----------------|-------------|---------------|-----------------|
| `opportunity_002__opportunity_002_content_side__title-optimizer` | `title-optimizer` | `blueprints/execution_blueprint.json#blueprint_opportunity_002/opportunity_002_content_side` | `{"requiredDimensions": ["demand"], "contextDimensions": ["trend", "metric"]}` | `[{"gapId": "opportunity_002__visual_signal_unresolved__d7521017", "gapType": "visual_signal_unresolved", "sourceRef": null, "missingFieldPath": "visual_hypotheses.visualPromises", "severity": "high", "severitySource": "stage signal unresolved for visual: card cited expectedIds=[] but no matching upstream signal; treated as high by contract"}]` |
| `opportunity_002__opportunity_002_content_side__video-storyboard` | `video-storyboard` | `blueprints/execution_blueprint.json#blueprint_opportunity_002/opportunity_002_content_side` | `{"requiredDimensions": ["demand", "visual"], "contextDimensions": ["trend", "metric"]}` | `[{"gapId": "opportunity_002__visual_signal_unresolved__d7521017", "gapType": "visual_signal_unresolved", "sourceRef": null, "missingFieldPath": "visual_hypotheses.visualPromises", "severity": "high", "severitySource": "stage signal unresolved for visual: card cited expectedIds=[] but no matching upstream signal; treated as high by contract"}]` |
| `opportunity_002__opportunity_002_content_side__content-script` | `content-script` | `blueprints/execution_blueprint.json#blueprint_opportunity_002/opportunity_002_content_side` | `{"requiredDimensions": ["demand", "visual"], "contextDimensions": ["trend", "metric"]}` | `[{"gapId": "opportunity_002__visual_signal_unresolved__d7521017", "gapType": "visual_signal_unresolved", "sourceRef": null, "missingFieldPath": "visual_hypotheses.visualPromises", "severity": "high", "severitySource": "stage signal unresolved for visual: card cited expectedIds=[] but no matching upstream signal; treated as high by contract"}]` |
| `opportunity_002__opportunity_level__link-fission-planner` | `link-fission-planner` | `blueprints/execution_blueprint.json#blueprint_opportunity_002` | `{"requiredDimensions": ["demand", "shelf", "metric"], "contextDimensions": ["trend"]}` | `[{"gapId": "opportunity_002__shelf_signal_unresolved__f568531a", "gapType": "shelf_signal_unresolved", "sourceRef": null, "missingFieldPath": "shelf_fit_report.shelfFitSignals", "severity": "high", "severitySource": "stage signal unresolved for shelf: card cited expectedIds=[] but no matching upstream signal; treated as high by contract"}, {"gapId": "opportunity_002__demand_evidence_coverage_gap__acd557f4", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_001", "missingFieldPath": "demand_signals.demandGapReport[dg_001]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_001].severity=medium, upstream gapType=platform_coverage (non-blocking) -> degrade-only"}, {"gapId": "opportunity_002__demand_evidence_coverage_gap__f03499f3", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_002", "missingFieldPath": "demand_signals.demandGapReport[dg_002]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_002].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}, {"gapId": "opportunity_002__demand_evidence_coverage_gap__61ef4acf", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_003", "missingFieldPath": "demand_signals.demandGapReport[dg_003]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_003].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}]` |
| `opportunity_002__opportunity_level__new-product-validation` | `new-product-validation` | `blueprints/execution_blueprint.json#blueprint_opportunity_002` | `{"requiredDimensions": ["demand", "shelf", "metric"], "contextDimensions": ["trend", "visual"]}` | `[{"gapId": "opportunity_002__shelf_signal_unresolved__f568531a", "gapType": "shelf_signal_unresolved", "sourceRef": null, "missingFieldPath": "shelf_fit_report.shelfFitSignals", "severity": "high", "severitySource": "stage signal unresolved for shelf: card cited expectedIds=[] but no matching upstream signal; treated as high by contract"}, {"gapId": "opportunity_002__demand_evidence_coverage_gap__acd557f4", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_001", "missingFieldPath": "demand_signals.demandGapReport[dg_001]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_001].severity=medium, upstream gapType=platform_coverage (non-blocking) -> degrade-only"}, {"gapId": "opportunity_002__demand_evidence_coverage_gap__f03499f3", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_002", "missingFieldPath": "demand_signals.demandGapReport[dg_002]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_002].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}, {"gapId": "opportunity_002__demand_evidence_coverage_gap__61ef4acf", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_003", "missingFieldPath": "demand_signals.demandGapReport[dg_003]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_003].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}]` |
</details>

### 机会 opportunity_003

- 评分档位：medium
- 建议路径：优化现有商品
- 适用方向：货架承接=否；内容种草=是
- 下一步：先补齐视觉承诺缺少可验证的证据素材，再推进短视频分镜。

#### 证据覆盖

| 维度 | 覆盖状态 | 覆盖说明 |
|------|----------|----------|
| 需求痛点 | 证据充分 | 信号/指标 1；证据 47；评分事实 1 |
| 趋势变化 | 缺少证据 | 信号/指标 0；证据 0；评分事实 1 |
| 视觉证明 | 证据部分覆盖 | 信号/指标 1；证据 9；评分事实 1 |
| 关键指标 | 证据部分覆盖 | 信号/指标 1；证据 0；评分事实 4 |
| 货架承接 | 缺少证据 | 信号/指标 0；证据 0；评分事实 1 |

#### 动作与证据依赖

| 状态 | 优先级 | 动作项 | 场景 | 证据依赖 | 需补证据 |
|------|--------|--------|------|----------|----------|
| 可执行 | P1 | 标题与首屏文案 | 内容与货架共用 | 必须依赖：需求痛点；参考判断：趋势变化, 关键指标 | — |
| 需补证据 | P1 | 短视频分镜 | 内容与货架共用 | 必须依赖：需求痛点, 视觉证明；参考判断：趋势变化, 关键指标 | 视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明；视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明 |
| 可执行 | P1 | 内容脚本 | 内容种草 | 必须依赖：需求痛点, 视觉证明；参考判断：趋势变化, 关键指标 | 视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明；视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明；趋势信号未能绑定到候选机会卡证据链；严重度：中；来源：趋势证据 |
| 需补证据 | P1 | 链接分流方案 | 货架承接 | 必须依赖：需求痛点, 货架承接, 关键指标；参考判断：趋势变化 | 货架适配信号未能绑定到候选机会卡证据链；严重度：高；来源：货架承接；趋势信号未能绑定到候选机会卡证据链；严重度：中；来源：趋势证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据 |
| 需补证据 | P1 | 新品验证方案 | 内容与货架共用 | 必须依赖：需求痛点, 货架承接, 关键指标；参考判断：趋势变化, 视觉证明 | 货架适配信号未能绑定到候选机会卡证据链；严重度：高；来源：货架承接；趋势信号未能绑定到候选机会卡证据链；严重度：中；来源：趋势证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据；需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据 |

### 证据链详情
<details>
<summary>展开技术溯源字段</summary>

- scoreSnapshotRef: `opportunity/score_gate_result.json#rankedOpportunityCards/2`
- fiveDimensionTraceRef: `blueprints/execution_blueprint.json#blueprints/blueprint_opportunity_003/sourceTrace/fiveDimensionTrace`
- sourceTrace.primarySignals: `{"demandSignalId": "ds_001", "visualPromiseId": "vp_001", "shelfFitSignalId": null}`

| handoffId | executionSkill | scenarioRef | traceCoverage | materialGapRefs |
|-----------|----------------|-------------|---------------|-----------------|
| `opportunity_003__opportunity_003_content_side__title-optimizer` | `title-optimizer` | `blueprints/execution_blueprint.json#blueprint_opportunity_003/opportunity_003_content_side` | `{"requiredDimensions": ["demand"], "contextDimensions": ["trend", "metric"]}` | `[]` |
| `opportunity_003__opportunity_003_content_side__video-storyboard` | `video-storyboard` | `blueprints/execution_blueprint.json#blueprint_opportunity_003/opportunity_003_content_side` | `{"requiredDimensions": ["demand", "visual"], "contextDimensions": ["trend", "metric"]}` | `[{"gapId": "opportunity_003__visual_proof_missing__b096b385", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[0]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}, {"gapId": "opportunity_003__visual_proof_missing__bb2efc68", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[1]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}]` |
| `opportunity_003__opportunity_003_content_side__content-script` | `content-script` | `blueprints/execution_blueprint.json#blueprint_opportunity_003/opportunity_003_content_side` | `{"requiredDimensions": ["demand", "visual"], "contextDimensions": ["trend", "metric"]}` | `[{"gapId": "opportunity_003__visual_proof_missing__b096b385", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[0]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}, {"gapId": "opportunity_003__visual_proof_missing__bb2efc68", "gapType": "visual_proof_missing", "sourceRef": "vp_001", "missingFieldPath": "visual_hypotheses.visualPromises[vp_001].missingEvidence[1]", "severity": "high", "severitySource": "visual_promise[vp_001].confidence=medium and promiseProofGap gate active -> high"}, {"gapId": "opportunity_003__trend_signal_unresolved__4197fea8", "gapType": "trend_signal_unresolved", "sourceRef": null, "missingFieldPath": "trend_signals.trendSignals", "severity": "medium", "severitySource": "stage signal unresolved for trend: card cited expectedIds=[] but no matching upstream signal; treated as medium by contract"}]` |
| `opportunity_003__opportunity_level__link-fission-planner` | `link-fission-planner` | `blueprints/execution_blueprint.json#blueprint_opportunity_003` | `{"requiredDimensions": ["demand", "shelf", "metric"], "contextDimensions": ["trend"]}` | `[{"gapId": "opportunity_003__shelf_signal_unresolved__f568531a", "gapType": "shelf_signal_unresolved", "sourceRef": null, "missingFieldPath": "shelf_fit_report.shelfFitSignals", "severity": "high", "severitySource": "stage signal unresolved for shelf: card cited expectedIds=[] but no matching upstream signal; treated as high by contract"}, {"gapId": "opportunity_003__trend_signal_unresolved__4197fea8", "gapType": "trend_signal_unresolved", "sourceRef": null, "missingFieldPath": "trend_signals.trendSignals", "severity": "medium", "severitySource": "stage signal unresolved for trend: card cited expectedIds=[] but no matching upstream signal; treated as medium by contract"}, {"gapId": "opportunity_003__demand_evidence_coverage_gap__acd557f4", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_001", "missingFieldPath": "demand_signals.demandGapReport[dg_001]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_001].severity=medium, upstream gapType=platform_coverage (non-blocking) -> degrade-only"}, {"gapId": "opportunity_003__demand_evidence_coverage_gap__f03499f3", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_002", "missingFieldPath": "demand_signals.demandGapReport[dg_002]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_002].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}, {"gapId": "opportunity_003__demand_evidence_coverage_gap__61ef4acf", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_003", "missingFieldPath": "demand_signals.demandGapReport[dg_003]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_003].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}]` |
| `opportunity_003__opportunity_level__new-product-validation` | `new-product-validation` | `blueprints/execution_blueprint.json#blueprint_opportunity_003` | `{"requiredDimensions": ["demand", "shelf", "metric"], "contextDimensions": ["trend", "visual"]}` | `[{"gapId": "opportunity_003__shelf_signal_unresolved__f568531a", "gapType": "shelf_signal_unresolved", "sourceRef": null, "missingFieldPath": "shelf_fit_report.shelfFitSignals", "severity": "high", "severitySource": "stage signal unresolved for shelf: card cited expectedIds=[] but no matching upstream signal; treated as high by contract"}, {"gapId": "opportunity_003__trend_signal_unresolved__4197fea8", "gapType": "trend_signal_unresolved", "sourceRef": null, "missingFieldPath": "trend_signals.trendSignals", "severity": "medium", "severitySource": "stage signal unresolved for trend: card cited expectedIds=[] but no matching upstream signal; treated as medium by contract"}, {"gapId": "opportunity_003__demand_evidence_coverage_gap__acd557f4", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_001", "missingFieldPath": "demand_signals.demandGapReport[dg_001]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_001].severity=medium, upstream gapType=platform_coverage (non-blocking) -> degrade-only"}, {"gapId": "opportunity_003__demand_evidence_coverage_gap__f03499f3", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_002", "missingFieldPath": "demand_signals.demandGapReport[dg_002]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_002].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}, {"gapId": "opportunity_003__demand_evidence_coverage_gap__61ef4acf", "gapType": "demand_evidence_coverage_gap", "sourceRef": "dg_003", "missingFieldPath": "demand_signals.demandGapReport[dg_003]", "severity": "medium", "severitySource": "demand_signals.demandGapReport[dg_003].severity=medium, upstream gapType=evidence_type_missing (non-blocking) -> degrade-only"}]` |
</details>

## 需补证据汇总

- 机会 opportunity_001：视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明
- 机会 opportunity_001：视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明
- 机会 opportunity_002：视觉承诺信号未能绑定到候选机会卡证据链；严重度：高；来源：视觉证明
- 机会 opportunity_002：货架适配信号未能绑定到候选机会卡证据链；严重度：高；来源：货架承接
- 机会 opportunity_003：货架适配信号未能绑定到候选机会卡证据链；严重度：高；来源：货架承接
- 机会 opportunity_003：视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明
- 机会 opportunity_003：视觉承诺缺少可验证的证据素材；严重度：高；来源：视觉证明
- 机会 opportunity_001：需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据
- 机会 opportunity_001：需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据
- 机会 opportunity_001：需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据
- 机会 opportunity_002：需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据
- 机会 opportunity_002：需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据
- 机会 opportunity_002：需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据
- 机会 opportunity_003：趋势信号未能绑定到候选机会卡证据链；严重度：中；来源：趋势证据
- 机会 opportunity_003：需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据
- 机会 opportunity_003：需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据
- 机会 opportunity_003：需求证据覆盖不足（单平台/缺复购等），数据质量降级但不阻断；严重度：中；来源：需求证据

## 技术溯源：gapImpactGraph

<details>
<summary>展开 gapImpactGraph</summary>

| severity | mode | gapId | gapType | handoff | status |
|----------|------|-------|---------|---------|--------|
| high | blocks | `opportunity_001__visual_proof_missing__b096b385` | `visual_proof_missing` | `opportunity_001__opportunity_001_content_side__video-storyboard` | blocked |
| high | blocks | `opportunity_001__visual_proof_missing__bb2efc68` | `visual_proof_missing` | `opportunity_001__opportunity_001_content_side__video-storyboard` | blocked |
| high | blocks | `opportunity_001__visual_proof_missing__b096b385` | `visual_proof_missing` | `opportunity_001__opportunity_001_shelf_side__main-image-spec` | blocked |
| high | blocks | `opportunity_001__visual_proof_missing__bb2efc68` | `visual_proof_missing` | `opportunity_001__opportunity_001_shelf_side__main-image-spec` | blocked |
| high | blocks | `opportunity_001__visual_proof_missing__b096b385` | `visual_proof_missing` | `opportunity_001__opportunity_001_shelf_side__video-storyboard` | blocked |
| high | blocks | `opportunity_001__visual_proof_missing__bb2efc68` | `visual_proof_missing` | `opportunity_001__opportunity_001_shelf_side__video-storyboard` | blocked |
| high | blocks | `opportunity_002__visual_signal_unresolved__d7521017` | `visual_signal_unresolved` | `opportunity_002__opportunity_002_content_side__content-script` | blocked |
| high | blocks | `opportunity_002__visual_signal_unresolved__d7521017` | `visual_signal_unresolved` | `opportunity_002__opportunity_002_content_side__video-storyboard` | blocked |
| high | blocks | `opportunity_002__shelf_signal_unresolved__f568531a` | `shelf_signal_unresolved` | `opportunity_002__opportunity_level__link-fission-planner` | blocked |
| high | blocks | `opportunity_002__shelf_signal_unresolved__f568531a` | `shelf_signal_unresolved` | `opportunity_002__opportunity_level__new-product-validation` | blocked |
| high | blocks | `opportunity_003__visual_proof_missing__b096b385` | `visual_proof_missing` | `opportunity_003__opportunity_003_content_side__video-storyboard` | blocked |
| high | blocks | `opportunity_003__visual_proof_missing__bb2efc68` | `visual_proof_missing` | `opportunity_003__opportunity_003_content_side__video-storyboard` | blocked |
| high | blocks | `opportunity_003__shelf_signal_unresolved__f568531a` | `shelf_signal_unresolved` | `opportunity_003__opportunity_level__link-fission-planner` | blocked |
| high | blocks | `opportunity_003__shelf_signal_unresolved__f568531a` | `shelf_signal_unresolved` | `opportunity_003__opportunity_level__new-product-validation` | blocked |
| high | degrades | `opportunity_001__visual_proof_missing__b096b385` | `visual_proof_missing` | `opportunity_001__opportunity_001_content_side__content-script` | ready |
| high | degrades | `opportunity_001__visual_proof_missing__bb2efc68` | `visual_proof_missing` | `opportunity_001__opportunity_001_content_side__content-script` | ready |
| high | degrades | `opportunity_001__visual_proof_missing__b096b385` | `visual_proof_missing` | `opportunity_001__opportunity_001_shelf_side__detail-page-builder` | ready |
| high | degrades | `opportunity_001__visual_proof_missing__bb2efc68` | `visual_proof_missing` | `opportunity_001__opportunity_001_shelf_side__detail-page-builder` | ready |
| high | degrades | `opportunity_002__visual_signal_unresolved__d7521017` | `visual_signal_unresolved` | `opportunity_002__opportunity_002_content_side__title-optimizer` | ready |
| high | degrades | `opportunity_003__visual_proof_missing__b096b385` | `visual_proof_missing` | `opportunity_003__opportunity_003_content_side__content-script` | ready |
| high | degrades | `opportunity_003__visual_proof_missing__bb2efc68` | `visual_proof_missing` | `opportunity_003__opportunity_003_content_side__content-script` | ready |
| medium | degrades | `opportunity_001__demand_evidence_coverage_gap__acd557f4` | `demand_evidence_coverage_gap` | `opportunity_001__opportunity_level__link-fission-planner` | ready |
| medium | degrades | `opportunity_001__demand_evidence_coverage_gap__f03499f3` | `demand_evidence_coverage_gap` | `opportunity_001__opportunity_level__link-fission-planner` | ready |
| medium | degrades | `opportunity_001__demand_evidence_coverage_gap__61ef4acf` | `demand_evidence_coverage_gap` | `opportunity_001__opportunity_level__link-fission-planner` | ready |
| medium | degrades | `opportunity_001__demand_evidence_coverage_gap__acd557f4` | `demand_evidence_coverage_gap` | `opportunity_001__opportunity_level__new-product-validation` | ready |
| medium | degrades | `opportunity_001__demand_evidence_coverage_gap__f03499f3` | `demand_evidence_coverage_gap` | `opportunity_001__opportunity_level__new-product-validation` | ready |
| medium | degrades | `opportunity_001__demand_evidence_coverage_gap__61ef4acf` | `demand_evidence_coverage_gap` | `opportunity_001__opportunity_level__new-product-validation` | ready |
| medium | degrades | `opportunity_002__demand_evidence_coverage_gap__acd557f4` | `demand_evidence_coverage_gap` | `opportunity_002__opportunity_level__link-fission-planner` | blocked |
| medium | degrades | `opportunity_002__demand_evidence_coverage_gap__f03499f3` | `demand_evidence_coverage_gap` | `opportunity_002__opportunity_level__link-fission-planner` | blocked |
| medium | degrades | `opportunity_002__demand_evidence_coverage_gap__61ef4acf` | `demand_evidence_coverage_gap` | `opportunity_002__opportunity_level__link-fission-planner` | blocked |
| medium | degrades | `opportunity_002__demand_evidence_coverage_gap__acd557f4` | `demand_evidence_coverage_gap` | `opportunity_002__opportunity_level__new-product-validation` | blocked |
| medium | degrades | `opportunity_002__demand_evidence_coverage_gap__f03499f3` | `demand_evidence_coverage_gap` | `opportunity_002__opportunity_level__new-product-validation` | blocked |
| medium | degrades | `opportunity_002__demand_evidence_coverage_gap__61ef4acf` | `demand_evidence_coverage_gap` | `opportunity_002__opportunity_level__new-product-validation` | blocked |
| medium | degrades | `opportunity_003__trend_signal_unresolved__4197fea8` | `trend_signal_unresolved` | `opportunity_003__opportunity_003_content_side__content-script` | ready |
| medium | degrades | `opportunity_003__trend_signal_unresolved__4197fea8` | `trend_signal_unresolved` | `opportunity_003__opportunity_level__link-fission-planner` | blocked |
| medium | degrades | `opportunity_003__demand_evidence_coverage_gap__acd557f4` | `demand_evidence_coverage_gap` | `opportunity_003__opportunity_level__link-fission-planner` | blocked |
| medium | degrades | `opportunity_003__demand_evidence_coverage_gap__f03499f3` | `demand_evidence_coverage_gap` | `opportunity_003__opportunity_level__link-fission-planner` | blocked |
| medium | degrades | `opportunity_003__demand_evidence_coverage_gap__61ef4acf` | `demand_evidence_coverage_gap` | `opportunity_003__opportunity_level__link-fission-planner` | blocked |
| medium | degrades | `opportunity_003__trend_signal_unresolved__4197fea8` | `trend_signal_unresolved` | `opportunity_003__opportunity_level__new-product-validation` | blocked |
| medium | degrades | `opportunity_003__demand_evidence_coverage_gap__acd557f4` | `demand_evidence_coverage_gap` | `opportunity_003__opportunity_level__new-product-validation` | blocked |
| medium | degrades | `opportunity_003__demand_evidence_coverage_gap__f03499f3` | `demand_evidence_coverage_gap` | `opportunity_003__opportunity_level__new-product-validation` | blocked |
| medium | degrades | `opportunity_003__demand_evidence_coverage_gap__61ef4acf` | `demand_evidence_coverage_gap` | `opportunity_003__opportunity_level__new-product-validation` | blocked |
</details>

## 执行链质量判断

### 阻断
- opportunity_001__opportunity_001_content_side__video-storyboard blocked by high-severity gap visual_proof_missing
- opportunity_001__opportunity_001_shelf_side__main-image-spec blocked by high-severity gap visual_proof_missing
- opportunity_001__opportunity_001_shelf_side__video-storyboard blocked by high-severity gap visual_proof_missing
- opportunity_002__opportunity_002_content_side__content-script blocked by high-severity gap visual_signal_unresolved
- opportunity_002__opportunity_002_content_side__video-storyboard blocked by high-severity gap visual_signal_unresolved
- opportunity_002__opportunity_level__link-fission-planner blocked by high-severity gap shelf_signal_unresolved
- opportunity_002__opportunity_level__new-product-validation blocked by high-severity gap shelf_signal_unresolved
- opportunity_003__opportunity_003_content_side__video-storyboard blocked by high-severity gap visual_proof_missing
- opportunity_003__opportunity_level__link-fission-planner blocked by high-severity gap shelf_signal_unresolved
- opportunity_003__opportunity_level__new-product-validation blocked by high-severity gap shelf_signal_unresolved

### 预警
- opportunity_001__opportunity_001_content_side__content-script affected by high-severity gap visual_proof_missing (mode=degrades, status=ready)
- opportunity_001__opportunity_001_shelf_side__detail-page-builder affected by high-severity gap visual_proof_missing (mode=degrades, status=ready)
- opportunity_002__opportunity_002_content_side__title-optimizer affected by high-severity gap visual_signal_unresolved (mode=degrades, status=ready)
- opportunity_003__opportunity_003_content_side__content-script affected by high-severity gap visual_proof_missing (mode=degrades, status=ready)
