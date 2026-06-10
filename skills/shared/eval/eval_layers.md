# 分层评估金字塔（Eval Layers）

每次跑链路或修改 skill 后，用本文件定义的五层尺子衡量「这次改的好还是坏」。每层独立可跑、独立红绿灯，上层失败不掩盖下层失败。

## 总览

```text
L0  进程层        能跑通 / 产物覆盖 / qualityEval 全 pass / 跨租户不变量
L1  契约层        schema round-trip / 引用反查 / 中性化黑名单 / fallback 一致性
L2  业务质量层     机会向量 / 假设命中 / gate 合理性 / lane 粒度       <- 改 skill 后最敏感
L3  跨次稳定性     与 golden_baselines/<fixtureId>/ 的 diff（含阈值）
L4  跨任务长期     experiment-feedback 回流后的命中率（多次任务历史）
```

## L0 进程层

| 指标 | 含义 | 来源 |
|---|---|---|
| `chainExitCodeAllZero` | 全链工具调用零异常返回 | shell 退出码 |
| `artifactCoverageRate` | A 类必有产物存在率 | `cross_industry_acceptance.md` A 段 |
| `qualityEvalOverallPassRate` | 各 skill 产物 `qualityEval.overallPass=true` 比例 | 每个产物根 |
| `crossTenantInvariantsPass` | I1-I7 全通过 | `examples/cross-tenant-smoke/expected/invariants.md` |

A 类产物清单（与 `cross_industry_acceptance.md` 对齐）：

```text
strategy/resolved_parameter_pack.json
strategy/analysis_strategy_trace.json
reasoning/demand_signals.json
reasoning/trend_signals.json
reasoning/visual_hypotheses.json
reasoning/shelf_fit_report.json
insight/insight_report.json
insight/candidate_opportunity_cards.json
insight/opportunity_evaluation_matrix.json
insight/opportunity_optimization_result.json    # vector-optimizer
insight/opportunity_vector_matrix.json          # vector-optimizer
insight/lane_evidence_matrix.json               # vector-optimizer
opportunity/score_gate_result.json
blueprints/execution_blueprint.json
plans/opportunity_action_plan.json
```

红灯阈值：

```text
artifactCoverageRate < 1.0
qualityEvalOverallPassRate < 1.0
chainExitCodeAllZero == false
crossTenantInvariantsPass == false
```

## L1 契约层

| 指标 | 含义 | 触发依赖 |
|---|---|---|
| `schemaConformanceRate` | 8 个核心产物 round-trip 合规率 | 优化 3 落地后才升级；当前先用 validate_*.py 输出 |
| `crossArtifactRefResolveRate` | candidate.signalIds → reasoning 反查率 | `cross_industry_acceptance.md` C 段 |
| `neutralityBlacklistHits` | 品类语 / 客户名 / 视觉 enum 在不应出现的产物里裸露次数 | B 段 |
| `fallbackFlagsConsistency` | `analysis_strategy_trace.fallbackFlags` 与 plan 摘要一致 | A 段 |

红灯阈值：

```text
schemaConformanceRate < 1.0
neutralityBlacklistHits > 0
crossArtifactRefResolveRate < 0.95
```

## L2 业务质量层（改 skill 后最敏感）

```text
opportunityQuality:
  validatedOpportunityCount             从 opportunity_optimization_result.metrics
  duplicateOpportunityRate              同上
  reverseEvidenceAttachedRate           opportunity_vector_matrix.quality
  ownCoverageFalseOpportunityCount      opportunity_optimization_result.metrics
  visibleOpportunityCount               同上
  proxyOnlyCandidateCount               同上
  duplicateByLaneOverlapRate            同上

hypothesisCoverage:                     依赖优化 2 落地
  linkedHypothesisRate                  candidate 命中预定义 hypothesis 比例
  noveltyRate                           涌现但未命中 hypothesis 比例
  dormantHypothesisCount                hypothesis 强但本次证据不足，应触发补采集

gateRationality:
  activeGateAlignment                   resolved_parameter_pack.activeGates ⊇ score_gate.triggeredGates
  blockedRate                           score_gate decision=block 比例
  scoreExplainabilityRate               每个 ranked card 都能追到 dimensionWeights 来源

laneGranularity:
  laneCoverageRate                      lane_evidence_matrix.quality
  validatedLaneCoverageRate             opportunity_optimization_result.metrics
  laneCandidateCount                    同上

themeProvenance:
  seedHitRate                           candidate.themeProvenance.origin=seed 比例
  emergentRate                          origin=emergent 比例
  mixedRate                             origin=mixed 比例
```

红灯阈值（示例，可在 `baseline_fixtures.md` 按 fixture 微调）：

```text
duplicateOpportunityRate > 0.30
reverseEvidenceAttachedRate < 0.50
validatedOpportunityCount == 0
ownCoverageFalseOpportunityCount > 0       <- own product 被误标为新品方向
```

## L3 跨次稳定性层

每次跑完链路自动 diff `golden_baselines/<fixtureId>/`：

```text
opportunityCountDelta
duplicateRateDelta                      退化阈值 +0.10
validatedRateDelta                      退化阈值 -0.10
linkedHypothesisRateDelta              依赖优化 2
identityRetentionRate                   依赖优化 1：identityKey 跨 stage 存活率
artifactsDigestDiff                     除 timestamp / createdAt 外的产物指纹差异
```

红灯阈值：

```text
duplicateRateDelta > +0.10
validatedRateDelta < -0.10
identityRetentionRate < 0.95            优化 1 落地后启用
artifactsDigestDiff has unexplained breakage
```

`promote_baseline.py` 是显式人工把关入口，不自动覆盖。

## L4 跨任务长期效果层

```text
hypothesisPriorAccuracy                 priorConfidence=high 的 hypothesis 最终被 validated 比例
noveltyToMemoryConversionRate           novelty 机会被 promote 进 memory 比例
memoryToNextHypothesisHitRate           memory 项 promote 成下次 hypothesis 后真的命中比例
```

依赖优化 2 闭环 + 多次任务历史，最后接入。当前阶段不计算。

## 红绿灯优先级

```text
L0 红 -> 直接阻断后续判断（链路都没跑通）
L1 红 -> 阻断发版与新行业接入
L2 红 -> 改动可能伤了机会质量，需要回滚或解释
L3 红 -> 行为漂移，要么 promote_baseline，要么修复
L4 红 -> 长期策略调整信号，不阻断单次发布
```

## 入口约定

```text
代码侧 CI:
  scripts/run_code_change_eval.sh
  在固定 fixture 上跑全链 -> build_run_eval_report.py -> diff_against_baseline.py
  退出码非 0 表示任意层红灯

资产侧 onboarding:
  scripts/run_asset_eval.sh <tenantId>
  跑到 L2，不要求 L3（新接入没有 baseline 可比）
```