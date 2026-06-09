# 机会向量发现可迭代规范

## 1. 当前差距

当前链路已经能把重复机会降级为“被合并变体”，但第一阶段实现仍有明显限制：

- 赛道空间主要用作 evidence tag，尚未完全成为机会发现入口。
- 机会向量仍容易从既有 `candidateOpportunityCards` 反推，导致 seed theme 影响过强。
- 场景/人群可能来自同一句需求命题，而不是标准化 audience lane 与 scenario lane 的组合。
- 需求簇、场景/人群、痛点/任务容易塌缩成同一句“自然轻薄购买入口”。
- 自有商品已覆盖、关键词代理、货架词频等反向或 proxy 信号容易被包装成新机会。

因此，`opportunity-vector-optimizer` 的目标不是继续做机会卡后处理器，而是升级为“赛道驱动的机会发现层”。

## 2. 目标链路

标准链路固定为：

```text
EvidencePack
→ LaneTaxonomyResolved
→ LaneEvidenceMatrix
→ LaneOpportunityCandidates
→ OpportunityVectorMatrix
→ OpportunityOptimizationResult
→ BusinessBriefReport
```

`candidateOpportunityCards` 可以作为召回锚点，但不能直接等同最终机会。真正机会必须由 lane 组合和多源证据证明。

## 3. 赛道空间

`opportunityLaneTaxonomy` 必须把类目机会空间拆成标准 lane group：

- `audienceLanes`：用户画像，例如发量焦虑/防脱人群、遮白发人群、年轻风格尝鲜人群、通勤效率用户。
- `scenarioLanes`：使用、购买或内容场景，例如抖音评论区购买入口、通勤快速出门、职场、旅行拍照、婚礼约会。
- `hairTypeLanes`：发性或头发问题，例如发缝/头顶问题、白发问题、脱发/发量少、油头、细软塌。
- `craftLanes`：工艺，例如轻薄无边、仿真头皮、免发网、递针手织。
- `styleLanes`：风格或视觉卖点，例如自然无感、高颅顶、空气刘海、八字刘海。

通勤、职场、旅行拍照、婚礼、遮白、防脱、快速出门等词必须先归入上述 lane，再进入机会计算。业务简报不得把未命中证据的 lane 暗示为已成立场景。

## 4. Lane 候选契约

`LaneOpportunityCandidate` 是机会发现中间层。一个候选至少包含：

- `audienceLane?`
- `scenarioLane?`
- `painJob`
- `trendSignal?`
- `visualPromise?`
- `shelfGap?`
- `ownCoverage?`
- `verifiableAction?`
- `reverseEvidence?`

如果缺 audience 或 scenario，候选只能进入 `candidate_needs_proof`。如果只有关键词、互动、货架榜单、价格带或销量等 proxy signal，也只能进入 `candidate_needs_proof`，不能包装成正式机会。

同一 demand cluster 下，如果 scenario、persona、hairType、craft、style 没有实质差异，应合并为 `duplicateVariants`，并说明重叠 lane 与缺独立证据。

## 5. 维度来源

机会向量必须遵守以下来源边界：

- `demandCluster`：来自用户需求簇、业务任务和 lane 组合，不是机会标题。
- `scenarioPersona`：必须来自 `audienceLanes + scenarioLanes` 的结构化组合。
- `painJob`：来自用户原话、评价、问答、客服或评论中的任务失败点/顾虑，不得和 `demandCluster` 完全同值。
- `keywordDemand`：来自关键词、搜索、价格需求代理，只能支持趋势/潜力/承接，不证明已验证需求。
- `visualPromise`：来自内容和视觉证据，形成证明假设和素材任务，不能替代需求。
- `shelfCoverage`：来自竞品、价格带、榜单、商品承接和销量分布。
- `competitionGap`：表示证明、价格、表达、工艺、评价、场景或人群上的可验证错位，不等于没人覆盖。
- `ownCoverage`：来自自有商品和经营指标，既可证明承接能力，也可能成为反向证据。
- `reverseEvidence`：必须显式记录自有已覆盖、proxy-only、缺 audience/scenario、缺视觉证明、缺货架承接、缺趋势稳定性等风险。

## 6. 业务简报表达

业务简报只消费优化结果，不参与机会发现。默认展示：

- 正式机会：展示命中的标准化 lane，包括人群、场景、发性/问题、工艺、风格。
- 被合并变体：展示“重叠赛道”和“缺独立证据”，不复制完整行动卡。
- 待补证候选机会：展示候选命题、缺口、先补什么、补完验证什么、可能解锁什么动作。

如果通勤、职场、旅行拍照、婚礼等 lane 没有 evidence 命中，不得出现在正式机会的适用场景或赛道命中里。

## 7. 质量指标

`OpportunityQualityReport` 至少跟踪：

- `laneCandidateCount`：赛道候选数。
- `proxyOnlyCandidateCount`：只有 proxy signal 的候选数。
- `validatedLaneCoverageRate`：正式机会中 audience/scenario 等关键 lane 覆盖率。
- `duplicateByLaneOverlapRate`：按 lane 重叠被合并的比例。
- `legacyInputMode` 或等价诊断：是否仍依赖旧候选机会卡作为唯一输入。
- 反向证据可见率：自有已覆盖、proxy-only、缺独立证据是否进入优化结果和业务简报。

每次增强后必须能回答：重复机会是否减少、未证实场景是否被拦住、反向证据是否更可见、正式机会是否更像从标准赛道空间发现出来的机会。

## 8. 迭代路线

第一阶段：在 `opportunity-vector-optimizer` 中生成 `lane_opportunity_candidates.json`，并让 vector matrix 优先消费 lane candidates；旧 `candidateOpportunityCards` 只作为兼容召回锚点。

第二阶段：让 `insight-report` 直接消费 `LaneOpportunityCandidates`，减少从 seed theme 反推机会卡的比例。

第三阶段：按 lane 组合做更细的候选生成、证据聚合和反向证据扣分，避免“轻薄自然”这类高频泛词反复生成重复机会。

第四阶段：引入用户画像接口和跨平台用户历史笔记/评论，增强 audience lane 的计算，而不是只依赖类目词表。
