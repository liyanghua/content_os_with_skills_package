# Category Profile

类目 Profile 负责让同一套 skills 迁移到不同品类，而不是把品类知识写死在 prompt 中。

它定义品类事实结构，ParameterPack 定义这些事实的权重和 gate。

## CategoryProfile

```json
{
  "categoryId": "string",
  "categoryName": "string",
  "industryId": "string",
  "contentQueries": [],
  "shelfCategoryRefs": [],
  "demandTaxonomy": {
    "demandTypes": [],
    "painTypes": [],
    "purchaseIntentTypes": [],
    "objectionTypes": []
  },
  "trendTaxonomy": {
    "trendDimensions": [],
    "lifecycleSignals": [],
    "saturationSignals": []
  },
  "visualPromiseTaxonomy": {
    "visualPromiseTypes": [],
    "proofContentPatterns": [],
    "proofGapTypes": []
  },
  "shelfFitTaxonomy": {
    "shelfFields": [],
    "skuFitFields": [],
    "priceBandFields": [],
    "reviewProofFields": [],
    "ownProductFitFields": []
  },
  "opportunityThemeTaxonomy": {
    "themeAnchors": [
      {
        "themeKey": "string",
        "label": "string",
        "terms": []
      }
    ],
    "genericStopTerms": [],
    "mergeSignals": [],
    "splitSignals": [],
    "defaultThemeFallback": "merge_to_primary"
  },
  "categoryRiskGates": [],
  "defaultIndustryPackRef": "string|null",
  "defaultCategoryPackRef": "string|null",
  "fallbackStrategyRef": "string|null"
}
```

## Example Focus: 刘海片 / 假发类

```text
需求：遮发际线、修饰脸型、自然度、牢固度、佩戴舒适、真假发衔接、场景急救
趋势：空气刘海、八字刘海、法式刘海、自然隐形、懒人改造、局部假发
视觉：before/after、发际线遮盖、脸型变化、佩戴痕迹、真人上头、近景细节
货架：颜色、长度、弧度、发量、夹子/发网结构、价格带、主图证明、评价证明
风险：夸大自然、色差、掉落、闷热、佩戴痕迹、退换货高风险
```

## Cross-category Migration

```text
替换 CategoryProfile
替换 CategoryBestParameterPack
保留 skill 本体
保留 EvidencePack 和 OpportunityCard 通用结构
```

如果一个新品类无法通过 CategoryProfile 和 ParameterPack 接入，而必须修改 reasoning skill 主逻辑，说明品类抽象不足。
