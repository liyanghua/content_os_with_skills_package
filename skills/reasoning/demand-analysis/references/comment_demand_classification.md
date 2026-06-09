# Comment Demand Classification (Chinese E-commerce)

## Overview

EvidencePack `commentEvidence` blocks from Douyin/Xiaohongshu contain raw user text in `rawExcerpt` / `facts.content`. These blocks have **no pre-classified demandTag or painPoint** — the agent must perform keyword-based classification to group comments into demand signals.

## Classification Scheme

### Signal Categories and Keywords

| Category | Chinese Keywords | Demand Relevance |
|----------|------------------|------------------|
| purchase_intent_ask_link | 链接, 怎么买, 在哪买, 在哪, 哪里买, 求链, 购物车 | Strong — explicit acquisition intent |
| purchase_intent_buy | 想买, 买一个, 下单, 已买, 买了, 购买 | Strong — explicit purchase action |
| pain_thickness_unnatural | 厚, 不自然, 假, 丑, 村姑, 条形码, 不像 | Strong if repeated — core product gap |
| pain_oil_deform | 油, 变形, 洗了, 睡了, 翘, 乱 | Medium — durability/usage pain |
| pain_color_mismatch | 颜色, 色号, 染色, 色差, 摩卡, 棕色, 浅棕, 深棕 | Medium — SKU coverage gap |
| positive_natural_good | 好用, 好看, 自然, 服帖, 不错, 喜欢, 萌, 美 | Cross-validate pain signals (counter-evidence) |
| query_how_to_wear | 怎么戴, 怎么固定, 怎么弄, 怎么用, 夹, 戴法 | Medium — onboarding friction |
| recommendation_request | 推荐, 求推荐, 求推, 有没有推荐 | Strong — active search intent |
| other (unclassified) | @好友, 闲聊, 夸赞博主, 表情包, 时间标记 | Excluded from demand signals |

## Typical Distribution

From 242 comments on 刘海假发片 (Douyin):
- purchase_intent (link + buy): ~47 comments (19%)
- pain_thickness_unnatural: ~50 comments (21%)
- positive_feedback: ~24-57 comments (10-24%, overlaps with pain)
- pain_color_mismatch: ~10 comments (4%)
- query_how_to_wear: ~6-8 comments (3%)
- recommendation_request: ~3 comments (1%)
- **unclassified "other": ~114 comments (47%)**

Expect ~40-50% of comments to be unclassifiable social noise. This is normal and should be reported as an info-level gap, not a blocking issue.

## Strength Assignment Rules

| Evidence Combination | Strength |
|---------------------|----------|
| 30+ purchase-intent comments + shelf transaction data (revenue > 1M) | **strong** |
| 20+ repeated pain comments + shelf top-seller卖点 validates the gap | **strong** |
| Shelf monthly top-10 revenue ≥ ¥1M (actual transactions) | **strong** |
| 5-15 pain/preference comments, no transaction cross-validation | **medium** |
| Content engagement only (likes/collections/comments) | **weak** (guardrail: not demand alone) |
| Visual evidence only | **hypothesis** (not demand) |

## Cross-Validation with Shelf Evidence

The strongest demand signals come from **comment pain + shelf selling-point alignment**:
- If top sellers' marketing copy (sellingPoint in shelfEvidence) addresses the same pain expressed in comments, the demand signal is confirmed by both supply and demand sides.
- Example: comments say "太厚不自然" + #1 seller sellingPoint = "薄到透明的极致呼吸感" → strong signal confirmed.

## Gap Report Patterns

Standard gaps to include in `demandGapReport`:
1. **platform_coverage** — single platform only (medium severity)
2. **evidence_type_missing: Q&A** — no pre-purchase question data (medium)
3. **evidence_type_missing: reviews** — no post-purchase review data (medium)
4. **evidence_type_missing: search_volume** — no trend data (low)
5. **classification_coverage** — % of comments that are social noise (info)
