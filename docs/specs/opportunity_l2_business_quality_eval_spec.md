# L2 业务质量评估规范

日期：2026-06-10  
适用范围：机会卡、动作卡、业务简报的单轮业务质量评估  
核心目标：用少量稳定指标判断「这一轮机会洞察是否值得业务使用」。

## 1. 设计原则

L2 业务质量层不评价系统是否跑通，也不替代 schema、引用反查和跨任务稳定性评估。它只回答两个业务问题：

1. 这一轮是否发现了值得业务认真看的、彼此不同的机会？
2. 这些机会是否能转成具体、可执行、可验证的动作？

因此，L2 指标必须分层：

```text
Gate                前置门槛，不通过则本轮 L2 不出有效结论
First-principle     第一性指标，决定 L2 主结论
Key diagnostics     解释第一性指标为什么高/低
Observability       仅记录趋势，不参与主红绿灯
```

## 2. 指标分层

### 2.1 Gate：前置门槛

#### `inputFreshnessPass`

定义：最终机会与动作产物是否消费了最新关键上游事实。

公式：

```text
inputFreshnessPass =
  downstream artifacts are newer than all declared upstream artifacts
  AND lineage refs / hashes match
```

关键依赖：

```text
EvidencePack 2.0
normalized_fact_matrix
insight_findings
lane_evidence_matrix
opportunity_vector_matrix
score_gate_result
opportunity_optimization_result
action_candidate_matrix
action_quality_report
business_brief
```

判定：

```text
true  = 本轮 L2 指标可信
false = 本轮 L2 只作为诊断，不作为优化效果结论
```

### 2.2 First-principle Metrics：第一性指标

#### `validDistinctOpportunityCount`

定义：本轮发现的有效且彼此独立的机会数量。

公式：

```text
validDistinctOpportunityCount =
count(distinct opportunityIdentityKey)
where opportunity is qualified
```

`qualified` 条件：

```text
score >= 70
businessReadiness = validated
非 proxy-only
evidenceGroundingPass = true
无 fatal reverse evidence
不是 duplicateVariant
```

`opportunityIdentityKey` 组成：

```text
categoryId
demandClusterId
audienceLaneKey
scenarioLaneKey
hairProblemLaneKey
painJobFingerprint
craftLaneKey or styleLaneKey
competitionGapType
```

阈值：

```text
0    = 红灯
1    = 黄灯，可出报告但机会空间偏窄
>= 2 = 绿灯
```

当前 WIG 诊断值：

```text
validDistinctOpportunityCount = 1
```

#### `actionReadyOpportunityRate`

定义：有效独立机会中，至少有一张可展示动作卡的机会占比。可展示动作卡指 readiness in `{action_ready, proof_ready}`；`data_needed / blocked` 只能进入待补材料或基础诊断任务。

公式：

```text
actionReadyOpportunityRate =
valid opportunities with at least one rendered action card
where readiness in {action_ready, proof_ready}
/
validDistinctOpportunityCount
```

`action_ready` 条件：

```text
有明确动作对象
有明确动作类型
有动作专属 evidenceBundle
有执行边界
有验证指标或退出条件
```

`proof_ready` 条件：

```text
有明确动作对象
有明确动作类型
有动作专属 evidenceBundle 或明确 missingProofTasks
有需补数据或补素材清单
有可先推进的小样本验证边界
不能包装成可放大动作
```

阈值：

```text
0        = 红灯
0.5~0.7  = 黄灯
>= 0.7   = 绿灯
```

当前 WIG 诊断值：

```text
actionReadyOpportunityRate = 0
```

原因：当前动作卡有状态、边界和数据要求，但尚无严格的动作级 `actionEvidenceBundle`。

### 2.3 Key Diagnostics：关键诊断指标

关键诊断指标只解释第一性指标，不再单独扩张成新的主红绿灯。

| 指标 | 解释对象 | 公式 | 当前 WIG 诊断值 |
|---|---|---|---:|
| `qualifiedOpportunityRate` | 有效机会是否足够 | `qualifiedOpportunityCount / candidateOpportunityCount` | `1/3 = 0.333` |
| `distinctOpportunityRate` | 机会是否重复 | `distinct opportunityIdentityKey count / candidateOpportunityCount` | `1/3 = 0.333` |
| `evidenceGroundingRate` | 证据是否完整 | `groundedOpportunityCount / qualifiedOpportunityCount` | `1/1 = 1.0*` |
| `reverseEvidenceCoverageRate` | 风险是否可见 | `opportunitiesWithReverseEvidence / opportunitiesExpectedToHaveReverseEvidence` | `1/1 = 1.0*` |
| `actionSpecificityRate` | 动作依据是否专属 | `actionCardsWithActionEvidenceBundle / visibleActionCardCount` | `0/6 = 0` |

`*`：当前 `inputFreshnessPass=false`，所以这些值只能作为旧轮次诊断值。

### 2.4 Observability：仅观测指标

以下指标仍可写入 `run_eval_report.json`，但不参与 L2 主红绿灯：

```text
visibleOpportunityCount
duplicateVariantCount
duplicateByLaneOverlapRate
proxyOnlyCandidateCount
ownCoverageFalseOpportunityCount
executableActionRate
allActionsHaveExecBoundary
allActionsHaveDataRequirements
productCardCount
seedHitRate
emergentRate
mixedRate
scoreExplainabilityRate
personaTfIdfCoverageRate
linkVariantOrthogonalityRate
targetObjectSpecificityRate
validationMetricCoverageRate
missingDataExplicitRate
reusedRationaleRate
standaloneActionLeakageCount
```

其中 `executableActionRate` 降级为结构诊断：它只能说明动作卡结构完整，不能证明动作卡已有动作级专属依据。

## 3. 当前 WIG 一轮结论

当前产物时间显示：

```text
social_persona_segments: 2026-06-09 13:29
lane_evidence_matrix:   2026-06-09 08:33
optimizer_result:       2026-06-09 08:33
business_brief:         2026-06-09 12:27
```

所以：

```text
inputFreshnessPass = false
```

当前诊断值：

```text
validDistinctOpportunityCount = 1
actionReadyOpportunityRate = 0

qualifiedOpportunityRate = 0.333
distinctOpportunityRate = 0.333
evidenceGroundingRate = 1.0*
reverseEvidenceCoverageRate = 1.0* / run_eval_report 口径待统一
actionSpecificityRate = 0
```

L2 结论：

```text
L2 failed
```

失败原因：

1. 最新画像没有进入最终机会链路。
2. 有效机会只有 1 个，机会空间偏窄。
3. 3 张候选机会 lane 签名相同，多样性不足。
4. 动作卡缺少动作级 `actionEvidenceBundle`。

## 4. 优化动作映射

### P0：端到端新鲜度与评估口径统一

目标指标：

```text
inputFreshnessPass
reverseEvidenceCoverageRate
```

优化动作：

- 为 `evidence_pack / social_persona_segments / shelf_candidates / lane_evidence_matrix / opportunity_optimization_result / business_brief` 建立 lineage。
- 每个关键产物记录 `upstream.path / upstream.sha256 / upstream.createdAt`。
- `build_run_eval_report.py` 增加 freshness 检查。
- 统一 `reverseEvidenceCoverageRate` 的计算来源，避免同一轮 `run_eval_report=0.0` 但 optimizer=1.0。

验收目标：

```text
inputFreshnessPass: false -> true
reverseEvidenceCoverageRate: run_eval_report 与 optimizer 口径一致
```

### P1：事实归一 + 赛道驱动机会发现

目标指标：

```text
validDistinctOpportunityCount
qualifiedOpportunityRate
distinctOpportunityRate
evidenceGroundingRate
```

优化动作：

- 新增 `normalized_fact_matrix.json`，统一内容、评论、画像、关键词、货架、竞品、自有商品事实。
- 新增 `insight_findings.json`，沉淀需求集中、场景偏好、购买顾虑、货架空白、竞品参照、自有覆盖。
- `opportunity-vector-optimizer` 从 lane space 生成候选，不再主要从 `candidateOpportunityCards` 反推。
- 增加 `opportunityIdentityKey`，同 identityKey 的机会合并为变体。
- 消费 XHS 画像中的 `tfIdfScore / audienceProfileDistribution / negativeExpressionStats`。

验收目标：

```text
validDistinctOpportunityCount: 1 -> >= 2
distinctOpportunityRate: 0.333 -> >= 0.70
qualifiedOpportunityRate: 稳定 >= 0.30
```

### P2：动作卡事实绑定与可执行性升级

目标指标：

```text
actionReadyOpportunityRate
actionSpecificityRate
```

优化动作：

- 为每张动作卡新增 `actionEvidenceBundle`。
- 按 action type 绑定不同事实：
  - 标题卡：标题词、搜索词、首图、点击、加购、成交。
  - 视觉卡：真人前后、网底近景、买家秀、镜头素材。
  - 详情页卡：自有 9 图、竞品 9 图、证明顺序。
  - 链接卡：SKU、变量、上架时间、点击/加购/成交/退款。
  - 新品/改品卡：样品、成本、评价、退款、复购、竞品结构。
- 动作对象拆分为低销售自有款、自有高销款、竞品标杆、待补证材料。
- `business_brief` 只展示 action-ready 或 proof-ready 的动作，不把模板化动作包装成可放大动作。

验收目标：

```text
actionSpecificityRate: 0 -> >= 0.70
actionReadyOpportunityRate: 0 -> >= 0.70
```

## 5. 每轮 L2 报告格式

每轮优化后，L2 报告必须只展示三层：

```text
Gate:
  inputFreshnessPass

First-principle:
  validDistinctOpportunityCount
  actionReadyOpportunityRate

Key diagnostics:
  qualifiedOpportunityRate
  distinctOpportunityRate
  evidenceGroundingRate
  reverseEvidenceCoverageRate
  actionSpecificityRate
```

推荐输出：

```text
eval/l2_business_quality_report.json
eval/l2_business_quality_report.md
```

`run_eval_report.json` 可以继续保留全量 diagnostics，但业务评审默认阅读 `l2_business_quality_report.md`。

## 6. 与现有文档的关系

- `docs/opportunity-quality-layer-review.md` 是技术评审与演进记录。
- `docs/opportunity_eval_optimization_review.md` 是旧版优化评审，后续应降级为历史背景。
- 本文档是 L2 业务质量评估的 canonical spec；若其他文档与本文冲突，以本文为准。
