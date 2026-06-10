# 机会卡与动作卡分层评估体系技术评审报告

日期：2026-06-10  
对象：Content OS 多源洞察到业务简报链路  
评审目标：从最终业务效果出发，评估当前分层体系对「机会卡质量与多样性」以及「动作卡可执行与具体」的支撑程度。

> Canonical spec：L2 业务质量评估的正式口径已沉淀到
> `docs/specs/opportunity_l2_business_quality_eval_spec.md`。如果本文中的历史评审口径与该 spec 冲突，以 spec 为准。

## 1. 结论

当前体系已经解决了一部分「多机会平铺」和「工程字段泄露」的问题，但还没有真正完成从多源数据到高质量机会发现的闭环。

最核心的问题不是业务简报文案，而是中间层仍缺少两个关键能力：

1. 新增事实是否被下游真正消费的端到端评估。
2. 从归一事实和洞察中发现机会，而不是从旧机会卡反推机会。

因此，优化优先级建议为：

1. **P0：端到端新鲜度与评估闭环。**
2. **P1：事实归一 + 赛道驱动机会发现。**
3. **P2：动作卡事实绑定与可执行性评估。**

## 2. 分层评估体系与指标计算

> 基线引用：`skills/shared/eval/eval_layers.md`、`skills/shared/eval/metrics_schema.py`、`skills/shared/eval/scripts/build_run_eval_report.py`。
> 后文 P0 / P1 / P2 提到的「新增指标」全部映射到本节，以下表格给出来源、公式与阈值。

### 2.1 五层金字塔

| 层 | 关注点 | 红灯触发（典型） | 阻断范围 |
|---|---|---|---|
| L0 进程层 | 跑得通 + 必产物在场 + 各 skill qualityEval 全 pass | `artifactCoverageRate < 1.0` / `qualityEvalOverallPassRate < 1.0` | 后续所有评估 |
| L1 契约层 | schema / 引用反查 / 中性化 / fallback 一致性 | `neutralityBlacklistHits > 0` 等 | 发版与新行业接入 |
| L2 业务质量层 | 机会向量、假设命中、gate、lane、主题、brief | `duplicateOpportunityRate > 0.30` 等 | 单次产物可用性 |
| L3 跨次稳定性 | 与 golden baseline 的 diff | `duplicateRateDelta > +0.10` 等 | 行为漂移告警 |
| L4 跨任务长期 | 跨任务历史命中率 | 依赖 memory / 优化 2 闭环 | 长期策略调整 |

### 2.2 红绿灯精简：第一性指标 + 关键指标

下表是本评估体系的红绿灯口径。指标少而稳定，是「这次产出值不值得用」的最终判据。2.3 起为完整字典，仅用于诊断翻阅和后续扩展参考；红绿灯不从字典再追加任何项。

前置：L0 进程层与 L1 契约层视为 prerequisite，任意红灯直接终止评估，不进入下面三件套。

#### 2.2.1 第一性指标（North Star，3 项）

| 指标 | 定义 | 计算公式 | 阈值 |
|---|---|---|---|
| `opportunityTruthRate` | 机会经得起反证、`ownCoverage` 自洽、命中 active gate | `count(c ∈ visible : reverseEvidence(c) ≠ ∅ ∧ ownCoverageConsistent(c) ∧ gateAligned(c)) / max(|visible|, 1)` | `≥ 0.80` |
| `opportunityDiversityIndex` | 可见机会的 lane 签名独立度 | `|distinct laneSignature(c) for c ∈ visible| / max(|visible|, 1)` | `≥ 0.80` |
| `actionExecutableRate` | 动作三件齐：专属证据 ∧ 明确对象 ∧ 退出条件 | `count(a ∈ A : evidenceBundle(a) ≠ ∅ ∧ targetObject(a) ≠ ∅ ∧ exitCriteria(a) ≠ ∅) / max(|A|, 1)` | `≥ 0.70` |

任意一项红灯，整轮 `overallPass = false`。

#### 2.2.2 关键指标（Diagnostic，7 项）

NorthStar 红时按下表追因；不直接参与红绿灯判定，但发版会签前必看。

| 归属 | 关键指标 | 警戒值 | 字典位置 |
|---|---|---|---|
| OTR | `reverseEvidenceAttachedRate` | `< 0.50` | 2.5 `opportunityQuality` |
| OTR | `ownCoverageFalseOpportunityCount` | `> 0` | 2.5 `opportunityQuality` |
| ODI | `duplicateOpportunityRate` | `> 0.30` | 2.5 `opportunityQuality` |
| ODI | `legacyCardDerivedCandidateRate` | `> 0.50` | 2.8.2 发现层组 |
| AER | `actionSpecificEvidenceRate` | `< 0.80` | 2.8.3 动作卡组 |
| AER | `reusedRationaleRate` | `> 0.30` | 2.8.3 动作卡组 |
| 共用前置 | `staleArtifactCount` | `> 0` | 2.8.1 新鲜度组 |

`staleArtifactCount > 0` 意味着上游不新鲜，三件 NorthStar 数值不可采信，直接挂起本轮评估。

#### 2.2.3 仅观测指标（observability）

字典中除上述 3 + 7 + L0 / L1 prerequisite 之外的所有项一律降级为 observability：

- 写入 `run_eval_report.json`，不影响 `verdicts` 与 `overallPass`
- 用于趋势观察、根因下钻、未来 NorthStar 候选池
- 包括但不限于：`undifferentiatedVariantCount`、`scoreExplainabilityRate`、`seedHitRate / emergentRate / mixedRate`、`personaTfIdfCoverageRate`、`linkVariantOrthogonalityRate`、`hypothesisCoverage.*`、L3 / L4 全部指标

#### 2.2.4 与字典的对应关系

```text
L0 / L1                     prerequisite（红即终止）
NorthStar (3)               主红绿灯
Diagnostic (7)              发版会签前看
其他字典项                   observability，只看趋势
```

`metrics_schema.py` 不需要新增字段来承载 NorthStar：

- `opportunityTruthRate`：由 `opportunityQuality.reverseEvidenceAttachedRate / ownCoverageFalseOpportunityCount` 与 `gateRationality.activeGateAlignment` 现有字段聚合
- `opportunityDiversityIndex`：以 lane 签名维度替换 `1 - duplicateOpportunityRate`，build 阶段直接算出
- `actionExecutableRate`：来自 2.8.3 `actionExecutability.executableActionRate`

新增工作集中在 `build_run_eval_report.py`：增加 `_compute_north_stars()`，把上述三项写入 `report.northStar`，由 `verdicts` 单独裁决。

#### 2.2.5 与本期 P0 / P1 / P2 的对应关系

P0 / P1 / P2 不是平行的「机会 / 多样 / 动作」三件套，而是一条因果链：P0 决定 NorthStar 是否可信，P1 / P2 决定 NorthStar 各自的天花板。

```text
P0 端到端新鲜度        ──►  staleArtifactCount  ──►  prerequisite，不通过则 NorthStar 不出分
                                                      │
                            ┌─────────────────────────┼─────────────────────────┐
                            ▼                         ▼                         ▼
P1 事实归一 + 赛道驱动 ──►  ODI 主驱动            ──►  OTR 副驱动           ──►  AER 间接受益
P2 动作卡事实绑定      ──►  AER 主驱动            ──►  OTR 副驱动（ownCoverage 拆分）
```

主从关系矩阵：

| 优化 | 主推 NorthStar | 次推 NorthStar | 直接拉绿的 Diagnostic |
|---|---|---|---|
| P0 端到端新鲜度 | 三件 NorthStar 的 prerequisite | — | `staleArtifactCount` |
| P1 事实归一 + 赛道驱动 | `opportunityDiversityIndex` | `opportunityTruthRate`（reverseEvidence 来源扩面） | `duplicateOpportunityRate` / `legacyCardDerivedCandidateRate` / `reverseEvidenceAttachedRate` |
| P2 动作卡事实绑定 | `actionExecutableRate` | `opportunityTruthRate`（`ownCoverage` 与 `categoryCoverage` 拆分） | `actionSpecificEvidenceRate` / `reusedRationaleRate` / `ownCoverageFalseOpportunityCount` |

读法：

- `opportunityTruthRate` 没有专属优化项，它是 P1 + P2 的副产品。这反过来意味着——只做 P0 不会让 OTR 变绿，OTR 红是 P1 / P2 没动的强信号。
- `opportunityDiversityIndex` 与 `actionExecutableRate` 各自由一项主推，验收口径清晰，不会出现「做了优化但拿不准看哪个指标」。
- 三项 NorthStar 没有一项依赖 L4（跨任务长期），所以本期不引入 memory / experiment-feedback 闭环也能闭合验收。

由此自然给出落地顺序：

```text
P0 →（NorthStar 可信）→ P1（拉 ODI，顺带托 OTR）→ P2（拉 AER，顺带补 OTR）
```

如果跳过 P0 直接做 P1 / P2，就会出现「指标变化不可解释」——因为不知道 NorthStar 数值是来自上游新数据，还是仍然在消费旧产物。

### 2.3 字典：L0 进程层

| 指标 | 计算公式 | 数据源 | 阈值 |
|---|---|---|---|
| `chainExitCodeAllZero` | `all(exitCode_i == 0)` | 各 skill shell 退出码 | `== true` |
| `artifactCoverageRate` | `count(present(A_i)) / count(A_i)` | A 类产物清单 vs `artifact_root` | `≥ 1.0` |
| `qualityEvalOverallPassRate` | `count(qualityEval.overallPass == true) / count(产物)` | 各产物根字段 | `≥ 1.0` |
| `crossTenantInvariantsPass` | `all(I_1..I_7 pass)` | `cross-tenant-smoke/expected` | `== true` |

### 2.4 字典：L1 契约层

| 指标 | 计算公式 | 数据源 | 阈值 |
|---|---|---|---|
| `schemaConformanceRate` | round-trip 通过数 / 总 schema 数 | `shared/contracts` | `≥ 1.0` |
| `crossArtifactRefResolveRate` | 反查命中数 / 待反查引用总数 | `candidate.signalIds → reasoning.*` | `≥ 0.95` |
| `neutralityBlacklistHits` | 黑名单命中次数 | 不应出现品类/客户名/视觉 enum 的产物 | `== 0` |
| `fallbackFlagsConsistency` | `trace.fallbackFlags ≡ plan 摘要` | `analysis_strategy_trace` | `== true` |

### 2.5 字典：L2 业务质量层

`opportunityQuality`（机会卡多样性 + 真伪）：

| 指标 | 计算公式 | 阈值 |
|---|---|---|
| `visibleOpportunityCount` | `count(score ≥ 70 ∧ status == visible)` | observability |
| `validatedOpportunityCount` | `count(status == validated)` | `≥ 1` |
| `duplicateOpportunityRate` | `duplicateVariantCount / max(visible + candidate, 1)` | `≤ 0.30` |
| `duplicateByLaneOverlapRate` | 同 lane 集合的候选对数 / 候选总对数 | observability |
| `reverseEvidenceAttachedRate` | `count(reverseEvidenceRefs ≠ ∅) / visibleOpportunityCount` | `≥ 0.50` |
| `ownCoverageFalseOpportunityCount` | `count(ownCoverage 标签与 evidenceRefs 不一致)` | `== 0` |
| `undifferentiatedVariantCount` | `count(missingIndependentLanes ≠ ∅)` | warn @ `2` |

`briefQuality`（HTML 渲染层契约）：

| 指标 | 计算公式 | 阈值 |
|---|---|---|
| `actionCardCount` | `count(.action-card)` | `≥ 1` |
| `allActionsHaveStatus` | `count(action ∧ .status-pill) / actionCardCount` | `≥ 1.0` |
| `allActionsHaveExecBoundary` | `count(action ∧ 含"执行边界") / actionCardCount` | `≥ 1.0`（warn） |
| `allActionsHaveDataRequirements` | `count(action ∧ 含"需补数据") / actionCardCount` | `≥ 1.0`（warn） |
| `productCardCount` | `count(.product-card)` | `≥ 1` |

`gateRationality / laneGranularity / themeProvenance / hypothesisCoverage` 保持 `eval_layers.md` 现状，不重复。

### 2.6 字典：L3 跨次稳定性

| 指标 | 计算公式 | 阈值 |
|---|---|---|
| `duplicateRateDelta` | `rate_now − rate_baseline` | `≤ +0.10` |
| `validatedRateDelta` | `(validated/visible)_now − (validated/visible)_baseline` | `≥ −0.10` |
| `identityRetentionRate` | `identityKey` 跨 stage 存活数 / 起始数 | `≥ 0.95` |
| `artifactsDigestDiff` | `sha256(产物字段，剔除 timestamp)` 差异 | 仅允许可解释差异 |

### 2.7 字典：L4 跨任务长期

| 指标 | 计算公式 | 备注 |
|---|---|---|
| `hypothesisPriorAccuracy` | `priorConfidence=high ∧ validated` 数 / `priorConfidence=high` 总数 | 依赖 memory 闭环 |
| `noveltyToMemoryConversionRate` | `novelty → memory` 数 / `novelty` 总数 | 依赖 memory 闭环 |
| `memoryToNextHypothesisHitRate` | `memory → hypothesis → validated` 数 / `memory → hypothesis` 总数 | 依赖多任务历史 |

### 2.8 字典：本期新增指标（与 P0 / P1 / P2 配套）

为承接后文三项优化，需要在 `metrics_schema.py` 上扩出三组新指标，结构与已有 L0 / L1 / L2 字段对齐。

#### 2.8.1 新鲜度组（P0，新增「Lineage」子层）

定义产物时间序：`tProd(x) = max(generatedAt, mtime) of artifact x`，`Upstream(x)` 为 x 在 lineage 声明里依赖的上游产物集合。

| 指标 | 计算公式 | 阈值 |
|---|---|---|
| `staleArtifactCount` | `count(x ∈ Downstream : ∃ u ∈ Upstream(x), tProd(u) > tProd(x))` | `== 0`（red） |
| `freshnessPass` | `staleArtifactCount == 0 ∧ 关键产物全在场` | `== true` |
| `personaConsumedByLaneMatrix` | `1 if lane_evidence_matrix.lineage.refs 含 social_persona_segments.json 且 sha256 匹配 else 0` | `== 1` |
| `personaBackedAudienceLaneCount` | `count(lane ∈ audience-axis : lane.evidenceRefs ∩ persona.entries ≠ ∅)` | `≥ 1`（warn） |
| `personaBackedScenarioLaneCount` | 同上，`axis = scenario` | `≥ 1`（warn） |

依赖落点：`lane_evidence_matrix / opportunity_optimization_result / business_brief` 各产物根新增 `lineage.upstream[]`（path / sha256 / generatedAt）；`build_run_eval_report.py` 新增 `_collect_lineage(root)`。

#### 2.8.2 发现层组（P1，扩展 `L2.opportunityQuality` / `L2.laneGranularity`）

设 `C = lane_opportunity_candidates`，`C_legacy = { c ∈ C : c.origin == "lane_enriched_from_candidate_cards" }`。

| 指标 | 计算公式 | 阈值 |
|---|---|---|
| `laneDiscoveredCandidateCount` | `|C \ C_legacy|` | `≥ 0.5 · |C|`（warn） |
| `legacyCardDerivedCandidateRate` | `|C_legacy| / |C|` | `≤ 0.50` |
| `distinctLaneSignatureCount` | `count(unique sorted(c.laneTags) for c in visible)` | `≥ visibleOpportunityCount` |
| `scenarioDiversityCount` | `count(unique laneTag where axis = scenario in visible)` | `≥ 2`（warn） |
| `audienceDiversityCount` | `count(unique laneTag where axis = audience in visible)` | `≥ 2`（warn） |
| `personaTfIdfCoverageRate` | `|persona.tfIdfTerms ∩ ⋃ c.evidenceTerms| / |persona.tfIdfTerms|` | `≥ 0.40` |

依赖落点：`opportunity_vector_optimizer` 生成 candidate 时打 `origin` 与 `laneSignature`；persona TF-IDF 接入 `lane_evidence_matrix.personaEvidence`。

#### 2.8.3 动作卡组（P2，新增 `L2.actionExecutability` 子层）

设 `A = opportunity_action_plan.actions`；对每个 `a ∈ A`：

- `evidenceBundle(a) = a.evidenceRefs ∪ a.objectRefs`
- 全局 rationale 集合 `R = { a.rationaleHash : a ∈ A }`

| 指标 | 计算公式 | 阈值 |
|---|---|---|
| `actionSpecificEvidenceRate` | `count(a : evidenceBundle(a) 仅引用与 a.actionType 相关的事实类型) / |A|` | `≥ 0.80` |
| `actionObjectDifferentiationRate` | `count(a : a.targetObject ≠ default opportunity object) / |A|` | `≥ 0.50` |
| `reusedRationaleRate` | `(|A| − |distinct R|) / |A|` | `≤ 0.30` |
| `missingDataExplicitRate` | `count(a : a.missingData ≠ ∅) / count(a : 命中 needDataGate)` | `≥ 1.0`（warn） |
| `executableActionRate` | `count(a : evidenceBundle(a) ≠ ∅ ∧ a.targetObject ≠ ∅ ∧ a.exitCriteria ≠ ∅) / |A|` | `≥ 0.70` |
| `linkVariantOrthogonalityRate` | 在 link-fission action 内，变量两两正交对数 / 变量总对数 | `≥ 0.80` |

依赖落点：`build_opportunity_action_plan.py` 输出补 `evidenceRefs / targetObject / exitCriteria / rationaleHash / missingData` 五字段；`build_run_eval_report.py` 新增 `_collect_action_executability(root)`。

### 2.9 与现有 `metrics_schema.py` 的差异

```text
# 已有
L0ProcessMetrics
L1ContractMetrics
L2BusinessQualityMetrics:
  opportunityQuality / hypothesisCoverage / gateRationality
  laneGranularity / themeProvenance / briefQuality

# 本期需新增
LineageMetrics                              ← 2.7.1（位于 L1 与 L2 之间或并入 L0 子层）
L2BusinessQualityMetrics.discoveryQuality   ← 2.7.2 子层
L2BusinessQualityMetrics.actionExecutability ← 2.7.3 子层
```

阈值统一进 `L2_THRESHOLDS`（新增项），避免散落在 build 脚本里。

## 3. 当前链路现状

当前链路大致为：

```text
多源采集
→ EvidencePack / SocialPersonaSegments / ShelfCandidates
→ LaneEvidenceMatrix
→ LaneOpportunityCandidates
→ OpportunityVectorMatrix
→ OpportunityOptimizationResult
→ Score / ActionPlan
→ BusinessBrief
```

已有进展：

- XHS 用户画像事实已生成：
  - `sampleUserCount = 63`
  - `sampledHistoryNoteCount = 534`
  - `filteredMerchantCount = 30`
  - 已包含 TF-IDF 分布，如遮白发、发量焦虑、旅行拍照、通勤快速出门、怕厚重等。
- 赛道 taxonomy 已经成型：
  - 人群 4 类
  - 场景 5 类
  - 发性/问题 5 类
  - 工艺 4 类
  - 风格 4 类
- 当前机会质量报告已经能衡量降重：
  - 可见机会从 3 降到 1
  - 重复机会率从 `0.6667` 降到 `0`
  - 2 个机会被降级为 `duplicateVariants`
- 业务简报 HTML 已经默认只展示 70 分以上机会。

## 4. 主要差距

### 4.1 新增画像数据尚未真正进入最终链路

当前真实产物里，`social_persona_segments.json` 的生成时间晚于 `lane_evidence_matrix` 和 `opportunity_optimization_result`。这意味着：

- XHS 画像事实已经有了。
- 但当前机会卡和业务简报还不能证明它们消费了最新画像。
- 所以现在不能判断「画像增强后机会质量是否变好」。

这属于评估闭环问题。当前体系能评估最终机会有没有降重，但不能稳定判断每一层是否消费了最新上游事实。

### 4.2 机会仍主要来自旧机会卡反推

当前 `lane_opportunity_candidates` 的来源仍是：

```text
lane_enriched_from_candidate_cards
```

这说明它不是从赛道空间中主动发现机会，而是在已有机会卡基础上补 lane。

结果是三张机会的 lane 组合高度一致：

```text
发量焦虑/遮白发
× 抖音购买入口
× 发缝/脱发
× 轻薄无边/递针手织
× 自然无感/空气刘海
```

当前多样性主要靠后处理合并，而不是在发现阶段自然生成。

### 4.3 动作卡仍偏模板化

动作卡已经区分了标题、视觉、详情页、内容脚本、链接分流、新品/改品等类型，但每张卡仍大量复用同一组：

- 痛点
- 自有商品
- 竞品对象
- 我方承接现状
- 竞争空白

这说明动作卡「表达上不同」，但还没有做到「证据绑定不同」。

## 5. 最值得优化的 3 点

## P0：端到端新鲜度与评估闭环

### 问题

上游新数据接入后，下游可能仍消费旧产物。当前评估体系没有强制暴露这个问题。

### 优化方向

为每个关键产物增加 lineage / freshness 检查：

- `EvidencePack`
- `SocialPersonaSegments`
- `ShelfEvidenceCandidates`
- `LaneEvidenceMatrix`
- `OpportunityOptimizationResult`
- `BusinessBrief`

如果上游产物比下游新，质量报告应标记：

```text
staleDownstream = true
```

并提示业务简报不是基于最新事实生成。

### 新增指标

```text
personaConsumedByLaneMatrix
personaBackedAudienceLaneCount
personaBackedScenarioLaneCount
staleArtifactCount
freshnessPass
```

### 预期变化

- 能明确判断「画像接入后是否真的影响机会卡」。
- 避免只看到新数据文件，但最终报告仍是旧判断。
- 建立端到端验收口径。

## P1：事实归一 + 赛道驱动机会发现

### 问题

当前机会候选仍依赖旧 opportunity cards，导致机会多样性不足。

### 优化方向

新增两个中间层：

```text
normalized_fact_matrix.json
insight_findings.json
```

`normalized_fact_matrix` 负责统一沉淀：

- 用户画像事实
- 内容/评论事实
- 关键词趋势事实
- 竞品事实
- 自有商品事实
- 价格带事实
- 反向证据

`insight_findings` 负责归纳洞察：

- 需求集中
- 场景偏好
- 购买顾虑
- 货架空白
- 竞品参照
- 自有覆盖
- 差异化空间

然后由 `opportunity-vector-optimizer` 从下面的组合中生成机会：

```text
人群 × 场景 × 痛点/任务 × 趋势信号 × 关键词需求
× 视觉承诺 × 货架承接 × 竞争空白 × 我方覆盖
× 可验证动作 × 反向证据
```

### 新增指标

```text
laneDiscoveredCandidateCount
legacyCardDerivedCandidateRate
distinctLaneSignatureCount
scenarioDiversityCount
audienceDiversityCount
duplicateByLaneOverlapRate
personaTfIdfCoverageRate
```

### 预期变化

机会不再都集中在「高颅顶遮白发自然轻薄」一个大框里。

如果数据支持，可以拆出更清晰的候选，例如：

- 遮白发人群机会
- 发量焦虑人群机会
- 通勤快速出门机会
- 旅行拍照机会
- 评论区购买入口承接机会

如果数据不支持，也能明确标记为候选或缺证，而不是包装成正式机会。

## P2：动作卡事实绑定与可执行性评估

### 问题

动作卡目前偏模板化，缺少动作级事实绑定。

### 优化方向

为每张动作卡增加 `actionEvidenceBundle`。

不同动作只消费与自己相关的事实：

- 标题卡：标题词、搜索词、首图、点击、加购、成交。
- 视觉卡：真人前后、发缝网底近景、买家秀、镜头素材。
- 详情页卡：自有 9 图、竞品 9 图、评价、问答、证明顺序。
- 链接分流卡：SKU、标题变量、主图变量、价格变量、上架时间、归因指标。
- 新品/改品卡：样品、成本、价格带、退款、复购、竞品结构。

动作卡还需要区分对象：

- 低销售自有款：优化对象。
- 自有高销款：内部参照。
- 竞品标杆：外部参照。
- 不应所有动作默认同一组对象。

### 新增指标

```text
actionSpecificEvidenceRate
actionObjectDifferentiationRate
reusedRationaleRate
missingDataExplicitRate
executableActionRate
linkVariantOrthogonalityRate
```

### 预期变化

动作卡会从「建议做什么」升级为：

```text
基于哪些证据
对哪个对象
先做哪一步
缺什么数据
看什么指标
什么情况下暂停
```

可执行动作数量可能会减少，但动作质量会明显提升。

## 6. 优先级建议

### 第一优先级：P0

先确保最新画像、货架、关键词数据真的进入最终报告。

如果没有 P0，后续所有「质量提升」都无法可信评估。

### 第二优先级：P1

机会卡质量和多样性的根因在发现层，不在业务简报文案层。

需要从旧卡反推，升级为赛道空间发现。

### 第三优先级：P2

动作卡可执行性依赖前面的事实归一和机会发现。

等机会向量更稳定后，再做动作级事实绑定，收益更高。

## 7. 最终判断

当前系统已经有「降噪外壳」，但还缺「事实归一和洞察计算骨架」。

下一轮最应该验收的不是文案是否更顺，而是：

```text
新增画像、关键词、货架、自有、竞品事实
是否让机会候选更分散
是否降低重复机会
是否让动作依据更专属
是否让可执行动作更少但更具体
```
