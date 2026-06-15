# 06 Derived Task Packages

## TP-P1-4a：Findings TF-IDF Ranking Upgrade

- Priority: P1
- Blocking: false
- Source: TP-P1-4a-1 gaps `gap-demand-term-idf` and `gap-cross-channel-term-stats`
- Goal: 在当前规则型业务词清洗基础上，引入 TF-IDF / IDF / 命中用户数 / 命中笔记数 / 互动权重 / 负向率。
- Acceptance:
  - `termEvidenceStats[]` 输出 `tfIdfScore`
  - 输出 `hitUserCount / hitContentCount / channelStats`
  - WIG 的需求词排序能解释类目特异性，而不仅是命中量

## TP-P1-4a-2：Demand Term Bucketing

- Priority: P1
- Blocking: false
- Source: TP-P1-4a-1 gap `gap-demand-term-bucketing`
- Goal: 将 `businessDemandTerms` 拆成业务桶，避免购买入口、价格、质量顾虑和发型问题混在同一 demand cluster。
- Suggested buckets:
  - `purchaseEntryNeeds`
  - `priceBarriers`
  - `naturalnessQualityBarriers`
  - `hairProblemNeeds`
  - `visualProofNeeds`
- Acceptance:
  - `demandConcentrations[].termBuckets` 非空
  - TP-P1-5 可以按 bucket 生成不同 candidate 或不同 painJob

## TP-P1-5：Lane-first Discovery Consumes Clean Demand Terms

- Priority: P0
- Blocking: true for P1 completion
- Source: roadmap next task
- Goal: TP-P1-5 消费 `businessDemandTerms / termEvidenceStats / purchaseBarriers / scenarioPreferences / audienceProfileSignals`，生成 lane-first opportunity candidates。
- Acceptance:
  - candidate 不使用表情/语气 token 作为 `demandCluster`
  - `opportunityIdentityKey` 不含噪声词
  - proxy-only finding 不生成 validated opportunity
