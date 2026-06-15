# Unified Evidence Model 与 P1 赛道驱动机会发现设计规范

日期：2026-06-10  
状态：P1 技术设计规范  
适用范围：Content OS 从多源数据融合到机会卡、动作卡、业务简报的事实归一与机会发现链路。

## 1. 背景与目标

当前链路已经能把多源数据跑到 `business_brief`，也能把重复机会降级为“被合并变体”。但 P1 的核心问题仍然存在：

1. 事实源分散：`EvidencePack`、`SocialPersonaSegments`、`ShelfEvidenceCandidates`、`MetricMatrix` 可能被下游分别读取，容易形成旁路事实源。
2. 机会发现仍偏后处理：`opportunity-vector-optimizer` 当前容易从既有 `candidateOpportunityCards` 反推机会，而不是从标准化赛道空间中发现机会。
3. 人群、场景、痛点、趋势、货架、反向证据的证明力边界不够统一，容易把 proxy signal 包装成已验证需求。
4. 每轮优化缺少清晰的 P1 验收口径，导致“多了数据”不等于“机会更好”。

本规范的目标是定义一套稳定的五层架构和 Unified Evidence Model，使新增数据先进入统一事实边界，再派生成可计算矩阵、洞察发现和机会向量。后续 P1 的优化都必须能解释自己如何提升：

```text
validDistinctOpportunityCount
qualifiedOpportunityRate
distinctOpportunityRate
evidenceGroundingRate
reverseEvidenceCoverageRate
```

> 分级口径：上述 5 项指标在 L2 评估中的 first-principle / diagnostic 划分以 `docs/specs/opportunity_l2_business_quality_eval_spec.md` 为准（当前：`validDistinctOpportunityCount` 为 first-principle，其余 4 项为 diagnostic）。`reverseEvidenceCoverageRate` 的 canonical 公式见 L2 spec §2.5，本文与 optimizer 实现必须复用同一个 helper。

## 2. 五层架构

标准链路分为五层。任何 skill 或 artifact 都必须明确自己属于哪一层，不能跨层改写上游结论。

```text
多源数据层
→ 事实归一层
→ 可计算层
→ 洞察和推理层
→ 业务表达层
```

### 2.1 多源数据层

职责：真实采集、raw 落盘、manifest 记录、接口状态与缺口。

典型 artifact：

- `collection/raw_data_manifest.json`
- `collection/xhs_user_info_*.jsonl`
- `collection/xhs_user_posted_notes_*.jsonl`
- `shelf/raw_shelf_manifest.json`
- `shelf/raw/*.json`
- `shelf/shelf_collection_plan.json`

边界：

- 只记录接口返回、采集状态、分页停止原因和失败信息。
- 不生成需求结论、机会卡、评分、行动建议。
- 空结果必须记录为 data gap，不用样例数据或占位数据伪造事实。

### 2.2 事实归一层

职责：把内容、评论、互动、用户画像、关键词、货架、竞品、自有商品和指标统一成可追溯事实。

核心 artifact：

```text
evidence/evidence_pack.json  # EvidencePack 2.0 / Unified Evidence Model
```

定位：

- EvidencePack 2.0 是机会链路唯一事实边界。
- `SocialPersonaSegments`、`ShelfEvidenceCandidates`、`MetricMatrix` 不再作为 optimizer 的旁路输入，而是作为 EvidencePack 2.0 的输入来源或派生来源。
- 事实归一层不做机会判断，不打机会分，不决定行动优先级。

### 2.3 可计算层

职责：把统一事实转成可计算、可比较、可评估的矩阵和向量。

典型 artifact：

- `insight/normalized_fact_matrix.json`
- `insight/lane_evidence_matrix.json`
- `insight/lane_opportunity_candidates.json`
- `insight/opportunity_vector_matrix.json`
- `insight/opportunity_evaluation_matrix.json`
- `opportunity/score_gate_result.json` 中的 score trace、dimension scores、gate trigger trace

边界：

- 可以计算权重、聚合、指纹、lane 命中、proxy-only、反向证据覆盖。
- 不输出业务读者可直接执行的建议。
- 不把标题、文案或 seed theme 当作机会身份。

### 2.4 洞察和推理层

职责：把可计算事实转成结构化洞察、机会判断、分组、gate decision 和动作推理。

典型 artifact：

- `insight/insight_findings.json`
- `opportunity/score_gate_result.json` 中的 gate decision、ranking、recommended path
- `insight/opportunity_optimization_result.json`
- `opportunity/action_plan.json`
- `blueprints/execution_blueprint.json`

边界：

- 可以形成机会、候选、被合并变体、补证任务和动作假设。
- 必须保留证据链、反向证据和缺口。
- 不改写事实层原文，不伪造缺失数据。

### 2.5 业务表达层

职责：面向业务用户重组阅读顺序和语言。

典型 artifact：

- `opportunity/business_brief.json`
- `opportunity/business_brief.md`
- `opportunity/business_brief.html`
- `opportunity/reasoning_card_report.json`
- `opportunity/reasoning_canvas_report.json`
- `evidence/evidence_pack_report.html`

边界：

- 只做表达、分组、主次层级和可读性优化。
- 不改变事实、score、ranking、GAP、action status。
- 默认不展示 raw id、sourceRef、handoffId、gapId、traceGraph 等工程字段。

## 3. Unified Evidence Model

EvidencePack 2.0 不只是 evidence block 列表，而是统一事实模型。它既能表达原子事实，也能表达聚合事实和缺口事实。

### 3.1 Evidence Block 类型

```text
AtomicEvidence       单条原始事实，例如一条评论、一条商品、一条关键词、一条价格带记录。
AggregateEvidence    聚合事实，例如一个 XHS 人群分组、一组价格带分布、一个竞品结构摘要。
MetricEvidence       指标事实，例如访客、转化、退款、销售额、MoM/YoY、互动指标。
GapEvidence          缺口事实，例如接口未采集、字段缺失、样本不足、只有 proxy signal。
```

### 3.2 核心字段

每个 evidence block 至少包含以下语义字段。具体 JSON 可保持兼容，不要求一次性重写现有字段名，但新增 builder 必须能映射到这些概念。

| 字段 | 含义 |
|---|---|
| `evidenceId` | 全局稳定证据 ID |
| `entityType` | `content / comment / userPersona / product / keyword / priceBand / metric / risk / gap` |
| `factType` | `text / metric / media / aggregate / diagnosticGap` |
| `subType` | 来源业务子类型，如 `industry_keyword_7d`、`own_product_performance` |
| `signalRole` | 该事实在机会计算中的角色 |
| `proofPower` | 证明力等级 |
| `facts` | 结构化事实内容 |
| `metrics` | 数值指标，保留单位、周期、口径 |
| `joinKeys` | `contentId / authorUserId / goodsId / keyword / priceBand / categoryId / laneKey` |
| `lineage` | source artifact、source path、record hash、createdAt |
| `quality` | confidence、limitations、data gaps |
| `visibilityPolicy` | 是否允许进入业务简报、Evidence Explorer、技术溯源 |

### 3.3 Signal Role

`signalRole` 是后续计算最关键的归一字段。

```text
verifiedDemand              用户原话、评价、问答、客服等直接需求证据
trendProxy                  搜索、互动、榜单、增长、关键词等趋势代理
shelfCoverage               市场货架承接、竞品承接、价格带承接
ownCoverage                 自有商品、店铺、经营指标承接
competitionGap              竞品和自有之间的差异化空间
audienceLaneSupport         用户画像对人群 lane 的支持
scenarioPreference          用户画像或内容语境对场景 lane 的支持
contentExpressionPreference 内容表达偏好，例如测评、教程、前后对比
visualProof                 图片、视频、买家秀、详情页等视觉证明
reverseEvidence             自有已覆盖、转化弱、退款高、评价差、proxy-only 等反向证据
dataGap                     缺采集、缺字段、样本不足、接口为空
```

### 3.4 Proof Power

`proofPower` 用于防止 proxy signal 被误用。

```text
direct       可直接支持当前维度，例如评论原话支持需求痛点
proxy        只能作为代理信号，例如互动、关键词、榜单、搜索热度
context      只提供背景理解，例如用户历史笔记画像
reverse      反向证据或扣减证据
gap          缺口或待补数据
```

证明力边界：

- `commentEvidence` 中可追溯用户原话可以进入 `verifiedDemand`。
- `industry_keyword_7d`、`keyword_price_demand_proxy`、互动指标、榜单销量只能进入 `trendProxy` 或 `shelfCoverage`，不得直接进入 `verifiedDemand`。
- `SocialPersonaSegments` 只能进入 `audienceLaneSupport / scenarioPreference / contentExpressionPreference`，不得进入 `verifiedDemand` 或 `demandStrength`。
- 自有商品已覆盖、退款高、转化弱、评价差、缺详情页证明顺序必须进入 `reverseEvidence` 或 `ownCoverage`，不得包装成新机会。

## 4. 现有事实产物与 EvidencePack 2.0 的关系

### 4.1 ShelfEvidenceCandidates

`ShelfEvidenceCandidates` 是货架侧全量候选事实层，不是最终事实边界。

进入 EvidencePack 2.0 时按记录展开：

- `monthly_top_goods / weekly_top_goods` → product 或 shelf evidence。
- `monthly_speed_goods / weekly_speed_goods` → trend proxy + shelf coverage。
- `price_band_summary` → priceBand aggregate evidence。
- `price_band_goods` → product evidence + price-band join keys。
- `keyword_price_demand_proxy` → keyword trend proxy，不进入需求强度。
- `industry_keyword_7d` → keyword trend proxy，不进入需求强度。
- `own_product / own_product_performance` → ownCoverage + MetricEvidence。

候选层漏映射时，EvidencePack 可以 fallback 补入，但必须记录 `candidateCoverageGaps`，并把 fallback 标为非稳态路径。

### 4.2 SocialPersonaSegments

`SocialPersonaSegments` 是 XHS 用户画像聚合事实，不是消费者个体画像展示层。

进入 EvidencePack 2.0 时生成 `AggregateEvidence`：

- `segments[].coreNeeds` → audience lane support 或 content expression context。
- `segments[].scenes` → scenario preference。
- `segments[].purchaseBarriers` → reverse evidence 或 pain/job context。
- `segments[].keywords` 与 `tfIdfScore` → lane term weight，不进入 demandStrength。
- `audienceProfileDistribution` → audience confidence 和样本结构说明。
- `negativeExpressionStats` → purchase barrier、reverse evidence、pain/job 候选来源。

隐私边界：

- 业务简报默认不展示用户 ID、昵称、主页、`red_id` 或个人历史笔记明细。
- Evidence Explorer 可展示工程视角样本，但必须明确这是画像样本，不是单个消费者结论。

### 4.3 MetricMatrix

`MetricMatrix` 当前是指标聚合产物，短期保留兼容；P1 后应逐步变成 EvidencePack 2.0 的派生视图。

短期路径：

```text
raw / shelf / collection
→ MetricMatrix
→ EvidencePack 2.0 ingest as MetricEvidence
```

长期目标：

```text
raw / shelf / collection
→ EvidencePack 2.0
→ MetricMatrix view
```

这样避免指标事实既在 `metric_matrix.json`，又在 EvidencePack 中重复定义 source of truth。

## 5. normalized_fact_matrix.json

`normalized_fact_matrix.json` 是 EvidencePack 2.0 的可计算视图，不是新的事实源。

职责：

- 把 evidence blocks 转成按实体、维度、lane、证明力可聚合的矩阵。
- 固化 TF、IDF、样本量、指标周期、proxy-only、reverse evidence 等计算字段。
- 给 lane evidence matrix、insight findings、opportunity vector 使用。

推荐结构：

```json
{
  "schemaVersion": "0.1.0",
  "inputRefs": {"evidencePackRef": "evidence/evidence_pack.json"},
  "factRows": [],
  "entityIndex": {},
  "laneTermIndex": {},
  "proofPowerSummary": {},
  "quality": {
    "factRowCount": 0,
    "proxyOnlyFactCount": 0,
    "reverseEvidenceCount": 0,
    "personaFactCount": 0,
    "shelfFactCount": 0,
    "dataGaps": []
  }
}
```

`factRows[]` 最少包含：

```text
factId
evidenceId
entityType
entityKey
factType
signalRole
proofPower
textTerms
metricValues
timeRange
channel
categoryId
joinKeys
candidateLaneTags
sourceRef
confidence
```

## 6. insight_findings.json

`insight_findings.json` 是机器可读洞察，不替代人读版 `insight_report`。

职责：

- 从 `normalized_fact_matrix` 归纳需求集中、场景偏好、购买顾虑、货架空白、竞品参照、自有覆盖、差异化空间。
- 为机会发现提供结构化 finding，而不是让 optimizer 直接从散乱事实里猜机会。
- 保留 finding 的证明力和反向证据。

推荐 finding 类型：

```text
demandConcentration
scenarioPreference
audienceProfileSignal
purchaseBarrier
keywordTrendProxy
shelfCoveragePattern
priceBandGap
competitorBenchmark
ownCoverageStrength
ownCoverageWeakness
visualProofGap
reverseEvidenceFinding
```

边界：

- finding 可以形成业务判断，但必须引用 fact/evidence。
- finding 不输出机会分数。
- proxy-only finding 不能直接升级为 validated opportunity。

## 7. opportunity-vector-optimizer 的新职责

P1 后，`opportunity-vector-optimizer` 应拆成两个逻辑阶段。可以先在同一个 skill 内实现，不必立即拆 skill。

### 7.1 Discover 阶段

输入：

```text
EvidencePack 2.0
normalized_fact_matrix.json
insight_findings.json
LaneTaxonomyResolved
candidateOpportunityCards optional legacy recall anchors
```

输出：

```text
lane_evidence_matrix.json
lane_opportunity_candidates.json
opportunity_vector_matrix.json
opportunity_evaluation_matrix.json
```

职责：

- 从 lane space 组合候选，而不是从机会标题反推。
- 明确每个候选的 audience、scenario、hair/problem、craft、style 命中和缺失。
- 标记 `sourceMode=lane_space_discovery` 或 `lane_enriched_from_candidate_cards`。
- 对缺 audience、缺 scenario、proxy-only 的候选标记 `candidate_needs_proof`。
- 可生成 `verifiableActionCandidates[]` 作为动作意图，但不得生成完整动作卡；完整动作卡的 `actionEvidenceBundle`、目标对象、readiness 和质量评估属于 P2。

### 7.2 Optimize 阶段

输入：

```text
opportunity_vector_matrix.json
score_gate_result.json
action_plan.json optional
```

输出：

```text
opportunity_optimization_result.json
opportunity_quality_report.json
```

职责：

- 使用 score-gate 结果做正式机会、候选机会、被合并变体、拒绝机会分组。
- 使用 `opportunityIdentityKey` 合并重复机会。
- 显式暴露 reverse evidence、own coverage、missing proof tasks。
- 不改变 score、gate decision、action-plan status。

## 8. score-gate 的分层归属

`opportunity-score-gate` 不是业务表达层，也不应从业务文案重新推断维度强弱。

拆分归属：

```text
可计算层：
  baseScores
  clientAdjustedScores
  dimension score trace
  active gate matching trace

洞察和推理层：
  baseGateDecision
  clientAdjustedGateDecision
  rankedOpportunityCards
  recommendedPath
  missingProof / gate explanation
```

P1 后推荐输入：

```text
opportunity_evaluation_matrix.json  # 由 vector/finding 派生
resolved_parameter_pack.json
client overlay optional
```

兼容输入：

```text
candidate_opportunity_cards.json
legacy opportunity_evaluation_matrix.json
```

如果 score-gate 仍消费 legacy candidate cards，质量报告必须记录 legacy input rate，不能当作完整 lane-driven discovery。

## 9. opportunityIdentityKey

`opportunityIdentityKey` 用于判断机会是否独立，不用于展示。

默认组成：

```text
categoryId
demandClusterId
audienceLaneKey
scenarioLaneKey
hairProblemLaneKey
painJobFingerprint
craftLaneKey or styleLaneKey
competitionGapType
```

生成规则：

- 所有字段先做标准 lane 归一，再生成 key。
- 标题、短句、seed theme、动作类型、score、推荐状态不得进入 key。
- audience 或 scenario 缺失时，key 中保留 `unknown`，但该候选不能作为 validated 独立机会（与 L2 spec §2.2 `qualified` 条件一致：`audienceLaneKey` 与 `scenarioLaneKey` 至少有一边非 unknown）。
- 同一 demand cluster 下，如果 audience、scenario、hair/problem、craft/style 没有独立证据差异，必须合并为 duplicate variant。
- 仅关键词不同但证明链相同，默认是链接裂变或表达变体，不是独立机会。

## 10. XHS 画像事实的消费方式

XHS 画像的定位是“人群和场景理解”，不是“需求已验证”。

### 10.1 tfIdfScore

用途：

- 提高 audience/scenario/style/craft lane term 的命中权重。
- 区分高频泛词与人群特征词。
- 辅助 finding 排序，例如核心需求、场景偏好、表达主题。

限制：

- 不进入 `demandStrength`。
- 不直接生成 validated opportunity。
- 必须记录样本用户数、笔记数、时间窗口和过滤口径。

### 10.2 audienceProfileDistribution

用途：

- 计算 audience lane 的样本支持度和置信度。
- 判断某机会是否有明确人群分布，还是只有泛类目背景。
- 在业务简报中展示聚合人群画像摘要。

限制：

- 缺性别、年龄标签时不得推断。
- 分布过散或样本过小只能作为 data gap 或低置信背景。

### 10.3 negativeExpressionStats

用途：

- 提取购买顾虑和痛点候选，例如怕假、闷热、色差、厚重、不稳、退货。
- 作为 reverse evidence 或 missing proof task 的来源。
- 与评论原话、评价、退款指标结合后，可强化 pain/job。

限制：

- 如果负向表达只来自历史笔记，则只作为 context 或 barrier proxy。
- 只有来自当前品类评论、评价、客服、问答等直接语境时，才可支持 verified demand。

## 11. P1 更新后的开发动作

### P1-A：规范和 schema 对齐

- 新增本规范作为 P1 canonical design。
- 更新 `skills/shared/schemas.md` 中 EvidencePack、LaneEvidenceMatrix、OpportunityVectorMatrix 的说明。
- 在 `opportunity_vector_discovery_spec.md` 中引用本规范，明确 EvidencePack 2.0 是事实边界。

验收：

```text
rg -n "Unified Evidence Model|proofPower|signalRole|normalized_fact_matrix|insight_findings|opportunityIdentityKey" docs skills
```

### P1-B：EvidencePack 2.0 统一事实入口

- 让 evidence-pack 吸收 shelf、persona、metric aggregate。
- 保留现有 evidenceBlocks 兼容字段，同时补充 `signalRole / proofPower / joinKeys / lineage`。
- 明确 persona、keyword、engagement、shelf proxy 不得映射为 `verifiedDemand`。

验收：

```text
SocialPersonaSegments 不直接被 optimizer 消费
ShelfEvidenceCandidates 正常路径 rawSupplementCount = 0
MetricMatrix 指标能在 EvidencePack 2.0 中找到 lineage
```

### P1-C：normalized_fact_matrix

- 从 EvidencePack 2.0 派生事实矩阵。
- 支持 TF、IDF、样本量、渠道、时间、实体 join、proxy-only、reverse evidence。
- 作为 lane matrix 和 findings 的唯一可计算事实输入。

验收：

```text
normalized_fact_matrix.inputRefs.evidencePackRef 存在
factRows 中包含 content/comment/persona/shelf/own/keyword/metric/risk
persona fact 无 demandStrength
keyword proxy fact 无 verifiedDemand
```

### P1-D：insight_findings

- 从 normalized facts 生成结构化洞察。
- 输出需求集中、场景偏好、购买顾虑、价格带、竞品、自有覆盖、反向证据。
- 标记每个 finding 的 proofPower 和 evidence/fact refs。

验收：

```text
insight_findings.json 不输出机会分数
proxy-only finding 不能升级为 validated
reverse evidence finding 可被 optimizer 消费
```

### P1-E：lane-first opportunity discovery

- optimizer discover 阶段优先从 lane evidence space 生成机会候选。
- legacy candidate cards 仅作为 recall anchors。
- 每个候选必须写明 matched lanes、missing lanes、proxy-only lanes。
- 使用 `opportunityIdentityKey` 合并重复机会。

验收：

```text
legacyCardDerivedCandidateRate 下降
distinctOpportunityRate 提升
duplicateByLaneOverlapRate 下降
validDistinctOpportunityCount 提升或缺证解释更清楚
```

### P1-F：L2 评估闭环

- 每轮 P1 优化后生成 L2 业务质量报告。
- 报告只突出 Gate、第一性指标、关键诊断指标。
- 若 `inputFreshnessPass=false`，本轮 L2 只作为诊断，不作为优化效果结论。

验收：

```text
inputFreshnessPass = true
validDistinctOpportunityCount >= 2 或明确解释数据不足
distinctOpportunityRate >= 0.70
qualifiedOpportunityRate >= 0.30
reverseEvidenceCoverageRate 口径一致
```

## 12. 迁移策略

第一阶段不破坏现有链路：

```text
EvidencePack v1 fields 保留
candidateOpportunityCards legacy fallback 保留
MetricMatrix 保留
business_brief 渲染逻辑保留
```

同时新增：

```text
EvidencePack 2.0 semantic fields
normalized_fact_matrix.json
insight_findings.json
lane_space_discovery sourceMode
opportunityIdentityKey
lineage / inputFreshness checks
```

当 lane-first discovery 稳定后，再降低 legacy candidate card 在机会发现中的权重。

## 13. 非目标

P1 不解决以下问题：

- 不生成最终投放、量产或上新决策。
- 不替代 P2 的 actionEvidenceBundle 和动作卡可执行性升级。
- 不把用户画像当作个人级用户研究报告。
- 不引入 LLM judge 作为硬门控。
- 不把 business brief 变成事实推理层。

## 14. 与 L2 指标的对应关系

| P1 动作 | 直接影响指标 | 预期变化 |
|---|---|---|
| EvidencePack 2.0 | `evidenceGroundingRate`、`reverseEvidenceCoverageRate`（canonical 见 L2 spec §2.5） | 证据角色更清楚，反向证据更可见 |
| normalized_fact_matrix | `inputFreshnessPass`、`evidenceGroundingRate` | 下游消费口径统一 |
| insight_findings | `qualifiedOpportunityRate` | 机会候选不再只靠标题和 seed |
| lane-first discovery | `validDistinctOpportunityCount`、`distinctOpportunityRate` | 机会多样性提升 |
| opportunityIdentityKey | `duplicateByLaneOverlapRate` | 重复机会减少 |
| persona signal consumption | `audienceDiversityCount`、`scenarioDiversityCount` | 人群和场景更可计算 |

## 15. 最终判断标准

P1 完成后，系统应该能回答：

1. 每个机会来自哪些统一事实，而不是来自哪个标题。
2. 每个机会命中了哪些标准 lane，缺哪些 lane。
3. 哪些信号是 verified demand，哪些只是 proxy。
4. 自有已覆盖、转化弱、评价差、缺素材等反向证据是否进入机会判断。
5. 多个机会是否真的在人群、场景、发性/问题、工艺/风格或竞争空白上独立。
6. 新增 XHS 画像、货架关键词、价格带、自有商品指标后，机会质量和多样性是否可被 L2 指标验证。
