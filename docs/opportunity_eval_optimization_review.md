# 机会洞察包优化技术评审

> 评估视角：分层评估体系（L0–L4）。优先级按「对机会卡质量+多样性、行动卡可执行度」的边际影响从大到小排序。
> 范围：仅评审，不含实现。
>
> Canonical spec：L2 业务质量评估的正式口径已沉淀到
> `docs/specs/opportunity_l2_business_quality_eval_spec.md`。本文保留为历史评审背景；如果指标口径冲突，以 spec 为准。

## 1. 现状

WIG（假发刘海验证）样本最近一轮 `run_eval_report.json`：

| 层 | 指标 | 实测 | 阈值 | 等级 |
|---|---|---|---|---|
| L0 | artifactCoverageRate | 0.90 | ≥1.0 | 红 |
| L0 | qualityEvalOverallPassRate | 0.83 | ≥1.0 | 红 |
| L2 | duplicateOpportunityRate | 0.67 | ≤0.30 | 红 |
| L2 | ownCoverageFalseOpportunityCount | 1 | =0 | 红 |
| L2 | reverseEvidenceAttachedRate | 0.00 | ≥0.50 | 警 |
| L2 | undifferentiatedVariantCount | 2 | ≤1 | 警 |
| L2 | briefQuality.* | 全绿 | — | 通过 |

`overallPass=true` 来自 L0 红线主要是固定的缺失件（onboarding 留痕等），真正影响产出可用性的瓶颈在 L2。

数据流向上的关键事实：

- `opportunity_vector_optimizer` 当前**不消费** `social_persona_segments` 与 `tfIdfScore`；机会向量主要由 `lane_evidence_matrix` 与 demand_signals 拼接，缺多源对齐。
- `lane_evidence_matrix` 已有 `taggedEvidence / laneStats / personaEvidence` 三段，但 personaEvidence 来源单一（评论级），没接 social_persona 的 keywordStats / negativeExpressions。
- `business_brief` 渲染层（conclusion-card / action-card / detail-row-card）已稳定，但上游机会重复或覆盖错位时，brief 会忠实把噪声放大成 3 张同义卡片。

## 2. 最值得优化的 3 个点

### 优先级 1 — duplicateOpportunityRate = 0.67（红，跨车道机会重复）

**位置**：`opportunity_vector_optimizer` 的「车道→机会」投影阶段。

**症状**：3 个机会里 2 个核心论点（「自然真发感 + 视觉吸引」）实质同义，只是车道标签和文案换壳。brief 渲染 3 张 conclusion-card，用户只读到 1 个论点 × 3 次。

**为什么第一**：

- 直接打掉机会卡的「多样性」，评估主轴上最贵的红线。
- 是 `undifferentiatedVariantCount=2` 警告的上游因——重复机会必然派生出相互拷贝的变体动作。
- 修复成本可控：聚合阶段缺一个稳定的合并键，不是底层模型问题。

### 优先级 2 — ownCoverageFalseOpportunityCount = 1（红，自有覆盖错判）

**位置**：`opportunity_vector_optimizer` 的 `ownShop / coverage` 字段计算 + 下游 `creator_only_evidence` 门控。

**症状**：某机会同时出现「视觉吸引 9 分」和「缺视觉证据」。前者来自类目级达人内容，后者指自有店铺产品。门控把「类目侧已有证据」误算为「我方已覆盖」，导致行动卡被压低优先级或漏发。

**为什么第二**：

- 直接打掉行动卡的可执行度——被误判为「已覆盖」的机会不会进入排期。
- 1 例 false 在 3 机会样本里就是 33% 错判面，跨任务复用会被放大。
- 修复路径清晰：把 `categoryCoverage` 与 `ownCoverage` 拆成两个独立字段。

### 优先级 3 — 多源融合：social_persona → vector_optimizer / lane_evidence_matrix

**位置**：`build_opportunity_vector_optimizer.py` 与 `lane_evidence_matrix` 生成端。

**症状**：

- `reverseEvidenceAttachedRate = 0`：所有机会都没有反向证据，行动卡缺审稿点。
- 车道维度全部来自单一 demand_signals 链，缺人群/语义/否定表达三个独立信号源。
- `social_persona_segments.json` 已有 `keywordStats / dimensionDistributions / negativeExpressions / audienceProfileDistribution`，**生产侧已落、消费侧未接**。

**为什么第三**：

- 它是放大器而非堵漏。先把优先级 1、2 修掉再灌多源信号，否则只会放大错误。
- 同时解决 reverseEvidence 警告 + 多样性扩面，性价比高。

## 3. 如何优化

### 3.1 去重（优先级 1）

机会落库前增加 `opportunityIdentityKey`：

- key = `normalize(coreClaim) + sorted(painSignalIds) + targetSegment`
- 同 key 的机会合并 `evidenceRefs / laneTags`，保留 priority 最高者的 actionPlan
- 新增观测指标 `mergedOpportunityCount`（仅用于回放观察去重幅度）

落点：`opportunity_vector_optimizer` 的 lane → opportunity 投影完成、写盘前。不动 demand_signals 与 lane_evidence_matrix。

### 3.2 拆分自有覆盖（优先级 2）

`opportunity_vector_optimizer` 输出新增两个字段：

- `categoryCoverage`：来自类目级达人/竞品证据
- `ownCoverage`：仅来自 `evidence_pack` 中 `provenance.tenantId == self` 的证据

下游门控 `creator_only_evidence` / `coverage_gate` 只读 `ownCoverage`。brief 端可继续展示 `categoryCoverage` 作为「市场已验证」，但不影响动作排期。

`build_run_eval_report.py` 的判定改为：当 `ownCoverage.evidenceCount == 0` 但机会未进入「待补证据」队列时记 1。

### 3.3 多源融合（优先级 3）

分两步、低风险：

第一步，把 social_persona 接进 `lane_evidence_matrix`：

- `personaEvidence[]` 新增可选字段 `keywordStats / negativeExpressions`，从 `social_persona_segments.json` 直读。
- schema 主结构不变，老消费端零影响。

第二步，`opportunity_vector_optimizer` 生成机会时新增：

- `reverseEvidenceRefs`：从 `negativeExpressions` 筛选与机会主张反向相关的条目（机会主张「轻薄通风」则匹配「闷热」类负向表达）。
- `personaAlignmentScore`：用 `audienceProfileDistribution` 与机会目标人群做余弦对齐。

这两个字段喂入 brief 的 action-card detail-row 新增「反向证据」行，同时供 eval 计算 `reverseEvidenceAttachedRate`。

## 4. 预期评估变化

按优化项独立估计（不叠加）：

| 优化 | 主指标 | 现状 | 预期 | 关联指标 |
|---|---|---|---|---|
| 1 去重 | duplicateOpportunityRate | 0.67 | ≤0.30（绿） | undifferentiatedVariantCount: 2 → ≤1 |
| 2 覆盖拆分 | ownCoverageFalseOpportunityCount | 1 | 0（绿） | actionCardCount 不降；新增 categoryCoverage 曝光 |
| 3 多源融合 | reverseEvidenceAttachedRate | 0.00 | ≥0.50（绿） | laneGranularity 维度增加 ≥2；undifferentiatedVariant 继续下降 |

`briefQuality.*` 不会因这三项倒退（它评的是渲染层契约，与上游内容正交）。

`metrics_schema.py` 同步：

- 新增 `mergedOpportunityCount`（int，observability）
- 修订 `ownCoverageFalseOpportunityCount` 判定语义
- `reverseEvidenceAttachedRate` 已存在，但分母定义需明确为「应有反向证据的机会数」

## 5. 不在本期做（已识别，deferred）

- L3 跨任务不变量、L4 长期趋势：依赖多任务样本，目前只有 WIG 一个 fixture。
- LLM judge：已上线作可选增强，本期不进硬门控。
- `OpportunityLifecycle / noveltyFlag`：跨任务历史依赖，与 L3 一并落地更合算。
