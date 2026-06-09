# Content OS Opportunity Discovery Skills — 分层分析框架就绪检测报告

---

**检测日期**: 2026-05-30
**检测范围**: `/content_os/skills/`
**检测类型**: 协议和资产检查（不生成机会判断、机会卡、评分或推荐）
**目标**: 验证 skills 层是否已支持 EvidencePack 之后的分层策略消费框架

---

## 验收总评

| 结论 | 状态 |
|------|------|
| 总体判定 | ✅ **框架基本就绪** |
| 通过项 | 5 / 6 |
| 条件通过项 | 1 / 6（opportunity-score-gate 模板缺字段） |
| 阻断性缺口 | 0 |
| 建议补充缺口 | 5 |

---

## 一、Skill Count 检查

### 预期：24 个 SKILL.md
### 实际：24 个 ✅

| # | 层级 | Skill 名称 | 所在目录 |
|---|------|-----------|---------|
| 1 | core | content-category-aggregation | `core/content-category-aggregation/` |
| 2 | core | data-collection | `core/data-collection/` |
| 3 | core | shelf-market-intelligence | `core/shelf-market-intelligence/` |
| 4 | core | evidence-pack | `core/evidence-pack/` |
| 5 | core | insight-report | `core/insight-report/` |
| 6 | core | opportunity-card | `core/opportunity-card/` |
| 7 | core | opportunity-score-gate | `core/opportunity-score-gate/` |
| 8 | core | collection-visualization | `core/collection-visualization/` |
| 9 | reasoning | demand-analysis | `reasoning/demand-analysis/` |
| 10 | reasoning | trend-insight | `reasoning/trend-insight/` |
| 11 | reasoning | visual-demand-probe | `reasoning/visual-demand-probe/` |
| 12 | reasoning | shelf-fit-analysis | `reasoning/shelf-fit-analysis/` |
| 13 | reasoning | opportunity-translation | `reasoning/opportunity-translation/` |
| 14 | strategy | parameter-pack-management | `strategy/parameter-pack-management/` |
| 15 | strategy | strategy-auto-research | `strategy/strategy-auto-research/` |
| 16 | strategy | enterprise-strategy-calibration | `strategy/enterprise-strategy-calibration/` |
| 17 | strategy | enterprise-data-fusion | `strategy/enterprise-data-fusion/` |
| 18 | memory | experiment-feedback | `memory/experiment-feedback/` |
| 19 | memory | industry-memory | `memory/industry-memory/` |
| 20 | memory | training-dataset-builder | `memory/training-dataset-builder/` |
| 21 | sandbox | sandbox-event-stream | `sandbox/sandbox-event-stream/` |
| 22 | sandbox | opportunity-sandbox-generation | `sandbox/opportunity-sandbox-generation/` |
| 23 | sandbox | project-review-sandbox | `sandbox/project-review-sandbox/` |
| 24 | umbrella | industry-opportunity-brain | `industry-opportunity-brain/` |

**判定：✅ 通过**

---

## 二、共享策略协议检查

### 预期：5 个核心协议文件

| # | 协议文件 | 存在 | 行数 | 状态 |
|---|---------|------|------|------|
| 1 | `shared/analysis_strategy.md` | ✅ 存在 | 182 | ✅ |
| 2 | `shared/parameter_pack.md` | ✅ 存在 | 207 | ✅ |
| 3 | `shared/category_profile.md` | ✅ 存在 | 64 | ✅ |
| 4 | `shared/enterprise_strategy.md` | ✅ 存在 | 85 | ✅ |
| 5 | `shared/cross_industry_enterprise_onboarding.md` | ✅ 存在 | 109 | ✅ |

### 额外共享协议（非核心但有参考价值）

| 文件 | 内容 |
|------|------|
| `shared/evidence_taxonomy.md` | 证据分类体系 |
| `shared/opportunity_dimension.md` | 机会维度定义 |
| `shared/gate_policy.md` | Gate 策略定义 |
| `shared/scene_profile.md` | 场景 Profile |
| `shared/data_source_profile.md` | 数据源 Profile |
| `shared/observability.md` | 可观测性协议 |
| `shared/evaluation.md` | 评估协议 |
| `shared/schemas.md` | 数据结构定义 |
| `shared/hermes_integration.md` | Hermes 集成协议 |
| `shared/hermes_inrepo_promotion.md` | 仓库内提升协议 |
| `shared/sandbox_protocol.md` | Sandbox 协议 |
| `shared/training_sample_schema.md` | 训练样本 schema |
| `shared/memory_schema.md` | Memory schema |

**判定：✅ 通过** — 5 个核心协议全部存在且内容完整，另有 13 个辅助协议。合计 18 个 shared 文件。

---

## 三、parameter-pack-management 模板检查

### 预期：至少 resolved_parameter_pack.json + analysis_strategy_trace.json

| # | 模板文件 | 存在 | 状态 |
|---|---------|------|------|
| 1 | `templates/resolved_parameter_pack.json` | ✅ 存在 | ✅ |
| 2 | `templates/analysis_strategy_trace.json` | ✅ 存在 | ✅ |
| 3 | `templates/category_best_parameter_pack.json` | ✅ 存在（额外） | ✅ |

### resolved_parameter_pack.json 字段检查

| 字段 | 存在 | 类型 | 状态 |
|------|------|------|------|
| resolvedPackId | ✅ | string | ✅ |
| taskId | ✅ | string | ✅ |
| baseIndustryPackRef | ✅ | string | ✅ |
| categoryPackRef | ✅ | string | ✅ |
| enterpriseStrategyRef | ✅ | null\|string | ✅ |
| fallbackFlags | ✅ | object(3 bool) | ✅ |
| resolvedDimensionWeights | ✅ | object(10 dims) | ✅ |
| resolvedFactWeights | ✅ | object | ✅ |
| thresholds | ✅ | object | ✅ |
| activeGates | ✅ | array | ✅ |
| resolutionTrace | ✅ | array | ✅ |
| missingStrategyInputs | ✅ | array | ✅ |
| createdAt | ✅ | string | ✅ |

### analysis_strategy_trace.json 字段检查

| 字段 | 存在 | 类型 | 状态 |
|------|------|------|------|
| taskId | ✅ | string | ✅ |
| resolvedPackId | ✅ | string | ✅ |
| strategyRefs | ✅ | object | ✅ |
| fallbackFlags | ✅ | object(3 bool) | ✅ |
| appliedOverrides | ✅ | array | ✅ |
| activeGates | ✅ | array | ✅ |
| missingStrategyInputs | ✅ | array | ✅ |
| reasoningConsumers | ✅ | array(4 skills) | ✅ |
| downstreamConsumers | ✅ | array(2 skills) | ✅ |

**判定：✅ 通过**

---

## 四、四个 Reasoning Skills 是否声明消费 ResolvedParameterPack

### 4.1 demand-analysis ✅

| 检查项 | 声明内容 | 来源位置 |
|--------|----------|---------|
| Inputs 声明 | `ResolvedParameterPack` | SKILL.md line 33 |
| Overview 声明 | "consumes `ResolvedParameterPack.resolvedFactWeights` and `activeGates`" | SKILL.md line 20 |
| Consumed Strategy Fields | 5 factWeights + 2 gates | SKILL.md lines 47-55 |
| 不输出最终评分 | "it does not calculate final opportunity score" | SKILL.md line 21 |

**Consumed Fields 完整列表：**
```text
resolvedFactWeights.explicitPain
resolvedFactWeights.purchaseIntent
resolvedFactWeights.commentRepetition
resolvedFactWeights.transactionEvidence
resolvedFactWeights.reviewProof
activeGates.noDemandEvidence
activeGates.visualOnlyClaim
```

### 4.2 trend-insight ✅

| 检查项 | 声明内容 | 来源位置 |
|--------|----------|---------|
| Inputs 声明 | `ResolvedParameterPack` | SKILL.md line 33 |
| Overview 声明 | "consumes `ResolvedParameterPack.resolvedFactWeights` and category trend taxonomy" | SKILL.md line 20 |
| Consumed Strategy Fields | 1 dimWeight + 4 factWeights + 1 gate | SKILL.md lines 47-53 |
| 不输出最终评分 | "does not calculate final opportunity score" | SKILL.md line 21 |
| trendStrength 缺口自述 | Pitfalls 段落（line 70）描述了 evidence pack 常见 trendStrength 标记缺失的处理方案 | SKILL.md line 70 |

**Consumed Fields 完整列表：**
```text
resolvedDimensionWeights.trendStrength
resolvedFactWeights.contentHotspot
resolvedFactWeights.competitorPattern
resolvedFactWeights.priceBandMovement
resolvedFactWeights.lifecycleEvidence
activeGates.weakDataQuality
```

### 4.3 visual-demand-probe ✅

| 检查项 | 声明内容 | 来源位置 |
|--------|----------|---------|
| Inputs 声明 | `ResolvedParameterPack` | SKILL.md line 33 |
| Overview 声明 | "consumes `ResolvedParameterPack.resolvedFactWeights` and `activeGates.promiseProofGap`" | SKILL.md line 20 |
| Consumed Strategy Fields | 1 dimWeight + 5 factWeights + 2 gates | SKILL.md lines 47-56 |
| 不验证需求 | "It is a probe, not a demand validator" | SKILL.md line 18 |

**Consumed Fields 完整列表：**
```text
resolvedDimensionWeights.visualConsistency
resolvedFactWeights.visualPromise
resolvedFactWeights.beforeAfterProof
resolvedFactWeights.realPersonTryOn
resolvedFactWeights.closeUpDetailProof
resolvedFactWeights.proofAssetCapability
activeGates.visualOnlyClaim
activeGates.promiseProofGap
```

### 4.4 shelf-fit-analysis ✅

| 检查项 | 声明内容 | 来源位置 |
|--------|----------|---------|
| Inputs 声明 | `ResolvedParameterPack` | SKILL.md line 35 |
| Overview 声明 | "consumes `ResolvedParameterPack.resolvedFactWeights`, `activeGates`, and optional `EnterpriseOpportunityStrategy`" | SKILL.md line 22 |
| Consumed Strategy Fields | 2 dimWeights + 4 factWeights + 3 gates | SKILL.md lines 51-59 |
| 不推断需求 | "it does not infer demand strength" | SKILL.md line 22 |

**Consumed Fields 完整列表：**
```text
resolvedDimensionWeights.shelfFit
resolvedDimensionWeights.ownProductFit
resolvedFactWeights.ownProductCoverage
resolvedFactWeights.priceBandCapability
resolvedFactWeights.reviewProof
resolvedFactWeights.proofAssetCapability
activeGates.noShelfFit
activeGates.noEnterpriseFit
activeGates.promiseProofGap
```

### Reasoning 汇总

| Reasoning Skill | ResolvedParameterPack Inputs | Consumed Fields | 维度不交叉 | 状态 |
|----------------|---------------------------|-----------------|-----------|------|
| demand-analysis | ✅ FactWeights + Gates | 5 weights + 2 gates | ✅ 不输出评分 | ✅ |
| trend-insight | ✅ DimWeights + FactWeights + Gates | 1 dim + 4 weights + 1 gate | ✅ 不输出评分 | ✅ |
| visual-demand-probe | ✅ DimWeights + FactWeights + Gates | 1 dim + 5 weights + 2 gates | ✅ 不验证需求 | ✅ |
| shelf-fit-analysis | ✅ DimWeights + FactWeights + Gates | 2 dims + 4 weights + 3 gates | ✅ 不推断需求 | ✅ |

**判定：✅ 通过**

---

## 五、insight-report 是否只汇总 reasoning 产物

### 5.1 SKILL.md 声明检查

| 检查项 | 声明内容 | 来源位置 | 状态 |
|--------|----------|---------|------|
| 定位 | "converts normalized evidence and specialist reasoning outputs into a business-readable `InsightReport`" | line 18 | ✅ 汇总型 |
| 不做最终判断 | "does not create final opportunity cards, rankings, or gate decisions" | line 20-21 | ✅ |
| Consumption Boundary 显式声明 | 见下方引用 | lines 69-75 | ✅ |
| Inputs 声明 | EvidencePack + 4 种 reasoning outputs + CategoryProfile + ResolvedParameterPack | lines 37-47 | ✅ |
| 不绕过 reasoning | "不要绕过 demand-analysis 直接判断需求" | line 71 | ✅ |
| 不绕过 reasoning | "不要绕过 trend-insight 直接判断趋势" | line 72 | ✅ |
| 不绕过 reasoning | "不要绕过 visual-demand-probe 直接将视觉承诺当需求" | line 73 | ✅ |
| 不绕过 reasoning | "不要绕过 shelf-fit-analysis 直接判断企业承接" | line 74 | ✅ |

### 5.2 Consumption Boundary 原文引用

```text
insight-report 只汇总 specialist reasoning outputs。
不要绕过 demand-analysis 直接判断需求。
不要绕过 trend-insight 直接判断趋势。
不要绕过 visual-demand-probe 直接将视觉承诺当需求。
不要绕过 shelf-fit-analysis 直接判断企业承接。
```

### 5.3 Judgement Areas 声明

```text
demand:   真实需求和痛点
trend:    行业方向和生命周期
visual:   视觉承诺和需求假设
shelf:    商品和货架承接
enterprise: 企业承接和策略差异
risk:     证据缺口和阻断点
```

六大 Judgement Area 均与四个 reasoning skills + enterprise strategy 对齐，不存在额外独立判断维度。

### 5.4 模板检查

| 模板 | 文件 | 状态 |
|------|------|------|
| insight_report.md | `templates/insight_report.md` | ✅ 存在（17 行，含 Summary / Evidence-backed Insights / Hypotheses / Data Gaps / Human Review Points） |
| insight_eval.json | — | ⚠️ **SKILL.md 声明输出但模板文件不存在** |

**判定：✅ 通过**

Consumption Boundary 段落是框架承接的关键隔离机制，明确禁止绕过四个 reasoning skills。

---

## 六、opportunity-score-gate 是否消费 resolvedDimensionWeights 和 activeGates

### 6.1 SKILL.md 声明检查

| 检查项 | 声明内容 | 来源位置 | 状态 |
|--------|----------|---------|------|
| Inputs 声明 | `ResolvedParameterPack` | line 42 | ✅ |
| Overview 说明 | "scores opportunity cards and applies risk gates" | line 18 | ✅ |
| ResolvedParameterPack 来源 | line 29 | ✅ |
| Consumed Strategy Fields | 9 dimWeights + activeGates + thresholds | lines 57-68 | ✅ |
| Gate Rules | 7 种 gate 处理规则明确 | lines 96-103 | ✅ |
| Guardrail | "Use `ResolvedParameterPack`, not ad hoc weights" | line 107 | ✅ |
| Guardrail | "High numeric score cannot bypass an active blocking gate" | line 111 | ✅ |
| Guardrail | "Gate decisions are separate from numeric score" | line 109 | ✅ |

### 6.2 Consumed Strategy Fields 完整列表

```text
resolvedDimensionWeights.demandStrength
resolvedDimensionWeights.trendStrength
resolvedDimensionWeights.contentPotential
resolvedDimensionWeights.shelfFit
resolvedDimensionWeights.ownProductFit
resolvedDimensionWeights.competitionGap
resolvedDimensionWeights.visualConsistency
resolvedDimensionWeights.dataQuality
resolvedDimensionWeights.executionFeasibility
activeGates
thresholds
```

**注意**：SKILL.md Dimensions 段落定义了 10 个维度（含 `riskGate`），但 Consumed Strategy Fields 仅列出 9 个 dimensionWeights（不含 riskGate）。这是因为 riskGate 通过 `activeGates` 机制实现，不作为独立 numeric dimension。与 analysis_strategy.md 的设计一致。

### 6.3 输出模板检查 (score_gate_result.json)

| 字段/结构 | 存在 | 状态 |
|-----------|------|------|
| taskId | ✅ | ✅ |
| weightSource | ✅ | ✅ |
| scores[].opportunityId | ✅ | ✅ |
| scores[].dimensionScores (9 dims) | ✅ | ✅ |
| scores[].weightedScore | ✅ | ✅ |
| scores[].scoreReasons | ✅ | ✅ |
| gateDecisions[].opportunityId | ✅ | ✅ |
| gateDecisions[].decision | ✅ | ✅ |
| gateDecisions[].triggeredGates | ✅ | ✅ |
| gateDecisions[].blockingReasons | ✅ | ✅ |
| gateDecisions[].requiredEvidence | ✅ | ✅ |
| gateDecisions[].humanReviewRequired | ✅ | ✅ |
| rankedOpportunityCards | ✅ | ✅ |
| **resolvedPackId** | ❌ **缺失** | ⚠️ |
| **thresholds** | ❌ **缺失** | ⚠️ |
| **strategyTraceRef** | ❌ **缺失** | ⚠️ |

### 6.4 模板缺口详情

score_gate_result.json 模板存在以下字段缺失：

| 缺失字段 | 严重度 | 说明 |
|----------|--------|------|
| `resolvedPackId` | 中 | 无法从输出中直接回溯使用了哪个 ResolvedParameterPack；目前只能通过 `weightSource`（string）间接引用 |
| `thresholds` | 中 | SKILL.md 明确声明消费 `thresholds`，但模板中未体现阈值字段，gate 决策无法显式追溯阈值来源 |
| `strategyTraceRef` | 低 | 建议添加对 AnalysisStrategyTrace 的引用，形成 score → strategy → evidence 完整链路 |
| `fallbackFlags` | 低 | 建议从 ResolvedParameterPack 传递 fallback 标记，使评分可感知策略降级 |

**判定：⚠️ 条件性通过**

SKILL.md 协议层完整声明了 resolvedDimensionWeights + activeGates + thresholds 的消费，但输出模板（score_gate_result.json）存在 2 个中等缺失字段（resolvedPackId、thresholds）。这不影响框架承接的可执行性（运行时可补充），但影响输出可追溯性。

---

## 七、缺口清单

### 🟡 建议补充项

| 缺口编号 | 涉及位置 | 缺口描述 | 严重度 | 修复方案 |
|----------|---------|---------|--------|---------|
| **FG-1** | opportunity-score-gate score_gate_result.json | 缺少 `resolvedPackId` 字段，无法回溯使用了哪个 ResolvedParameterPack | 中 | 在模板根级添加 `"resolvedPackId": ""` |
| **FG-2** | opportunity-score-gate score_gate_result.json | 缺少 `thresholds` 字段，SKILL.md 声明消费但模板无对应结构 | 中 | 在模板中添加 `"appliedThresholds": {}` |
| **FG-3** | insight-report | SKILL.md Outputs 声明 `insight_eval.json`，但模板文件不存在 | 中 | 创建 `templates/insight_eval.json` 或从 Outputs 中移除 |
| **FG-4** | insight-report insight_report.md | 模板过于简化（17 行），缺少 strategyRef / fallbackFlags / activeGates 追溯 | 低 | 建议增加 strategyRef 和 gate 摘要段落 |
| **FG-5** | opportunity-score-gate score_gate_result.json | 缺少 `fallbackFlags` 传递，评分无法感知策略降级状态 | 低 | 添加 `"fallbackFlags": {}` 字段 |

### 🟢 无缺口项

| 检查维度 | 状态 |
|---------|------|
| Skill count = 24 | ✅ |
| 5 个共享策略协议全部存在 | ✅ |
| parameter-pack-management 2 个模板完整 | ✅ |
| 4 个 reasoning skills 声明消费 ResolvedParameterPack | ✅ |
| 4 个 reasoning skills 维度不交叉 | ✅ |
| 4 个 reasoning skills 不输出最终评分 | ✅ |
| insight-report 只汇总 reasoning 产物 | ✅ |
| insight-report Consumption Boundary 完整 | ✅ |
| opportunity-score-gate SKILL.md 消费 resolvedDimensionWeights + activeGates | ✅ |
| opportunity-score-gate Guardrail 禁止绕过 ResolvedParameterPack | ✅ |
| cross_industry_enterprise_onboarding Stable Chain 完整 | ✅ |

---

## 八、Stable Chain 端到端验证

基于 `cross_industry_enterprise_onboarding.md` 定义的 Stable Chain：

```text
evidence-pack
→ demand-analysis
→ trend-insight
→ visual-demand-probe
→ shelf-fit-analysis
→ insight-report
→ opportunity-translation
→ opportunity-card
→ opportunity-score-gate
```

| 链环节 | SKILL.md | Inputs 引用上游 | Outputs 可被下游消费 | ResolvedParameterPack |
|--------|---------|----------------|-------------------|---------------------|
| evidence-pack | ✅ | raw data | EvidencePack | — |
| demand-analysis | ✅ | EvidencePack ✅ | demand_signals.json ✅ | ✅ 消费 |
| trend-insight | ✅ | EvidencePack ✅ | trend_signals.json ✅ | ✅ 消费 |
| visual-demand-probe | ✅ | EvidencePack ✅ | visual_hypotheses.json ✅ | ✅ 消费 |
| shelf-fit-analysis | ✅ | EvidencePack + optional reasoning ✅ | shelf_fit_report.json ✅ | ✅ 消费 |
| insight-report | ✅ | 4 reasoning outputs ✅ | insight_report.md ✅ | ✅ 引用 |
| opportunity-translation | ✅ | InsightReport + optional reasoning ✅ | opportunity_directions.json ✅ | ❌ 未声明 |
| opportunity-card | ✅ | (需进一步检查) | OpportunityCard ✅ | — |
| opportunity-score-gate | ✅ | OpportunityCard + reasoning ✅ | score_gate_result.json ✅ | ✅ 消费 |

### opportunity-translation 策略消费状态

| 检查项 | 状态 |
|--------|------|
| SKILL.md Inputs 是否含 ResolvedParameterPack | ❌ 未声明 |
| SKILL.md Inputs 含 InsightReport | ✅ |
| SKILL.md Inputs 含 optional reasoning signals | ✅ DemandSignal, TrendSignal, VisualHypothesis, ShelfFit |
| SKILL.md Inputs 含 EnterpriseStrategy | ✅ (optional) |
| 是否有 Consumed Strategy Fields 段落 | ❌ 无 |

**分析**：opportunity-translation 定位在 insight-report 之后、opportunity-card 之前，其输入已经由 insight-report 聚合了 ResolvedParameterPack 的策略影响。它作为"翻译层"不直接消费策略参数在架构上是合理的，但如果需要在 action 层面显式追溯策略来源，建议添加。

**判定：非阻断性，建议性缺口**

---

## 九、Reasoning Output 模板 Strategy 追溯一致性

| 模板 | strategyRef | appliedFactWeights | activeGates | 状态 |
|------|-------------|-------------------|-------------|------|
| demand_signals.json | ✅ | ✅ | ✅ | ✅ |
| trend_signals.json | ✅ | ✅ | ✅ | ✅ |
| visual_hypotheses.json | ✅ | ✅ | ✅ | ✅ |
| shelf_fit_report.json | ✅ | ✅ | ✅ | ✅ |
| score_gate_result.json | ⚠️ weightSource(间接) | ❌ 无 | ✅ triggeredGates(间接) | ⚠️ |

四个 reasoning 模板的策略追溯结构完全一致，score_gate_result.json 通过 `weightSource` 和 `triggeredGates` 间接追溯。

---

## 十、综合评估矩阵

```
                     协议定义  模板结构  Inputs 声明  Fields 声明  隔离 Guardrail
                     ────────  ────────  ──────────  ───────────  ──────────────
analysis_strategy    ✅ 182行    ✅ 完整      —           —             —
parameter_pack       ✅ 207行    ✅ 完整      —           —             —
category_profile     ✅ 64行     ✅ 完整      —           —             —
enterprise_strategy  ✅ 85行     ✅ 完整      —           —             —
onboarding           ✅ 109行    —            —           —             —
param-pack-mgmt      ✅ 78行     ✅ 3模板     ✅           ✅             —
demand-analysis      ✅ 82行     ✅ 1模板     ✅           ✅             ✅
trend-insight        ✅ 86行     ✅ 1模板     ✅           ✅             ✅
visual-demand-probe  ✅ 83行     ✅ 1模板     ✅           ✅             ✅
shelf-fit-analysis   ✅ 86行     ✅ 1模板     ✅           ✅             ✅
insight-report       ✅ 92行     ⚠️ 简模      ✅           —             ✅
opportunity-score    ✅ 118行    ⚠️ 缺字段    ✅           ✅             ✅
opportunity-trans    ✅ 64行     —            —           —             —
```

---

## 十一、结论

**框架策略承接能力：就绪（5 处建议性补充）**

| 检查项 | 结果 |
|--------|------|
| 1. Skill count = 24 | ✅ 通过 |
| 2. 5 个共享策略协议 | ✅ 全部存在 |
| 3. parameter-pack-management 模板 | ✅ resolved_parameter_pack + analysis_strategy_trace 完整 |
| 4. 4 个 reasoning skills 消费 ResolvedParameterPack | ✅ 全部声明 |
| 5. insight-report 只汇总 reasoning 产物 | ✅ Consumption Boundary 明确禁止绕过 |
| 6. opportunity-score-gate 消费 resolvedDimensionWeights + activeGates | ⚠️ SKILL.md 完整声明，模板缺 resolvedPackId + thresholds |

**框架已经具备完整的 EvidencePack → Strategy Resolution → Reasoning → Insight → Score 分层消费链路。主要改进空间集中在 score_gate_result.json 模板的可追溯性字段补全和 insight_eval.json 模板的创建。**

---

**报告结束**

*本报告仅验证协议和资产结构，未包含任何商业结论、机会判断或评分。*
