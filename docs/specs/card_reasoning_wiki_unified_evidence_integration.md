# Card Reasoning Wiki 与 Unified Evidence Model 集成规范

日期：2026-06-12  
状态：设计规范  
适用范围：Content OS 从 Raw Data、Unified Evidence Model、结构化卡片、机会卡、动作卡到业务简报的推理协议层。

参考文档：

- `content-os/docs/card_reasoning_wiki_design_implementation.md`
- `docs/specs/unified_evidence_model_p1_design.md`
- `docs/specs/action_card_evaluation_p2_design.md`
- `docs/specs/implementation_roadmap_p0_p1_p2.md`
- `docs/specs/category_onboarding_adaptation_task_plan.md`

## 1. 一句话结论

`Card Reasoning Wiki` 不是新的事实层，也不是普通 RAG 知识库。它是建立在 `Unified Evidence Model` 之上的业务推理协议层。

标准定位：

```text
Raw Data / DataAPI / XHS / DY / Shelf
→ EvidencePack 2.0 / Unified Evidence Model
→ normalized_fact_matrix
→ insight_findings
→ business object cards / reasoning card graph
→ Card Reasoning Wiki compiled rules + task context packs
→ LLM 结构化推理 / validator / action evaluator
→ opportunity cards / action cards / business brief
```

核心分工：

- `Unified Evidence Model` 负责事实统一、证据边界、proof power、lineage 和 raw trace。
- `Card Reasoning Wiki` 负责定义卡片语义、关系规则、推理路径、行业 know-how、失败案例和 LLM 可用的运行时规则。
- LLM 可以基于 wiki 协议生成结构化卡片、关系和解释，但不得创造事实，不得把 proxy/context 证据升级成 direct demand。

## 2. 设计目标

本规范解决四个问题：

1. Raw data 已经进入 Unified Evidence Model 后，卡片推理层如何追溯回原始记录。
2. Card Reasoning Wiki 如何被编译成 LLM 可消费的 context pack，而不是让 LLM 自由读全文档。
3. 行业 know-how 如何进入推理过程，但不伪装成 evidence。
4. 机会卡和动作卡如何使用卡片图和 wiki 规则，同时保持 P1/P2 分层边界。

本规范不改变 P0/P1/P2 的主链路，不要求立即重写现有 builder。它定义的是下一阶段 LLM-wiki reasoning layer 的规范入口。

## 3. 分层定位

在五层架构中，Card Reasoning Wiki 属于“洞察和推理层”的协议子层，同时为可计算层和业务表达层提供规则约束。

| 层级 | 相关职责 | 与 Wiki 的关系 |
|---|---|---|
| 多源数据层 | raw 采集、manifest、接口状态、分页、失败原因 | Wiki 不直接消费 raw 全量，只通过 source trace 回查 |
| 事实归一层 | EvidencePack 2.0 统一事实、proofPower、signalRole、lineage | Wiki 读取事实边界，不重判事实真伪 |
| 可计算层 | normalized facts、findings、lane candidates、action candidates | Wiki 提供卡片类型、合法关系、规则模板 |
| 洞察和推理层 | cards、card graph、opportunity、gap、action readiness | Wiki 是协议层，约束 LLM 和 validator 的推理路径 |
| 业务表达层 | brief、report、explorer、canvas | Wiki 可提供表达审查规则，但不改变 score/gate/status |

## 4. 核心原则

### 4.1 Wiki 不是事实源

Wiki 中的行业经验、策略、失败案例和规则都不是 evidence。它们只能用于：

- 约束哪些事实能支持哪些判断。
- 指导应该生成哪些卡片或 gap。
- 指导动作卡的 proof standard。
- 指导 LLM 使用什么输出结构。
- 发现推理越界、证据缺口和动作不可执行。

不得用于：

- 替代用户评论、评价、问答、客服等 direct evidence。
- 直接生成 validated opportunity。
- 直接提升 opportunity score。
- 直接把 action readiness 改成 `action_ready`。

### 4.2 Raw trace 必须贯穿

任何业务对象卡、机会卡、动作卡中的事实性判断，都必须能回查到：

```text
rawSourceRef
→ evidenceId
→ factId
→ findingId optional
→ cardId
→ opportunityId / actionId optional
```

如果某个判断只能来自 wiki know-how，而没有 evidence 支撑，应表达为：

```text
ruleApplied / proofRequirement / dataGap / missingProofTask
```

不能表达为已发生事实。

### 4.3 LLM 输出必须结构化且可校验

LLM 不直接输出自由文本结论作为最终事实。LLM 输出必须包含：

- `cardType`
- `claim`
- `supportingEvidenceRefs[]`
- `supportingFactRefs[]`
- `ruleRefs[]`
- `proofPowerUsed`
- `confidence`
- `missingProofTasks[]`
- `forbiddenUsageChecks[]`

Validator 必须能检查：

- 是否引用了存在的 evidence/fact。
- proofPower 是否足以支持 claim。
- relation 是否在 wiki 的 edge legality matrix 中合法。
- 是否把 proxy/context 当成 direct demand。
- 是否有 unsupported claim。

## 5. Raw Data 到 Card 的双向映射

### 5.1 标准链路

```text
Raw Record
→ Evidence Block
→ Fact Row
→ Finding
→ Business Object Card
→ Card Edge
→ Opportunity / Action
```

各层职责：

| 对象 | 职责 | 是否事实源 |
|---|---|---|
| Raw Record | 原始接口返回、文件记录、评论、商品、指标 | 是 |
| Evidence Block | 统一事实边界，带 proofPower/signalRole/lineage | 是 |
| Fact Row | 可计算视图，不新增事实 | 否 |
| Finding | 结构化模式，不输出机会分 | 否 |
| Business Object Card | 业务对象化表达，引用事实和规则 | 否 |
| Card Edge | 业务关系表达，引用合法关系规则 | 否 |
| Opportunity / Action | 推理结果和执行对象 | 否 |

### 5.2 新增推荐产物：card_source_mapping.json

推荐新增：

```text
reasoning/card_source_mapping.json
```

用途：

- 建立 card 到 raw/evidence/fact/finding 的反查索引。
- 支持 Evidence Explorer / Reasoning Canvas 点击回溯。
- 支持 validator 发现 unsupported claim。
- 支持评估 card grounding 和 proxy misuse。

最小结构：

```json
{
  "schemaVersion": "0.1.0",
  "inputRefs": {
    "evidencePackRef": "evidence/evidence_pack.json",
    "normalizedFactMatrixRef": "insight/normalized_fact_matrix.json",
    "insightFindingsRef": "insight/insight_findings.json",
    "businessObjectCardsRef": "reasoning/business_object_cards.json",
    "reasoningCardGraphRef": "reasoning/reasoning_card_graph.json"
  },
  "cardMappings": [
    {
      "cardId": "card_demand_001",
      "cardType": "demand",
      "claim": "用户担心入户地垫防滑和吸水效果不足",
      "supportingEvidenceRefs": ["ev_comment_001"],
      "supportingFactRefs": ["fact_demand_001"],
      "supportingFindingRefs": ["finding_purchase_barrier_001"],
      "rawSourceRefs": [
        {
          "sourceArtifact": "collection/xhs_comments_*.jsonl",
          "recordHash": "sha256:...",
          "sourcePath": "$.comments[0]"
        }
      ],
      "proofPowerUsed": ["direct"],
      "signalRolesUsed": ["verifiedDemand"],
      "ruleRefs": ["rule.demand_requires_direct_evidence"],
      "usageRole": "support_opportunity",
      "visibilityPolicy": {
        "businessBrief": "summary_only",
        "evidenceExplorer": "trace_allowed"
      }
    }
  ],
  "edgeMappings": [
    {
      "edgeId": "edge_001",
      "fromCardId": "card_demand_001",
      "relation": "requires_proof",
      "toCardId": "card_gap_001",
      "ruleRefs": ["rule.edge_legality.requires_proof"],
      "supportingEvidenceRefs": ["ev_comment_001"],
      "legality": "valid"
    }
  ],
  "quality": {
    "cardTraceCoverageRate": 1.0,
    "rawTraceCoverageRate": 1.0,
    "unsupportedClaimCount": 0,
    "proxyMisuseViolationCount": 0,
    "forbiddenEdgeCount": 0
  }
}
```

### 5.3 Raw trace 字段要求

`EvidencePack 2.0` 已要求每条 evidence 带 `lineage`。为了支持卡片推理层，lineage 至少需要能映射成：

```text
sourceArtifact
sourcePath
recordHash
mapperName
createdAt
rawRecordType
platform optional
channel optional
categoryId optional
tenantRuntimeRef optional
```

隐私边界：

- 业务简报默认不展示用户 ID、昵称、主页、`red_id`、tenant/userId 或 raw URL。
- Evidence Explorer 可以展示工程 trace，但必须区分消费者用户、内容作者、企业租户 ID。
- `card_source_mapping.json` 可以保留 raw trace，但渲染层必须按 `visibilityPolicy` 控制展示。

## 6. Business Object Card 规范

### 6.1 推荐卡片类型

卡片类型沿用 `card_reasoning_wiki_design_implementation.md` 的方向，分为五类：

```text
事实对象卡：
user_fact_card / content_card / comment_card / product_card / keyword_card / metric_card

业务语义卡：
persona_card / demand_card / scenario_card / purchase_barrier_card / visual_proof_card

诊断卡：
gap_card / risk_card / data_gap_card / reverse_evidence_card

推理结果卡：
opportunity_card / action_card / experiment_card / result_card

策略资产卡：
strategy_card / failure_case_card / knowhow_rule_card
```

### 6.2 最小字段

所有 card 至少包含：

```text
cardId
cardType
title
claim
sourceLayer
supportingEvidenceRefs[]
supportingFactRefs[]
supportingFindingRefs[]
ruleRefs[]
proofPowerRequired
proofPowerUsed
signalRolesUsed
confidence
limitations[]
missingProofTasks[]
allowedUsage[]
forbiddenUsage[]
visibilityPolicy
```

### 6.3 卡片不能做的事

- `keyword_card` 不能直接支持 strong demand。
- `persona_card` 不能直接证明需求成立。
- `content_card` 的互动指标不能直接证明购买意图。
- `strategy_card` 不能替代 evidence。
- `action_card` 不能只引用 opportunity evidence，必须有 action-specific evidence bundle。
- `opportunity_card` 不能用标题差异当作 identity key。

## 7. Wiki 编译与 LLM Context Pack

### 7.1 Wiki 源文件

Wiki 源文件包括：

```text
wiki/cards/*.md
wiki/reasoning/*.md
wiki/artifacts/*.md
wiki/strategies/*.md
wiki/failures/*.md
wiki/queries/*.md
wiki/synthesis/*.md
wiki/registry/*.md
```

源文件面向人维护，不直接作为 LLM 运行时输入。

### 7.2 编译产物

推荐编译为：

```text
skills/core/card-reasoning-wiki/outputs/compiled_rules/
  card_definition_rules.json
  evidence_usage_rules.json
  proof_power_rules.json
  edge_legality_rules.json
  path_template_rules.json
  gap_action_rules.json
  action_state_rules.json
  industry_knowhow_rules.json
  category_overlay_rules.json
  tenant_overlay_rules.json

skills/core/card-reasoning-wiki/outputs/context_packs/
  demand_card_context_pack.md
  opportunity_validation_context_pack.md
  gap_diagnosis_context_pack.md
  action_derivation_context_pack.md
  business_brief_review_context_pack.md
```

### 7.3 Context Pack 必须包含

每个 task-specific context pack 至少包含：

```text
Task objective
Allowed input artifacts
Allowed output schema
Relevant card types
Required evidence roles
Proof power boundary
Allowed relations
Forbidden relations
Industry/category/tenant rules
Known failure cases
Validator rules
Downgrade rules
Examples with refs
```

### 7.4 LLM 使用边界

LLM 只允许使用 context pack 中列明的 artifact 摘要和 evidence/fact refs。LLM 不应读取全量 raw，也不应跳过 EvidencePack 自己解析原始接口。

当 LLM 发现事实不足时，标准输出是：

```text
data_gap_card
missingProofTask
readiness downgrade
manualReviewRequired
```

而不是补写一个看似完整的判断。

## 8. 行业 Know-how Overlay

### 8.1 三层 overlay

行业 know-how 采用三层叠加：

```text
industry overlay      行业通用规则
category overlay      类目特定规则
tenant overlay        当前企业/租户业务规则
```

优先级：

```text
tenant overlay > category overlay > industry overlay > base wiki rules
```

但任何 overlay 都不能覆盖证据边界。也就是说，租户规则可以要求重点观察某个关键词，但不能把该关键词指标变成 direct demand evidence。

### 8.2 Overlay 进入方式

推荐输入：

```text
strategy/category_profile.json
strategy/lane_taxonomy_resolved.json
strategy/trigger_keyword_plan.json
shelf/shelf_collection_plan.json
strategy/action_template_config.json optional
wiki/strategies/category_specific_rules.md
wiki/strategies/enterprise_specific_rules.md
```

推荐编译产物：

```text
compiled_rules/industry_knowhow_rules.json
compiled_rules/category_overlay_rules.json
compiled_rules/tenant_overlay_rules.json
```

### 8.3 入户地垫示例

对 `入户地垫 / 201829521 / 家居饰品`，category overlay 可包含：

```text
核心证明标准：
- 防滑
- 吸水
- 刮泥
- 耐磨
- 易清洁
- 尺寸适配
- 门缝高度
- 厚薄
- 材质与异味

典型场景：
- 入户门
- 玄关
- 浴室门口
- 厨房门口
- 雨雪天
- 宠物家庭
- 老人儿童家庭

动作卡 proof standard：
- 主图动作需要防滑/吸水/刮泥等视觉证明素材。
- 详情页动作需要自有与竞品的模块顺序拆解。
- 链接裂变需要按场景、尺寸、材质、价格带或证明点拆分。
- 新品/改品需要样品、尺寸、材质、评价/退款/问大家和竞品结构。

高风险边界：
- 未有检测或真实证明时，不得承诺绝对防滑、安全、环保、防火、儿童老人无风险。
```

## 9. 与 P1 机会发现的关系

P1 的 `opportunity-vector-optimizer` 仍负责机会计算。Card Reasoning Wiki 不替代 optimizer。

推荐关系：

```text
insight_findings
→ business_object_cards
→ reasoning_card_graph
→ lane_opportunity_candidates
→ opportunity_vector_matrix
→ opportunity_optimization_result
```

短期兼容：

- `business_object_cards` 和 `reasoning_card_graph` 可以作为 reasoning view，不强制成为 optimizer 唯一输入。
- optimizer 仍可以直接消费 `normalized_fact_matrix / insight_findings / lane_taxonomy_resolved`。
- 如果 card graph 可用，optimizer 可以读取 demand/scenario/gap/reverse cards 作为结构化中间层。

长期目标：

- 机会的 claim、lane hit、gap、reverse evidence 都能追到 card。
- card 再追到 fact/evidence/raw。
- optimizer 不从 prompt 文案反推机会，而从 card graph 和 findings 中发现机会。

P1 边界：

- Wiki 可以定义什么路径能生成 opportunity。
- Wiki 不能直接给 opportunity 打分。
- Wiki 不能把 proxy-only card 变成 validated opportunity。
- Wiki 可以要求 proxy-only candidate 降级为 `candidate_needs_proof`。

## 10. 与 P2 动作卡的关系

P2 的 `action-evaluation` 仍负责动作卡计算和 readiness。Card Reasoning Wiki 提供动作推理协议和 proof standard。

推荐关系：

```text
validated opportunity
→ verifiableActionCandidates[]
→ gap cards / proof requirement cards
→ action_derivation_context_pack
→ action_candidate_matrix
→ action_quality_report
→ business_brief action section
```

动作卡必须区分：

```text
opportunityEvidenceRefs       为什么有这个机会
actionSpecificEvidenceRefs    为什么做这个动作
targetObjectRefs              对哪个对象做
benchmarkObjectRefs           和谁对比
reverseEvidenceRefs           有什么风险或阻断
missingProofTasks             还缺什么才能放大
```

Wiki 可以定义：

- gap 到 action 的合法映射。
- 不同 actionType 的 proof standard。
- action readiness 状态机。
- 哪些动作必须降级为 `proof_ready / data_needed / blocked`。

Wiki 不能做：

- 不能绕过 action evaluator 直接生成 `action_ready`。
- 不能让没有目标对象的动作进入业务简报正式动作卡。
- 不能把基础补数任务包装成机会动作卡。

## 11. Validator 与评估指标

### 11.1 新增推荐 Validator

推荐新增或扩展：

```text
validate_card_source_mapping.py
validate_reasoning_card_graph.py
validate_wiki_rule_application.py
validate_llm_card_output.py
```

检查项：

- card 引用的 evidence/fact/finding 是否存在。
- card claim 是否被足够 proofPower 支撑。
- edge 是否在合法关系矩阵中。
- proxy/context 是否被误用为 direct demand。
- action card 是否只复制 opportunity evidence。
- category overlay 是否泄露旧品类词。
- LLM 是否输出 schema 外字段或 unsupported claim。

### 11.2 关键指标

推荐写入 L2 或 reasoning quality report：

| 指标 | 公式 | 目标 |
|---|---|---|
| `cardTraceCoverageRate` | 有 evidence/fact refs 的 card 数 / card 总数 | `>= 0.95` |
| `rawTraceCoverageRate` | 可回查 raw source 的 card 数 / card 总数 | `>= 0.90` |
| `wikiRuleCoverageRate` | 带 ruleRefs 的 card/edge 数 / card/edge 总数 | `>= 0.90` |
| `unsupportedClaimCount` | 无 evidence/fact/rule 支撑的事实性 claim 数 | `= 0` |
| `proxyMisuseViolationCount` | proxy/context 被当成 direct demand 的次数 | `= 0` |
| `forbiddenEdgeCount` | 非法 card relation 数 | `= 0` |
| `actionEvidenceOverlapRate` | 动作专属证据与机会证据完全重叠的动作占比 | `<= 0.10` |
| `categoryRuleLeakageCount` | 旧品类词或错误类目规则泄露次数 | `= 0` |
| `knowhowAsEvidenceViolationCount` | know-how 被当作事实证据使用次数 | `= 0` |

### 11.3 失败处理

如果 validator 发现失败：

- `unsupportedClaimCount > 0`：删除或降级 claim，生成 data gap。
- `proxyMisuseViolationCount > 0`：降级 opportunity/action readiness。
- `forbiddenEdgeCount > 0`：删除 edge，并生成 graph validation error。
- `categoryRuleLeakageCount > 0`：阻断新品类验收。
- `knowhowAsEvidenceViolationCount > 0`：阻断 LLM 输出进入正式链路。

## 12. 推荐新增产物清单

```text
reasoning/business_object_cards.json
reasoning/reasoning_card_graph.json
reasoning/card_source_mapping.json
reasoning/card_reasoning_quality_report.json
reasoning/card_reasoning_quality_report.md

skills/core/card-reasoning-wiki/outputs/compiled_rules/*.json
skills/core/card-reasoning-wiki/outputs/context_packs/*.md
skills/core/card-reasoning-wiki/outputs/wiki_lint_report.json
skills/core/card-reasoning-wiki/outputs/wiki_rule_compile_report.json
```

这些产物与 P1/P2 的关系：

```text
business_object_cards.json       可作为 P1 opportunity discovery 的结构化中间层
reasoning_card_graph.json        可作为 canvas/report/validator 的关系层
card_source_mapping.json         支持 trace、点击回溯和 grounding eval
card_reasoning_quality_report    支持 L2/P3 质量评估
compiled_rules/context_packs     支持 LLM builder、validator、reviewer
```

## 13. 推荐实施阶段

本规范建议作为 P3 或 P1/P2 后续增强，不插队破坏当前 P0/P1/P2 主线。

### TP-WIKI-1：Wiki source 与 compiled rules 骨架

- 输入：现有 `card_reasoning_wiki_design_implementation.md`、P1/P2 spec。
- 输出：`skills/core/card-reasoning-wiki/` 骨架、wiki pages、compiled rule schema。
- 验收：`wikiRuleCompilePass = true`。

### TP-WIKI-2：Business Object Cards 与 card_source_mapping

- 输入：`evidence_pack.json`、`normalized_fact_matrix.json`、`insight_findings.json`。
- 输出：`business_object_cards.json`、`card_source_mapping.json`。
- 验收：`cardTraceCoverageRate >= 0.95`，`unsupportedClaimCount = 0`。

### TP-WIKI-3：Reasoning Card Graph 与 edge validator

- 输入：business object cards、compiled edge rules。
- 输出：`reasoning_card_graph.json`、graph validation report。
- 验收：`forbiddenEdgeCount = 0`。

### TP-WIKI-4：LLM Context Pack 接入

- 输入：compiled rules、artifact summaries、task objective。
- 输出：task-specific context packs、LLM structured card outputs。
- 验收：LLM 输出 schema pass，`proxyMisuseViolationCount = 0`。

### TP-WIKI-5：行业 / 类目 / 租户 Know-how Overlay

- 输入：`category_profile.json`、`lane_taxonomy_resolved.json`、`trigger_keyword_plan.json`、manual know-how。
- 输出：overlay compiled rules。
- 验收：`knowhowAsEvidenceViolationCount = 0`，`categoryRuleLeakageCount = 0`。

### TP-WIKI-6：接入 P1/P2 和业务报告

- 输入：card graph、card source mapping、P1/P2 artifacts。
- 输出：opportunity/action trace enriched report、reasoning canvas click-through。
- 验收：机会卡和动作卡都能解释“事实来源 + 推理规则 + 行业规则 + 缺口”。

## 14. 和新品类适配的关系

新品类接入时，Card Reasoning Wiki 必须遵守 `category_onboarding_adaptation_task_plan.md` 的原则：

- 不允许为了新品类改 reasoning 主逻辑塞品类词。
- 品类语义来自 `CategoryProfile / LaneTaxonomyResolved / EvidencePack / action template config / wiki overlay`。
- 触发关键词是采集和召回入口，不是 direct demand。
- DataAPI 社媒人群是 persona/context，不是需求证明。
- 旧品类词泄露是 blocking 问题。

对没有人工 lane taxonomy 的品类，Wiki 支持两种机会生成路径：

```text
路径 A：预定义 lane taxonomy
Evidence/Finding → lane cards → lane opportunity candidates → opportunity vector

路径 B：数据驱动 emergent cards
Evidence/Finding → demand/scenario/gap cards → emergent lane suggestions → opportunity candidates
```

路径 B 生成的 emergent lane 必须标记为：

```text
sourceMode = data_driven_emergent_lane
needsHumanReview = true
```

人工确认后才能进入稳定 `LaneTaxonomyResolved`。

## 15. 验收清单

静态验收：

```bash
rg -n "card_source_mapping|compiled_rules|context_packs|knowhowAsEvidenceViolationCount|proxyMisuseViolationCount|Card Reasoning Wiki" \
  docs/specs/card_reasoning_wiki_unified_evidence_integration.md
```

设计一致性验收：

- Wiki 明确不是事实层。
- Raw trace 能从 card 反查到 evidence/fact/raw。
- LLM 只消费 context pack 和 artifact summary，不直接自由读 raw。
- 行业 know-how 只能作为 rule/proof standard，不作为 evidence。
- P1 仍负责机会计算，P2 仍负责动作计算。
- 新品类适配支持预定义 lane 和数据驱动 emergent lane 两条路径。

后续实现验收：

- `cardTraceCoverageRate >= 0.95`
- `rawTraceCoverageRate >= 0.90`
- `proxyMisuseViolationCount = 0`
- `forbiddenEdgeCount = 0`
- `unsupportedClaimCount = 0`
- `knowhowAsEvidenceViolationCount = 0`
- `categoryRuleLeakageCount = 0`
