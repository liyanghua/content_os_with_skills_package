# 入户地垫新品类 E2E Onboarding Brief

Run: `run-20260612-1439`  
Status: `draft_needs_human_review`  
Scope: `E2E-0 输入与边界确认`

## Category Identity

```text
categoryName: 入户地垫
categoryId: 201829521
industryName: 家居饰品
industryId: home_decor
```

## Business Goal

本轮按“综合机会”启动，覆盖：

- 货架优化
- 内容种草
- 链接裂变
- 新品/改品验证
- 自有商品承接诊断

第一轮不直接承诺生成可放大动作，先确认类目配置、触发关键词、货架采集计划和 lane taxonomy 草案。

## Data Scope

```text
channels:
- DataAPI shelf / keyword / category profile
- XHS optional content collection
- DY optional content collection
- comments / reviews / Q&A if available from DataAPI

timeWindow:
- keyword and shelf: latest available API period
- content: initial 30-180 days depending on channel availability

persona:
- DataAPI social persona can be used as context only
- XHS/DY content evidence must preserve channel
```

## Enterprise Runtime Context

Runtime values come from `.env` and are not written into reusable category semantics:

```text
ZICHEN_TENANT_ID: present
ZICHEN_USER_ID: present
ZICHEN_BASE_URL: present
```

## Own And Competitor Boundary

Current status: `needs_human_review`

Pending inputs:

- ownBrandNames
- ownShopIds
- ownGoodsCandidates
- excludedBrands / excludedShops
- mustIncludeCompetitors

Until these are confirmed, own coverage and competitor benchmark can only be planned, not validated.

## Manual Business Knowledge

Initial proof standards for 入户地垫:

- 防滑
- 吸水
- 刮泥/除尘
- 耐磨
- 易清洗
- 尺寸适配
- 门缝高度
- 厚薄
- 材质与异味

High-risk claims requiring proof:

- 绝对防滑
- 绝对安全
- 环保无害
- 防火
- 老人儿童零风险
- 宠物完全安全

## Review Needed Before E2E-2

- Confirm own goods and shop boundary.
- Confirm whether XHS and DY should both be collected.
- Confirm must-collect trigger keywords.
- Confirm whether lane taxonomy draft matches business language.
- Confirm proof standards for action cards.
