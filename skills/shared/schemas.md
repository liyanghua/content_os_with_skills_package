# Schemas

## 核心对象链路

```text
BusinessQuestion
→ OpportunityDiscoveryTask
→ CollectionPlan
→ RawDataManifest
→ EvidencePack
→ DemandSignal / TrendSignal / VisualDemandHypothesis / ShelfFitReport
→ InsightReport
→ CandidateOpportunityCards
→ OpportunityEvaluationMatrix
→ ScoreGateResult / RankedOpportunityCards
→ LaneTaxonomyResolved / LaneEvidenceMatrix / LaneOpportunityCandidates
→ OpportunityVectorMatrix / OpportunityOptimizationResult / OpportunityQualityReport
→ OpportunityActionPlan
→ ReasoningCardReport
→ BusinessBriefReport
```

## Contract Index

Manifest contract names must be declared here so runtime adapters can verify
skill handoffs without parsing every schema body.

```text
AnalysisSignalCards
BusinessBriefReport
BusinessQuestion
CandidateOpportunityCards
CategoryBestParameterPack
CategoryProfile
ClientOpportunityPolicy
CollectionPlan
ContentEvidenceProtocol
ContentCategoryCandidates
DemandSignal
DemandSignals
EnterpriseCapabilityProfile
EnterpriseConstraintProfile
EnterpriseEvidencePack
EnterpriseOpportunityStrategy
EvidencePack
ExecutionBlueprint
ExecutionBrief
ExperimentFeedback
ExpressionDoc
GateDecision
IndustryDefaultParameterPack
IndustryMemoryItem
InsightReport
InsightReportTaste
InsightFindings
LaneEvidenceMatrix
LaneOpportunityCandidates
LaneTaxonomyResolved
MetricMatrix
NormalizedFactMatrix
OpportunityActionPlan
OpportunityCard
OpportunityCardView
OpportunityDirection
OpportunityDirections
OpportunityDiscoveryTask
OpportunityEvaluationMatrix
OpportunityOptimizationResult
OpportunityQualityReport
OpportunityScore
OpportunityVectorMatrix
PolishedReasoningCardReport
RankedOpportunityCards
ReasoningCardReport
ReasoningCanvasGraph
ReasoningCanvasReport
ReasoningCanvasView
ResolvedParameterPack
ReviewDecision
RevisedOpportunityCards
SandboxEventStream
SandboxSession
ScoreGateResult
ShelfEvidenceCandidates
ShelfFitReport
ShelfMarketSnapshot
SocialPersonaSegments
TenantManifest
TrainingSample
TrendSignal
TrendSignals
VisualCardSet
VisualDemandHypothesis
VisualHypotheses
```

兼容旧产物：

```text
OpportunityDirection
OpportunityCard
OpportunityScore
GateDecision
```

旧对象仍可被 renderer 或 legacy mode 消费，但不再是标准必跑链路。

## OpportunityDiscoveryTask

```json
{
  "projectId": "string",
  "taskId": "string",
  "categoryId": "string",
  "sceneId": "string|null",
  "businessQuestion": "string",
  "enterpriseContextRef": "string|null",
  "categoryProfileRef": "string",
  "strategyProfileRef": "string|null",
  "status": "task_created|brief_confirmed|collection|evidence|insight|opportunity|scoring|review|done|blocked",
  "artifactRoot": "projects/{project_id}/opportunity_tasks/{task_id}"
}
```

## EvidencePack

```json
{
  "evidencePackId": "string",
  "taskId": "string",
  "sourceManifests": ["string"],
  "evidenceBlocks": [],
  "quality": {
    "coverage": "low|medium|high",
    "traceability": "low|medium|high",
    "rawSupplementCount": 0,
    "candidateCoverageGaps": [],
    "knownGaps": []
  }
}
```

## ContentEvidenceProtocol

`ContentEvidenceProtocol` 是内容侧进入 EvidencePack 前的统一归一协议。XHS 和 DY 的笔记内容、互动指标和评论内容必须映射到同一套字段，但必须保留渠道来源，避免后续画像、需求和互动代理被平台字段拖散。

统一对象分三类：

```json
{
  "schemaVersion": "0.1.0",
  "platform": "xhs|dy",
  "channel": "xiaohongshu|douyin",
  "content": {
    "contentId": "string",
    "contentType": "note|video|image_text|unknown",
    "title": "string",
    "displayTitle": "string",
    "desc": "string",
    "authorUserId": "string",
    "authorNickname": "string",
    "authorAvatarUrl": "string",
    "createdAt": "unix seconds|null",
    "updatedAt": "unix seconds|null",
    "sourceKeyword": "string",
    "contentUrl": "string",
    "coverUrl": "string",
    "imageUrls": [],
    "videoDurationSec": 0,
    "rawFields": {}
  },
  "engagement": {
    "contentId": "string",
    "likedCount": 0,
    "collectedCount": 0,
    "commentCount": 0,
    "shareCount": 0,
    "viewCount": 0,
    "searchRelevanceScore": 0,
    "rawFields": {}
  },
  "comments": [
    {
      "commentId": "string",
      "contentId": "string",
      "commentText": "string",
      "authorUserId": "string",
      "authorNickname": "string",
      "likedCount": 0,
      "ipLocation": "string",
      "createdAt": "unix seconds|null",
      "rawFields": {}
    }
  ],
  "sourceRef": {
    "platform": "xhs|dy",
    "rawPath": "string",
    "rawLine": 0,
    "collectionTaskId": "string"
  }
}
```

字段边界：

- `content` 归一为 `contentEvidence`，用于内容潜力和视觉一致性，不直接证明需求。
- `engagement` 归一为 `engagementEvidence`，用于互动/趋势代理，不直接证明需求。
- `comments[]` 归一为 `commentEvidence`，只有可追溯的用户原话才能进入 `demandStrength`。
- `platform/channel` 是一等字段，后续可按渠道切片分析；但机会计算默认消费归一字段，不直接依赖 XHS 或 DY 原始字段名。
- 平台特有字段，例如 XHS `xsec_token`、DY `aweme_id`、不同封面结构、不同互动命名，只能保存在 `rawFields` 或 `sourceRef`，不得扩散到后续机会向量主字段。
- 同一 `contentId` 下的 `contentEvidence`、`engagementEvidence` 和 `commentEvidence` 应可关联；Evidence Explorer 可以把互动和评论挂到对应内容卡下展示。

## ShelfEvidenceCandidates

```json
{
  "taskId": "string",
  "skillName": "shelf-market-intelligence",
  "categoryProfile": {},
  "sourceManifestRef": "shelf/raw_shelf_manifest.json",
  "evidenceCandidates": [],
  "quality": {
    "coverageMode": "full_raw_manifest",
    "candidateCount": 0,
    "candidateCoverage": {
      "toolName": {
        "status": "mapped|partial|unmapped",
        "rawRecordCount": 0,
        "loadedRawRecordCount": 0,
        "candidateCount": 0,
        "missingCandidateCount": 0,
        "rawFileCount": 0
      }
    },
    "dataGaps": []
  }
}
```

`ShelfEvidenceCandidates` is a full raw-backed candidate layer. It should not
sample, rank, or denoise raw shelf records. If `EvidencePack.quality.rawSupplementCount`
is greater than 0, the shelf candidate layer missed records and should be rebuilt.

## InsightReport

```json
{
  "insightReportId": "string",
  "taskId": "string",
  "summary": "string",
  "insights": [
    {
      "insightId": "string",
      "claim": "string",
      "judgementType": "demand|trend|visual|shelf|enterprise|risk",
      "confidence": "low|medium|high",
      "supportingEvidenceIds": [],
      "assumptions": [],
      "missingEvidence": []
    }
  ]
}
```

## NormalizedFactMatrix

`NormalizedFactMatrix` 是 EvidencePack 2.0 的可计算视图。它不新增事实、不重判事实真伪，只把 evidence block 转成下游可计算的 fact row 与分组索引。

核心字段：

```json
{
  "schemaVersion": "string",
  "taskId": "string",
  "inputRefs": {"evidencePackRef": "evidence/evidence_pack.json"},
  "factRows": [
    {
      "factId": "string",
      "evidenceId": "string",
      "entityType": "content|comment|keyword|product|metric|userPersona|risk|gap",
      "signalRole": "verifiedDemand|audienceLaneSupport|scenarioPreference|trendProxy|shelfCoverage|competitionGap|ownCoverage|reverseEvidence|dataGap",
      "proofPower": "direct|context|proxy|reverse|gap",
      "textTerms": "string",
      "metricValues": {},
      "factPayload": {},
      "joinKeys": {},
      "candidateLaneTags": []
    }
  ],
  "factGroups": {
    "demandFacts": [],
    "audienceFacts": [],
    "scenarioFacts": [],
    "keywordProxyFacts": [],
    "shelfFacts": [],
    "competitorFacts": [],
    "ownCoverageFacts": [],
    "reverseEvidenceFacts": [],
    "dataGapFacts": []
  },
  "quality": {
    "missingJoinKeyCount": 0,
    "directDemandFactCount": 0,
    "keywordProxyFactCount": 0
  }
}
```

边界：

- `factPayload` 是结构化事实透传，来源仍是 EvidencePack 的 `facts`，不得混入 raw-only 字段。
- 关键词、互动、货架继续作为 `proxy`，不能进入 direct demand。
- XHS 用户画像只能进入 `audienceFacts / scenarioFacts / contentExpressionPreference`，不得派生 `demandStrength`。

## InsightFindings

`InsightFindings` 是机器可读洞察层，输入为 `NormalizedFactMatrix`，输出给赛道驱动机会发现使用。它回答“事实里看到了什么模式”，不输出机会分数，不输出动作卡。

核心数组：

```json
{
  "schemaVersion": "string",
  "taskId": "string",
  "inputRefs": {"normalizedFactMatrixRef": "insight/normalized_fact_matrix.json"},
  "demandConcentrations": [],
  "scenarioPreferences": [],
  "audienceProfileSignals": [],
  "purchaseBarriers": [],
  "negativeExpressionFindings": [],
  "keywordDemandSignals": [],
  "shelfGapFindings": [],
  "competitiveReferenceFindings": [],
  "ownCoverageFindings": [],
  "reverseEvidenceFindings": [],
  "dataGaps": []
}
```

每条 finding 至少包含：

```json
{
  "findingId": "string",
  "findingType": "demandConcentration|scenarioPreference|audienceProfileSignal|purchaseBarrier|negativeExpressionFinding|keywordTrendProxy|shelfCoveragePattern|priceBandGap|competitorBenchmark|ownCoverageStrength|ownCoverageWeakness|visualProofGap|reverseEvidenceFinding|dataGap",
  "summary": "string",
  "supportingFactRefs": [],
  "supportingEvidenceRefs": [],
  "proofPowerMix": {},
  "sampleStats": {},
  "metricStats": {},
  "proxyOnly": false,
  "confidence": "low|medium|high",
  "missingProofTasks": [],
  "reverseEvidenceRefs": []
}
```

边界：

- `demandConcentration` 可以额外包含 `businessDemandTerms[]`、`filteredNoiseTerms[]`、`termEvidenceStats[]`，用于证明需求词已经过滤表情/语气 token，并可追溯到命中 fact/evidence。
- `keywordDemandSignals`、货架类 finding 必须保留 `proxyOnly=true`，不得直接升级为 validated opportunity。
- `purchaseBarriers` 和 `negativeExpressionFindings` 可以来自用户原话、评价、退款、客服或 persona context；persona context 需要补 direct 证据。
- `reverseEvidenceFindings` 必须被后续 optimizer/action evaluator 消费，用于扣减、降级和动作边界。

## CandidateOpportunityCards

```json
{
  "taskId": "string",
  "skillName": "candidate-opportunity-card",
  "candidateOpportunityCards": [
    {
      "opportunityId": "opportunity_001",
      "themeId": "theme_001",
      "title": "业务机会主题",
      "oneLineOpportunity": "一句话说明机会是什么",
      "businessMeaning": "为什么值得业务关注",
      "linkedInsightThreadIds": [],
      "sourceEvidenceRefs": [],
      "sourceMetricRefs": [],
      "keyTerms": [],
      "crossStagePatterns": [],
      "evidenceChain": {
        "demand": {},
        "trend": {},
        "visual": {},
        "shelf": {}
      },
      "metricSupport": {
        "contentEngagement": {},
        "marketCompetition": {},
        "ownProductPerformance": {}
      },
      "initialActionPaths": [],
      "riskAndGapSummary": {},
      "traceRefs": {}
    }
  ],
  "qualityEval": {}
}
```

候选机会卡不输出最终分数、排名、优先级或 gate decision。

## OpportunityEvaluationMatrix

```json
{
  "taskId": "string",
  "skillName": "opportunity-evaluation-matrix",
  "evaluationProfile": {
    "dimensionVersion": "0.1.0",
    "genericTrackAvailable": true,
    "clientOverlayAvailable": false
  },
  "opportunityEvaluations": [
    {
      "opportunityId": "opportunity_001",
      "baseDimensionFacts": {
        "demandStrength": {
          "level": "strong|medium|weak|unknown",
          "numericHint": 0.78,
          "businessReason": "业务可读原因",
          "supportingFactRefs": [],
          "supportingEvidenceIds": [],
          "gaps": [],
          "qualityStatus": "supported|partial|gap|unknown"
        }
      },
      "clientOverlayDimensionFacts": {
        "clientPolicyFit": {},
        "ownProductFit": {},
        "enterpriseCapabilityFit": {},
        "constraintRisk": {}
      },
      "candidateTriggeredGateFacts": [],
      "evaluationBoundary": "维度事实用于评分输入，不代表最终排序或立项决策。"
    }
  ],
  "qualityEval": {}
}
```

## ScoreGateResult

```json
{
  "taskId": "string",
  "scoreProfile": {
    "inputMode": "evaluation_matrix",
    "defaultRankingBasis": "client_adjusted|base",
    "legacyInputMode": false
  },
  "baseScores": [],
  "baseGateDecision": {},
  "clientAdjustedScores": [],
  "clientAdjustedGateDecision": {},
  "rankedOpportunityCards": [],
  "displayListRef": "opportunity/opportunity_score_list.html",
  "scoreExplainability": {},
  "qualityEval": {}
}
```

`score-gate` 只应用权重、gate、排序和解释，不从卡片文案重新生成维度事实。

## OpportunityActionPlan

```json
{
  "taskId": "string",
  "plans": [
    {
      "opportunityId": "opportunity_001",
      "scoreBand": "high|medium|low|blocked",
      "recommendationLabel": "优先验证|补证据后验证|观察|暂停",
      "scoreGateBoundary": "不改变 score-gate 结论",
      "actions": [],
      "doNotDoYet": [],
      "traceRefs": {}
    }
  ],
  "qualityEval": {}
}
```

## ReasoningCardReport

```json
{
  "taskId": "string",
  "skillName": "opportunity-reasoning-report",
  "createdAt": "ISO-8601",
  "inputRefs": {
    "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json",
    "scoreGateRef": "opportunity/score_gate_result.json",
    "executionBlueprintRef": "blueprints/execution_blueprint.json",
    "opportunityActionPlanRef": "opportunity/opportunity_action_plan.json",
    "expressionDirRef": "expression/",
    "socialPersonaSegmentsRef": "insight/social_persona_segments.json"
  },
  "opportunityCount": 1,
  "opportunityChains": [
    {
      "opportunityId": "opportunity_001",
      "title": "业务可读机会标题",
      "summary": "一句话机会链摘要",
      "layerCounts": {"fact": 4, "reasoning": 8, "expression": 7},
      "activePath": ["card_id"],
      "cards": [
        {
          "id": "string",
          "opportunityId": "opportunity_001",
          "layer": "fact|reasoning|expression",
          "type": "scenario|demand|trend|visual_promise|opportunity|persona_fact|user_fact|competitor_fact|own_fact|metric_fact|gap|action",
          "title": "业务可读卡片标题",
          "summary": "业务可读卡片摘要",
          "sourceRefs": [],
          "confidence": "low|medium|high",
          "status": "supported|partial|hypothesis|blocked|deprecated|ready|skipped",
          "businessView": {
            "headline": "业务标题",
            "takeaway": "一句话业务判断",
            "concreteFacts": ["代表用户原话、商品、指标、缺口或证明素材"],
            "businessMeaning": "为什么这张卡对机会判断重要",
            "boundary": "判断边界，例如趋势不是需求、视觉承诺不是需求",
            "explainTrace": [{"step": "由哪些上游证据/规则/卡片推导"}]
          },
          "actionSpec": {
            "targetScope": "货架标题与首屏文案|内容标题与首屏文案|货架主图证明素材|...",
            "targetObjects": [{"goodsName": "string", "goodsId": "string", "metricSummary": "string"}],
            "objective": "本动作要解决的业务问题",
            "concreteChanges": ["具体要改什么"],
            "displaySequence": ["主图、详情页或内容的展示顺序"],
            "evidenceBasis": [{"cardId": "card_id", "reason": "为什么使用这张卡"}],
            "blockedBy": [{"description": "阻断原因", "evidenceTask": "补证据任务"}],
            "validationMetric": "点击、咨询、收藏、成交或证明素材完成度"
          },
          "reasoningPath": [
            {"cardId": "card_id", "relation": "场景 -> 需求/事实/GAP -> 机会 -> 动作"}
          ]
        }
      ],
      "edges": [
        {
          "id": "string",
          "from": "card_id",
          "to": "card_id",
          "relationType": "supports|validates|contradicts|reveals_gap|can_carry|blocks|degrades|converts_to_action",
          "weight": 0.5,
          "evidenceRefs": [],
          "ruleId": "string"
        }
      ],
      "presentationViewV2": {
        "scenarioCard": {
          "title": "场景卡",
          "summary": "业务可读场景摘要",
          "who": "人群/角色",
          "trigger": "触发时刻",
          "useContext": "使用情境",
          "constraints": "约束条件",
          "desiredOutcome": "期望结果",
          "proofStandard": "顾虑/证明标准"
        },
          "opportunityCard": {
          "title": "机会卡",
          "what": "机会是什么",
          "howItCame": "机会怎么来的",
          "whyWorthDoing": "为什么值得做",
          "reasoningLines": [
            "场景：...",
            "需求：...",
            "趋势：...",
            "视觉承诺：...",
            "竞品事实：...",
            "我方事实：...",
            "差距：..."
          ],
          "keyEvidence": ["业务可读依据摘要"],
          "gapSummary": ["合并后的差距摘要"]
        },
        "actionCards": [
          {
            "title": "标题与首屏表达优化|补视觉证明素材|详情页证明顺序优化",
            "status": "可执行|需补证据|暂不执行|可先推进，但依赖补证据",
            "targetObject": "目标商品/商品组/渠道",
            "targetAudience": "适用人群",
            "expressionFocus": "表达重点",
            "actionSummary": "动作概述",
            "concreteSteps": ["具体怎么做"],
            "sourcePath": "场景 -> 需求/趋势/事实 -> 差距 -> 动作",
            "gapSolved": ["本动作解决或等待补齐的差距"],
            "validationMetric": "验证指标"
          }
        ],
        "secondaryActionCards": [
          {
            "title": "内容种草脚本|链接分流验证|备选改品/新品验证",
            "status": "业务文案状态",
            "targetObject": "目标商品/商品组/渠道",
            "targetAudience": "适用人群",
            "expressionFocus": "表达重点",
            "actionSummary": "动作概述",
            "concreteSteps": ["具体怎么做"],
            "sourcePath": "场景 -> 需求/趋势/事实 -> 差距 -> 动作",
            "gapSolved": ["本动作解决或等待补齐的差距"],
            "validationMetric": "验证指标"
          }
        ]
      }
    }
  ],
  "qualityEval": {}
}
```

`ReasoningCardReport` 是表达/组合层 contract。它不得改变 facts、score、ranking、gate 或 handoff status，只把现有链路重组为静态卡片 Graph。

`cards[]/edges[]` 是完整事实/推理/表达溯源 source of truth；`presentationViewV2` 是默认 HTML/Markdown 的业务展示 source of truth。默认展示只围绕场景卡、机会卡、动作卡，需求、趋势、视觉承诺、事实和 GAP 必须被合并到机会与动作的来源路径中，而不是重复铺开成可见卡片墙。

默认 HTML/Markdown 可见区必须使用 `shared/opportunity_report_render_map.json` 和 `shared/visual_expression_render_map.json` 把 `hook_*`、`shot_*`、`detail_block_*`、`dim_*` 等执行 enum 翻译成业务语言。原始 id、pointer、enum、signal、gap、handoff 只能保留在 JSON 的 `cards[]/edges[]` 和折叠的技术溯源区。

若存在 `insight/social_persona_segments.json`，builder 可生成 `persona_fact` 卡，并把人群画像摘要注入 `presentationViewV2.scenarioCard` 和 `presentationViewV2.opportunityCard`。社媒画像只作为新增事实层和展示层输入，不得改变 score、ranking、gate、blueprint、action-plan 或 handoff status。

## SocialPersonaSegments

```json
{
  "schemaVersion": "0.1.0",
  "taskId": "string",
  "createdAt": "ISO-8601",
  "sourcePlatform": "xhs",
  "historyNoteSelection": {
    "mode": "hybrid",
    "topN": 20,
    "timeWindowDays": 180,
    "sortBy": "relevance_then_engagement",
    "fallback": "if_not_enough_notes_use_recent_topN",
    "minNotesForPersona": 8
  },
  "quality": {
    "sampleUserCount": 120,
    "sampledHistoryNoteCount": 1800,
    "filteredMerchantCount": 24,
    "filteredOutOfWindowCount": 300,
    "filteredLowRelevanceCount": 420,
    "maxPersonaUsers": 100,
    "postedNotesMaxPages": 3,
    "maxPostedNotesPerUser": 60,
    "dataGaps": []
  },
  "segments": [
    {
      "personaId": "persona_hair_anxiety_daily",
      "name": "发量焦虑日常用户",
      "grade": "S",
      "share": "17%",
      "genderRatio": "63%女",
      "ageRange": "21-38岁",
      "regions": ["广东23%", "浙江10%"],
      "coreNeeds": ["发量/高颅顶", "自然无痕"],
      "scenes": ["上班通勤前快速修饰发缝"],
      "purchaseBarriers": ["怕闷热", "怕被看出"],
      "keywords": ["轻薄假发片", "高颅顶垫发片"],
      "priceBands": ["205-600元机会带"],
      "actionHints": ["主打隐形发缝和透气底网"],
      "historyNoteSelection": {
        "mode": "hybrid",
        "topN": 20,
        "timeWindowDays": 180,
        "sortBy": "relevance_then_engagement",
        "fallback": "if_not_enough_notes_use_recent_topN",
        "minNotesForPersona": 8
      },
      "quality": {
        "sampleUserCount": 120,
        "sampledHistoryNoteCount": 1800,
        "filteredMerchantCount": 24,
        "filteredOutOfWindowCount": 300,
        "filteredLowRelevanceCount": 420,
        "dataGaps": []
      },
      "evidenceRoles": ["audienceLaneSupport", "scenarioPreference", "contentExpressionPreference"],
      "sampledUsers": [
        {
          "userId": "string",
          "nickname": "string",
          "region": "string",
          "historyNoteCount": 20,
          "topHistoryNotes": [
            {"noteId": "string", "title": "string", "createdAt": "ISO-8601", "likedCount": "string"}
          ]
        }
      ],
      "sourceRefs": ["social-report#persona_hair_anxiety_daily"],
      "confidence": "low|medium|high"
    }
  ]
}
```

`SocialPersonaSegments` 是可选事实层输入。缺失时 `opportunity-reasoning-report` 必须照常生成；存在时只能增加人群画像事实和展示摘要，不能参与评分、排序、gate 或动作状态决策。历史笔记用于理解长期人群画像、内容兴趣、场景和表达偏好，不能直接当作当前品类需求已验证证据。

XHS 用户画像采集默认规模由 `userProfileCollection` 固化：`maxPersonaUsers=100`、`postedNotesMaxPages=3`、`maxPostedNotesPerUser=60`，并过滤 `brand / buyer / official_seller`。XHS 用户历史笔记选择策略由 `userPostedNotesPolicy` 固化：默认 `mode=hybrid`、`topN=20`、`timeWindowDays=180`、`sortBy=relevance_then_engagement`、`fallback=if_not_enough_notes_use_recent_topN`、`minNotesForPersona=8`。画像产物必须记录 `historyNoteSelection` 与 `quality.sampleUserCount / sampledHistoryNoteCount / filteredMerchantCount / filteredOutOfWindowCount / filteredLowRelevanceCount / dataGaps`，避免后续误读画像样本口径。

`evidenceRoles` 只能使用 `audienceLaneSupport / scenarioPreference / contentExpressionPreference` 等画像支持角色；不得出现 `demandStrength`。`sampledUsers[]` 用于 Evidence Explorer 工程视图展示作者样本和历史笔记摘要，业务简报默认不展示用户 ID、昵称或个人历史笔记明细。

验收 `SocialPersonaSegments` 时必须先确认 XHS raw 采集闭环：`search_notes.note.user.userid -> get_user_info.userid -> get_user_posted_notes.userid/user_id` 能串联同一批作者；`red_id` 主要来自 `get_user_info`，历史笔记缺 `red_id` 不算失败。真实采集完成后，manifest 中 `userProfileFiles[]` 与 `userPostedNoteFiles[]` 应为 `available`，`selectedAuthorCount / userInfoSuccessCount / postedNotesSuccessCount` 应大于 0，并记录失败用户、分页停止原因和 data gaps。画像产物验收时，完成采集的任务应生成非空 `segments[]`，`sourcePlatform=xhs`，`quality.sampleUserCount > 0`，`quality.sampledHistoryNoteCount >= 8`，并能看到 `coreNeeds / scenes / purchaseBarriers / keywords / sampledUsers[].historyNoteCount`。如果 `segments[]` 为空，优先检查 raw 缺失、manifest 状态未置为 `available`、文件路径错误、商家号过滤、历史笔记超窗口或品类相关度不足。

证明力边界固定：XHS 用户画像只能支持 `audienceLaneSupport / scenarioPreference / contentExpressionPreference`，不得包含、派生或映射为 `demandStrength`。业务简报默认只展示聚合后的人群画像和 lane 支持摘要，不展示用户 ID、昵称、主页、`red_id` 或个人历史笔记明细。

## ReasoningCanvasGraph

```json
{
  "taskId": "string",
  "skillName": "opportunity-reasoning-canvas",
  "createdAt": "ISO-8601",
  "sourceReportRef": "opportunity/reasoning_card_report.json",
  "nodes": [],
  "edges": [],
  "adjacencyMap": {},
  "activePathByOpportunity": {},
  "qualityEval": {}
}
```

`ReasoningCanvasGraph` 是 `ReasoningCardReport` 的画布/图谱投影视图。它只能折叠和重排已有节点、边、active path 与 source refs，不得新增事实、机会、动作、score、ranking、gate 或 GAP。

## ReasoningCanvasReport

```json
{
  "taskId": "string",
  "skillName": "opportunity-reasoning-canvas",
  "createdAt": "ISO-8601",
  "sourceGraphRef": "opportunity/reasoning_canvas_graph.json",
  "format": "markdown|html",
  "qualityEval": {}
}
```

`ReasoningCanvasReport` 是 `ReasoningCanvasGraph` 的人读折叠报告产物 contract 名称。Markdown/HTML 文件可以承载该 contract，但必须保留 source graph ref 和技术溯源折叠能力。

## ReasoningCanvasView

```json
{
  "schemaVersion": "0.1.0",
  "taskId": "string",
  "generatedAt": "ISO-8601",
  "graphRef": "opportunity/reasoning_canvas_graph.json",
  "opportunityCanvases": [
    {
      "opportunityId": "opportunity_001",
      "title": "业务可读机会标题",
      "summary": "一句话机会摘要",
      "lanes": [
        {
          "laneId": "scenario|demand|trend|visual_promise|opportunity|user_fact|competitor_fact|own_fact|gap|action",
          "title": "场景卡",
          "cards": [
            {
              "cardId": "graph node id",
              "type": "lane id",
              "typeLabel": "业务卡片类型",
              "title": "标题",
              "summary": "一句话摘要",
              "status": "业务状态",
              "sourceRefs": [],
              "detailSections": [
                {"title": "结构化详情区", "rows": [], "items": []}
              ],
              "technicalTrace": {}
            }
          ]
        }
      ],
      "visibleEdges": [
        {"id": "edge id", "from": "card id", "to": "card id", "label": "支持"}
      ]
    }
  ]
}
```

`ReasoningCanvasView` 是表达/渲染层 view model。它只能从 `ReasoningCanvasGraph` 和 `ReasoningCardReport.cards[]` 派生业务标题、摘要、详情区和可见边标签，不得改变 graph node/edge、score、ranking、gate、GAP 或 action status。原始 pointer/id/sourceRefs 必须保留在 `technicalTrace` 或 graph 中，默认 HTML 可见区不得暴露工程 token。

## BusinessBriefReport

```json
{
  "schemaVersion": "1.0.0",
  "taskId": "string",
  "createdAt": "ISO-8601",
  "sourceRefs": {
    "scoreGateRef": "opportunity/score_gate_result.json",
    "reasoningCardReportRef": "opportunity/reasoning_card_report.json",
    "actionPlanRef": "opportunity/opportunity_action_plan.json",
    "blueprintRef": "blueprints/execution_blueprint.json",
    "canvasGraphRef": "opportunity/reasoning_canvas_graph.json",
    "canvasViewRef": "opportunity/reasoning_canvas_view.json",
    "resolvedParameterPackRef": "strategy/resolved_parameter_pack.json"
  },
  "oneLineConclusions": [
    {
      "opportunityId": "opportunity_001",
      "text": "<品类>·<场景>·<人群> 是<高/中/低>等级机会，<takeaway>",
      "category": "自然轻薄刘海补发片",
      "opportunityThemeDescription": "自然轻薄刘海补发片：围绕担心厚重不自然，用免发网+超薄+真人近景证明承接自然轻薄需求，先验证补齐真人近景证明素材",
      "scenarioDescription": "抖音内容评论区询问购买链接、价格/色号后想顺利下单",
      "personaDescription": "有购买意愿、活跃在抖音内容评论区、正在询问链接/价格/色号的女性用户",
      "personaSegment": "有购买意愿、活跃在抖音内容评论区、正在询问链接/价格/色号的女性用户",
      "painStatement": "担心厚重不自然、到手效果和博主展示不一致，同时找不到合适款式或购买入口",
      "scoreBandLabel": "高|中|低",
      "score": 0,
      "opportunityStrength": "中等级机会（71分）",
      "ratingBasisSummary": [
        {"dimension": "需求强度", "status": "强", "evidenceCount": 47, "gaps": [], "text": "需求强度：强（证据 47 条）"}
      ],
      "opportunityDescription": "2-3 句业务展开说明",
      "opportunityFramework": [
        {"label": "痛点陈述", "value": "担心厚重不自然、到手效果和博主展示不一致"},
        {"label": "需求证据", "value": "用户主动询问购买渠道和表达购买意愿"},
        {"label": "趋势信号", "value": "月环比增速超过30%的商品出现"},
        {"label": "竞争空白", "value": "35-90元价格带中轻薄方向竞品覆盖薄弱"},
        {"label": "我方承接现状", "value": "已有自有商品和自有市场高销款可参考"},
        {"label": "优化后承接", "value": "用免发网+超薄+真人近景证明承接自然轻薄需求"},
        {"label": "先验证什么", "value": "补齐真人近景证明素材"}
      ]
    }
  ],
  "marketTrendBrief": [
    {
      "opportunityId": "opportunity_001",
      "trend": "趋势：...",
      "scenarioDemand": "场景：...下，...",
      "visualAttraction": "视觉吸引点：..."
    }
  ],
  "opportunityDetails": [
    {
      "opportunityId": "opportunity_001",
      "title": "机会卡标题",
      "summary": "一句摘要",
      "sections": [
        {"title": "一句话决策", "rows": [{"label": "结论", "value": "..."}], "items": []},
        {"title": "5 维业务进度", "rows": [], "items": ["需求强度：强"]},
        {"title": "补证待办", "rows": [], "items": ["补视觉证明素材"]}
      ]
    }
  ],
  "readyTodos": {"shelfSide": [], "contentSide": []},
  "actionCards": [
    {
      "opportunityId": "opportunity_001",
      "title": "标题与首屏表达优化",
      "summary": "",
      "status": "可立即启动|可先启动（需同步补证）|需先补证据|暂不可启动 / 等待补料",
      "targetProducts": [
        {
          "title": "商品标题",
          "brandName": "品牌名",
          "salesText": "销售额 ¥184.2万",
          "priceText": "客单价 ¥199.38",
          "rankText": "榜单第 1",
          "roleLabel": "自有市场高销款",
          "goodsId": "886079113731",
          "imageUrl": "https://..."
        }
      ],
      "benchmarkProducts": [
        {
          "title": "参照商品标题",
          "roleLabel": "自有高销款|竞品参照",
          "salesText": "销售额 ¥93.0万",
          "priceText": "客单价 ¥71.48",
          "rankText": "榜单第 2",
          "goodsId": "734691003235",
          "imageUrl": "https://..."
        }
      ],
      "targetScopeLabel": "执行对象：低销售自有商品|视觉补拍商品|链接测试组|内容脚本",
      "sections": [
        {"title": "针对对象", "rows": [], "items": ["见下方商品卡"]},
        {"title": "参照对象", "rows": [], "items": ["见下方参照商品卡"]},
        {"title": "行动依据", "rows": [{"label": "标题表达依据", "value": "..."}, {"label": "解决痛点", "value": "..."}, {"label": "竞争空白", "value": "..."}], "items": []},
        {"title": "链接裂变方案", "rows": [], "items": ["本机会推荐拆分维度：词 / 价 / 图 / 人 / 场 / 性。"]}
      ]
    }
  ],
  "blockedTodos": [
    {
      "opportunityId": "opportunity_001",
      "text": "<执行动作>·<货架侧/内容侧>·<场景> 等待：<GAP 文案> ×N",
      "waitingOn": [{"label": "缺视觉证据", "count": 2}]
    }
  ],
  "materialTodos": [
    {
      "opportunityId": "opportunity_001",
      "title": "补视觉证明素材",
      "materials": ["真人试戴前后对比", "发缝/网底近景", "真实评价/买家秀"],
      "impactActions": ["补视觉证明素材"],
      "why": "为什么要补"
    }
  ],
  "ratingBasis": [
    {
      "opportunityId": "opportunity_001",
      "overallLabel": "高|中|低",
      "score": 0,
      "dimensions": [
        {"dimension": "需求强度", "status": "强|中|弱", "evidenceCount": 0, "gaps": []}
      ]
    }
  ]
}
```

`BusinessBriefReport` 是最终业务阅读入口的 source of truth。它只从 score gate、reasoning card report、action plan、blueprint、canvas graph、canvas view、商品原始结构化数据、客户策略包和可选的 `OpportunityOptimizationResult` 派生；不得解析 HTML，不得改变 score、ranking、gate、GAP 或 handoff status。默认原则是事实层/推理层/表达层分离：业务简报只重组业务语言和阅读主次，不新增事实或动作。`visibilityPolicy.minVisibleOpportunityScore` 当前默认为 70；低于阈值的机会仍保留在 JSON，并标记 `visibleInBusinessBrief=false` 与 `hiddenReason=score_below_threshold`，但默认 HTML/Markdown 不渲染其候选或变体正文。`oneLineConclusions[]` 默认渲染为顶部结构化机会概览，使用 `opportunityThemeDescription` 作为“机会主题”可见标题，不使用“正式机会 1”这类编号标题；其后展示品类 / 适用场景 / 人群 / 痛点陈述、机会强度 + 五维评级依据、机会框架。必须用 `personaSegment` 表达用户画像，用 `painStatement` 单独表达痛点，不得把“担心厚重不自然”等痛点混进人群字段。`opportunityFramework[]` 是业务框架化表达，固定包含痛点陈述、需求证据、趋势信号、竞争空白、我方承接现状、优化后承接、先验证什么。`optimizationDirection` 保留在 JSON 中供机器反查，默认 HTML/Markdown 不单独渲染“反向证据与优化方向”；若未来开启可见展示，必须具体到自有商品、可用指标、参照商品、缺失诊断数据和下一步对照验证，不得输出“自有货架转化弱项”这类抽象复述。`opportunityDescription` 可保留在 JSON 中供机器消费或后续润色，但默认 HTML/Markdown 不渲染大段自然语言描述。`opportunityGroups` 支持 `validatedOpportunities / candidateOpportunities / duplicateVariants / rejectedOpportunities`：有优化结果时，正式机会和候选机会按优化结果分组，重复机会只展示为“被合并变体”，不复制完整行动卡。`targetProducts[]` 商品卡保留 `goodsId`，首图优先读取 target object 的 `imageUrl/mainImageUrl/goods_img/pic`，缺失时按 `goodsId` 或标题从 `shelf/raw/own_goods.json`、`shelf/raw/weekly_top_goods.json` 的 `pic/goods_img` 补齐；仍缺失时才展示“暂无首图”占位。`targetProducts[]` 只表示执行对象，`benchmarkProducts[]` 表示自有高销款或竞品参照；竞品不得作为执行对象。不同类型行动卡必须按动作目的拆分目标对象，不能全部复用同一组商品卡。`ratingBasis[]` 仍保留为机器反查和顶部 `ratingBasisSummary[]` 的来源，但默认 HTML/Markdown 不再单独渲染底部“机会等级评级依据”章节。默认 HTML/Markdown 必须隐藏 `handoffId/gapId/sourceRef/scenarioRef/signalIds` 等工程字段。`opportunityDetails[].sections` 默认只保留业务决策、进度和补证待办；任何“缺视觉证据/建议先补视觉证明”必须展开为真人试戴前后对比、发缝/网底/边缘/厚薄/透气孔近景、发色过渡、买家秀/评价和购买顾虑回答等可派工材料；`判断` 与 `建议动作` 语义重复时应合并为 `结论`。`actionCards[]` 只复制业务字段，不得复制 `traceGraph/traceSteps/businessSteps`、`核心判断` 或 `代表事实`。行动卡默认展示执行对象商品卡、可选参照对象商品卡和 action-specific `行动依据`；不得直接复制机会框架，不得同时渲染重复的 `summary` 和“为什么要做”。行动卡还应包含 `dataRequirements[]`、`analysisNeeded[]` 和 `executionBoundary`，用于说明需补数据、需要分析和执行边界。详情页动作完整方案需要自有/竞品详情页拆解和 9 张图/9 模块证明顺序；内容脚本需要脚本框架、开场钩子、证明镜头、购买入口/CTA 证据；链接裂变需要具体 `linkVariantPlan[]` 和“裂变依据 + 做法”清单，不展示“变量值”；新品/改品验证缺样品/SKU、评价、退款、复购和竞品结构拆解时只能作为验证假设。当行动可先做结构但依赖素材补证时，业务状态使用“可先启动（需同步补证）”；当行动本身就是补素材/补证据时，业务状态使用“需先补证据”。链接裂变行动可消费 `resolvedParameterPackRef.clientOpportunityPolicy.linkSplitMethod` 和 blueprint `linkFissionHints`，默认展示业务维度“词/价/图/人/场/性”和客户 guardrails，不得暴露 `dim_*`、指针或 source refs。完整机器反查只通过 JSON `sourceRefs` 回到上游产物。

## LaneTaxonomyResolved

```json
{
  "schemaVersion": "0.1.0",
  "taskId": "string",
  "skillName": "opportunity-vector-optimizer",
  "inputRefs": {"categoryProfileRef": "strategy/category_profile.json"},
  "audienceLanes": [{"laneKey": "string", "label": "string", "terms": ["string"], "source": "string"}],
  "craftLanes": [],
  "styleLanes": [],
  "scenarioLanes": [],
  "hairTypeLanes": [],
  "quality": {"fallbackUsed": [], "laneGroupCount": {}}
}
```

`LaneTaxonomyResolved` 是机会向量的业务赛道词表。它可以来自 `category_profile.opportunityLaneTaxonomy`，也可以保守回退到主题锚点或内置默认词表；必须记录 fallback，以便评估机会向量是否依赖人工边界。

## LaneEvidenceMatrix

```json
{
  "schemaVersion": "0.1.0",
  "taskId": "string",
  "inputRefs": {"evidencePackRef": "evidence/evidence_pack.json", "laneTaxonomyRef": "strategy/lane_taxonomy_resolved.json"},
  "taggedEvidence": [
    {"evidenceId": "string", "evidenceType": "commentEvidence|shelfEvidence|enterpriseEvidence", "subType": "string", "usableFor": [], "laneTags": []}
  ],
  "laneStats": [
    {
      "laneKey": "string",
      "evidenceCount": 0,
      "evidenceTypes": {},
      "signalRoles": {},
      "userEvidenceCount": 0,
      "shelfEvidenceCount": 0,
      "ownEvidenceCount": 0,
      "proxyEvidenceCount": 0,
      "proxyOnly": false
    }
  ],
  "quality": {
    "evidenceCount": 0,
    "taggedEvidenceCount": 0,
    "laneCoverageRate": 0.0,
    "userEvidenceLaneCount": 0,
    "shelfEvidenceLaneCount": 0,
    "ownEvidenceLaneCount": 0,
    "proxyEvidenceLaneCount": 0
  }
}
```

`LaneEvidenceMatrix` 把 EvidencePack 中的评论、内容、货架、自有商品和关键词代理证据映射到赛道维度。`keyword_price_demand_proxy`、`industry_keyword_7d` 和互动证据只能标记为 proxy signal，不得证明已验证需求。

## LaneOpportunityCandidates

```json
{
  "schemaVersion": "0.1.0",
  "taskId": "string",
  "inputRefs": {
    "evidencePackRef": "evidence/evidence_pack.json",
    "laneEvidenceMatrixRef": "insight/lane_evidence_matrix.json",
    "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json"
  },
  "laneOpportunityCandidates": [
    {
      "laneCandidateId": "loc_001",
      "opportunityId": "opportunity_001",
      "sourceMode": "lane_space_discovery|lane_enriched_from_candidate_cards",
      "demandCluster": "string",
      "scenarioPersona": "string",
      "painJob": "string",
      "matchedLanes": {
        "audienceLanes": [],
        "scenarioLanes": [],
        "hairTypeLanes": [],
        "craftLanes": [],
        "styleLanes": []
      },
      "missingLanes": [],
      "proxyOnlyLanes": [],
      "evidenceRoles": {
        "userEvidenceCount": 0,
        "shelfEvidenceCount": 0,
        "ownEvidenceCount": 0,
        "proxyEvidenceCount": 0,
        "proxyOnly": false
      },
      "businessReadinessSeed": "validated|candidate_needs_proof"
    }
  ],
  "quality": {
    "laneCandidateCount": 0,
    "validatedSeedCount": 0,
    "proxyOnlyCandidateCount": 0,
    "legacyCandidateCardInput": false
  }
}
```

`LaneOpportunityCandidates` 是赛道驱动机会发现的中间层。它把标准化人群、场景、发性/问题、工艺、风格 lane 与多源证据组合成候选，再交给 `OpportunityVectorMatrix` 评分、去重和降级。`sourceMode=lane_enriched_from_candidate_cards` 表示旧候选机会卡只作为召回锚点；`sourceMode=lane_space_discovery` 表示候选直接从 lane evidence space 生成。缺少人群或场景、只有关键词/互动/货架 proxy 信号、或没有用户原话证据时，只能进入 `candidate_needs_proof`。

## OpportunityVectorMatrix

```json
{
  "schemaVersion": "0.1.0",
  "taskId": "string",
  "inputRefs": {
    "candidateOpportunityCardsRef": "insight/candidate_opportunity_cards.json",
    "laneOpportunityCandidatesRef": "insight/lane_opportunity_candidates.json"
  },
  "opportunityVectors": [
    {
      "opportunityVectorId": "ov_001",
      "opportunityId": "opportunity_001",
      "laneCandidateId": "loc_001",
      "sourceMode": "lane_space_discovery|lane_enriched_from_candidate_cards|legacy_candidate_card_only",
      "laneSummary": {},
      "dimensions": {
        "demandCluster": {"value": "", "score": 0.0, "confidence": "high|medium|low", "supportingEvidenceRefs": [], "counterEvidenceRefs": [], "missingProof": [], "businessReason": ""},
        "scenarioPersona": {},
        "painJob": {},
        "trendSignal": {},
        "keywordDemand": {},
        "visualPromise": {},
        "shelfCoverage": {},
        "competitionGap": {},
        "ownCoverage": {},
        "verifiableAction": {},
        "reverseEvidence": {}
      },
      "optimizationScore": 0.0
    }
  ]
}
```

`OpportunityVectorMatrix` 把 lane 候选表达为固定维度向量：需求簇、场景/人群、痛点/任务、趋势信号、关键词需求、视觉承诺、货架承接、竞争空白、我方覆盖、可验证动作、反向证据。每个维度必须有分数、置信度、证据引用、反向证据引用、缺失证明和业务原因，便于后续去重、降级和效果评估。`scenarioPersona` 必须来自 `audienceLanes + scenarioLanes` 的结构化组合，`painJob` 必须与 `demandCluster` 区分，不能直接复制同一句需求命题。

## OpportunityOptimizationResult

```json
{
  "schemaVersion": "0.1.0",
  "validatedOpportunities": [{"opportunityId": "opportunity_001", "businessReadiness": "validated", "laneSummary": {}, "duplicateVariantIds": []}],
  "candidateOpportunities": [{"opportunityId": "opportunity_002", "businessReadiness": "candidate_needs_proof", "missingProofTasks": []}],
  "duplicateVariants": [{"opportunityId": "opportunity_003", "businessReadiness": "duplicate_variant", "mergedIntoOpportunityId": "opportunity_001", "overlapLanes": [], "missingIndependentLanes": [], "missingProofTasks": []}],
  "rejectedOpportunities": [],
  "metrics": {"visibleOpportunityCount": 1, "duplicateOpportunityRate": 0.0, "laneCandidateCount": 0, "duplicateByLaneOverlapRate": 0.0}
}
```

`OpportunityOptimizationResult` 是多机会主次分层的决策结果。正式机会进入业务简报主报告；候选机会只展示补证任务；重复变体只展示“被合并变体”、重叠赛道和缺独立证据，不复制完整动作卡。它不改变 score gate 或 action-plan 原始状态。`BusinessBriefReport` 默认消费当前轮次的 `OpportunityOptimizationResult`；如果上游产物更新后 optimizer 过期，业务简报应忽略 stale optimizer，避免误用旧分组。

## OpportunityQualityReport

```json
{
  "schemaVersion": "0.1.0",
  "baseline": {"visibleOpportunityCount": 3, "duplicateOpportunityRate": 0.67},
  "current": {"visibleOpportunityCount": 1, "duplicateOpportunityRate": 0.0},
  "improvements": {"duplicateOpportunityRateDelta": -0.67, "visibleOpportunityDelta": -2},
  "diagnostics": {"validatedOpportunityIds": [], "duplicateVariantIds": [], "reverseEvidence": []}
}
```

`OpportunityQualityReport` 对比优化前后的可见机会数、重复机会率、反向证据可见性和赛道覆盖率，用于评估每一步向量化增强是否真的降低噪音、提升机会表达精度。它只评估机会表达和分组质量，不替代事实层、评分层或 action-plan 判断。

## ActionEvaluationStatus

```json
{
  "schemaVersion": "0.1.0",
  "taskId": "string",
  "skillName": "action-evaluation",
  "createdAt": "ISO-8601",
  "phase": "TP-P2-1-skeleton",
  "skeletonReady": true,
  "inputRefs": {
    "opportunityOptimizationResultRef": "insight/opportunity_optimization_result.json",
    "evidencePackRef": "evidence/evidence_pack.json",
    "normalizedFactMatrixRef": "insight/normalized_fact_matrix.json",
    "scoreGateResultRef": "opportunity/score_gate_result.json"
  },
  "outputsAvailable": {
    "actionCandidateMatrix": false,
    "actionQualityReport": false
  },
  "qualityEval": {"overallPass": true, "score": 100, "issues": [], "warnings": []}
}
```

`ActionEvaluationStatus` 是 `action-evaluation` 在 TP-P2-1 的骨架状态产物，用来证明 skill 已注册、可运行、可验证。它不得伪造 `ActionCandidateMatrix` 或 `ActionQualityReport`；`outputsAvailable.actionCandidateMatrix=false` 和 `outputsAvailable.actionQualityReport=false` 是 TP-P2-1 的预期状态。TP-P2-2 才生成 `action_candidate_matrix.json`，TP-P2-3 才生成 `action_quality_report.json/md`。

## ActionCandidateMatrix

```json
{
  "schemaVersion": "0.1.0",
  "taskId": "string",
  "skillName": "action-evaluation",
  "phase": "TP-P2-2-action-candidate-matrix",
  "inputRefs": {
    "opportunityOptimizationResultRef": "insight/opportunity_optimization_result.json",
    "evidencePackRef": "evidence/evidence_pack.json",
    "normalizedFactMatrixRef": "insight/normalized_fact_matrix.json",
    "scoreGateResultRef": "opportunity/score_gate_result.json"
  },
  "summary": {"validatedOpportunityCount": 0, "actionIntentCount": 0, "actionCandidateCount": 0},
  "actions": [
    {
      "actionId": "opportunity_001::main_image_spec",
      "opportunityId": "opportunity_001",
      "actionType": "main_image_spec",
      "sourceActionIntentRef": "opportunity_001::main_image_spec",
      "targetObjects": [],
      "benchmarkObjects": [],
      "actionEvidenceBundle": {
        "opportunityEvidenceRefs": [],
        "actionSpecificEvidenceRefs": [],
        "targetObjectRefs": [],
        "benchmarkObjectRefs": [],
        "reverseEvidenceRefs": [],
        "missingProofTasks": []
      },
      "dataRequirements": [],
      "analysisNeeded": [],
      "executionBoundary": {},
      "validationMetric": {"intent": ""},
      "exitCriteria": {"intent": ""},
      "readinessSeed": "needs_proof"
    }
  ],
  "quality": {"actionEvidenceBundleCompleteRate": 0.0, "readinessFinalized": false}
}
```

`ActionCandidateMatrix` 是 TP-P2-2 的可计算动作候选产物。它消费 P1 `verifiableActionCandidates[]`，按 `actionType` 将机会意图、动作专属事实、目标对象提示、参照对象提示、反向证据和缺失证明任务绑定到一个 action candidate。它可以携带 `readinessSeed`，但不得输出最终 `readiness`；最终 `action_ready / proof_ready / data_needed / blocked` 属于 TP-P2-3 的 `ActionQualityReport`。

## ActionQualityReport

```json
{
  "schemaVersion": "0.1.0",
  "taskId": "string",
  "skillName": "action-evaluation",
  "phase": "TP-P2-3-action-quality-report",
  "inputRefs": {
    "actionCandidateMatrixRef": "opportunity/action_candidate_matrix.json"
  },
  "summary": {
    "actionCandidateCount": 0,
    "visibleActionCardCount": 0,
    "distinctOpportunityCount": 0,
    "actionReadyOpportunityCount": 0,
    "readinessFinalized": true
  },
  "metrics": {
    "actionReadyOpportunityRate": 0.0,
    "actionSpecificityRate": 0.0,
    "targetObjectSpecificityRate": 0.0,
    "validationMetricCoverageRate": 0.0,
    "missingDataExplicitRate": 0.0,
    "reusedRationaleRate": 0.0,
    "standaloneActionLeakageCount": 0,
    "actionEvidenceOverlapRate": 0.0
  },
  "readinessDistribution": {
    "action_ready": 0,
    "proof_ready": 0,
    "data_needed": 0,
    "blocked": 0
  },
  "actions": [
    {
      "actionId": "opportunity_001::main_image_spec",
      "opportunityId": "opportunity_001",
      "opportunityIdentityKey": "string",
      "actionType": "main_image_spec",
      "readiness": "action_ready|proof_ready|data_needed|blocked",
      "hiddenReason": "",
      "readinessReasons": [],
      "actionSpecificityStatus": "action_specific|needs_action_specific_proof|missing_action_specific_evidence",
      "actionEvidenceOverlapRefs": [],
      "actionRationaleHash": "sha256",
      "targetObjectCount": 0,
      "benchmarkObjectCount": 0,
      "actionSpecificEvidenceCount": 0,
      "opportunityEvidenceCount": 0,
      "missingProofTasks": [],
      "dataRequirements": [],
      "analysisNeeded": [],
      "validationMetric": {"intent": ""},
      "exitCriteria": {"intent": ""}
    }
  ],
  "diagnostics": {
    "overlapActions": [],
    "reusedRationaleGroups": [],
    "standaloneActions": [],
    "dataNeededActions": []
  },
  "quality": {"overallPass": true, "issues": [], "warnings": []}
}
```

`ActionQualityReport` 是 TP-P2-3 的动作质量评估产物。它只消费 `ActionCandidateMatrix`，不重新发现机会、不重算机会分数、不改 action-plan 状态。`action_candidate_matrix.json` 仍保留 `readinessSeed`，最终 `readiness` 只在 `ActionQualityReport` 中出现。

验收原则：

- `action_ready` 必须同时具备 `targetObjects`、`actionSpecificEvidenceRefs`、`validationMetric.intent` 和 `exitCriteria.intent`。
- `proof_ready` 可以推进小样本验证，但必须通过 `missingProofTasks` 或 `dataRequirements` 明确放大前缺口。
- `data_needed / blocked` 不得进入业务简报正式行动卡，只能进入待补材料或基础诊断任务。
- `actionSpecificityRate` 不能只看字段非空；如果 `opportunityEvidenceRefs` 与 `actionSpecificEvidenceRefs` 有交集，必须通过 `actionEvidenceOverlapRate` 和 `actionSpecificityStatus=needs_action_specific_proof` 暴露。
- `standaloneActionLeakageCount` 必须用于防止未绑定机会的补数任务被包装成机会行动卡。

## PolishedReasoningCardReport

```json
{
  "taskId": "string",
  "skillName": "opportunity-reasoning-report-polished",
  "createdAt": "ISO-8601",
  "sourceReportRef": "opportunity/reasoning_card_report.json",
  "inputDigestHash": "sha256 of deterministic ReasoningCardReport",
  "polishPromptVersion": "string",
  "provider": "fake|none|qwen|deepseek|...",
  "model": "string",
  "opportunityCount": 1,
  "opportunityChains": [
    {
      "opportunityId": "opportunity_001",
      "title": "润色后的标题",
      "presentationViewV2": {
        "scenarioCard": {},
        "opportunityCard": {},
        "actionCards": []
      }
    }
  ]
}
```

`PolishedReasoningCardReport` 只能从 `ReasoningCardReport.presentationViewV2` 改写表达，不得新增 opportunityId、actionId、gapId、score、ranking、商品、事实、指标、动作或 GAP。`qwen` 和 `deepseek` provider 走 OpenAI-compatible chat completions；merge step 必须保留 action 数量、顺序、标题、状态、目标对象和 source path。缺少 polished 产物不影响 deterministic 主链验收。

Action plan 只对 `high|medium` 或用户显式指定的机会展开具体执行动作，不输出最终立项、量产或投放决策。

## ExpressionDoc

```json
{
  "taskId": "string",
  "skillId": "title-optimizer|main-image-spec|detail-page-builder|video-storyboard|content-script|link-fission-planner|new-product-validation",
  "createdAt": "ISO8601",
  "items": [
    {
      "itemId": "string",
      "blueprintId": "string",
      "scenarioId": "string",
      "status": "ready|blocked|skipped",
      "resolvedSlots": {"<slotName>": "<value>"},
      "draftPrompt": {"system": "string", "user": "string"},
      "unresolved": [
        {"slot": "string", "sourceField": "string", "sourceRef": "string", "status": "ref_unknown|field_unresolved"}
      ]
    }
  ],
  "stats": {"total": 0, "ready": 0, "blocked": 0, "skipped": 0}
}
```

`opportunity-expression` 把 brief 中的 `*Ptr` 解析成真实值并拼装确定性 prompt；本 skill 不调 LLM，runtime 直接消费 `draftPrompt`。`stats.ready + stats.blocked + stats.skipped == stats.total`。
