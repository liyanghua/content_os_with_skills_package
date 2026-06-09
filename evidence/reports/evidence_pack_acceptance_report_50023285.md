# EvidencePack 分析框架承接验收报告

---

**报告日期**: 2026-05-30
**验收类型**: 框架承接验证（不生成商业结论、机会卡、评分或推荐）
**目标品类**: 刘海片 (categoryId: 50023285)
**Evidence Pack ID**: `evidence_pack_50023285`
**Task ID**: `category_50023285_douyin_liuhai_jiafa_20260530`
**数据来源**: 抖音搜索结果 + 货架市场情报
**Evidence Blocks 总数**: 339 条

---

## 验收总评

| 结论 | 状态 |
|------|------|
| 整体验收 | ⚠️ **条件性通过** |
| 通过项 | 8 / 10 |
| 条件通过项 | 1 / 10（trend-insight 存在结构性缺口） |
| 阻断性缺口 | 1 个（GAP-1：trendStrength 维度无 Evidence） |
| 建议补充项 | 3 个（GAP-2/3/4：categoryProfile 字段补全 + quality 元数据） |

**决策建议**：

- **立即可运行**：demand-analysis ✅、visual-demand-probe ✅、shelf-fit-analysis ✅
- **需修复后运行**：trend-insight（补充 usableFor 标记，约 10 分钟工作量）
- 或：以当前状态继续，trend-insight 降级运行并在 trace 中标记 evidenceMissing

---

## 一、输入资产清单

### 1.1 EvidencePack

| 字段 | 值 |
|------|-----|
| 路径 | `evidence/evidence_pack.json` |
| evidencePackId | `evidence_pack_50023285` |
| taskId | `category_50023285_douyin_liuhai_jiafa_20260530` |
| createdAt | 2026-05-30T07:02:59.184288+00:00 |
| skillName | evidence-pack |
| evidenceBlocks 数量 | 339 |
| sourceManifests | `category/category_content_manifest.json`, `shelf/raw_shelf_manifest.json` |
| sourceCandidateRefs | `category/content_evidence_candidates.json`, `shelf/shelf_evidence_candidates.json` |

### 1.2 Evidence Blocks 分布

| type | subType | 数量 | 占比 | usableFor |
|------|---------|------|------|-----------|
| commentEvidence | platform_comment | 242 | 71.4% | demandStrength |
| shelfEvidence | monthly_top_goods | 10 | 2.9% | shelfFit |
| shelfEvidence | weekly_top_goods | 10 | 2.9% | shelfFit |
| shelfEvidence | monthly_speed_goods | 10 | 2.9% | shelfFit |
| shelfEvidence | weekly_speed_goods | 10 | 2.9% | shelfFit |
| shelfEvidence | price_band_summary | 6 | 1.8% | shelfFit |
| engagementEvidence | platform_content_engagement | 14 | 4.1% | contentPotential |
| engagementEvidence | keyword_price_demand_proxy | 5 | 1.5% | contentPotential |
| enterpriseEvidence | own_product | 10 | 2.9% | ownProductFit |
| enterpriseEvidence | own_product_performance | 5 | 1.5% | ownProductFit |
| contentEvidence | platform_content | 14 | 4.1% | contentPotential + visualConsistency |
| riskEvidence | shelf_fit_gap | 3 | 0.9% | riskGate |

### 1.3 Top-level categoryProfile

```json
{
  "categoryId": "50023285",
  "categoryName": "刘海片",
  "contentQueries": ["刘海假发片"],
  "shelfTaskId": "shelf_liuhaipian_202604"
}
```

### 1.4 Quality Section

```json
{
  "coverage": "high",
  "traceability": "high",
  "evidenceCount": 339,
  "byType": {
    "commentEvidence": 242,
    "contentEvidence": 14,
    "engagementEvidence": 19,
    "enterpriseEvidence": 15,
    "riskEvidence": 3,
    "shelfEvidence": 46
  },
  "knownGaps": []
}
```

---

## 二、策略协议资产检查

### 2.1 analysis_strategy.md

| 检查项 | 结果 |
|--------|------|
| Strategy Layers 定义 | ✅ IndustryDefault → CategoryBest → EnterpriseOpportunity → Resolved |
| Resolution Priority 定义 | ✅ enterprise > category > industry baseline |
| Missing Category 策略 | ✅ "缺少品类策略时使用行业默认策略，并记录 fallback" |
| Missing Enterprise 策略 | ✅ "缺少企业策略时不能输出企业适配结论，只能输出 enterpriseUnknown 或 enterpriseGap" |
| dimensionWeights 定义 | ✅ 10 维度完整 |
| factWeights 定义 | ✅ 12 种权重完整 |
| activeGates 定义 | ✅ 7 种 gate 完整 |
| Trace Requirements 定义 | ✅ 10 项 trace 字段齐全 |

### 2.2 parameter_pack.md

| 检查项 | 结果 |
|--------|------|
| IndustryDefaultParameterPack 示例 | ✅ `industry_default_v1` 完整定义 |
| CategoryBestParameterPack 示例 | ✅ `category_50023285_pack_v1` 以刘海片为示例定义 |
| EnterpriseOpportunityStrategy 模板 | ✅ 模板定义完整 |
| ResolvedParameterPack 模板 | ✅ 模板定义完整 |
| fallbackPolicy.category | ✅ `"use_industry_default_and_mark_fallback"` |
| fallbackPolicy.enterprise | ✅ `"mark_enterprise_unknown"` |
| CategoryBest evidencePreference.prefer | ✅ `["reviewProof", "realPersonTryOn", "beforeAfterProof"]` |
| CategoryBest evidencePreference.doNotOverweight | ✅ `["contentEngagement", "visualPromise"]` |
| CategoryBest categoryGates | ✅ `promiseProofGap, colorMismatchRisk, wearingTraceRisk, stabilityRisk` |

### 2.3 category_profile.md

| 检查项 | 结果 |
|--------|------|
| CategoryProfile schema 定义 | ✅ 含 categoryId, categoryName, industryId, contentQueries, shelfCategoryRefs 及 4 组 taxonomy |
| 刘海片 focus 示例 | ✅ 需求、趋势、视觉、货架、风险五维度均有文字描述 |
| Cross-category Migration 规则 | ✅ 替换 Profile + Pack，保留 skill 本体 |

### 2.4 enterprise_strategy.md

| 检查项 | 结果 |
|--------|------|
| EnterpriseEvidencePack schema | ✅ 企业能力、风险偏好、实验引用等字段齐全 |
| EnterpriseOpportunityStrategy schema | ✅ weight/threshold/gate/execution override 齐全 |
| Calibration Targets 定义 | ✅ 6 个校准目标完整 |
| Fit Results 枚举 | ✅ fit / fixable / validationRequired / notFit / blocked / unknown |
| Guardrails | ✅ "缺少企业数据时输出 unknown 或 enterpriseGap，不要假设企业能承接" |
| Override Examples | ✅ 6 种典型场景示例 |

---

## 三、逐项验收结果

### 验收项 1：EvidencePack 是否包含 categoryRef

| 检查子项 | 结果 | 详情 |
|----------|------|------|
| Top-level `categoryRef` 字段 | ❌ 不存在此字段名 | — |
| Top-level `categoryProfile` 字段 | ✅ 存在 | 含 categoryId + categoryName + contentQueries + shelfTaskId |
| 每个 block 内嵌 `categoryRef` | ✅ 339/339 (100%) | `{categoryId: "50023285", categoryName: "刘海片"}` |

**判定：✅ 通过（命名微调）**

Top-level 使用 `categoryProfile` 代替裸 `categoryRef`，携带更丰富上下文。每个 block 内嵌标准 categoryRef。下游 reasoning skills 均可读取。

---

### 验收项 2：evidenceBlocks 是否都有 sourceRef/sourceRefs 和 categoryRef

| 检查子项 | 结果 | 详情 |
|----------|------|------|
| 有 `sourceRef`（单数） | **339 / 339 (100%)** | 全部包含 collectionTaskId, platform, query, rawPath, rawLine |
| 有 `sourceRefs`（复数） | 0 / 339 | 未使用复数形式（非错误） |
| 有 `categoryRef` | **339 / 339 (100%)** | — |
| 缺少任一溯源字段 | **0** | — |

**判定：✅ 通过**

所有 block 均可通过 `sourceRef.collectionTaskId` + `sourceRef.rawPath` + `sourceRef.rawLine` 追溯到原始 jsonl 文件的精确行号。

**sourceRef 结构示例：**
```json
{
  "collectionTaskId": "douyin_liuhai_jiafa_20260530",
  "platform": "dy",
  "query": "刘海假发片",
  "visualCardsPath": "content-os/collection/collection_visual_cards.json",
  "cardIndex": 0,
  "contentId": "7579211336841138542",
  "rawPath": "content-os/third_party/MediaCrawler/data/douyin/jsonl/search_contents_2026-05-30.jsonl",
  "rawLine": 1
}
```

---

### 验收项 3：evidenceTypes 是否足够支撑四类 reasoning

#### 3.1 维度覆盖率总览

| 策略维度 | Evidence Blocks | 覆盖率 | 状态 |
|----------|----------------|--------|------|
| demandStrength | 242 | 71.4% | ✅ 充足 |
| **trendStrength** | **0** | **0%** | **❌ 缺失** |
| contentPotential | 33 | 9.7% | ✅ 充足 |
| shelfFit | 46 | 13.6% | ✅ 充足 |
| ownProductFit | 15 | 4.4% | ✅ 适中 |
| visualConsistency | 14 | 4.1% | ⚠️ 偏薄 |
| riskGate | 3 | 0.9% | ⚠️ 偏薄 |

#### 3.2 demand-analysis — ✅ 可承接

| 检查项 | 结果 |
|--------|------|
| 对应 usableFor 维度 | `demandStrength` |
| 可用 evidence blocks | 242 条 commentEvidence |
| 购买意图信号覆盖 | 80 / 242 条评论含购买关键词（买/链接/想要/求/种草等） |
| limitations 隔离 | ✅ "Comment text is raw user expression; demand strength must be judged downstream." |
| 需求类型覆盖 | 使用咨询（颜色查询、佩戴方法）、购买诉求（求链接、补色号）、质量投诉（厚、不自然、色差）、场景需求（遮白发、修饰脸型） |

#### 3.3 trend-insight — ⚠️ 结构性缺口

| 检查项 | 结果 |
|--------|------|
| 对应 usableFor 维度 | `trendStrength` |
| 可用 evidence blocks | **0 条** |
| 潜在代理证据 | 20 条 speed_goods（含 MoM/YoY）、5 条 keyword_price_demand_proxy |
| 问题 | 上述 25 条 blocks 仅标记为 shelfFit 或 contentPotential，未将 trendStrength 加入 usableFor |

**缺口详情：**

```
speed_goods blocks（20 条）当前标记：usableFor: ["shelfFit"]
  ├── monthly_speed_goods × 10 — 含 salesRevenueMoM（环比增速最高 91.78%）
  └── weekly_speed_goods  × 10 — 含 rank, lastWeekRank, buyersInterval, visitorsInterval

keyword_price_demand_proxy blocks（5 条）当前标记：usableFor: ["contentPotential"]
  └── 含 goodsCount + aggregateRevenue，可作为价格带趋势的代理指标
```

**修复方案**：将 speed_goods 的 `usableFor` 扩展为 `["shelfFit", "trendStrength"]`，可选将 keyword_price_demand_proxy 也加入 trendStrength。

#### 3.4 visual-demand-probe — ✅ 可承接（证据偏薄）

| 检查项 | 结果 |
|--------|------|
| 对应 usableFor 维度 | `visualConsistency` + `contentPotential` |
| contentEvidence blocks | 14 条，覆盖 14 个唯一 contentId |
| engagementEvidence blocks | 14 条 (contentPotential) |
| limitations 隔离 | ✅ "Content record shows platform expression and reach context, not verified user demand by itself." |
| 数据来源 | 仅抖音单一平台 |
| 风险点 | 视觉证据覆盖面窄，14 条内容可能来自少量 KOL，代表性有限 |

#### 3.5 shelf-fit-analysis — ✅ 可承接

| 检查项 | 结果 |
|--------|------|
| 对应 usableFor 维度 | `shelfFit` + `ownProductFit` |
| shelfEvidence blocks | 46 条，6 种 subType |
| enterpriseEvidence blocks | 15 条（10 own_product + 5 performance） |
| riskEvidence (shelf_fit_gap) | 3 条（含退款率 + 转化率） |
| 价格带覆盖 | 6 区间：0-35 / 35-90 / 90-230 / 230-490 / 490-1140 / 1140+ |
| limitations 隔离 | ✅ "API data reflects shelf transaction proxy, not final user demand." |
| riskEvidence 隔离 | ✅ "Do not treat competitor fit as own product fit." |

**判定：⚠️ 条件性通过（trendStrength 缺口阻断 trend-insight）**

---

### 验收项 4：是否能形成 ResolvedParameterPack 的输入结构

#### 4.1 输入层可用性

| 输入层 | 状态 | 来源 |
|--------|------|------|
| IndustryDefaultParameterPack | ✅ 协议定义完整 | parameter_pack.md `industry_default_v1` |
| CategoryProfile | ✅ EvidencePack 内含 | evidence_pack.json `categoryProfile` |
| CategoryBestParameterPack | ⚠️ 协议示例（未独立实例化） | parameter_pack.md `category_50023285_pack_v1` |
| EnterpriseOpportunityStrategy | ❌ 缺失（预期内） | 触发 `enterpriseStrategyMissing=true` |
| PreviousParameterPack | ❌ 首次运行（正常） | — |
| EvalCriteria | ❌ 首次运行（正常） | — |

#### 4.2 模板字段可填充性

| ResolvedParameterPack 字段 | 可填充 | 来源 |
|----------------------------|--------|------|
| resolvedPackId | ✅ | 生成 |
| taskId | ✅ | evidence_pack.taskId |
| baseIndustryPackRef | ✅ | `"industry_default_v1"` |
| categoryPackRef | ✅ | `"category_50023285_pack_v1"` |
| enterpriseStrategyRef | ✅ | `null` |
| fallbackFlags.categoryStrategyFallback | ✅ | `false`（有 category pack） |
| fallbackFlags.enterpriseStrategyMissing | ✅ | `true` |
| fallbackFlags.evidenceMappingFallback | ✅ | `false` |
| resolvedDimensionWeights (10 维度) | ✅ | industry baseline + category overrides 合并 |
| resolvedFactWeights | ✅ | industry baseline + category factOverrides 合并 |
| thresholds | ✅ | 从各层合并 |
| activeGates (7+ 种) | ✅ | 从各层 gate rules 合并 |
| resolutionTrace | ✅ | 记录每次 override |
| missingStrategyInputs | ✅ | `["EnterpriseOpportunityStrategy"]` |
| createdAt | ✅ | 时间戳 |

**判定：✅ 通过**

模板结构完整可承接。策略解析可正常执行，输出带完整 fallback 标记。

---

### 验收项 5：是否能形成 AnalysisStrategyTrace 的输入结构

| Trace 字段 | 可填充 | 来源 |
|------------|--------|------|
| taskId | ✅ | evidence_pack.taskId |
| resolvedPackId | ✅ | 策略解析时生成 |
| strategyRefs.baseIndustryPackRef | ✅ | `"industry_default_v1"` |
| strategyRefs.categoryPackRef | ✅ | `"category_50023285_pack_v1"` |
| strategyRefs.enterpriseStrategyRef | ✅ | `null` |
| fallbackFlags.categoryStrategyFallback | ✅ | `false` |
| fallbackFlags.enterpriseStrategyMissing | ✅ | `true` |
| fallbackFlags.evidenceMappingFallback | ✅ | `false` |
| appliedOverrides[] | ✅ | CategoryBest dimensionOverrides + factOverrides |
| activeGates[] | ✅ | 从各层 gate 合并规则生成 |
| missingStrategyInputs[] | ✅ | `["EnterpriseOpportunityStrategy"]` |
| reasoningConsumers[] | ✅ | `["demand-analysis", "trend-insight", "visual-demand-probe", "shelf-fit-analysis"]` |
| downstreamConsumers[] | ✅ | `["insight-report", "opportunity-score-gate"]` |

**判定：✅ 通过**

所有必填字段均可填充或显式标记为 fallback/missing。trace 可完整记录本次策略解析过程。

---

### 验收项 6：四个 Reasoning 输出模板是否都能记录 strategyRef、appliedFactWeights、activeGates

| 模板 | strategyRef | appliedFactWeights | activeGates | 额外策略字段 |
|------|-------------|-------------------|-------------|-------------|
| demand_signals.json | ✅ resolvedPackId + categoryProfileRef + enterpriseStrategyRef | ✅ `{}` | ✅ `[]` | — |
| trend_signals.json | ✅ resolvedPackId + categoryProfileRef | ✅ `{}` | ✅ `[]` | — |
| visual_hypotheses.json | ✅ resolvedPackId + categoryProfileRef + enterpriseStrategyRef | ✅ `{}` | ✅ `[]` | — |
| shelf_fit_report.json | ✅ resolvedPackId + categoryProfileRef + enterpriseStrategyRef | ✅ `{}` | ✅ `[]` | `enterpriseGap[]` |

**判定：✅ 通过**

四模板结构一致性良好。每个 reasoning 输出均可回溯：使用的 ResolvedPack、应用的 factWeight、激活的 gate。shelf_fit_report 还具有 `enterpriseGap` 专用字段来标记企业数据不足。

---

### 验收项 7：不要把 content engagement 直接判断为需求

| 隔离层 | 机制 | 状态 |
|--------|------|------|
| **Evidence 分类层** | engagementEvidence `usableFor` 仅含 `["contentPotential"]`，不含 `demandStrength` | ✅ |
| **keyword_price_demand_proxy** | `usableFor` 仅含 `["contentPotential"]`，不含 `demandStrength` | ✅ |
| **limitations 标注层** | engagementEvidence: "Engagement is a reach and interaction proxy, not purchase intent or demand strength." | ✅ |
| **limitations 标注层** | keyword_price_demand_proxy: "Shelf data is a demand proxy, not final verified user demand. Do not promote to verified demand." | ✅ |
| **ParameterPack 策略层** | categoryBest.factOverrides.contentEngagement = `"cap_0.4_without_comment_support"` | ✅ |
| **ParameterPack 偏好层** | categoryBest.evidencePreference.doNotOverweight = `["contentEngagement", "visualPromise"]` | ✅ |

**判定：✅ 通过**

三重隔离机制（分类 → 标注 → 策略）有效阻止了 engagement → demand 的越级推断。

---

### 验收项 8：不要把 visual promise 直接判断为 verified demand

| 隔离层 | 机制 | 状态 |
|--------|------|------|
| **Evidence 分类层** | contentEvidence `usableFor` = `["contentPotential", "visualConsistency"]`，不含 `demandStrength` | ✅ |
| **limitations 标注层** | "Content record shows platform expression and reach context, not verified user demand by itself." | ✅ |
| **visual_hypotheses 模板** | status 字段使用 `"unverified\|partially_supported\|validated_by_demand_evidence"` 三级标注 | ✅ |
| **visual_hypotheses 模板** | `requiredDemandEvidence[]` 字段显式声明需要哪些需求证据来验证 | ✅ |
| **分析策略协议层** | analysis_strategy.md 明确："visual-demand-probe 使用 visual 相关 factWeights 和 promiseProofGap，不验证需求" | ✅ |
| **Gate 层** | `promiseProofGap` gate 存在于 industryDefault 和 categoryBest | ✅ |

**判定：✅ 通过**

视觉承诺被限制在一致性分析范围内。visual_hypotheses 的输出结构要求显式标注验证状态和所需需求证据，形成结构性隔离。

---

### 验收项 9：不要把 shelf fit 当成 demand strength

| 隔离层 | 机制 | 状态 |
|--------|------|------|
| **Evidence 分类层** | shelfEvidence `usableFor` 仅含 `["shelfFit"]`，不含 `demandStrength` | ✅ |
| **price_band_summary limitations** | "API data reflects shelf transaction proxy, not final user demand." | ✅ |
| **riskEvidence limitations** | "Do not treat competitor fit as own product fit." + "Refund rate alone does not confirm shelf fit gap without context." | ✅ |
| **shelf_fit_report 模板** | 独立字段区分：`competitorShelfFit`, `ownShelfFit`, `priceBandFit`, `skuFit` | ✅ |
| **分析策略协议层** | analysis_strategy.md: "shelf-fit-analysis 使用 shelf / own product 相关 factWeights 和 noShelfFit / noEnterpriseFit，不替代需求分析" | ✅ |
| **Gate 独立性** | `noShelfFit` 与 `noDemandEvidence` 为独立 gate | ✅ |

**判定：✅ 通过**

货架数据全链路标记为 `shelfFit` 维度。退款率数据正确归入 `riskGate`。shelf_fit_report 模板通过字段级隔离（enterpriseGap / shelfGaps / recommendedFixes）进一步防止概念混淆。

---

### 验收项 10：验收结果和缺口清单

详见下方第四部分。

---

## 四、完整缺口清单

### 🔴 阻断性缺口（需修复才能完成全量分析）

| 缺口编号 | 缺口 | 影响 | 修复方案 | 预估工作量 |
|----------|------|------|----------|-----------|
| **GAP-1** | `trendStrength` 维度 0 条 evidence block | trend-insight skill 无法运行 | 将 20 条 speed_goods blocks 的 usableFor 扩展为 `["shelfFit", "trendStrength"]`；可选将 5 条 keyword_price_demand_proxy 加入 trendStrength | ~10 分钟 |

### 🟡 建议补充项（非阻断性）

| 缺口编号 | 缺口 | 影响 | 修复方案 |
|----------|------|------|----------|
| **GAP-2** | categoryProfile 缺少 `industryId` 字段 | 策略解析时无法显式关联行业默认包 | 在 categoryProfile 中添加 `"industryId": "commerce_default"` |
| **GAP-3** | categoryProfile 缺少 4 组 taxonomy | reasoning skills 无法使用品类定制化 taxonomy，需依赖内建默认 | 补充 `demandTaxonomy`, `trendTaxonomy`, `visualPromiseTaxonomy`, `shelfFitTaxonomy` |
| **GAP-4** | quality.knownGaps 为空数组 | 元数据未反映 trendStrength 缺失的真实情况 | 填入 `["no_trendStrength_evidence"]` |

### 🟢 已确认无缺口的维度

| 维度 | 状态 | 备注 |
|------|------|------|
| demandStrength | ✅ 充足 | 242 blocks，含购买意图信号 |
| contentPotential | ✅ 充足 | 33 blocks（14 content + 14 engagement + 5 keyword proxy） |
| shelfFit | ✅ 充足 | 46 blocks，6 种 subType，6 价格带 |
| ownProductFit | ✅ 适中 | 15 blocks（10 product + 5 performance） |
| visualConsistency | ⚠️ 偏薄 | 14 blocks，仅抖音单平台，覆盖面有限 |
| riskGate | ⚠️ 偏薄 | 3 blocks，但作为 gate 触发使用，数量够用 |

---

## 五、隔离验证矩阵

| 规则 | 隔离层 1（Evidence 分类） | 隔离层 2（limitations 标注） | 隔离层 3（ParameterPack 策略） | 综合判定 |
|------|--------------------------|------------------------------|-------------------------------|----------|
| Engagement ≠ Demand | ✅ | ✅ | ✅ | ✅ 三重隔离 |
| Visual Promise ≠ Verified Demand | ✅ | ✅ | ✅ | ✅ 三重隔离 + 模板级标注 |
| Shelf Fit ≠ Demand Strength | ✅ | ✅ | ✅ | ✅ 三重隔离 + 字段级拆分 |

---

## 六、框架承接流程可行性分析

### 6.1 ResolvedParameterPack 解析流程

```
IndustryDefaultParameterPack (industry_default_v1)
  + CategoryBestParameterPack (category_50023285_pack_v1)
  - EnterpriseOpportunityStrategy (missing → enterpriseStrategyMissing=true)
  = ResolvedParameterPack (resolved_50023285_no_enterprise_v1)
```

合并结果预估（基于 parameter_pack.md 定义）：

| 策略维度 | industry baseline | category override | resolved |
|----------|-------------------|-------------------|----------|
| demandStrength | 0.18 | — | 0.18 |
| trendStrength | 0.12 | — | 0.12 |
| contentPotential | 0.12 | cap_if_no_demand | 0.12 (capped) |
| shelfFit | 0.12 | +0.04 | 0.16 |
| ownProductFit | 0.12 | — | 0.12 |
| competitionGap | 0.10 | — | 0.10 |
| visualConsistency | 0.08 | +0.04 | 0.12 |
| dataQuality | 0.08 | — | 0.08 |
| executionFeasibility | 0.08 | — | 0.08 |

| factWeight | industry baseline | category override | resolved |
|-----------|-------------------|-------------------|----------|
| explicitPain | 1.0 | — | 1.0 |
| purchaseIntent | 1.0 | — | 1.0 |
| beforeAfterProof | — | +0.25 | 0.25 (added) |
| realPersonTryOn | — | +0.25 | 0.25 (added) |
| closeUpDetailProof | — | +0.20 | 0.20 (added) |
| contentEngagement | 0.4 | cap_0.4_without_comment_support | 0.4 (capped) |
| visualPromise | 0.35 | — (doNotOverweight) | 0.35 |

### 6.2 Reasoning Skills 可执行性

| Reasoning Skill | 可执行性 | 预计行为 |
|----------------|----------|----------|
| demand-analysis | ✅ 可立即执行 | 消费 242 条评论证据，输出 demandSignals + demandGapReport |
| trend-insight | ⚠️ 需修复或降级运行 | 修复后消费 speed_goods MoM/YoY；不修复则输出降级结果并标记 |
| visual-demand-probe | ✅ 可立即执行 | 消费 14 条内容证据，输出 visualPromises + visualDemandHypotheses |
| shelf-fit-analysis | ✅ 可立即执行 | 消费 46 条货架证据 + 15 条企业证据，输出 shelfFitSignals + enterpriseGap |

### 6.3 预期 Fallback 标记

运行 ResolvedParameterPack 解析后，以下 fallback 会自动触发：

```json
{
  "fallbackFlags": {
    "categoryStrategyFallback": false,
    "enterpriseStrategyMissing": true,
    "evidenceMappingFallback": false
  },
  "missingStrategyInputs": ["EnterpriseOpportunityStrategy"]
}
```

---

## 七、附录

### A. 原始数据文件引用

| 文件 | 路径 |
|------|------|
| EvidencePack | `evidence/evidence_pack.json` |
| analysis_strategy.md | `skills/shared/analysis_strategy.md` |
| parameter_pack.md | `skills/shared/parameter_pack.md` |
| category_profile.md | `skills/shared/category_profile.md` |
| enterprise_strategy.md | `skills/shared/enterprise_strategy.md` |
| resolved_parameter_pack.json | `skills/strategy/parameter-pack-management/templates/resolved_parameter_pack.json` |
| analysis_strategy_trace.json | `skills/strategy/parameter-pack-management/templates/analysis_strategy_trace.json` |
| demand_signals.json | `skills/reasoning/demand-analysis/templates/demand_signals.json` |
| trend_signals.json | `skills/reasoning/trend-insight/templates/trend_signals.json` |
| visual_hypotheses.json | `skills/reasoning/visual-demand-probe/templates/visual_hypotheses.json` |
| shelf_fit_report.json | `skills/reasoning/shelf-fit-analysis/templates/shelf_fit_report.json` |
| parameter-pack-management SKILL.md | `skills/strategy/parameter-pack-management/SKILL.md` |

### B. Evidence 维度覆盖热力图

```
                    demand  trend  content  shelf  ownProduct  visual  risk
commentEvidence      242      -       -       -       -          -      -
shelfEvidence         -       -       -      46       -          -      -
engagementEvidence    -       -      19       -       -          -      -
enterpriseEvidence    -       -       -       -      15          -      -
contentEvidence       -       -      14       -       -         14      -
riskEvidence          -       -       -       -       -          -      3
                    ─────────────────────────────────────────────────────
TOTAL                242      0      33      46      15         14      3
```

### C. Comment Evidence 需求信号分布（前 10 例）

| evidenceId | 信号类型 | 摘要 |
|-----------|---------|------|
| ev_00005 | 购买意图 | "我想去染这个后买！" |
| ev_00007 | 购买后投诉 | "千万别买…这个刘海特别厚…根本没这么薄这么自然" |
| ev_00008 | 关联购买 | "夹板有链接吗？" |
| ev_00009 | SKU 缺货 | "只有摩卡色和自然色呀？想要浅棕色" |
| ev_00010 | 使用痛点 | "自己本身就是齐刘海的话该怎么戴…弄到两边特别奇怪" |
| ev_00013 | 功能扩展需求 | "主播能不能出点能盖住后脑勺的那种" |
| ev_00014 | 色差投诉 | "你的浅棕我的浅棕好像不一样" |
| ev_00016 | SKU 缺货 | "浅棕色的链接怎么没有" |
| ev_00017 | 关联购买 | "我想要直板夹链接 宝" |
| ev_00021 | 补货催促 | "pp快补自然色" |

### D. 货架价格带分布

| 价格带 | 销售额 (元) | 占比 |
|--------|------------|------|
| 0 - 35 | 1,015,871.28 | 5.3% |
| 35 - 90 | 5,551,143.91 | 28.9% |
| 90 - 230 | 7,938,467.66 | 41.3% |
| 230 - 490 | 2,096,035.62 | 10.9% |
| 490 - 1140 | 1,700,809.98 | 8.9% |
| 1140+ | 319,513.07 | 1.7% |

### E. 企业自有商品 Performance 样例

| goodsId | visitors | realAmount | payPercent | refundPercent |
|---------|----------|------------|------------|---------------|
| 858945669535 | 1 | ¥167.00 | 100.0% | 0.0% |
| 1044643027951 | 22 | ¥151.45 | 9.09% | 36.63% |
| 947014795074 | 7 | ¥149.00 | 14.29% | 0.0% |
| 923352679353 | 12 | ¥143.00 | 8.33% | — |
| 1007497424887 | 8 | ¥142.20 | 12.5% | — |

---

**报告结束**

*本报告仅验证框架承接能力，未包含任何商业结论、机会评分、需求判定或推荐决策。*
