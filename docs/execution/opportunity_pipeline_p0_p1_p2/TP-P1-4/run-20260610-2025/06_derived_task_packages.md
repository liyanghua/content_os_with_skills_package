# 06 Derived Task Packages

## TP-P1-4a-1：需求词抽取清洗与业务词优先级

- Priority: P0
- Blocking: recommended before TP-P1-5 scoring use
- Source: TP-P1-4 gap `gap-demand-term-cleaning`
- Goal: 修复 `demandConcentrations` 抽出表情/语气词的问题，让需求集中点稳定表达业务需求、痛点和任务，而不是情绪 token。
- Problem example: 当前 WIG 的 `demandConcentrations[0].summary` 出现 `流泪、黑脸、捂脸、泪奔、黄脸祈祷`。
- Required logic:
  - 增加情绪/表情/语气停用词表，例如 `流泪、黑脸、捂脸、泪奔、黄脸祈祷、可怜、笑哭`。
  - 建立业务需求词白名单/优先词表，例如 `怕假发感、厚重、不自然、色差、遮白发、高颅顶、发缝、轻薄、购买入口、色号、掉、不稳、闷、油、贵`。
  - demand term 排序至少结合 direct demand 命中数、评论互动、负向表达、persona context 和 lane term。
  - 输出 `businessDemandTerms[]`、`filteredNoiseTerms[]`、`termEvidenceStats[]`，便于审核为什么这些词进入需求。
- Acceptance:
  - WIG `demandConcentrations[0].summary` 不出现表情/语气词。
  - WIG `demandConcentrations[0].businessDemandTerms` 至少包含 3 个业务需求词。
  - `filteredNoiseTerms` 包含本轮被过滤的表情/语气词。
  - 新增测试覆盖“表情词高频但不得进入需求 summary”的场景。

## TP-P1-4a：Findings TF-IDF Ranking Upgrade

- Priority: P1
- Blocking: false
- Source: TP-P1-4 gap `gap-insight-findings-ranking-depth`
- Goal: 对 `demandConcentrations / scenarioPreferences / purchaseBarriers / negativeExpressionFindings` 引入更稳定的 TF-IDF、命中用户数、命中笔记数、互动权重和负向率。
- Acceptance:
  - finding 输出 `tfIdfScore`
  - finding 输出 `hitFactCount / hitEvidenceCount / hitUserCount`
  - WIG purchase barrier 排序能解释为什么某一顾虑优先

## TP-P1-4b：Persona Distribution Consumption

- Priority: P1
- Blocking: false
- Source: TP-P1-4 gap `gap-persona-structured-distribution`
- Goal: 当 `social_persona_segments.json` 稳定输出 `audienceProfileDistribution / negativeExpressionStats / tfIdfScore` 后，normalized matrix 透传并由 `audienceProfileSignals / purchaseBarriers` 消费。
- Acceptance:
  - `audienceProfileSignals[].audienceProfileDistribution` 在真实 WIG 数据中非空
  - 画像性别/年龄/兴趣主题分布进入 sample stats 或 extra fields
  - 不派生 `demandStrength`

## TP-P1-5：Lane-first Discovery Consumes Findings

- Priority: P0
- Blocking: true for P1 completion
- Source: roadmap next task
- Goal: 使用 `insight_findings.json` 参与 lane-first opportunity candidate generation。
- Acceptance:
  - `legacyCardDerivedCandidateRate <= 0.50`
  - `validDistinctOpportunityCount >= 2`
  - `distinctOpportunityRate >= 0.70`
  - proxy-only finding 不生成 validated opportunity

## TP-REPORT-1：Insight Findings Review View

- Priority: P2
- Blocking: false
- Source: TP-P1-4 gap `gap-finding-report-human-readable`
- Goal: 给 Evidence Explorer 或 evaluation report 增加 findings 视图，便于人工审核机器洞察的 fact/evidence 来源。
- Acceptance:
  - 展示 finding 类型、summary、proofPowerMix、proxyOnly、supporting evidence refs
  - 默认不展示 raw id 给业务简报
  - 可按 finding type / proof power / proxyOnly 筛选
