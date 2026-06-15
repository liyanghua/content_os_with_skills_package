# P3 机会推理机器补齐执行方案

> **适用前提：** 前序 P1/P2 已完成：`EvidencePack 2.0 -> normalized_fact_matrix -> insight_findings -> opportunity-vector-optimizer -> action_candidate_matrix -> action_quality_report -> business_brief -> L2 eval` 已经跑通。  
> **本阶段目标：** 在现有稳定链路基础上，补齐“机会推理机器”的关键产物：Card Graph、Graph Validator、Static Card Report、Action Deriver、Canvas Overlay 预留结构，以及业务可审计的机会链路报告。

---

## 0. 背景与目标

前序方案已经完成了链路层优化：

```text
EvidencePack 2.0
  -> normalized_fact_matrix
  -> insight_findings
  -> opportunity-vector-optimizer
  -> action_candidate_matrix
  -> action_quality_report
  -> business_brief
  -> L2 business quality report
```

这条链路已经解决了：

1. 事实边界统一。
2. proxy / direct evidence 区分。
3. 机会发现从旧机会卡后处理升级为 findings-first。
4. 动作卡从机会卡中拆出，独立评估。
5. business brief 不再重新推断机会和动作依据。
6. L2 评估可以持续追踪质量变化。

但距离“机会推理机器”的目标态，还缺少一层核心能力：

```text
把事实、洞察、机会、GAP、动作显性化成可审计、可验证、可交互的 Card Graph。
```

因此，本阶段重点不是重新做机会发现，也不是重写动作卡，而是补齐：

```text
Card Graph Artifact
Graph Validator
Opportunity Confidence Model 统一输出
GAP -> Action Mapping
Action Deriver
Static Card Report
Canvas Overlay Schema
Business Brief 与 Card Report 分离
E2E 回归与质量门禁
```

---

## 1. 本阶段总体架构

### 1.1 当前已完成链路

```text
evidence-pack
  -> normalized_fact_matrix
  -> insight_findings
  -> opportunity-vector-optimizer
  -> action_candidate_matrix
  -> action_quality_report
  -> business_brief
  -> l2_business_quality_report
```

### 1.2 本阶段补齐后链路

```text
evidence-pack
  -> normalized_fact_matrix
  -> insight_findings
  -> opportunity-vector-optimizer
  -> reasoning_canvas_graph
  -> graph_validator_report
  -> action_candidate_matrix
  -> action_quality_report
  -> action_derivation_result
  -> business_brief
  -> static_card_report
  -> l2_business_quality_report
```

### 1.3 新增核心产物

| 产物 | 位置 | 作用 |
|---|---|---|
| `reasoning/reasoning_canvas_graph.json` | 新增 | 统一 Card Nodes + Semantic Edges |
| `reasoning/reasoning_canvas_graph_validator_report.json` | 新增 | 校验 Graph 结构和推理合法性 |
| `reasoning/action_derivation_result.json` | 新增 | 基于 Graph + Action Quality 推导动作状态 |
| `reasoning/reasoning_canvas_report.md` | 新增 | 静态机会链报告 |
| `reasoning/reasoning_canvas_report.html` | 新增 | 业务可读 HTML 报告 |
| `reasoning/canvas_session.schema.json` | 新增 | 为后续动态画布预留 overlay schema |
| `evaluation/reasoning_graph_quality_report.json` | 新增 | Graph 质量独立评估 |

---

## 2. 核心设计原则

### 2.1 严守模块边界

| 模块 | 只负责 | 禁止 |
|---|---|---|
| `EvidencePack` | 统一事实边界 | 生成机会判断 |
| `normalized_fact_matrix` | 事实计算视图 | 重新解释事实 |
| `insight_findings` | 模式发现 | 生成动作卡 |
| `opportunity-vector-optimizer` | 机会计算 | 生成完整执行动作 |
| `reasoning_canvas_graph` | 卡片和语义边结构化 | 自由发挥新判断 |
| `action_candidate_matrix` | 动作候选对象化 | 重新发现机会 |
| `action_quality_report` | 动作质量评估 | 改写动作意图 |
| `action_deriver` | 基于 active path 推导动作状态 | 每次都调用 LLM 重推理 |
| `business_brief` | 决策摘要表达 | 重新判断机会和动作 |
| `static_card_report` | 推理链审计表达 | 生成新机会 |

---

### 2.2 Graph 是推理结构，不是新的事实来源

`reasoning_canvas_graph.json` 只能从已有 artifact 中抽取节点和边，不新增事实、不伪造证据、不重新生成机会。

正确：

```text
opportunity-vector-optimizer 输出 opportunity
action_quality_report 输出 action readiness
reasoning_canvas_graph 把它们转成 opportunity node / action node / edge
```

错误：

```text
reasoning_canvas_graph 自己生成新的 opportunity
reasoning_canvas_graph 自己判断某个 action ready
reasoning_canvas_graph 自己把 keyword proxy 写成 direct demand
```

---

### 2.3 业务用户看到的是“可审阅机会链”，不是自由 Graph 白板

本阶段先做静态卡片报告，不做完整动态画布。

产品体验优先级：

```text
先让用户看懂机会链
再让用户审查证据
再让用户对比路径
最后才做拖拽画布
```

因此本阶段产物重点是：

```text
Static Card Report + Graph Artifact + Validator + Action Deriver
```

---

## 3. 新增 Chunk 总览

| Chunk | 名称 | 目标 |
|---|---|---|
| Chunk 8 | Evidence Usage Guard 增强 | 补齐 `evidenceStrength / allowedUsage / forbiddenUsage` |
| Chunk 9 | Opportunity Confidence Model 固化 | 统一机会可信度输出 |
| Chunk 10 | GAP Taxonomy 与 GAP -> Action Mapping | 标准化 GAP 类型和动作映射 |
| Chunk 11 | Reasoning Canvas Graph Builder | 生成 Card Graph |
| Chunk 12 | Graph Validator | 校验 Graph 合法性 |
| Chunk 13 | Action Deriver | 从 Graph + action quality 推导动作状态 |
| Chunk 14 | Static Card Report | 生成静态机会链报告 |
| Chunk 15 | Canvas Overlay Schema | 为动态画布预留用户操作层 |
| Chunk 16 | L2 / Graph Quality Eval 升级 | 把 graph/action/card 质量纳入评估 |
| Chunk 17 | E2E 回归与发布门禁 | 固化完整回归命令与 CI gate |

---

# Chunk 8：Evidence Usage Guard 增强

## 目标

前序 EvidencePack 2.0 已增加：

```text
signalRole
proofPower
joinKeys
lineage
```

本 Chunk 补齐：

```text
evidenceStrength
allowedUsage
forbiddenUsage
```

确保下游不会把 proxy evidence 错用成 direct demand，也不会把趋势、关键词、视觉承诺直接推导成动作。

---

## Files

- Modify: `skills/core/evidence-pack/scripts/build_evidence_pack.py`
- Modify: `skills/core/evidence-pack/SKILL.md`
- Modify: `tests/test_evidence_pack_mapping.py`
- Create: `tests/test_evidence_usage_guard.py`

---

## Schema Additions

### Evidence item 增加字段

```json
{
  "evidenceId": "ev_001",
  "signalRole": "demand_direct",
  "proofPower": "direct",
  "evidenceStrength": "weak | medium | strong",
  "allowedUsage": [
    "support_demand",
    "support_scenario",
    "support_trend",
    "reveal_gap",
    "support_action",
    "reverse_evidence",
    "proxy_only"
  ],
  "forbiddenUsage": [
    "support_demand_direct",
    "generate_action_directly"
  ]
}
```

---

## Rules

### direct demand evidence

```text
signalRole = demand_direct
proofPower = direct
allowedUsage 包含 support_demand
evidenceStrength 根据样本量、来源质量、去重用户数计算
```

### persona evidence

```text
signalRole = audience_support | scenario_support
proofPower = diagnostic | proxy
allowedUsage = support_audience / support_scenario
forbiddenUsage = support_demand_direct
```

### keyword / content heat / shelf proxy

```text
signalRole = keyword_proxy | trend_proxy | shelf_proxy
proofPower = proxy
allowedUsage = support_trend / proxy_only
forbiddenUsage = support_demand_direct / generate_action_directly
```

### reverse evidence

```text
signalRole = reverse_evidence
proofPower = reverse
allowedUsage = reverse_evidence / reveal_gap / block_action
```

---

## Tests

- [ ] proxy evidence 不允许进入 direct demand。
- [ ] keyword evidence 的 `forbiddenUsage` 包含 `support_demand_direct`。
- [ ] persona evidence 不允许生成 `demandStrength`。
- [ ] reverse evidence 可以触发 `blocks / degrades` edge。
- [ ] direct comment evidence 在样本量不足时为 `evidenceStrength=weak`。

---

## Acceptance

- 所有 evidence 都有 `evidenceStrength / allowedUsage / forbiddenUsage`。
- 下游可以通过 usage guard 判断证据是否可用于某类推理。
- 不破坏旧字段兼容。

---

# Chunk 9：Opportunity Confidence Model 固化

## 目标

将机会可信度模型固化到 `opportunity-vector-optimizer` 输出中，使每个 opportunity 不只是有总分，而是有可解释的分项得分。

---

## Files

- Modify: `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py`
- Modify: `tests/test_opportunity_vector_optimizer.py`
- Create: `tests/test_opportunity_confidence_model.py`

---

## Output Additions

每个 opportunity 增加：

```json
{
  "opportunityId": "opp_001",
  "confidenceModel": {
    "demandEvidenceScore": 0.78,
    "trendTimingScore": 0.62,
    "supplyGapScore": 0.74,
    "ownCarryScore": 0.66,
    "validationFeasibilityScore": 0.81,
    "saturationRiskPenalty": 0.12,
    "missingEvidencePenalty": 0.18,
    "totalScore": 0.69,
    "scoreBand": "B",
    "explanations": [
      {
        "dimension": "demandEvidenceScore",
        "reason": "direct demand facts are present but sample size is medium",
        "evidenceRefs": ["ev_001", "ev_009"]
      }
    ]
  }
}
```

---

## Formula

```text
totalScore =
  0.30 * demandEvidenceScore
+ 0.15 * trendTimingScore
+ 0.20 * supplyGapScore
+ 0.15 * ownCarryScore
+ 0.20 * validationFeasibilityScore
- 0.15 * saturationRiskPenalty
- 0.20 * missingEvidencePenalty
```

> 权重先作为配置项，不写死在业务逻辑里。

---

## Score Band

| Band | Score | 含义 | 允许动作 |
|---|---:|---|---|
| A | >= 0.80 | 强机会 | 可进入 `action_ready` |
| B | 0.65 - 0.79 | 中强机会 | 可进入 `proof_ready / degraded` |
| C | 0.45 - 0.64 | 证据不足 | 只能生成补证据 / 轻量验证 |
| D | < 0.45 | 暂停 | 不生成正式动作卡 |

---

## Tests

- [ ] proxy-only candidate 不能进入 A/B。
- [ ] 无 direct demand evidence 的 opportunity 至少被 missingEvidencePenalty 降级。
- [ ] ownCarryScore 低时，不允许直接生成正式执行动作。
- [ ] saturationRisk 高时，scoreBand 降级。
- [ ] 每个 score dimension 都有 explanation。

---

## Acceptance

- 每个 opportunity 都有可解释的 confidenceModel。
- L2 报告能读取 scoreBand 分布。
- Business Brief 可以展示“为什么是 A/B/C/D”。

---

# Chunk 10：GAP Taxonomy 与 GAP -> Action Mapping

## 目标

标准化 GAP 类型，并定义不同 GAP 允许生成的动作类型。避免“数据不足却生成正式动作”、“产品能力缺口却只建议改主图”等错误。

---

## Files

- Create: `skills/core/opportunity-action-plan/config/gap_action_mapping.yaml`
- Modify: `skills/core/opportunity-action-plan/scripts/build_action_candidate_matrix.py`
- Modify: `tests/test_action_candidate_matrix.py`
- Create: `tests/test_gap_action_mapping.py`

---

## GAP Taxonomy

```yaml
gapTypes:
  demand_evidence_gap:
    label: 需求证据缺口
    description: 缺少直接需求证据，当前判断主要来自 proxy 或弱样本。
  proof_gap:
    label: 证明缺口
    description: 用户需要看到证明，但我方或货架没有给出足够证明。
  expression_gap:
    label: 表达缺口
    description: 需求存在，但标题、主图、详情或内容表达错位。
  shelf_carry_gap:
    label: 货架承接缺口
    description: 当前链接、SKU、价格带或详情承接不足。
  product_capability_gap:
    label: 产品能力缺口
    description: 当前产品能力无法满足该场景。
  content_seeding_gap:
    label: 内容种草缺口
    description: 内容侧没有足够样本或脚本验证场景。
  data_gap:
    label: 数据缺口
    description: 判断所需数据缺失，无法进入正式动作。
```

---

## GAP -> Action Mapping

```yaml
mappings:
  demand_evidence_gap:
    allowedActions:
      - collect_comments
      - collect_qa
      - collect_customer_service_logs
      - search_query_expansion
      - demand_validation_probe
    blockedActions:
      - main_image_update
      - detail_page_rewrite
      - sku_split
      - new_product_launch

  proof_gap:
    allowedActions:
      - main_image_proof_update
      - detail_first_screen_proof
      - review_evidence_highlight
      - comparison_image_update
    blockedActions:
      - new_product_launch

  expression_gap:
    allowedActions:
      - title_rewrite
      - main_image_copy_update
      - selling_point_hierarchy_update
      - short_video_script_update
    blockedActions:
      - supplier_sampling

  shelf_carry_gap:
    allowedActions:
      - sku_split
      - link_split
      - price_band_adjustment
      - listing_structure_update
    blockedActions:
      - content_only_update

  product_capability_gap:
    allowedActions:
      - sample_validation
      - supplier_capability_check
      - sku_development_brief
    blockedActions:
      - main_image_only_update

  content_seeding_gap:
    allowedActions:
      - xhs_content_probe
      - douyin_short_video_probe
      - buyer_show_script_test
    blockedActions:
      - large_scale_paid_media

  data_gap:
    allowedActions:
      - collect_more_evidence
      - build_benchmark_set
      - fill_missing_target_objects
    blockedActions:
      - formal_execution_action
```

---

## Tests

- [ ] `demand_evidence_gap` 只能生成补证据动作。
- [ ] `proof_gap` 可以生成主图/详情证明动作。
- [ ] `product_capability_gap` 不允许只生成主图动作。
- [ ] `data_gap` 不允许进入正式 action card。
- [ ] 每个 action candidate 都能追溯到至少一个 gapType。

---

## Acceptance

- 所有 action candidate 都有 `sourceGapTypes[]`。
- 不合法的 GAP -> Action 映射会被阻断。
- Action Quality Report 能解释 blocked 原因。

---

# Chunk 11：Reasoning Canvas Graph Builder

## 目标

新增 `reasoning_canvas_graph.json`，把现有事实、finding、opportunity、gap、action 统一转成 Card Graph。

这是机会推理机器的核心产物。

---

## Files

- Create: `skills/core/opportunity-reasoning-report/scripts/build_reasoning_canvas_graph.py`
- Create: `skills/core/opportunity-reasoning-report/schemas/reasoning_canvas_graph.schema.json`
- Create: `tests/test_reasoning_canvas_graph.py`
- Output: `reasoning/reasoning_canvas_graph.json`

---

## Inputs

```text
evidence/evidence_pack.json
insight/normalized_fact_matrix.json
insight/insight_findings.json
opportunity/opportunity_vector_optimizer.json
opportunity/action_candidate_matrix.json
opportunity/action_quality_report.json
```

---

## Node Schema

```json
{
  "id": "node_001",
  "type": "scene_card | demand_card | trend_card | visual_promise_card | opportunity_card | user_fact_card | competitor_fact_card | own_fact_card | gap_card | action_card | data_gap_card",
  "title": "业务可读标题",
  "summary": "一句话判断",
  "sourceRefs": [],
  "evidenceRefs": [],
  "confidence": "low | medium | high",
  "status": "supported | partial | hypothesis | blocked | deprecated",
  "payload": {}
}
```

---

## Edge Schema

```json
{
  "id": "edge_001",
  "from": "node_001",
  "to": "node_002",
  "relationType": "supports | validates | contradicts | reveals_gap | can_carry | blocks | degrades | converts_to_action | needs_evidence",
  "weight": 0.6,
  "evidenceRefs": [],
  "ruleId": "rule_name",
  "status": "active | disabled | inferred | manual"
}
```

---

## Node Mapping Rules

| Source | Node Type |
|---|---|
| `demandConcentrations[]` | `demand_card` |
| `scenarioPreferences[]` | `scene_card` |
| `keywordDemandSignals[]` | `trend_card` 或 proxy signal |
| `negativeExpressionFindings[]` | `gap_card` 或 `user_fact_card` |
| `shelfGapFindings[]` | `gap_card` / `competitor_fact_card` |
| `ownCoverageFindings[]` | `own_fact_card` |
| `opportunityVectorMatrix.vectors[]` | `opportunity_card` |
| `action_candidate_matrix[]` | `action_card` |
| `dataGaps[]` | `data_gap_card` |

---

## Edge Mapping Rules

| From | To | relationType |
|---|---|---|
| demand_card | opportunity_card | supports |
| trend_card | opportunity_card | supports / degrades |
| user_fact_card | demand_card | validates / contradicts |
| competitor_fact_card | gap_card | reveals_gap |
| own_fact_card | gap_card | reveals_gap / can_carry |
| gap_card | action_card | converts_to_action |
| data_gap_card | opportunity_card | degrades / blocks |
| reverse evidence fact | action_card | blocks / degrades |

---

## Tests

- [ ] Graph 生成 nodes 和 edges。
- [ ] 每个 opportunity node 至少连接 demand 或 gap。
- [ ] 每个 action node 至少有一个 gap source。
- [ ] keyword proxy 不直接连接 action node。
- [ ] visual / trend / content heat 不直接生成 action node。
- [ ] 所有 sourceRefs / evidenceRefs 可追溯。

---

## Acceptance

- 生成稳定的 `reasoning_canvas_graph.json`。
- Graph 只结构化已有产物，不新增事实。
- 后续 static card report 和 canvas overlay 都消费该 Graph。

---

# Chunk 12：Graph Validator

## 目标

校验 `reasoning_canvas_graph.json` 的结构合法性和推理合法性，防止 Graph 退化成自由连线。

---

## Files

- Create: `skills/core/opportunity-reasoning-report/scripts/validate_reasoning_canvas_graph.py`
- Create: `skills/core/opportunity-reasoning-report/config/edge_legality_matrix.yaml`
- Create: `tests/test_reasoning_canvas_graph_validator.py`
- Output: `reasoning/reasoning_canvas_graph_validator_report.json`
- Output: `reasoning/reasoning_canvas_graph_validator_report.md`

---

## Edge Legality Matrix

```yaml
allowedEdges:
  demand_card:
    opportunity_card:
      - supports
      - contradicts

  trend_card:
    opportunity_card:
      - supports
      - degrades

  visual_promise_card:
    demand_card:
      - needs_evidence
    gap_card:
      - reveals_gap

  user_fact_card:
    demand_card:
      - validates
      - contradicts

  competitor_fact_card:
    gap_card:
      - reveals_gap
      - contradicts

  own_fact_card:
    gap_card:
      - reveals_gap
      - can_carry

  gap_card:
    action_card:
      - converts_to_action
      - blocks
      - degrades

  data_gap_card:
    opportunity_card:
      - blocks
      - degrades
    action_card:
      - blocks
```

---

## Hard Rules

```text
1. trend_card 不能直接连接 action_card。
2. visual_promise_card 不能直接证明 demand_card，只能 needs_evidence 或 reveals_gap。
3. content heat / keyword proxy 不能直接生成 action_card。
4. action_card 必须追溯到至少一个 gap_card。
5. opportunity_card 必须至少连接 demand_card / gap_card / data_gap_card 中的一类。
6. blocks / degrades edge 必须能影响 action state。
7. manual edge 必须通过 legality matrix。
```

---

## Validator Report Schema

```json
{
  "schemaVersion": "0.1.0",
  "graphRef": "reasoning/reasoning_canvas_graph.json",
  "summary": {
    "nodeCount": 0,
    "edgeCount": 0,
    "validEdgeRate": 1.0,
    "actionTraceabilityRate": 1.0,
    "opportunityTraceabilityRate": 1.0,
    "illegalDirectActionEdgeCount": 0,
    "proxyMisuseCount": 0
  },
  "violations": [],
  "warnings": [],
  "passed": true
}
```

---

## Tests

- [ ] illegal edge 会进入 violations。
- [ ] action 无 gap source 会失败。
- [ ] opportunity 无 demand/gap/data_gap source 会失败。
- [ ] trend -> action 直接边会失败。
- [ ] blocked edge 未影响 action state 会 warning 或 fail。

---

## Acceptance

- validator 可独立运行。
- CI gate 可使用 validator passed。
- L2 报告可引用 graph validator 结果。

---

# Chunk 13：Action Deriver

## 目标

基于 Graph、Action Candidate Matrix、Action Quality Report，生成可解释的动作推导结果。

Action Deriver 不重新发现机会，不重新生成动作，只决定：

```text
当前 active path 下，哪些 action ready，哪些 degraded，哪些 blocked，为什么。
```

---

## Files

- Create: `skills/core/opportunity-action-plan/scripts/build_action_derivation_result.py`
- Create: `tests/test_action_deriver.py`
- Output: `reasoning/action_derivation_result.json`

---

## Inputs

```text
reasoning/reasoning_canvas_graph.json
reasoning/reasoning_canvas_graph_validator_report.json
opportunity/action_candidate_matrix.json
opportunity/action_quality_report.json
```

---

## Output Schema

```json
{
  "schemaVersion": "0.1.0",
  "activePathId": "default_static_path",
  "coverage": {
    "scene": "covered | partial | missing",
    "demand": "strong | medium | weak | missing",
    "trend": "strong | medium | weak | missing",
    "shelf": "gap | covered | missing",
    "ownFit": "strong | medium | weak | missing",
    "reverseEvidence": "none | weak | strong"
  },
  "derivedGaps": [],
  "actionCards": [
    {
      "actionId": "action_001",
      "opportunityId": "opp_001",
      "state": "candidate | proof_ready | action_ready | data_needed | blocked | executed | validated | failed | killed",
      "stateReason": "why this state",
      "sourcePath": [],
      "sourceGapTypes": [],
      "validation": {
        "metric": "CTR",
        "baseline": null,
        "targetLift": ">=5%",
        "validationWindow": "7d",
        "killCriterion": "CTR uplift < 2% after 7d"
      },
      "blockedReasons": [],
      "missingData": []
    }
  ],
  "qualityEval": {}
}
```

---

## State Rules

### action_ready

```text
scoreBand in A/B
AND actionQuality readiness = action_ready
AND action has targetObjects
AND action has validationMetric
AND action traces to gap_card
AND no hard block edge active
```

### proof_ready

```text
scoreBand in A/B/C
AND action type belongs to proof / expression / content probe
AND missing evidence is not hard blocker
AND validation metric exists
```

### data_needed

```text
required data missing
OR direct demand evidence insufficient
OR targetObjects missing
OR benchmarkObjects required but missing
```

### blocked

```text
hard block edge exists
OR gap type does not allow action type
OR action violates edge legality
OR scoreBand = D
```

---

## Tests

- [ ] hard block edge 使 action 变成 blocked。
- [ ] data_gap 只能生成 data_needed。
- [ ] proof_gap + 有 target object + 有 metric 生成 proof_ready。
- [ ] scoreBand D 不生成正式 action。
- [ ] action_ready 必须有 validation metric 和 kill criterion。
- [ ] 禁用关键 evidence 后 action 降级。

---

## Acceptance

- 生成 `action_derivation_result.json`。
- 每个动作状态都有解释。
- business brief 和 static card report 都可消费该结果。

---

# Chunk 14：Static Card Report

## 目标

生成业务用户可读的静态机会链报告，验证卡片语言和推理链是否成立。

这不是普通 business brief，而是“机会推理链审计报告”。

---

## Files

- Create: `skills/core/opportunity-reasoning-report/scripts/build_reasoning_canvas_report.py`
- Create: `tests/test_reasoning_canvas_report.py`
- Output: `reasoning/reasoning_canvas_report.md`
- Output: `reasoning/reasoning_canvas_report.html`

---

## Inputs

```text
reasoning/reasoning_canvas_graph.json
reasoning/reasoning_canvas_graph_validator_report.json
reasoning/action_derivation_result.json
opportunity/opportunity_vector_optimizer.json
opportunity/action_quality_report.json
```

---

## Report Structure

```text
# 机会推理链报告

## 1. 本轮推荐结论
- 推荐优先验证的机会
- 暂不建议推进的机会
- 需要补证据的机会
- 可直接派工的动作

## 2. 机会链总览
场景卡
  -> 需求卡 / 趋势卡 / 视觉承诺卡
  -> 机会卡
  -> 用户事实卡 / 竞品事实卡 / 我方事实卡
  -> GAP 卡
  -> 动作卡

## 3. Top Opportunity Cards
每个机会：
- 机会命题
- scoreBand
- confidenceModel
- 适用场景
- 目标人群
- 证据链
- 当前状态

## 4. Evidence Cards
- 用户事实
- 竞品事实
- 我方事实
- reverse evidence
- proxy evidence warning

## 5. GAP Cards
- gap type
- severity
- source refs
- impact
- required fix

## 6. Action Cards
按状态分组：
- action_ready
- proof_ready
- data_needed
- blocked

## 7. Validation Plan
- metric
- baseline
- target lift
- validation window
- kill criterion

## 8. Graph Quality
- graph validator summary
- illegal edge warning
- traceability
- proxy misuse count

## 9. Evidence Appendix
- sourceRefs
- evidenceRefs
- lineage
```

---

## Tests

- [ ] report 不展示 blocked/data_needed 为正式行动卡。
- [ ] 每个 action card 都能显示 source path。
- [ ] proxy evidence 有明显 warning。
- [ ] opportunity card 展示 confidenceModel。
- [ ] Graph validator failed 时报告顶部提示风险。
- [ ] 报告中不出现无 sourceRefs 的卡片。

---

## Acceptance

- 业务用户可以读懂完整机会链。
- 报告能解释为什么推荐、为什么阻断、为什么降级。
- 静态报告可以作为后续动态画布的语义验证基线。

---

# Chunk 15：Canvas Overlay Schema

## 目标

为后续动态画布预留用户操作层，但本阶段不实现前端画布。

Canvas Overlay 只记录用户选择、禁用、手动边、active path，不改写基础 Graph。

---

## Files

- Create: `skills/core/opportunity-reasoning-report/schemas/canvas_session.schema.json`
- Create: `tests/test_canvas_session_schema.py`
- Output Example: `reasoning/canvas_session.example.json`

---

## Schema

```json
{
  "sessionId": "canvas_session_001",
  "graphRef": "reasoning/reasoning_canvas_graph.json",
  "positions": {
    "node_001": { "x": 100, "y": 200 }
  },
  "selectedCardIds": [],
  "manualEdges": [
    {
      "id": "manual_edge_001",
      "from": "node_001",
      "to": "node_002",
      "relationType": "supports",
      "reason": "用户确认该事实支持该机会",
      "createdBy": "user",
      "createdAt": "2026-06-11T00:00:00Z"
    }
  ],
  "disabledEdges": [],
  "activePathId": "path_001",
  "savedPaths": [
    {
      "pathId": "path_001",
      "name": "默认机会链",
      "nodeIds": [],
      "edgeIds": [],
      "notes": ""
    }
  ]
}
```

---

## Rules

```text
1. Canvas Overlay 不改写 Graph Model。
2. manualEdges 必须通过 Edge Legality Matrix。
3. disabledEdges 只影响 active path，不删除原始 edge。
4. activePath 变化后，Action Deriver 重新计算状态。
5. 用户拖拽位置不触发推理变化。
```

---

## Tests

- [ ] canvas session schema 校验通过。
- [ ] manual edge 不合法时 validator 拒绝。
- [ ] disabled edge 不删除 graph edge。
- [ ] selectedCardIds 不影响 action，除非进入 activePath。
- [ ] activePath 可被 action deriver 消费。

---

## Acceptance

- 后续前端画布可以直接消费该 schema。
- 当前阶段可生成 example session。
- Overlay 和 Graph Model 边界清楚。

---

# Chunk 16：L2 / Graph Quality Eval 升级

## 目标

把 Reasoning Graph、Action Deriver、Static Card Report 纳入 L2 质量评估。

---

## Files

- Modify: `skills/shared/eval/scripts/build_run_eval_report.py`
- Modify: `skills/shared/eval/metrics_schema.py`
- Create: `tests/test_reasoning_graph_quality_eval.py`
- Output: `evaluation/reasoning_graph_quality_report.json`
- Modify Output: `evaluation/l2_business_quality_report.json`
- Modify Output: `evaluation/l2_business_quality_report.md`

---

## New Metrics

### Graph Quality

```json
{
  "graphNodeCoverageRate": 0.0,
  "validEdgeRate": 0.0,
  "actionTraceabilityRate": 0.0,
  "opportunityTraceabilityRate": 0.0,
  "proxyMisuseCount": 0,
  "illegalDirectActionEdgeCount": 0,
  "manualEdgeLegalityRate": 1.0
}
```

### Card Report Quality

```json
{
  "cardSourceRefCoverageRate": 0.0,
  "cardEvidenceRefCoverageRate": 0.0,
  "gapCardCoverageRate": 0.0,
  "actionStateExplanationRate": 0.0,
  "blockedActionHiddenFromFormalPlanRate": 0.0
}
```

### Action Derivation Quality

```json
{
  "actionStateCoverageRate": 0.0,
  "readyActionValidationCoverageRate": 0.0,
  "blockedReasonCoverageRate": 0.0,
  "dataNeededExplicitRate": 0.0,
  "gapToActionLegalityRate": 0.0
}
```

---

## Tests

- [ ] L2 报告包含 graph quality metrics。
- [ ] Graph artifact 缺失时指标标记为 `not_available`，不是误判为 0。
- [ ] illegal edge 会降低 validEdgeRate。
- [ ] action 无 sourcePath 会降低 actionTraceabilityRate。
- [ ] blocked action 出现在正式行动区会降低 brief/report quality。

---

## Acceptance

- L2 能解释推理图质量，而不是只评估机会和动作。
- 每轮优化可以比较 Graph / Card / Action 质量变化。
- 指标缺失、产物缺失、真实质量低三者能区分。

---

# Chunk 17：E2E 回归与发布门禁

## 目标

固化本阶段完整回归命令、测试计划和发布门禁，确保每次变更不会破坏前序 P1/P2 链路。

---

## E2E Build Commands

```bash
ARTIFACT_ROOT=projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

python3 skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root $ARTIFACT_ROOT

python3 skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root $ARTIFACT_ROOT

python3 skills/core/insight-report/scripts/build_insight_findings.py \
  --artifact-root $ARTIFACT_ROOT

python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root $ARTIFACT_ROOT

python3 skills/core/opportunity-reasoning-report/scripts/build_reasoning_canvas_graph.py \
  --artifact-root $ARTIFACT_ROOT

python3 skills/core/opportunity-reasoning-report/scripts/validate_reasoning_canvas_graph.py \
  --artifact-root $ARTIFACT_ROOT

python3 skills/core/opportunity-action-plan/scripts/build_action_candidate_matrix.py \
  --artifact-root $ARTIFACT_ROOT

python3 skills/core/opportunity-action-plan/scripts/build_action_quality_report.py \
  --artifact-root $ARTIFACT_ROOT

python3 skills/core/opportunity-action-plan/scripts/build_action_derivation_result.py \
  --artifact-root $ARTIFACT_ROOT

python3 skills/core/opportunity-reasoning-report/scripts/build_business_brief.py \
  --artifact-root $ARTIFACT_ROOT

python3 skills/core/opportunity-reasoning-report/scripts/build_reasoning_canvas_report.py \
  --artifact-root $ARTIFACT_ROOT

python3 skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root $ARTIFACT_ROOT
```

---

## Full Test Plan

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_evidence_pack_mapping.py \
  tests/test_evidence_usage_guard.py \
  tests/test_evidence_pack_report.py \
  tests/test_social_persona_segments.py \
  tests/test_normalized_fact_matrix.py \
  tests/test_insight_findings.py \
  tests/test_opportunity_vector_optimizer.py \
  tests/test_opportunity_confidence_model.py \
  tests/test_gap_action_mapping.py \
  tests/test_opportunity_vector_optimizer.py \
  tests/test_reasoning_canvas_graph.py \
  tests/test_reasoning_canvas_graph_validator.py \
  tests/test_action_candidate_matrix.py \
  tests/test_action_quality_report.py \
  tests/test_action_deriver.py \
  tests/test_business_brief_contract.py \
  tests/test_reasoning_canvas_report.py \
  tests/test_canvas_session_schema.py \
  tests/test_reasoning_graph_quality_eval.py \
  tests/test_opportunity_l2_business_quality_eval.py \
  -q

python3 skills/adapters/validate_skill_manifests.py
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check
```

---

## Release Gate

发布前必须满足：

```text
1. 所有测试通过。
2. Graph validator passed = true。
3. validEdgeRate >= 0.98。
4. actionTraceabilityRate >= 0.95。
5. opportunityTraceabilityRate >= 0.95。
6. proxyMisuseCount = 0。
7. illegalDirectActionEdgeCount = 0。
8. readyActionValidationCoverageRate >= 0.90。
9. blocked action 不得出现在正式行动区。
10. business brief 和 static card report 均可生成。
```

---

# 4. 推荐实施顺序

```text
1. Chunk 8：Evidence Usage Guard 增强
2. Chunk 9：Opportunity Confidence Model 固化
3. Chunk 10：GAP Taxonomy 与 GAP -> Action Mapping
4. Chunk 11：Reasoning Canvas Graph Builder
5. Chunk 12：Graph Validator
6. Chunk 13：Action Deriver
7. Chunk 14：Static Card Report
8. Chunk 15：Canvas Overlay Schema
9. Chunk 16：L2 / Graph Quality Eval 升级
10. Chunk 17：E2E 回归与发布门禁
```

理由：

```text
先补 evidence usage，防止 Graph 构建时误用证据。
再固化 opportunity confidence，保证 opportunity node 可解释。
再固化 GAP -> Action，保证 action node 合法。
然后生成 Graph 和 Validator。
再做 Action Deriver 和 Static Report。
最后把评估和发布门禁接上。
```

---

# 5. 关键验收样例

建议至少使用 3 个 case 做回归：

## Case 1：假发 / 通勤修饰发缝

目标验证：

```text
direct demand evidence -> proof gap -> main image proof update
```

期望结果：

```text
机会 scoreBand = A/B
动作状态 = proof_ready 或 action_ready
主图证明动作可以生成
```

---

## Case 2：桌垫 / 防水防油真实买家秀场景

目标验证：

```text
content heat / visual promise 不能直接证明需求
必须有评论/评价/问答/交易证据才能升级
```

期望结果：

```text
proxy-only 情况下 scoreBand <= C
动作状态 = data_needed
不能直接生成正式主图动作
```

---

## Case 3：窗帘 / 遮光奶油风租房快速安装场景

目标验证：

```text
scenario lane + product capability gap -> sample validation / SKU development brief
```

期望结果：

```text
如果我方无 SKU 承接，则不能只生成表达优化动作
必须生成 product capability / SKU 补位类动作
```

---

# 6. 产物目录建议

```text
projects/{project_id}/opportunity_tasks/{task_id}/
  evidence/
    evidence_pack.json
  insight/
    normalized_fact_matrix.json
    insight_findings.json
    social_persona_segments.json
  opportunity/
    opportunity_vector_optimizer.json
    action_candidate_matrix.json
    action_quality_report.json
  reasoning/
    reasoning_canvas_graph.json
    reasoning_canvas_graph_validator_report.json
    action_derivation_result.json
    reasoning_canvas_report.md
    reasoning_canvas_report.html
    canvas_session.example.json
  business/
    business_brief.md
    business_brief.html
  evaluation/
    reasoning_graph_quality_report.json
    l2_business_quality_report.json
    l2_business_quality_report.md
```

---

# 7. 本阶段完成后的能力边界

完成后，洞察助手将具备：

```text
1. 统一事实模型。
2. 事实可计算视图。
3. 机器洞察发现。
4. 机会向量计算。
5. 机会可信度解释。
6. GAP 标准化诊断。
7. 动作候选对象化。
8. 动作质量独立评估。
9. 推理链 Card Graph。
10. Graph 合法性校验。
11. Action Deriver 动态推导。
12. 静态机会链报告。
13. Canvas Overlay 预留。
14. L2 / Graph Quality 质量闭环。
```

这时系统已经从“洞察报告生成器”升级为：

```text
可审计、可解释、可派工、可验证的机会推理机器。
```

---

# 8. 暂不做的内容

本阶段不做：

```text
1. 完整动态拖拽画布前端。
2. 多用户协同编辑。
3. 手动 edge 的复杂冲突解决。
4. LLM 实时重推理。
5. 自动执行到平台发布。
6. 投放预算自动优化。
7. 多任务跨项目 opportunity memory。
```

这些属于后续 P4 / P5。

---

# 9. 下一阶段预告：P4 动态画布与人机协同

P3 完成后，P4 可以进入：

```text
1. Next.js Reasoning Canvas 页面。
2. 左侧 Card Library。
3. 中间 Graph Canvas。
4. 右侧 Active Path Inspector。
5. Action Preview Panel。
6. 用户启用/禁用证据。
7. 用户保存路径 A/B。
8. Action Deriver 实时刷新。
9. 生成 execution brief。
```

P4 的前提是 P3 的 Graph 和 Static Card Report 已经稳定，否则画布只会变成好看的白板。

---

# 10. Agentic Worker 执行提示

建议 AI-coding 工具严格按以下方式执行：

```text
1. 每个 Chunk 单独开分支或独立提交。
2. 每个 Chunk 先写 failing test。
3. 每个 builder 都必须支持 --artifact-root。
4. 每个新增 artifact 都必须有 schema 或 contract test。
5. 不允许为了测试通过伪造业务判断。
6. 不允许修改上游 artifact 的语义。
7. legacy fallback 可以保留，但必须输出 warning。
8. 每轮提交后跑对应 chunk tests。
9. 每三个 chunk 跑一次 E2E。
10. 最后跑 Full Test Plan 和 manifest loader check。
```

---

## 附录 A：最小可交付版本

如果时间有限，P3 最小闭环只做以下 5 个：

```text
1. Chunk 9：Opportunity Confidence Model
2. Chunk 10：GAP -> Action Mapping
3. Chunk 11：Reasoning Canvas Graph Builder
4. Chunk 12：Graph Validator
5. Chunk 14：Static Card Report
```

最小验收：

```text
1. 能生成 reasoning_canvas_graph.json。
2. 能生成 graph validator report。
3. 能生成 reasoning_canvas_report.md/html。
4. action node 都能追溯到 gap node。
5. trend / keyword / visual proxy 不能直接生成 action。
```

---

## 附录 B：推荐文件清单

```text
skills/core/evidence-pack/scripts/build_evidence_pack.py
skills/core/evidence-pack/SKILL.md
skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py
skills/core/opportunity-action-plan/config/gap_action_mapping.yaml
skills/core/opportunity-action-plan/scripts/build_action_candidate_matrix.py
skills/core/opportunity-action-plan/scripts/build_action_quality_report.py
skills/core/opportunity-action-plan/scripts/build_action_derivation_result.py
skills/core/opportunity-reasoning-report/scripts/build_reasoning_canvas_graph.py
skills/core/opportunity-reasoning-report/scripts/validate_reasoning_canvas_graph.py
skills/core/opportunity-reasoning-report/scripts/build_reasoning_canvas_report.py
skills/core/opportunity-reasoning-report/schemas/reasoning_canvas_graph.schema.json
skills/core/opportunity-reasoning-report/schemas/canvas_session.schema.json
skills/core/opportunity-reasoning-report/config/edge_legality_matrix.yaml
skills/shared/eval/scripts/build_run_eval_report.py
skills/shared/eval/metrics_schema.py
```

---

## 附录 C：推荐测试清单

```text
tests/test_evidence_usage_guard.py
tests/test_opportunity_confidence_model.py
tests/test_gap_action_mapping.py
tests/test_reasoning_canvas_graph.py
tests/test_reasoning_canvas_graph_validator.py
tests/test_action_deriver.py
tests/test_reasoning_canvas_report.py
tests/test_canvas_session_schema.py
tests/test_reasoning_graph_quality_eval.py
```

---

## 附录 D：核心判断

本阶段的核心不是“让报告更漂亮”，而是让系统具备以下能力：

```text
一条机会为什么成立？
哪些证据是直接证据？
哪些证据只是 proxy？
当前最大的 GAP 是什么？
这个 GAP 能转成什么动作？
这个动作为什么 ready / degraded / blocked？
用户禁用某条证据后，动作为什么变化？
所有判断能否追溯到 sourceRefs / evidenceRefs？
```

如果这些问题能被稳定回答，洞察助手就真正进入了“机会推理机器”的阶段。
