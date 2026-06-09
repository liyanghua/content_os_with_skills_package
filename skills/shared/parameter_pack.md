# Parameter Pack

参数包把“怎么判断机会”从一次性经验变成可版本化策略。

它不是单纯的最终评分表，而是维度权重、事实权重、阈值和 gate 的策略协议。

## Pack Layers

```text
IndustryDefaultParameterPack
→ CategoryBestParameterPack
→ EnterpriseProfile
→ EnterpriseOpportunityStrategy
→ ResolvedParameterPack
```

## IndustryDefaultParameterPack

行业默认参数包定义通用 baseline。

```json
{
  "packId": "industry_default_v1",
  "packType": "industryDefault",
  "industryId": "commerce_default",
  "version": "0.1.0",
  "dimensionWeights": {
    "demandStrength": 0.18,
    "trendStrength": 0.12,
    "contentPotential": 0.12,
    "shelfFit": 0.12,
    "ownProductFit": 0.12,
    "competitionGap": 0.10,
    "visualConsistency": 0.08,
    "dataQuality": 0.08,
    "executionFeasibility": 0.08
  },
  "factWeights": {
    "explicitPain": 1.0,
    "purchaseIntent": 1.0,
    "commentRepetition": 0.8,
    "contentEngagement": 0.4,
    "visualPromise": 0.35,
    "transactionEvidence": 0.9,
    "reviewProof": 0.7,
    "ownProductCoverage": 0.8,
    "priceBandCapability": 0.7,
    "proofAssetCapability": 0.7
  },
  "thresholds": {},
  "gateRules": [
    "noDemandEvidence",
    "weakDataQuality",
    "visualOnlyClaim",
    "noShelfFit",
    "noEnterpriseFit",
    "complianceRisk",
    "promiseProofGap"
  ],
  "fallbackPolicy": {
    "missingCategoryPack": "use_industry_default_and_mark_fallback",
    "missingEnterpriseStrategy": "mark_enterprise_unknown"
  }
}
```

## CategoryBestParameterPack

品类参数包表达品类侧重点，不写入企业私有偏好。

```json
{
  "packId": "category_50023285_pack_v1",
  "packType": "categoryBest",
  "categoryId": "50023285",
  "categoryName": "刘海片",
  "baseIndustryPackRef": "industry_default_v1",
  "version": "0.1.0",
  "dimensionOverrides": {
    "visualConsistency": "+0.04",
    "shelfFit": "+0.04",
    "contentPotential": "cap_if_no_demand"
  },
  "factOverrides": {
    "beforeAfterProof": "+0.25",
    "realPersonTryOn": "+0.25",
    "closeUpDetailProof": "+0.20",
    "colorMatchEvidence": "+0.20",
    "firmnessEvidence": "+0.15",
    "contentEngagement": "cap_0.4_without_comment_support"
  },
  "categoryGates": [
    "promiseProofGap",
    "colorMismatchRisk",
    "wearingTraceRisk",
    "stabilityRisk"
  ],
  "themeClusteringPolicy": {
    "minEvidenceRefsPerTheme": 1,
    "strongPatternPriority": ["full_chain_thread", "demand_shelf_fit"],
    "splitPreference": ["scene", "product_form"],
    "fallbackMode": "merge_to_primary"
  },
  "evidencePreference": {
    "prefer": ["reviewProof", "realPersonTryOn", "beforeAfterProof"],
    "doNotOverweight": ["contentEngagement", "visualPromise"]
  },
  "applicableScenes": [],
  "knownFailureModes": [],
  "learnedFromRuns": []
}
```

## EnterpriseOpportunityStrategy

企业策略表达企业侧重点，只能作为 override，不改写证据事实。

```json
{
  "strategyId": "enterprise_strategy_xxx",
  "enterpriseId": "string",
  "baseCategoryPackId": "category_50023285_pack_v1",
  "businessGoal": "string",
  "dimensionOverrides": {
    "ownProductFit": "+0.05",
    "executionFeasibility": "+0.03"
  },
  "factOverrides": {
    "ownProductCoverage": "+0.2_if_matching_sku_exists",
    "proofAssetCapability": "required_for_initiate",
    "priceBandCapability": "downgrade_if_outside_main_band"
  },
  "thresholdOverrides": {},
  "gateOverrides": [
    {
      "gate": "promiseProofGap",
      "action": "block_initiate_without_visual_proof"
    }
  ],
  "executionPreference": {},
  "fastValidationPolicy": {},
  "updatedFromExperimentRefs": []
}
```

## EnterpriseProfile

企业身份配置只用于识别自有品牌、店铺和自有数据来源，不调整权重。

```json
{
  "enterpriseId": "sky_tree",
  "enterpriseName": "天空树",
  "enterpriseIdentity": {
    "ownBrandNames": ["天空树"],
    "ownBrandAliases": ["Sky Tree"],
    "ownShopNames": ["天空树旗舰店", "沐妍假发旗舰店"],
    "ownShopIds": ["369140217"],
    "matchPolicy": "exact_or_alias"
  }
}
```

ResolvedParameterPack 必须携带 `enterpriseIdentity`，供 `shelf-fit-analysis` 把市场榜单中的自有品牌表现与真实竞品分开。

## ResolvedParameterPack

ResolvedParameterPack 是本次任务实际使用的参数包。

```json
{
  "resolvedPackId": "resolved_50023285_enterprise_xxx_v1",
  "baseIndustryPackRef": "industry_default_v1",
  "categoryPackRef": "category_50023285_pack_v1",
  "enterpriseStrategyRef": "enterprise_strategy_xxx",
  "enterpriseProfileRef": "enterprise_profile_xxx",
  "enterpriseIdentity": {
    "ownBrandNames": ["天空树"],
    "ownBrandAliases": ["Sky Tree"],
    "ownShopNames": ["天空树旗舰店", "沐妍假发旗舰店"],
    "ownShopIds": ["369140217"],
    "matchPolicy": "exact_or_alias"
  },
  "clientOpportunityPolicyRef": null,
  "clientOpportunityPolicy": {},
  "clientOverlayStatus": {
    "policyAvailable": false,
    "enterpriseDataAvailable": true,
    "clientOverlayAvailable": true
  },
  "enterpriseDataStatus": {
    "available": true,
    "status": "available",
    "source": "enterpriseProfile.ownedDataRefs",
    "availableRefs": []
  },
  "resolvedDimensionWeights": {
    "demandStrength": 0.16,
    "trendStrength": 0.10,
    "contentPotential": 0.12,
    "shelfFit": 0.16,
    "ownProductFit": 0.17,
    "competitionGap": 0.08,
    "visualConsistency": 0.12,
    "dataQuality": 0.04,
    "executionFeasibility": 0.05
  },
  "resolvedFactWeights": {
    "explicitPain": 1.0,
    "purchaseIntent": 1.0,
    "beforeAfterProof": 0.85,
    "realPersonTryOn": 0.85,
    "reviewProof": 0.8,
    "contentEngagement": 0.4,
    "ownProductCoverage": 0.9
  },
  "activeGates": [
    "noDemandEvidence",
    "visualOnlyClaim",
    "promiseProofGap",
    "noShelfFit",
    "noEnterpriseFit"
  ],
  "resolutionTrace": []
}
```

## Usage Rules

- `dimensionWeights` 主要服务 `opportunity-score-gate`。
- 在新机会链路中，`dimensionWeights` 只应用于 `insight/opportunity_evaluation_matrix.json` 里的维度事实，不从机会卡文案重新推断强弱。
- `factWeights` 主要服务四个 reasoning skills。
- `activeGates` 同时服务 reasoning 降级和 score/gate 决策。
- `activeGates` 是可用检查列表，不等于已触发 gate；已触发 gate 必须来自 evaluation matrix 的 `candidateTriggeredGateFacts` 或同等可追溯事实。
- `opportunityThemeTaxonomy` 与 `themeClusteringPolicy` 服务 `insight-report` 生成候选机会主题，不能写企业私有打法。
- 品类参数包可以覆盖行业 baseline，但不能包含企业私有约束。
- 品类参数包不能包含企业私有品牌、店铺或自有货盘身份。
- 企业策略可以覆盖权重、阈值、gate 和执行偏好，但必须记录原因和证据引用。
- 企业身份必须来自 EnterpriseProfile，并通过 ResolvedParameterPack 传递给 shelf-fit-analysis。
- 客户打法必须来自 ClientOpportunityPolicy，并作为可选 overlay 传递给 candidate opportunity generation、opportunity evaluation matrix、opportunity-score-gate 和 opportunity-action-plan。
- 缺少品类参数包时使用行业默认策略，并在 trace 中标记 fallback。
- 缺少企业策略或客户策略时不能影响通用主链路，只能影响 client-adjusted/enterprise overlay 判断。
- 缺少企业自有数据时不触发通用机会失败，也不能把 `noEnterpriseFit` 写入 base gate。
- `opportunity-score-gate` 输出验证排序和 gate 建议，不输出最终立项、量产或投放决策。
- `opportunity-action-plan` 只消费 score-gate 后的入选机会或用户指定机会，不能改变 score band、排序和 gate 结论。

## Cross-industry Migration

新行业接入时调整：

```text
IndustryDefaultParameterPack optional
CategoryProfile
CategoryBestParameterPack
EvidenceMapping
```

新企业接入时调整：

```text
EnterpriseEvidencePack
EnterpriseOpportunityStrategy
```

四个 reasoning skills 的主逻辑保持不变。
