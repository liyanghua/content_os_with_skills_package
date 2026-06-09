# Enterprise Strategy

企业策略负责把行业和品类机会校准成“这家公司值得怎样验证或推进”。

企业策略不改写 EvidencePack 事实，也不替代 CategoryBestParameterPack；它只提供企业侧的 weight、threshold、gate 和 execution policy overrides。

Enterprise strategy, client policy, and enterprise owned data are optional overlays. If a client does not provide them, the generic category opportunity chain must still run. Missing overlay inputs should be recorded as status, not treated as generic opportunity risk.

## EnterpriseProfile

企业身份配置用于竞争分析中的自有品牌/店铺排除。它不改写 EvidencePack 事实，也不调整权重。

```json
{
  "enterpriseId": "string",
  "enterpriseName": "string",
  "version": "0.1.0",
  "enterpriseIdentity": {
    "ownBrandNames": [],
    "ownBrandAliases": [],
    "ownShopNames": [],
    "ownShopIds": [],
    "matchPolicy": "exact_or_alias"
  },
  "ownedDataRefs": {
    "ownGoodsRef": "string|null",
    "ownGoodsMetricsRef": "string|null"
  },
  "notes": []
}
```

`parameter-pack-management` copies `enterpriseIdentity` into `ResolvedParameterPack`. `shelf-fit-analysis` must exclude matching market evidence from competitor refs and treat it as own market performance.

## ClientOpportunityPolicy

ClientOpportunityPolicy standardizes a client's playbook from raw strategy documents. It is optional and additive.

```json
{
  "policyId": "string",
  "enterpriseId": "string",
  "policyRules": [
    {
      "ruleId": "string",
      "ruleType": "productDecision|contentValidation|linkFission|guardrail",
      "trigger": "string",
      "recommendedActionType": "modify_existing_product|new_product_validation|link_fission_test|content_validation",
      "sourceRefs": []
    }
  ],
  "clientGuardrails": []
}
```

If missing, set `clientOverlayStatus.policyAvailable=false`; do not downgrade the generic opportunity track.

## EnterpriseEvidencePack

企业证据包由企业自有输入归一化得到。

```json
{
  "enterpriseId": "string",
  "sourceRefs": [],
  "ownProductCatalogRefs": [],
  "priceBandProfile": {},
  "brandPolicyRef": "string|null",
  "supplyChainCapability": [],
  "contentCapability": [],
  "proofAssetCapability": [],
  "riskPreference": "conservative|balanced|aggressive",
  "historicalExperimentRefs": [],
  "knownConstraints": [],
  "knownAdvantages": []
}
```

## EnterpriseOpportunityStrategy

```json
{
  "strategyId": "string",
  "enterpriseId": "string",
  "baseCategoryPackId": "string",
  "businessGoal": "string",
  "dimensionOverrides": {},
  "factOverrides": {},
  "thresholdOverrides": {},
  "gateOverrides": [],
  "executionPreference": {},
  "fastValidationPolicy": {},
  "updatedFromExperimentRefs": [],
  "calibrationReasons": []
}
```

## Calibration Targets

```text
ownProductFit
proofAssetCapability
priceBandCapability
contentExecutionCapability
executionFeasibility
riskAndConstraintFit
```

## Fit Results

```text
fit                  可以承接
fixable              小改商品/主图/SKU/内容后可承接
validationRequired   先低成本验证
notFit               当前不适合
blocked              被品牌、合规或证明缺口阻断
unknown              企业数据不足
```

## Override Examples

```text
企业已有成熟货盘 → ownProductFit 加权
企业内容团队强 → contentPotential / executionFeasibility 加权
企业主图证明弱 → proofAssetCapability 降权，promiseProofGap gate 提升
企业价格带偏高 → priceBandCapability 降权
企业风险偏保守 → initiate 阈值提高
企业擅长低成本测款 → evaluate 阈值降低
```

## Guardrails

- 行业成立，不代表企业值得做。
- 企业有能力低成本验证，可以提高 `evaluate` 优先级，但不能直接升级为 `initiate`。
- 企业 gate 可以收紧，不能静默放松行业或品类高风险 gate。
- 企业策略必须引用企业证据或历史实验，不能写成主观偏好。
- 缺少企业数据时输出 `unknown` 或 `enterpriseGap`，不要假设企业能承接。
- 缺少客户策略或企业自有数据时，不影响通用机会发现、通用机会转译或 `baseGateDecision`。
- `noEnterpriseFit` 只能作用于 client-adjusted/enterprise overlay track，不能作用于 generic/base track。
