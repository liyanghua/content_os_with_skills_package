# Analysis Strategy

分析策略协议负责把行业默认策略、品类侧重点和企业侧重点合成为一次任务可执行的判断口径。

它不是新的结论层，不生成需求、趋势、视觉或货架结论；它只规定 reasoning skills 应该如何读取证据、使用权重、处理缺口和触发 gate。

## Strategy Layers

```text
IndustryDefaultParameterPack
→ CategoryBestParameterPack
→ EnterpriseProfile
→ ClientOpportunityPolicy optional
→ EnterpriseOpportunityStrategy optional
→ ResolvedParameterPack
```

### IndustryDefaultParameterPack

行业默认策略是 baseline，定义通用机会判断口径：

```text
默认机会维度
默认事实权重
默认 gate
默认缺口降级规则
```

当没有品类参数包时，reasoning skills 可以使用行业默认策略继续分析，但必须在 trace 中标记 `categoryStrategyFallback=true`。

### CategoryBestParameterPack

品类参数包表达品类侧重点：

```text
哪些维度更重要
哪些事实更可信
哪些事实不能被过度放大
哪些风险必须 gate
```

品类参数包不能覆盖企业私有偏好，只能表达这个品类的通用判断口径。

### EnterpriseOpportunityStrategy

企业策略表达企业侧重点：

```text
企业能力可以放大的维度
企业短板需要降级的事实
企业风险偏好触发的 gate
企业低成本验证偏好
```

企业策略不能改写 EvidencePack 事实，只能作为 weight、threshold、gate 和 validation policy 的 override。

### ClientOpportunityPolicy

客户打法策略表达客户偏好的开品、改品、内容验证和链接打法。

它是可选 overlay：

```text
缺失时不影响通用品类机会
存在时只影响 client overlay、动作路径推荐和 client-adjusted 解释
不能改写 base opportunity 是否存在
```

### ResolvedParameterPack

ResolvedParameterPack 是本次任务实际使用的策略结果。

```text
IndustryDefaultParameterPack
+ CategoryBestParameterPack
+ EnterpriseProfile
+ ClientOpportunityPolicy optional
+ EnterpriseOpportunityStrategy optional
= ResolvedParameterPack
```

reasoning skills 消费 `resolvedFactWeights` 和 `activeGates`。

`insight-report` 生成 candidate opportunity cards 和 opportunity evaluation matrix。

`opportunity-score-gate` 消费 `resolvedDimensionWeights`、`thresholds`、`activeGates` 和 evaluation matrix。

## Resolution Priority

```text
enterprise/client overlay > category override > industry baseline
```

冲突处理：

```text
企业 gate 只能收紧，不能静默放松品类或行业高风险 gate。
企业权重可以上调或下调，但必须记录 reason 和 evidence refs。
品类参数包可以覆盖行业默认权重，但不能写入企业私有约束。
缺少品类策略时使用行业默认策略，并记录 fallback。
缺少客户策略或企业策略时不能影响通用主链路，只能让 client overlay 标记为 missing/unavailable。
```

## Weight Types

### dimensionWeights

用于最终机会维度和 score/gate：

```text
demandStrength
trendStrength
contentPotential
shelfFit
ownProductFit
competitionGap
visualConsistency
dataQuality
executionFeasibility
riskGate
```

在新链路中，维度权重应用于 `opportunity_evaluation_matrix.baseDimensionFacts` 和 `clientOverlayDimensionFacts`。Score-gate 不再从机会卡文案里重新推断维度强弱。

### factWeights

用于 reasoning 阶段判断事实强弱：

```text
explicitPain
purchaseIntent
commentRepetition
contentEngagement
visualPromise
beforeAfterProof
realPersonTryOn
transactionEvidence
reviewProof
ownProductCoverage
priceBandCapability
proofAssetCapability
```

### activeGates

用于 reasoning 和 score/gate 的阻断或降级：

```text
noDemandEvidence
weakDataQuality
visualOnlyClaim
noShelfFit
noEnterpriseFit
complianceRisk
promiseProofGap
```

`activeGates` 是启用的检查项，不代表已经触发。已触发 gate 必须来自 evaluation matrix 的 `candidateTriggeredGateFacts` 并经过 score-gate 校验。

## Reasoning Consumption

```text
demand-analysis 使用 demand 相关 factWeights，不输出总分。
trend-insight 使用 trend 相关 factWeights，不把热度直接当机会。
visual-demand-probe 使用 visual 相关 factWeights 和 promiseProofGap，不验证需求。
shelf-fit-analysis 使用 shelf / own product 相关 factWeights 和 noShelfFit / noEnterpriseFit，不替代需求分析。
```

## Opportunity Chain Consumption

```text
insight-report:
  汇总四源 reasoning，生成候选机会卡和 evaluation matrix。

opportunity-score-gate:
  只应用权重、threshold、gate、排序和解释。

opportunity-action-plan:
  只为 high/medium 或用户指定机会生成执行动作。
```

`noEnterpriseFit` 只能影响 client-adjusted track，不能写入 baseGateDecision。

## Cross-industry Migration

新行业接入时，只替换：

```text
IndustryDefaultParameterPack optional
CategoryProfile
CategoryBestParameterPack
EvidenceMapping
```

新企业接入时，只替换：

```text
EnterpriseEvidencePack
EnterpriseProfile
EnterpriseOpportunityStrategy
ClientOpportunityPolicy optional
```

如果新行业或新企业接入后必须修改四个 reasoning skills 的主逻辑，说明策略抽象失败。

## Trace Requirements

每次策略解析都必须输出 trace：

```text
baseIndustryPackRef
categoryPackRef
enterpriseStrategyRef
fallbackFlags
resolvedDimensionWeights
resolvedFactWeights
activeGates
clientOpportunityPolicyRef
clientOverlayStatus
enterpriseDataStatus
overrideReasons
missingStrategyInputs
```

trace 用来说明本次分析为何采用这些权重、哪些地方发生了 fallback，以及企业策略覆盖了哪些内容。
