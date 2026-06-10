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

## 6. 内容证据统一协议

内容侧进入 EvidencePack 前必须先归一成统一协议。XHS 和 DY 的笔记内容、互动内容和评论内容映射到同一套字段，但保留渠道差异：

- `content`：统一笔记/视频/图文内容字段，包括 `contentId`、标题、正文、作者、发布时间、封面图、图片列表、来源关键词。
- `engagement`：统一互动字段，包括点赞、收藏、评论、分享、浏览、搜索相关度等代理指标。
- `comments`：统一评论字段，包括评论 ID、所属内容 ID、评论文本、评论作者、点赞、IP/地区、时间。
- `platform/channel`：作为一等字段保留，例如 `xhs/xiaohongshu`、`dy/douyin`，用于渠道切片和质量评估。

机会计算默认消费归一字段，不直接依赖平台原始字段名。XHS `note.id / liked_count / comments_count / xsec_token`、DY `aweme_id / digg_count / comment_count` 等原始差异只能保存在 `rawFields` 或 `sourceRef`。

证明力边界固定：

- `contentEvidence` 只支持内容潜力和视觉一致性。
- `engagementEvidence` 只支持互动/趋势代理。
- `commentEvidence` 只有在有可追溯用户原话时才可支持需求强度。

同一 `contentId` 下的内容、互动和评论必须可关联。Evidence Explorer 可以把互动和评论挂在内容卡下展示；机会向量可以按渠道统计证据量，但不能因为平台不同而生成两套不可比较的字段。

## 7. 业务简报表达

业务简报只消费优化结果，不参与机会发现。默认展示：

- 正式机会：展示命中的标准化 lane，包括人群、场景、发性/问题、工艺、风格。
- 被合并变体：展示“重叠赛道”和“缺独立证据”，不复制完整行动卡。
- 待补证候选机会：展示候选命题、缺口、先补什么、补完验证什么、可能解锁什么动作。

如果通勤、职场、旅行拍照、婚礼等 lane 没有 evidence 命中，不得出现在正式机会的适用场景或赛道命中里。

## 8. 质量指标

`OpportunityQualityReport` 至少跟踪：

- `laneCandidateCount`：赛道候选数。
- `proxyOnlyCandidateCount`：只有 proxy signal 的候选数。
- `validatedLaneCoverageRate`：正式机会中 audience/scenario 等关键 lane 覆盖率。
- `duplicateByLaneOverlapRate`：按 lane 重叠被合并的比例。
- `legacyInputMode` 或等价诊断：是否仍依赖旧候选机会卡作为唯一输入。
- 反向证据可见率：自有已覆盖、proxy-only、缺独立证据是否进入优化结果和业务简报。

每次增强后必须能回答：重复机会是否减少、未证实场景是否被拦住、反向证据是否更可见、正式机会是否更像从标准赛道空间发现出来的机会。

## 9. XHS 用户画像接入

XHS 用户画像用于增强 `audienceLanes` 和部分 `scenarioLanes` 的可信度，不用于直接证明当前品类需求已经成立。

标准输入来自内容侧采集，不归入货架技能：

- `search_notes`：先按品类关键词召回类目相关笔记和候选用户。
- `get_user_info`：补用户性别、年龄标签、地区、账号类型、粉丝/获赞等基础画像字段。
- `get_user_posted_notes`：补用户历史笔记，用于理解长期兴趣、生活场景、表达偏好和潜在人群属性。
- `get_note_comments`：仍作为内容需求和互动证据使用；只有当评论用户被纳入画像样本时，才可作为画像候选来源之一。

用户样本必须先过滤明显商家、买手号、官方认证卖家和品牌账号。普通用户画像不得混入商家账号，否则会把经营者表达误当成消费者画像。

历史笔记选择策略默认固定为：

```json
{
  "mode": "hybrid",
  "topN": 20,
  "timeWindowDays": 180,
  "sortBy": "relevance_then_engagement",
  "fallback": "if_not_enough_notes_use_recent_topN",
  "minNotesForPersona": 8
}
```

解释：

- `topN` 控制每个用户最多进入画像计算的历史笔记数。
- `timeWindowDays` 控制优先分析的时间窗口。
- `hybrid` 先选时间窗内与品类相关且互动较高的笔记；如果不足 `minNotesForPersona`，再用近期高互动笔记补齐。
- 计划和产物必须记录实际使用的 Top N、时间窗口、过滤账号数、过滤过期笔记数和低相关笔记数。

画像信号进入机会向量时必须保留证明力边界：

- 可以支持 `audienceLane`：例如发量焦虑用户、遮白发用户、年轻风格尝鲜用户、通勤效率用户。
- 可以弱支持 `scenarioLane`：只有历史笔记或评论中真实出现通勤、职场、旅行拍照、婚礼约会、快速出门等场景时才算命中。
- 可以支持内容表达偏好：例如偏好测评、教程、前后对比、日常分享、购买链接询问。
- 不得直接进入 `demandStrength`；历史笔记只能说明人群长期画像和场景偏好，不等于当前品类的已验证购买需求。
- 不得把单个用户的历史兴趣外推成整个机会；必须聚合为 `SocialPersonaSegments` 并记录样本量、置信度和 data gaps。

业务简报只展示聚合后的人群画像和命中的 lane，不展示用户 ID、昵称、主页链接、原始画像字段或个人历史笔记明细。完整溯源保留在 JSON source refs。

## 10. 迭代路线

第一阶段：在 `opportunity-vector-optimizer` 中生成 `lane_opportunity_candidates.json`，并让 vector matrix 优先消费 lane candidates；旧 `candidateOpportunityCards` 只作为兼容召回锚点。

第二阶段：让 `insight-report` 直接消费 `LaneOpportunityCandidates`，减少从 seed theme 反推机会卡的比例。

第三阶段：按 lane 组合做更细的候选生成、证据聚合和反向证据扣分，避免“轻薄自然”这类高频泛词反复生成重复机会。

第四阶段：引入用户画像接口和跨平台用户历史笔记/评论，增强 audience lane 的计算，而不是只依赖类目词表。XHS 先按本规范接入；后续平台必须遵守相同的画像聚合、隐私和证明力边界。
