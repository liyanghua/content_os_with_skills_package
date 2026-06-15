# P2 动作卡计算、评估与报告设计规范

日期：2026-06-10  
状态：P2 技术设计规范  
适用范围：Content OS 从机会卡到动作卡、执行蓝图、行动计划和业务简报的动作计算与质量评估链路。

## 1. 背景与目标

`docs/specs/unified_evidence_model_p1_design.md` 定义了机会卡的完整发现路径：多源数据先进入 Unified Evidence Model，再经过事实矩阵、洞察发现、赛道候选、机会向量和 score gate，形成有效机会。

P2 解决另一个问题：一个有效机会如何带出多个动作，动作卡如何独立计算、评估和展示。

当前业务简报中动作卡的主要问题是：

1. 动作依据容易复用机会卡框架，导致多张行动卡看起来一样。
2. 动作对象不够具体，经常同一组自有商品和竞品被所有动作卡复用。
3. 动作是否可执行缺少独立评估，`ready` 更多是结构状态，不代表业务上可直接推进。
4. 缺少动作级证据束，无法判断“为什么是这个动作，而不是另一个动作”。
5. 一些基础补数任务被包装成机会动作卡，放大了业务噪音。

P2 的目标是把动作卡从“机会表达的附属段落”升级为“可计算、可评估、可验证的动作对象”。

核心原则：

```text
机会卡内生动作意图，不内生成熟动作卡。
动作卡必须经过 action-specific evidence bundle、对象、数据、边界和验证指标的独立评估。
```

## 2. 分层定位

P2 仍遵守五层架构：

```text
多源数据层
→ 事实归一层
→ 可计算层
→ 洞察和推理层
→ 业务表达层
```

动作相关对象在五层中的位置如下：

| 层 | 动作相关职责 | 典型产物 |
|---|---|---|
| 事实归一层 | 提供动作可用事实、对象、指标、素材、缺口 | `EvidencePack 2.0` |
| 可计算层 | 计算动作候选、动作证据束、对象匹配、readiness seed | `action_candidate_matrix.json` |
| 洞察和推理层 | 判断动作 readiness、阻断原因、验证路径、是否进入简报 | `action_quality_report.json/md`、`execution_blueprint.json` |
| 业务表达层 | 展示 action-ready / proof-ready 动作卡 | `business_brief.html/md` |

边界：

- `business_brief` 不计算动作，只渲染动作评估结果。
- `opportunity-action-plan` 保持 thin handoff，不重新读事实，不重判动作质量。
- 动作评估层负责把机会意图、事实证据和执行对象合成为动作候选与质量结论。

## 3. 机会卡、动作意图和动作卡的关系

机会卡回答：

```text
这个机会是什么？
为什么值得看？
它来自哪些人群、场景、痛点、趋势、货架和反向证据？
```

动作意图回答：

```text
这个机会可能通过哪些动作验证或承接？
为什么这些动作与机会有关？
这些动作大概要哪些证据和对象？
```

本文中 `actionIntent` 与 `verifiableActionCandidate` 表达同一层对象：它是机会内生的动作可能性，不是已经可展示的完整动作卡。

动作卡回答：

```text
具体对哪个对象做什么？
行动依据是什么？
还缺什么数据或素材？
可先做到哪一步？
用什么指标验证？
什么情况下停止或降级？
```

标准关系：

```text
validated opportunity
→ verifiableActionCandidates[]
→ actionCandidates[]
→ actionEvidenceBundle
→ action readiness
→ business brief action cards
```

一个机会可以带多个动作意图，但只有通过动作评估的候选才能成为业务简报中的动作卡。

## 4. verifiableActionCandidates

`verifiableActionCandidates[]` 是机会内生的动作意图，不是完整动作卡。

它可以写入 `OpportunityVectorMatrix` 或 `OpportunityOptimizationResult`，由 P1 的机会向量和优化结果生成。

最小字段：

```text
actionType
reasonFromOpportunity
targetObjectHint
requiredEvidenceRoles
expectedBusinessEffect
readinessSeed
```

字段含义：

| 字段 | 含义 |
|---|---|
| `actionType` | 动作类型，如 title、main_image、detail_page、content_script、link_fission、new_product、modify_product |
| `reasonFromOpportunity` | 为什么这个动作与机会相关，只能来自机会向量中的痛点、缺口、承接方向或反向证据 |
| `targetObjectHint` | 可能的动作对象类型，如低销自有款、自有高销款、竞品标杆、素材缺口、SKU 组 |
| `requiredEvidenceRoles` | 该动作需要哪些证据角色，例如 visualProof、ownCoverage、competitorBenchmark、metricEvidence |
| `expectedBusinessEffect` | 预期解决的问题，如提升点击、补证明、降低购买顾虑、验证链接承接 |
| `readinessSeed` | 初始状态，只能是初筛，不代表最终动作卡 readiness |

`readinessSeed` 允许值：

```text
likely_ready
needs_proof
needs_data
blocked_by_missing_object
blocked_by_low_score
```

## 5. actionCandidates

`actionCandidates[]` 是动作评估层生成的动作候选。

推荐产物：

```text
opportunity/action_candidate_matrix.json
```

最小字段：

```text
actionId
opportunityId
actionType
sourceActionIntentRef
targetObjects[]
benchmarkObjects[]
actionEvidenceBundle
dataRequirements[]
analysisNeeded[]
executionBoundary
validationMetric
exitCriteria
readiness
hiddenReason optional
```

`readiness` 允许值：

```text
action_ready   可直接推进，证据、对象、边界、验证指标齐备
proof_ready    可先推进补证明或小样本验证，但不能放大
data_needed    需要先补关键数据、素材或对象拆解
blocked        当前不能形成动作卡
```

业务简报默认只展示：

```text
action_ready
proof_ready
```

`data_needed` 和 `blocked` 默认进入：

```text
待补材料
基础诊断任务
素材修复任务
```

不得包装成机会行动卡。

## 6. actionEvidenceBundle

每张动作卡必须有自己的 `actionEvidenceBundle`。

它不是机会证据链的复制，而是 action-specific 证据集合。

最小结构：

```text
opportunityEvidenceRefs
actionSpecificEvidenceRefs
targetObjectRefs
benchmarkObjectRefs
reverseEvidenceRefs
missingProofTasks
```

字段边界：

| 字段 | 作用 |
|---|---|
| `opportunityEvidenceRefs` | 解释动作来自哪个机会，只能作为背景 |
| `actionSpecificEvidenceRefs` | 证明为什么做这个动作，是动作卡最核心证据 |
| `targetObjectRefs` | 要被修改、测试、补证或投放的对象 |
| `benchmarkObjectRefs` | 对照对象，如自有高销款、竞品标杆、优质内容样本 |
| `reverseEvidenceRefs` | 说明风险、阻断、弱项或为什么不能放大 |
| `missingProofTasks` | 缺什么数据、素材、拆解或实验才能提升 readiness |

质量要求：

- `actionSpecificEvidenceRefs` 不能为空，否则不能是 `action_ready`。
- `targetObjectRefs` 不能为空，否则不能是业务简报动作卡。
- `opportunityEvidenceRefs` 不能替代 `actionSpecificEvidenceRefs`。
- 所有 refs 必须可追溯到 EvidencePack、normalized facts、insight findings、vector matrix、score gate 或 blueprint。

## 7. 动作类型与证据要求

### 7.1 标题与首屏表达

动作类型：

```text
title_optimizer
first_screen_expression
```

需要证据：

- 关键词或搜索词趋势。
- 用户痛点或购买顾虑。
- 当前自有商品标题/首屏信息。
- 竞品标题、价格、卖点、成交或榜单参照。
- 点击、加购、成交、搜索访客等指标。

不得只用“机会主题”作为行动依据。

### 7.2 主图与视觉证明

动作类型：

```text
main_image_spec
visual_proof_material
```

需要证据：

- 真人试戴前后对比。
- 发缝、网底、边缘、厚薄、透气孔近景。
- 发色过渡、自然度、佩戴稳定性。
- 买家秀、评价、评论里的视觉顾虑。
- 自有主图和竞品主图对比。

缺素材时只能是 `proof_ready` 或 `data_needed`。

### 7.3 详情页证明顺序

动作类型：

```text
detail_page_builder
```

需要证据：

- 自有详情页 9 图或 9 模块拆解。
- 竞品详情页 9 图或 9 模块拆解。
- 用户购买顾虑排序。
- 证明顺序：痛点、场景、效果、材料、工艺、佩戴、色号、评价、保障。
- 对照指标：停留、点击、咨询、加购、成交、退款。

如果没有自有和竞品详情页拆解，不能标为 `action_ready`。

### 7.4 内容种草脚本

动作类型：

```text
content_script
video_storyboard
```

需要证据：

- 用户原话、评论场景、负向表达。
- 内容素材、镜头证据、达人/作者内容样本。
- 开场钩子、证明镜头、购买入口或 CTA 证据。
- 渠道和内容形态，如 XHS 图文、XHS 视频、DY 短视频。

默认只能先输出脚本框架。正式脚本需要素材和镜头证据。

### 7.5 链接裂变测试

动作类型：

```text
link_fission
```

需要证据：

- SKU / 货号 / 商品链接对象。
- 标题变量、主图变量、价格变量。
- 对应的人群、场景、卖点或关键词依据。
- 上架时间、点击、加购、成交、退款。
- 分组规则和退出条件。

展示格式采用：

```text
裂变依据：高颅顶
做法：标题或链接名突出高颅顶，绑定对应主图和 SKU 组
验证：看点击、加购、成交、退款差异
```

不展示“变量值”这种工程口径。

### 7.6 新品/改品验证

动作类型：

```text
new_product_validation
modify_product
```

需要证据：

- 样品或可改 SKU。
- 成本、价格带、竞品结构。
- 评价、退款、复购、客服咨询。
- 目标人群、目标场景和关键顾虑。
- 小样本验证计划和退出条件。

缺样品、SKU 或竞品结构拆解时，只能输出验证假设和补数清单。

## 8. 独立补数任务与机会动作卡

未绑定机会的动作不得进入业务简报动作卡。

允许单独存在的任务类型：

```text
基础补数任务
素材修复任务
货架诊断任务
接口采集任务
详情页拆解任务
竞品对照任务
```

这些任务进入：

```text
待补材料
基础诊断任务
工程/分析待办
```

它们不能计入：

```text
actionReadyOpportunityRate
actionSpecificityRate
visibleActionCardCount
```

如果一个动作没有 `opportunityId`，但被业务简报渲染为机会行动卡，计入：

```text
standaloneActionLeakageCount
```

## 9. 动作评估指标

### 9.1 First-principle Metric

#### `actionReadyOpportunityRate`

定义：有效机会中，至少有一张 `action_ready` 或 `proof_ready` 动作卡的机会占比。

公式：

```text
actionReadyOpportunityRate =
count(distinct opportunityIdentityKey of valid opportunities
      where ∃ rendered action card with readiness ∈ {action_ready, proof_ready})
/
validDistinctOpportunityCount
```

> 分母与 L2 spec §2.2 `validDistinctOpportunityCount` 同源，按 `opportunityIdentityKey` 去重；duplicateVariant 不计分母也不计分子。canonical 定义以 L2 spec 为准，本节为对齐复述。

判定：

```text
0        = 红灯
0.5~0.7  = 黄灯
>= 0.7   = 绿灯
```

### 9.2 Key Diagnostics

> 分级说明：本节 5 项均为 P2 报告的关键诊断，写入 `action_quality_report`；在 L2 评估中按 `opportunity_l2_business_quality_eval_spec.md` §2.3 引用，`actionReadyOpportunityRate / actionSpecificityRate` 失分时由本节提供根因。`actionSpecificityRate` 的 canonical 公式以本节为准（`actionSpecificEvidenceRefs ≠ ∅`，不能用 `actionEvidenceBundle` 容器整体存在替代）。

#### `actionSpecificityRate`

定义：可见动作卡中，拥有 action-specific evidence bundle 的比例。

公式：

```text
actionSpecificityRate =
count(visible action cards with non-empty actionSpecificEvidenceRefs)
/
count(visible action cards)
```

#### `targetObjectSpecificityRate`

定义：可见动作卡中，明确指向自有商品、竞品参照、素材对象或 SKU 组的比例。

公式：

```text
targetObjectSpecificityRate =
count(visible action cards with targetObjects[])
/
count(visible action cards)
```

#### `validationMetricCoverageRate`

定义：可见动作卡中，拥有验证指标和退出条件的比例。

公式：

```text
validationMetricCoverageRate =
count(visible action cards with validationMetric and exitCriteria)
/
count(visible action cards)
```

#### `missingDataExplicitRate`

定义：需要补数据的动作中，明确写出补数清单的比例。

公式：

```text
missingDataExplicitRate =
count(actions where readiness in {proof_ready, data_needed, blocked} and dataRequirements[] non-empty)
/
count(actions where readiness in {proof_ready, data_needed, blocked})
```

#### `reusedRationaleRate`

定义：多张动作卡复用同一段行动依据的比例。

公式：

```text
reusedRationaleRate =
(visibleActionCardCount - distinct(actionRationaleHash))
/
visibleActionCardCount
```

#### `standaloneActionLeakageCount`

定义：没有绑定有效机会，却被展示为机会行动卡的数量。

公式：

```text
standaloneActionLeakageCount =
count(rendered action cards where opportunityId is null or not in valid opportunities)
```

## 10. 动作质量报告

推荐产物：

```text
opportunity/action_quality_report.json
opportunity/action_quality_report.md
```

报告默认结构：

```text
1. 总览
   - validOpportunityCount
   - visibleActionCardCount
   - actionReadyOpportunityRate
   - actionSpecificityRate

2. 机会到动作链路
   - opportunityId
   - opportunityTheme
   - verifiableActionCandidates[]
   - actionCandidates[]
   - renderedActionCards[]

3. 动作 readiness 分布
   - action_ready
   - proof_ready
   - data_needed
   - blocked

4. 关键问题
   - reused rationale
   - missing target objects
   - missing validation metric
   - missing action-specific evidence
   - standalone leakage

5. 待补材料和基础诊断任务
```

报告原则：

- 报告可以展示工程字段，用于开发和评估。
- 业务简报不展示工程字段。
- 报告只评价动作质量，不修改动作、评分、机会分组或 gate 结论。

## 11. 与现有 skill 的关系

### 11.1 opportunity-vector-optimizer

职责：

- 生成机会向量。
- 生成 `verifiableActionCandidates[]`。
- 不生成完整动作卡。

### 11.2 opportunity-score-gate

职责：

- 提供机会优先级、score band、gate decision 和 recommended path。
- 不计算动作卡质量。

### 11.3 opportunity-execution-blueprint

职责：

- 把可执行或待验证的动作候选转成 pointer-only scenario。
- 保留 sourceTrace、materialGaps 和 render-map enum。
- 不写自然语言脚本，不重新打分。

P2 后，blueprint 应优先消费 action candidate 或 action readiness 信息，而不是直接从机会卡模板推导所有执行场景。

### 11.4 opportunity-action-plan

职责保持不变：

- 只生成 `executionHandoffs[]`。
- 不读取 EvidencePack。
- 不重新计算 `actionEvidenceBundle`。
- 不改变 score、gate、ranking、readiness。

### 11.5 business_brief

职责：

- 只渲染 `action_ready` 和 `proof_ready` 动作卡。
- 将 `data_needed / blocked` 放入待补材料或基础诊断任务。
- 不把基础补数任务包装成机会行动卡。
- 不根据 HTML 文案反推动作质量。

## 12. P2 开发动作

### P2-A：规范和 schema 对齐

- 新增本规范作为 P2 canonical design。
- 在 `skills/shared/schemas.md` 中补充 `ActionCandidateMatrix` 和 `ActionQualityReport` 说明。
- 在 L2 评估规范中明确 `actionReadyOpportunityRate` 和 `actionSpecificityRate` 的动作级来源。

验收：

```text
rg -n "actionIntent|verifiableActionCandidates|actionEvidenceBundle|actionReadyOpportunityRate|actionSpecificityRate|standaloneActionLeakageCount" docs skills
```

### P2-B：动作意图生成

- 在机会向量或优化结果中生成 `verifiableActionCandidates[]`。
- 每个动作意图必须绑定机会维度来源和 required evidence roles。
- 动作意图不能直接进入业务简报。

验收：

```text
每个 validated opportunity 至少有 1 个 verifiableActionCandidate
每个 action intent 有 actionType 和 reasonFromOpportunity
```

### P2-C：动作候选矩阵

- 新增 `action_candidate_matrix.json`。
- 绑定 target objects、benchmark objects、action-specific evidence、missing proof。
- 输出 readiness。

验收：

```text
action_ready 动作必须有 actionSpecificEvidenceRefs、targetObjects、validationMetric AND exitCriteria
proof_ready 动作必须有 missingProofTasks 或 dataRequirements、可先推进的小样本验证边界、且禁止用于全量放大
data_needed / blocked 不进入业务简报动作卡
```

### P2-D：动作质量报告

- 新增 `action_quality_report.json/md`。
- 输出 action readiness 分布、关键指标、问题清单和待补材料。
- 供 L2 评估消费。

验收：

```text
actionReadyOpportunityRate 可计算
actionSpecificityRate 可计算
reusedRationaleRate 可计算
standaloneActionLeakageCount 可计算
```

### P2-E：业务简报渲染对齐

- `business_brief` 只消费动作评估结果。
- 可见动作卡必须展示 action-specific 行动依据。
- 待补材料和基础诊断任务从动作卡正文中拆出。

验收：

```text
可见动作卡不复用同一段行动依据
没有 opportunityId 的任务不出现在机会行动卡区
链接裂变卡展示裂变依据、做法、验证指标
详情页卡缺 9 图拆解时不标为 action_ready
```

## 13. 测试场景

### 场景 1：一个机会多个动作

输入：一个 validated opportunity，含标题、主图、详情页、链接裂变四个 action intents。

期望：

- 四个 action candidates 都生成。
- 只有证据齐备的动作是 `action_ready`。
- 缺详情页 9 图拆解的详情页动作不是 `action_ready`。

### 场景 2：复用行动依据

输入：两张动作卡使用同一段“解决高颅顶遮白发痛点”的行动依据。

期望：

- `reusedRationaleRate > 0`。
- `actionSpecificityRate` 下降。
- 报告标记 rationale 复用。

### 场景 3：链接裂变证据不足

输入：链接裂变 action intent 只有“高颅顶”关键词，没有 SKU、链接、主图或验证指标。

期望：

- readiness 为 `data_needed` 或 `blocked`。
- 不进入业务简报动作卡。
- 进入待补材料。

### 场景 4：独立补数任务

输入：一个“补退款/评价/客服咨询数据”的任务，没有绑定 opportunityId。

期望：

- 进入基础诊断任务。
- 不计入 visible action card。
- `standaloneActionLeakageCount = 0`。

### 场景 5：业务简报回归

输入：P2 后业务简报。

期望：

- 动作卡数量可以减少。
- 每张可见动作卡有不同的 action-specific 行动依据。
- `actionReadyOpportunityRate` 和 `actionSpecificityRate` 可从动作质量报告计算。

## 14. 非目标

P2 不做：

- 不重新生成机会。
- 不改变 opportunity score、gate、ranking。
- 不替代执行技能生成最终标题、主图、详情页、脚本或链接。
- 不把 data-needed 任务包装成可执行动作。
- 不让 business brief 参与动作质量计算。

## 15. 最终判断标准

P2 完成后，系统应该能回答：

1. 一个机会为什么带出这些动作，而不是模板动作全集。
2. 每张动作卡为什么是这个动作，而不是复用机会依据。
3. 每张动作卡具体作用于哪个对象。
4. 这张动作卡已经具备哪些证据，还缺什么。
5. 这张动作卡是 action-ready、proof-ready、data-needed 还是 blocked。
6. 业务简报中展示的动作卡是否都能被动作质量报告验证。
