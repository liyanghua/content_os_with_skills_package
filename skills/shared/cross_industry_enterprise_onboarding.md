# Cross-industry and Enterprise Onboarding

新行业、新品类、新企业接入时，目标是不改 reasoning skills 主逻辑，只替换策略资产和证据映射资产。

## Stable Chain

```text
evidence-pack
→ demand-analysis
→ trend-insight
→ visual-demand-probe
→ shelf-fit-analysis
→ insight-report
  → candidate opportunity cards
  → opportunity evaluation matrix
→ opportunity-score-gate
→ opportunity-action-plan
```

`opportunity-card` is a renderer / legacy compatibility layer. `opportunity-translation` is no longer a required main-chain stage.

## Replaceable Assets

### New Industry

```text
IndustryDefaultParameterPack optional
CategoryProfile
CategoryBestParameterPack
EvidenceMapping
```

### New Enterprise

```text
EnterpriseEvidencePack
EnterpriseOpportunityStrategy
EnterpriseProfile
ClientOpportunityPolicy optional
ResolvedParameterPack
AnalysisStrategyTrace
```

## Do Not Change

```text
evidence-pack 通用结构
四个 reasoning skills 的主逻辑
insight-report 汇总边界
candidate opportunity card 结构
opportunity evaluation matrix 结构
opportunity-score-gate gate 执行机制
opportunity-action-plan score-gate 边界
```

## Industry Onboarding Checklist

```text
[ ] 是否已有可复用的 IndustryDefaultParameterPack
[ ] 是否定义 CategoryProfile
[ ] 是否定义 demand taxonomy
[ ] 是否定义 trend taxonomy
[ ] 是否定义 visual promise taxonomy
[ ] 是否定义 shelf fit taxonomy
[ ] 是否定义 category risk gates
[ ] 是否定义 CategoryBestParameterPack
[ ] 是否能把 raw 字段映射到 EvidencePack evidence types
[ ] 是否能把 evidence types 映射到 fact types
[ ] 是否记录 fallback policy
```

## Enterprise Onboarding Checklist

```text
[ ] 是否有自有商品目录
[ ] 是否有自有价格带
[ ] 是否有品牌策略或禁区
[ ] 是否有供应链能力
[ ] 是否有内容生产能力
[ ] 是否有视觉证明资产能力
[ ] 是否有历史实验结果
[ ] 是否有风险偏好
[ ] 是否有企业身份 EnterpriseProfile
[ ] 是否有客户打法 ClientOpportunityPolicy（可选）
[ ] 是否能生成 EnterpriseEvidencePack
[ ] 是否能生成 EnterpriseOpportunityStrategy
[ ] 是否能生成 ResolvedParameterPack
[ ] 是否能输出 AnalysisStrategyTrace
```

## Evidence Mapping Rule

```text
raw field → evidence type → fact type → reasoning consumer
```

示例：

```text
评论文本 → commentEvidence → explicitPain / objection / purchaseIntent → demand-analysis
内容互动 → engagementEvidence → contentEngagement → trend-insight / demand-analysis with cap
封面/主图 → visualEvidence → visualPromise / proofPattern → visual-demand-probe
成交/排行 → shelfEvidence → transactionEvidence / competitorPattern → trend-insight / shelf-fit-analysis
自有商品 → enterpriseEvidence → ownProductCoverage / priceBandCapability → shelf-fit-analysis / evaluation matrix / action-plan
```

## Acceptance Criteria

```text
换行业时，只新增或替换 IndustryDefaultParameterPack、CategoryProfile、CategoryBestParameterPack、EvidenceMapping。
换企业时，只新增或替换 EnterpriseProfile、EnterpriseEvidencePack、EnterpriseOpportunityStrategy、ClientOpportunityPolicy（可选）。
运行时必须生成 ResolvedParameterPack 和 AnalysisStrategyTrace。
四个 reasoning skills 不得读取行业 raw 字段自由发挥。
四个 reasoning skills 不得写死行业或企业规则。
缺少品类策略时必须 fallback 到行业默认策略并标记。
缺少企业策略或客户策略时不得阻断主链路，只能影响 client overlay。
缺少企业自有数据时不得影响通用机会判断。
```

如果新行业或新企业接入后必须修改 `demand-analysis`、`trend-insight`、`visual-demand-probe`、`shelf-fit-analysis` 主逻辑，说明策略抽象失败。
