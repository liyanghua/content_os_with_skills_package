# 04 Gap To Target

## Summary

TP-P1-4a-1 本轮验收通过，没有阻塞 TP-P1-5 的差距。

本轮解决的是“噪声词不能牵引 demand concentration”。剩余差距主要是需求词分桶和更精细排序。

## Gaps

### gap-demand-term-bucketing

- Blocking: false
- Current: `businessDemandTerms` 已干净，但仍混合了购买入口需求（`链接`）、价格顾虑（`贵`）、自然度/质量顾虑（`自然、掉、油、闷、色差`）和发型/发量问题（`发际线、头顶、发缝`）。
- Target: 后续应拆成 `purchaseEntryNeeds / priceBarriers / naturalnessQualityBarriers / hairProblemNeeds / visualProofNeeds` 等桶，供 TP-P1-5 更准确生成 `demandCluster + painJob`。
- Impact: 不阻塞 TP-P1-5，但会影响机会主题的精细度。

### gap-demand-term-idf

- Blocking: false
- Current: score 使用命中 fact 数、互动数和业务词优先级。
- Target: 引入 TF-IDF / IDF，降低所有内容都常见的泛词权重，提高类目特异词权重。
- Impact: 会提升后续机会多样性与排序解释力。

### gap-cross-channel-term-stats

- Blocking: false
- Current: WIG direct demand 主要来自 DY 评论；XHS persona 当前是 context support。
- Target: 后续需要按渠道输出 `channelStats`，区分 DY 评论需求、XHS 作者画像、XHS 历史笔记语境。
- Impact: 不阻塞当前链路，但对跨渠道洞察解释很重要。

## Blocking Decision

本轮无 blocking gap。可以进入 TP-P1-5，但 TP-P1-5 在消费 `businessDemandTerms` 时应保留 term bucket 或至少不要把 `链接/贵/自然/发际线` 混成一个不可解释机会。
