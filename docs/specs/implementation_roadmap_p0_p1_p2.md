# P0 / P1 / P2 实施路线图（任务包评估版）

> Status: canonical implementation roadmap
> Audience: skill maintainer, eval owner, brief renderer owner
> Companion specs:
> - `docs/specs/opportunity_l2_business_quality_eval_spec.md`（L2 评估口径）
> - `docs/specs/unified_evidence_model_p1_design.md`（P1 统一事实模型）
> - `docs/specs/action_card_evaluation_p2_design.md`（P2 动作卡评估）
> Related: `docs/specs/opportunity_pipeline_p1_p2_implementation_plan.md`（chunk 视角的早期实施稿，二者互补不冲突）

## 0. 文档定位

本文件是上述三份 canonical spec 的实施分册，回答「按哪种粒度落地、用什么指标判定每一步是否完成」。

约束：

- 不引入新的设计；任何与 spec 冲突处以 spec 为准。
- 不替代旧的 chunk 计划；旧文档保留作为 chunk-level 开发剧本，本文件提供任务包级评估视角。
- 每个任务包必须挂一条可量化指标（来自 L2/P1/P2 spec），否则不进本文件。
- 任务包之间显式标注依赖；并行可行的会标 `parallel-with`。

## 1. 节奏与依赖总览

```mermaid
flowchart LR
  subgraph P0[P0 北极星可信前提]
    P0a[lineage 契约 + builder 写入]
    P0b[freshness gate + L2 字段]
    P0c[reverse coverage 单源]
    P0d[fixture 回归]
  end
  subgraph P1[P1 事实归一 + lane-first 发现]
    P1a[EvidencePack 2.0]
    P1b[normalized_fact_matrix]
    P1c[persona 入 pack]
    P1d[insight_findings]
    P1e[lane-first discovery + identityKey]
    P1f[verifiableActionCandidates]
  end
  subgraph P2[P2 动作卡事实绑定]
    P2a[action-evaluation skill 骨架]
    P2b[action_candidate_matrix]
    P2c[action_quality_report]
    P2d[blueprint/action-plan 改造]
    P2e[brief 渲染对齐]
    P2f[eval 接入 actionExecutability]
  end
  P0 --> P1 --> P2
  P0a --> P0b
  P0b --> P0d
  P0c --> P0d
  P1a --> P1b
  P1a --> P1c
  P1b --> P1d --> P1e --> P1f
  P2a --> P2b --> P2c
  P2c --> P2d
  P2c --> P2e
  P2c --> P2f
```

阶段目标对齐 NorthStar：

- P0 → 让 `inputFreshnessPass / reverseEvidenceCoverageRate` 可信，否则后续指标变化无法解释。
- P1 → 拉绿 `opportunityDiversityIndex`，提升 `opportunityTruthRate`。
- P2 → 拉绿 `actionExecutableRate`，关闭 `standaloneActionLeakage`。

## 2. 任务包格式约定

每个任务包字段如下：

- `scope`：触达的 skill / 文件 / 产物边界
- `inputs`：依赖的上游 artifact 或字段
- `outputs`：产出物（路径与新增字段）
- `change-points`：关键改动要点（不展开实现细节）
- `metric`：可量化验收指标（含阈值、来源 spec 章节）
- `verify`：验证命令或 grep 表达
- `depends-on / parallel-with`：任务依赖

任务编号 `TP-{phase}-{seq}`。

## 3. P0 阶段（北极星可信前提）

### TP-P0-1：lineage 契约与产物写入

- scope：契约层 + 7 个 builder 写盘末尾追加 `lineage.upstream[]`
- inputs：每个 builder 当前已读取的上游 artifact 路径列表
- outputs：每份产物 JSON 含 `lineage.upstream[]`，每项 `path / sha256 / generatedAt / artifactType`
- change-points：
  - 新建 `skills/shared/contracts/lineage.py`：`Lineage(upstream: list[UpstreamRef])` dataclass
  - 7 个 builder 写盘前 collect upstream 并写入：
    - `skills/core/evidence-pack/scripts/build_evidence_pack.py`
    - `skills/core/social-persona-segments/scripts/build_social_persona_segments.py`
    - `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py`
    - `skills/core/opportunity-score-gate/scripts/build_opportunity_score_gate.py`（跨可计算 / 推理两层，lineage 分两段）
    - `skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py`
    - `skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py`
    - `skills/core/opportunity-reasoning-report/scripts/build_business_brief.py`
- metric：`lineageBlockCoverageRate = 1.0`（7 个产物全部含 `lineage.upstream[]`，由 freshness 检查工具枚举）
- verify：`python3 skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation` 输出 `lineageBlockCoverageRate = 1.0`
- depends-on：无；parallel-with：TP-P0-3

### TP-P0-2：freshness gate 与 L2 schema 字段

- scope：`skills/shared/eval/scripts/build_run_eval_report.py` + `skills/shared/eval/metrics_schema.py`
- inputs：TP-P0-1 写入的 `lineage.upstream[]`
- outputs：L2 报告新增 `inputFreshnessPass: bool` / `staleArtifactCount: int` / `staleArtifacts: list[str]`
- change-points：
  - 新增 `_compute_input_freshness(root)`：递归比对 `tProd(downstream) > tProd(upstream)` 且 `sha256 ∈ upstream.refs`
  - `inputFreshnessPass` 作为 L2 Gate；不通过则 NorthStar 不出分（标记 `not_available`）
- metric：`inputFreshnessPass = true`（WIG 与 children_desk_mat 两个 fixture）
- verify：见 TP-P0-1
- depends-on：TP-P0-1

### TP-P0-3：reverseEvidenceCoverageRate canonical helper

- scope：消除 `build_run_eval_report.py` 与 `build_opportunity_vector_optimizer.py` 重复实现
- inputs：现有两处分散计算逻辑
- outputs：`skills/shared/eval/reverse_coverage.py`，对应 L2 spec §2.5 公式与 `shouldHaveReverseSet` 判定
- change-points：两边都从此处 import；保留 1 周双跑，diff 写入 observability，确认一致后下线旧实现
- metric：同一 fixture 同一轮内 `run_eval_report.reverseEvidenceCoverageRate == optimizer.reverseEvidenceCoverageRate`（数值 diff = 0）
- verify：`python3 skills/shared/eval/scripts/diff_against_baseline.py` 报 `reverseCoverageConsistencyPass = true`
- depends-on：无；parallel-with：TP-P0-1 / TP-P0-2

### TP-P0-4：P0 整体回归

- scope：跑通 WIG 与 children_desk_mat 两个 fixture，比对 baseline
- inputs：TP-P0-1 / 2 / 3 完成后的产物
- outputs：更新后的 `skills/shared/eval/golden_baselines/wig` / `children_desk_mat` 元信息
- metric：`L0.artifactCoverageRate ≥ 0.9`（不退化）；`inputFreshnessPass = true`；`reverseCoverageConsistencyPass = true`
- verify：`python3 skills/shared/eval/scripts/promote_baseline.py --reason "P0 freshness landed" --reviewer <name>`
- depends-on：TP-P0-1 / TP-P0-2 / TP-P0-3

## 4. P1 阶段（事实归一 + 赛道驱动机会发现）

### TP-P1-1：EvidencePack 2.0 字段扩展

- scope：`skills/core/evidence-pack/scripts/build_evidence_pack.py` + 新建 `skills/shared/contracts/evidence_pack.py` dataclass
- inputs：现有 evidence block 字段
- outputs：每个 evidence block 新增 `signalRole / proofPower / joinKeys / quality / visibilityPolicy`，对齐 P1 spec §3.2
- change-points：
  - 保留 v1 旧字段不动；mapper 层只补字段，不改原始 facts
  - XHS 画像只能进 `audienceLaneSupport / scenarioPreference / contentExpressionPreference`
  - keyword/shelf/metric 只能作为 `trendProxy / shelfCoverage / ownCoverage` 等 proxy/context/reverse 角色，不得进入 `verifiedDemand`
  - 自有覆盖 / 退款 / 转化弱项进 `reverse`
- metric：`proxyOnlyFactCount + directDemandFactCount + reverseFactCount = totalEvidenceCount`（字段全标注，无未分类）
- verify：`python3 skills/core/evidence-pack/scripts/build_evidence_pack.py --artifact-root <wig>`，产物 `quality` 节点全字段非空
- depends-on：P0 全部完成

### TP-P1-2：normalized_fact_matrix 产物

- scope：新建 `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py`，挂在 evidence-pack SKILL chain 后段（不新建 skill）
- inputs：`evidence/evidence_pack.json` v2
- outputs：`insight/normalized_fact_matrix.json`，字段对齐 P1 spec §5（`factRows / entityIndex / laneTermIndex / proofPowerSummary / quality`）
- change-points：仅做分组重组，不重新判断事实真伪
- metric：`quality.missingJoinKeyCount = 0`（WIG fixture 内所有 fact 都能命中至少一个 joinKey）
- verify：`jq '.quality' insight/normalized_fact_matrix.json` 输出 `missingJoinKeyCount = 0`
- depends-on：TP-P1-1

### TP-P1-3：persona 摄入到 evidence-pack

- scope：删除 `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` 内 `_load_persona` 旁路，改由 evidence-pack 主体摄入
- inputs：`insight/social_persona_segments.json`
- outputs：evidence-pack 内 `AggregateEvidence(signalRole=audienceLaneSupport|scenarioPreference|contentExpressionPreference)` block；vector-optimizer 不再直接读 persona
- change-points：保留 1 周兼容 fallback；摄入失败时回滚旁路并写 `staleArtifacts`
- metric：`vectorOptimizerPersonaSideloadCount = 0`
- verify：`rg '_load_persona|social_persona_segments\.json' skills/core/opportunity-vector-optimizer | wc -l` 输出 0
- depends-on：TP-P1-1；parallel-with：TP-P1-2

### TP-P1-4：insight_findings 产物

- scope：`skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` 内拆出 `discover_findings(matrix)` 子流程
- inputs：`insight/normalized_fact_matrix.json`
- outputs：`insight/insight_findings.json`，类型集合见 P1 spec §6（demandConcentration / scenarioPreference / purchaseBarrier 等 12 类）
- change-points：keyword/shelf 只进 `keywordDemandSignals / shelfGapFindings`，不进 direct demand；不输出机会分数；不输出动作卡
- metric：WIG fixture 至少产出 `purchaseBarriers ≥ 1` 且 `keywordDemandSignals ≥ 3`
- verify：`jq '.purchaseBarriers | length, .keywordDemandSignals | length' insight/insight_findings.json`
- depends-on：TP-P1-2
- explicit TODO：`TP-P1-4a-1` 需求词抽取清洗与业务词优先级。`demandConcentrations` 必须过滤表情/语气 token（如 `流泪、黑脸、捂脸、泪奔、黄脸祈祷`），优先输出业务需求词（如 `怕假发感、厚重、不自然、色差、遮白发、高颅顶、发缝、轻薄、购买入口`），并输出 `businessDemandTerms[] / filteredNoiseTerms[] / termEvidenceStats[]`。

### TP-P1-5：lane-first opportunity discovery + identityKey

- scope：vector-optimizer Discover 阶段重写
- inputs：`strategy/lane_taxonomy_resolved.json` + `insight/lane_evidence_matrix.json` + `insight/insight_findings.json` + `insight/normalized_fact_matrix.json`
- outputs：`opportunity_optimization_result.json` 中候选标 `sourceMode ∈ {lane_space_discovery, lane_enriched_from_candidate_cards}`；legacy `candidateOpportunityCards` 降为 recall anchors
- change-points：
  - Optimize 阶段实现 `opportunityIdentityKey`（P1 spec §9）：`demandCluster + audienceLane + scenarioLane + hairTypeLane + craftLane + styleLane + shelfGap + ownCoverage`
  - audience/scenario 全 unknown 不计 valid distinct（与 L2 spec §2.2 对齐）
- metric：
  - `validDistinctOpportunityCount ≥ 2`（WIG，从 1 提升）
  - `distinctOpportunityRate ≥ 0.70`（从 0.333 提升）
  - `legacyCardDerivedCandidateRate ≤ 0.50`
  - `qualifiedOpportunityRate` 不低于当前 baseline（无退化）
- verify：`build_run_eval_report.py` 输出对应字段
- depends-on：TP-P1-4

### TP-P1-6：verifiableActionCandidates 内生

- scope：vector-optimizer 输出每个 validated opportunity 的 `verifiableActionCandidates[]`
- inputs：TP-P1-5 产物
- outputs：每张机会卡含 `verifiableActionCandidates[]`，字段见 P2 spec §4（`actionType / targetObjectIntent / validationMetricIntent / exitCriteriaIntent / requiredEvidenceRoles`），但不生成完整动作卡
- metric：`validatedOpportunityWithCandidateRate = 1.0`（每个 validated 都有 ≥ 1 个 candidate）
- verify：`jq '[.opportunities[] | select(.status=="validated") | (.verifiableActionCandidates | length > 0)] | all'` 返回 `true`
- depends-on：TP-P1-5

## 5. P2 阶段（动作卡事实绑定）

### TP-P2-1：action-evaluation skill 骨架

- scope：新建 `skills/reasoning/action-evaluation/`，结构与 `skills/reasoning/opportunity-execution-blueprint` 同型
- inputs：无（骨架）
- outputs：`SKILL.md / openclaw.yaml / scripts/build_action_evaluation.py / scripts/validate_action_evaluation.py / templates/`
- metric：`python3 skills/adapters/validate_skill_manifests.py` 通过；新 skill 在 `skills/adapters/hermes_loader.py --check` 与 `openclaw_loader.py --check` 中可见
- depends-on：P1 全部完成

### TP-P2-2：action_candidate_matrix 产物

- scope：实现 `build_action_evaluation.py` 第一段
- inputs：`opportunity_optimization_result.json`（含 `verifiableActionCandidates`）+ `evidence_pack.json` + `normalized_fact_matrix.json` + `score_gate_result.json`
- outputs：`opportunity/action_candidate_matrix.json`，字段对齐 P2 spec §5（`actionId / opportunityId / actionType / targetObjects / benchmarkObjects / actionEvidenceBundle / dataRequirements / analysisNeeded / executionBoundary / validationMetric / exitCriteria / readinessSeed`）
- change-points：`actionEvidenceBundle` 五段（`opportunityEvidenceRefs / actionSpecificEvidenceRefs / targetObjectRefs / benchmarkObjectRefs / reverseEvidenceRefs`）按 `actionType` 分派表填充；缺失项落 `missingProofTasks`
- metric：`actionEvidenceBundleCompleteRate ≥ 0.90`（动作卡 opportunity+actionSpecific 两段同时非空率）
- verify：`jq '[.actions[].actionEvidenceBundle | (.opportunityEvidenceRefs|length>0) and (.actionSpecificEvidenceRefs|length>0)] | (map(select(.))|length) / length' opportunity/action_candidate_matrix.json`
- depends-on：TP-P2-1

### TP-P2-3：action_quality_report 产物

- scope：实现 `build_action_evaluation.py` 第二段
- inputs：`opportunity/action_candidate_matrix.json`
- outputs：`opportunity/action_quality_report.{json,md}`，readiness ∈ `{action_ready, proof_ready, data_needed, blocked}`
- change-points：`action_ready` 严格定义 = `validationMetric AND exitCriteria`（与 L2 spec §2.2 一致）；`actionReadyOpportunityRate` 分母按 `opportunityIdentityKey` 去重
- metric（WIG fixture）：
  - `actionReadyOpportunityRate ≥ 0.70`（从 0 提升）
  - `actionSpecificityRate ≥ 0.70`（从 0 提升）
  - `standaloneActionLeakageCount = 0`
  - `reusedRationaleRate ≤ 0.30`
- verify：`build_run_eval_report.py` 集成后字段直读
- depends-on：TP-P2-2

#### TODO TP-P2-3c：action-specific evidence separation

- scope：`skills/reasoning/action-evaluation/scripts/build_action_evaluation.py` 的证据分派与 `action_quality_report` 诊断。
- inputs：`opportunity/action_candidate_matrix.json`、`evidence/evidence_pack.json`、`insight/normalized_fact_matrix.json`。
- outputs：
  - `action_quality_report.actions[].actionSpecificityStatus` 更严格区分 `action_specific / needs_action_specific_proof / copied_from_opportunity_evidence`。
  - `action_quality_report.diagnostics.overlapActions[]` 列出 `actionId / actionType / overlapRefs / missingActionSpecificProofRoles / recommendedFix`。
  - `action_quality_report.metrics.actionEvidenceOverlapRate` 继续保留，并作为 P2-5 前置质量门槛。
- change-points：
  - `opportunityEvidenceRefs` 只能解释“为什么有这个动作意图”，不能替代 `actionSpecificEvidenceRefs`。
  - 当 `actionSpecificEvidenceRefs` 与 `opportunityEvidenceRefs` 存在交集，且没有额外动作专属证据时，该动作不得算 `action_specific`。
  - 标题、主图、详情页、内容脚本、链接裂变、新品/改品分别定义动作专属 proof roles：
    - 标题：标题/首屏承接、搜索词、点击/加购/成交对比。
    - 主图：主图素材、真人前后对比、发缝/边缘/网底/厚薄等视觉证明。
    - 详情页：自有/竞品 9 图或 9 模块证明顺序、评价/退款/咨询原因。
    - 内容脚本：用户原话、镜头素材、评论场景、购买入口/CTA。
    - 链接裂变：链接组、SKU/价格/主图/标题分组、点击/加购/成交/退款指标。
    - 新品/改品：样品/SKU、可改点、竞品结构、评价/退款/复购证据。
- metric：
  - `actionEvidenceOverlapRate ≤ 0.10`
  - `actionSpecificityRate ≥ 0.85`
  - `copiedFromOpportunityEvidenceCount = 0`
- verify：
  - `pytest tests/test_action_evaluation_skill_contract.py -q`
  - `jq '.metrics.actionEvidenceOverlapRate, .metrics.actionSpecificityRate' opportunity/action_quality_report.json`
- blocks：建议在 TP-P2-5 前完成，否则业务简报行动依据仍可能重复。

#### TODO TP-P2-3d：readiness strictness calibration

- scope：`skills/reasoning/action-evaluation/scripts/build_action_evaluation.py` 的 readiness 判定。
- inputs：`opportunity/action_candidate_matrix.json`、`actionEvidenceBundle`、`dataRequirements[]`、`analysisNeeded[]`、`validationMetric`、`exitCriteria`。
- outputs：
  - `action_quality_report.actions[].readiness` 使用动作类型附加门槛，而不是只看结构字段齐备。
  - `action_quality_report.actions[].readinessReasons[]` 明确说明为什么是 `action_ready / proof_ready / data_needed / blocked`。
  - `action_quality_report.diagnostics.readinessDowngradeReasons[]` 输出被降级动作的 `actionId / actionType / from / to / reason`。
- change-points：
  - `action_ready` = 已有明确对象、动作专属证据、验证指标、退出条件，且该动作类型的关键 proof depth 达标。
  - `proof_ready` = 可先小流量验证或排框架，但仍缺关键证明材料；不得包装成可放大动作。
  - `data_needed` = 缺目标对象、竞品参照、素材、链接组、SKU、评价/退款/咨询等关键数据。
  - `blocked` = 未绑定机会、无目标对象、无验证指标、或动作与机会不匹配。
  - 动作类型附加门槛：
    - `detail_page_builder` 缺自有/竞品 9 图拆解时不能 `action_ready`。
    - `content_script` 缺镜头素材和 CTA/购买入口证据时不能 `action_ready`。
    - `link_fission` 缺具体链接组或裂变分组规则时不能 `action_ready`。
    - `main_image_spec` 缺视觉素材或主图/买家秀参照时不能 `action_ready`。
    - `title_optimizer` 缺标题变量和点击/加购验证口径时不能 `action_ready`。
    - `modify_product/new_product_validation` 缺样品/SKU、评价、退款、竞品结构时不能 `action_ready`。
- metric：
  - `readinessDowngradeCount > 0` for current WIG baseline unless all proof-depth evidence is truly present。
  - `actionReadyOpportunityRate` 不再允许因结构字段齐备而机械达到 `1.0`。
  - `proofReadyActionRate + dataNeededActionRate` 能解释主要缺口。
- verify：
  - `pytest tests/test_action_evaluation_skill_contract.py -q`
  - `jq '.readinessDistribution, .diagnostics.readinessDowngradeReasons' opportunity/action_quality_report.json`
- blocks：建议在 TP-P2-5 前完成，否则 brief 渲染会忠实展示过宽 readiness。

### TP-P2-4：blueprint 与 action-plan 改造

- scope：`skills/reasoning/opportunity-execution-blueprint/scripts/build_execution_blueprint.py` + `skills/core/opportunity-action-plan/scripts/build_opportunity_action_plan.py`
- inputs：TP-P2-2 / 3 产物
- outputs：blueprint scenario 优先消费 `action_candidate_matrix`，不再从机会卡模板推 scenario；action-plan 保持 thin handoff，`executionHandoffs[]` 引用 `actionId`，不重算 readiness
- metric：
  - `actionPlanRecomputeReadinessCount = 0`（grep readiness 计算逻辑残留）
  - `blueprintFromCandidateMatrixRate = 1.0`（blueprint scenario 全部可追到 `actionId`）
- depends-on：TP-P2-3

### TP-P2-5：brief 渲染对齐

- scope：`skills/core/opportunity-reasoning-report/scripts/build_business_brief.py`
- inputs：`opportunity/action_quality_report.json`
- outputs：动作卡区只渲染 `readiness ∈ {action_ready, proof_ready}`；`data_needed / blocked` 进「待补材料」「基础诊断任务」区
- change-points：增加 standalone leakage 防呆（无 `opportunityId` 的动作不进 action-card 区）
- metric：
  - 动作卡区 `data_needed` / `blocked` 出现次数 = 0（HTML/JSON 两端 grep）
  - `standaloneActionLeakageCount = 0`
- depends-on：TP-P2-3

### TP-P2-6：eval 接入 actionExecutability

- scope：`skills/shared/eval/scripts/build_run_eval_report.py` + `skills/shared/eval/metrics_schema.py`
- inputs：`opportunity/action_quality_report.json`
- outputs：L2 schema 增 `actionExecutability` 子层，含 P2 spec §9 全部诊断字段
- change-points：新增 `_collect_action_executability(root)`；缺产物时返回 `not_available` 而非 0
- metric：L2 报告含 `actionExecutability.{actionReadyOpportunityRate, actionSpecificityRate, targetObjectSpecificityRate, validationMetricCoverageRate, missingDataExplicitRate, reusedRationaleRate, standaloneActionLeakageCount}` 全部字段
- depends-on：TP-P2-3

## 6. 任务包矩阵速查

| ID | Phase | 关键产物/字段 | 主指标 | 阈值 | 依赖 |
|---|---|---|---|---|---|
| TP-P0-1 | P0 | `lineage.upstream[]` × 7 builder | `lineageBlockCoverageRate` | `= 1.0` | - |
| TP-P0-2 | P0 | `inputFreshnessPass` Gate | `inputFreshnessPass` | `= true` | TP-P0-1 |
| TP-P0-3 | P0 | `shared/eval/reverse_coverage.py` | `reverseCoverageConsistencyPass` | `= true` | - |
| TP-P0-4 | P0 | golden baselines 更新 | `L0.artifactCoverageRate` | `≥ 0.9` | TP-P0-1/2/3 |
| TP-P1-1 | P1 | EvidencePack `signalRole/proofPower/...` | 字段全标注率 | `= 1.0` | P0 |
| TP-P1-2 | P1 | `normalized_fact_matrix.json` | `missingJoinKeyCount` | `= 0` | TP-P1-1 |
| TP-P1-3 | P1 | persona 入 pack | `personaSideloadCount` | `= 0` | TP-P1-1 |
| TP-P1-4 | P1 | `insight_findings.json` | `purchaseBarriers / keywordDemandSignals` | `≥ 1 / ≥ 3` | TP-P1-2 |
| TP-P1-5 | P1 | lane-first discovery | `distinctOpportunityRate` | `≥ 0.70` | TP-P1-4 |
| TP-P1-6 | P1 | `verifiableActionCandidates[]` | `validatedOpportunityWithCandidateRate` | `= 1.0` | TP-P1-5 |
| TP-P2-1 | P2 | `action-evaluation` skill 骨架 | manifest 通过 | pass | P1 |
| TP-P2-2 | P2 | `action_candidate_matrix.json` | `actionEvidenceBundleCompleteRate` | `≥ 0.90` | TP-P2-1 |
| TP-P2-3 | P2 | `action_quality_report.{json,md}` | `actionReadyOpportunityRate` | `≥ 0.70` | TP-P2-2 |
| TP-P2-4 | P2 | blueprint/action-plan 改造 | `blueprintFromCandidateMatrixRate` | `= 1.0` | TP-P2-3 |
| TP-P2-5 | P2 | brief 只渲染 ready | `standaloneActionLeakageCount` | `= 0` | TP-P2-3 |
| TP-P2-6 | P2 | L2 `actionExecutability` 子层 | 字段齐备 | pass | TP-P2-3 |

## 7. 风险与降级

- P0 lineage 改造涉及 7 个 builder：写盘顺序若错，自家产物会被自己 stale。降级：TP-P0-2 先落地 freshness 检查与告警；TP-P0-1 分批改 builder，按 evidence-pack → vector-optimizer → brief 顺序覆盖 NorthStar 链路。
- TP-P1-3 删除 vector-optimizer `_load_persona` 旁路保留 1 周兼容；evidence-pack 摄入失败回滚旁路 + 写 `staleArtifacts`。
- P2 不在 P1 完成前接 brief；否则 brief 同时依赖新旧两套动作字段，回归面积大。
- golden_baselines 每阶段 `promote_baseline.py --reason --reviewer` 显式更新；禁止 inline 覆盖。

## 8. 端到端回归命令

```
# P0 落地后
python3 skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation \
  --fixture-id wig

python3 skills/shared/eval/scripts/diff_against_baseline.py \
  --fixture-id wig

# P1 落地后
python3 skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

# P2 落地后
python3 skills/reasoning/action-evaluation/scripts/build_action_evaluation.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/core/opportunity-reasoning-report/scripts/build_business_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
python3 skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation \
  --fixture-id wig
```

## 9. 与 chunk 计划的对齐表

| 本文件任务包 | 旧 chunk 文档 | 关系 |
|---|---|---|
| TP-P0-1 / TP-P0-3 | （旧文档无对应） | 新增：lineage 写入 + reverse helper 单源化 |
| TP-P0-2 / TP-P0-4 | Chunk 0 | 拆分 + 量化阈值化 |
| TP-P1-1 | Chunk 1 | 字段对齐 P1 spec §3.2 |
| TP-P1-2 | Chunk 2 | 归到 evidence-pack，不新建 skill |
| TP-P1-3 | （旧文档无对应） | 新增：persona 摄入收口 |
| TP-P1-4 | Chunk 3 | 不新建 `insight-report` skill，并入 vector-optimizer |
| TP-P1-5 / TP-P1-6 | Chunk 4 | 拆为 discovery + verifiable candidates |
| TP-P2-1 / TP-P2-2 / TP-P2-3 | Chunk 5 + 6 | 独立 skill `action-evaluation`，不挂 action-plan |
| TP-P2-4 | （旧文档无显式 chunk） | 新增：blueprint/action-plan 收口 |
| TP-P2-5 | Chunk 7 | 渲染口径量化 |
| TP-P2-6 | Chunk 0 | L2 报告增 actionExecutability 子层 |

## 10. 附录 A：EvidencePack 2.0 Mapping Rules

本附录补齐 TP-P1-1 的开发级字段映射。canonical 枚举以 `docs/specs/unified_evidence_model_p1_design.md` 为准。

### A.1 Canonical signalRole

```text
verifiedDemand              用户原话、评价、问答、客服等直接需求证据
trendProxy                  搜索、互动、榜单、增长、关键词等趋势代理
shelfCoverage               市场货架承接、竞品承接、价格带承接
ownCoverage                 自有商品、店铺、经营指标承接
competitionGap              竞品和自有之间的差异化空间
audienceLaneSupport         用户画像对人群 lane 的支持
scenarioPreference          用户画像或内容语境对场景 lane 的支持
contentExpressionPreference 内容表达偏好，例如测评、教程、前后对比
visualProof                 图片、视频、买家秀、详情页等视觉证明
reverseEvidence             自有已覆盖、转化弱、退款高、评价差、proxy-only 等反向证据
dataGap                     缺采集、缺字段、样本不足、接口为空
```

### A.2 Canonical proofPower

```text
direct   可直接支持当前维度，例如评论原话支持需求痛点
proxy    只能作为代理信号，例如互动、关键词、榜单、搜索热度
context  只提供背景理解，例如用户历史笔记画像
reverse  反向证据或扣减证据
gap      缺口或待补数据
```

### A.3 Evidence source mapping

| Source | entityType | factType | signalRole | proofPower | Required joinKeys | Notes |
|---|---|---|---|---|---|---|
| `commentEvidence` | `comment` | `text` | `verifiedDemand` / `scenarioPreference` / `reverseEvidence` | `direct` / `reverse` | `contentId`, `commentId`, `channel` | 用户原话可支持需求；负向表达可进入购买顾虑或反向证据。 |
| `contentEvidence` | `content` | `text` / `media` | `scenarioPreference` / `contentExpressionPreference` / `visualProof` | `context` / `direct` | `contentId`, `authorUserId`, `channel` | 内容标题、正文、封面、视频帧用于场景和表达，不默认证明需求。 |
| `engagementEvidence` | `content` | `metric` | `trendProxy` | `proxy` | `contentId`, `channel`, `keyword` | 点赞、收藏、评论、分享只能作为热度代理。 |
| `social_persona_segments` | `userPersona` | `aggregate` | `audienceLaneSupport` / `scenarioPreference` / `contentExpressionPreference` | `context` | `segmentId`, `laneKey`, `channel=xhs` | 画像进入人群/场景/表达偏好，不进入 `verifiedDemand`。 |
| `industry_keyword_7d` | `keyword` | `metric` | `trendProxy` | `proxy` | `keyword`, `categoryId`, `dateRange` | 行业近 7 天搜索/交易代理，不证明需求成立。 |
| `keyword_price_demand_proxy` | `keyword` | `metric` | `trendProxy` | `proxy` | `keyword`, `categoryId`, `priceBand` | 用于趋势/价格需求代理，不进入 `demandStrength`。 |
| `monthly_top_goods` / `weekly_top_goods` | `product` | `metric` | `shelfCoverage` | `proxy` | `goodsId`, `categoryId`, `rankPeriod` | 反映货架承接和竞品强度。 |
| `monthly_speed_goods` / `weekly_speed_goods` | `product` | `metric` | `trendProxy` / `shelfCoverage` | `proxy` | `goodsId`, `categoryId`, `rankPeriod` | 增长榜作为趋势代理和竞品参照。 |
| `price_band_summary` | `priceBand` | `aggregate` | `shelfCoverage` / `competitionGap` | `proxy` | `priceBand`, `categoryId`, `dateRange` | 用于价格带分布、空白和承接判断。 |
| `price_band_goods` | `product` | `metric` | `shelfCoverage` / `competitionGap` | `proxy` | `goodsId`, `priceBand`, `categoryId` | 竞品/货架商品全量展开。 |
| `own_product` | `product` | `aggregate` | `ownCoverage` | `context` / `reverse` | `goodsId`, `skuId`, `categoryId` | 自有已覆盖不能包装成新机会。 |
| `own_product_performance` | `metric` | `metric` | `ownCoverage` / `reverseEvidence` | `context` / `reverse` | `goodsId`, `dateRange`, `metricName` | 访客、转化、退款、评价、销售额用于承接和弱项。 |
| `riskEvidence` / `shelf_fit_gap` / data gap | `risk` / `gap` | `diagnosticGap` | `reverseEvidence` / `dataGap` | `reverse` / `gap` | `gapType`, `artifactRef` | 只能进入待补材料或风险，不得当作正向机会证明。 |

### A.4 Lineage and visibility

- 每条 evidence 必须带 `lineage.sourceArtifact / sourcePath / recordHash / mapperName / createdAt`。
- 业务简报默认不展示 raw id、sourceRef、用户 ID、昵称、主页、历史笔记明细。
- Evidence Explorer 可展示工程溯源，但必须区分 direct / proxy / context / reverse / gap。

## 11. 附录 B：normalized_fact_matrix Row Expansion Rules

本附录补齐 TP-P1-2 的事实矩阵展开规则。`normalized_fact_matrix.json` 是 EvidencePack 2.0 的可计算视图，不是新的事实源。

### B.1 Output structure

```json
{
  "schemaVersion": "0.1.0",
  "inputRefs": {"evidencePackRef": "evidence/evidence_pack.json"},
  "factRows": [],
  "factGroups": {},
  "entityIndex": {},
  "laneTermIndex": {},
  "proofPowerSummary": {},
  "quality": {}
}
```

### B.2 factRows minimum fields

```text
factId
evidenceId
entityType
entityKey
factType
signalRole
proofPower
textTerms
metricValues
timeRange
channel
categoryId
joinKeys
candidateLaneTags
confidence
sourceRef
```

### B.3 Row grain

- 一条 evidence 可以展开成多条 fact row。
- 每条 row 只表达一个可计算语义：一个需求、一个场景、一个指标、一个价格带、一个反向证据或一个缺口。
- AggregateEvidence 必须拆出可计算子事实，同时保留 `aggregateRef` 指回原 evidence。

### B.4 Expansion rules

| Evidence | Expansion |
|---|---|
| 评论原话 | 需求痛点 row、负向表达 row、场景/人群词 row。 |
| 内容笔记 | 场景 row、表达偏好 row、视觉素材 row、互动代理 row。 |
| XHS persona segment | 人群支持 row、场景偏好 row、表达主题 row、购买顾虑 row。 |
| 行业关键词 | 关键词趋势 row、搜索/支付/供需指标 row。 |
| 价格带 summary | 价格带分布 row、销售额占比 row、商品数 row、空白/拥挤诊断 row。 |
| 竞品商品 | 商品承接 row、价格/销量/增长 row、卖点/视觉 row。 |
| 自有商品 | 自有覆盖 row、转化/退款/评价 row、详情页/主图缺口 row。 |
| gap/risk | data gap row、reverse row、missing proof row。 |

### B.5 Derived groups

`factGroups` 是从 `factRows` 派生的便捷分组，不允许产生新事实：

```text
demandFacts
audienceFacts
scenarioFacts
keywordProxyFacts
shelfFacts
competitorFacts
ownCoverageFacts
reverseEvidenceFacts
dataGapFacts
```

### B.6 Quality fields

```text
factRowCount
proxyOnlyFactCount
directDemandFactCount
reverseEvidenceCount
personaFactCount
shelfFactCount
missingJoinKeyCount
unmappedSignalRoleCount
dataGaps
```

验收原则：

- `missingJoinKeyCount = 0` 是 P1 目标，不代表无数据缺口。
- proxy row 可以很多，但不得被归入 `demandFacts` 的 direct 证明。

## 12. 附录 C：insight_findings Calculation Rules

本附录补齐 TP-P1-4 的洞察计算规则。`insight_findings.json` 负责输出机器可读洞察，不输出机会分数，不输出动作卡。

### C.1 Finding minimum fields

```text
findingId
findingType
summary
supportingFactRefs
supportingEvidenceRefs
proofPowerMix
sampleStats
metricStats
proxyOnly
confidence
missingProofTasks
reverseEvidenceRefs
```

### C.2 Common scoring

推荐使用可解释的排序分，而不是不可解释黑箱分：

```text
findingStrength =
  proofWeight
  * log(1 + supportCount)
  * sourceDiversityWeight
  * freshnessWeight
  * confidence
```

默认权重：

```text
direct  = 1.00
context = 0.55
proxy   = 0.45
reverse = 单独进入风险/扣减，不作为正向 findingStrength
gap     = 0
```

文本排序使用：

```text
tfIdfScore = termFrequencyWithinCorpus * inverseDocumentFrequencyAcrossCorpus
```

其中 corpus 可以按渠道或事实类型拆分：评论、内容笔记、历史笔记、关键词、货架卖点。

### C.3 Finding-specific rules

| findingType | Main inputs | Logic | Boundary |
|---|---|---|---|
| `demandConcentration` | `verifiedDemand + direct` | 聚合评论/评价/问答里的痛点和任务失败点，按用户数、评论数、TF-IDF、负向率排序。 | keyword、互动、货架不能单独生成 direct demand。 |
| `scenarioPreference` | `scenarioPreference + context/direct` | 聚合内容语境、评论语境、persona scenes，输出场景样本量和渠道分布。 | 缺 direct 场景时标 `contextOnly=true`。 |
| `audienceProfileSignal` | `audienceLaneSupport + context` | 汇总年龄/性别标签、兴趣主题、历史笔记主题、样本用户数。 | 不推断接口未返回的人群属性。 |
| `purchaseBarrier` | 负向评论、差评、退款、客服/问答、persona barriers | 按负向表达 TF-IDF、命中用户数、商品/内容关联排序。 | 历史笔记负向表达仅为 context，需 direct 证据补强。 |
| `negativeExpressionFinding` | negative rows | 输出“怕假、厚重、色差、不稳、闷热”等负向表达簇。 | 可进入 reverse 或 missing proof。 |
| `keywordTrendProxy` | `industry_keyword_7d`、`keyword_price_demand_proxy` | 按搜索热度、支付买家、MoM/YoY、供需比排序。 | `proxyOnly=true`。 |
| `shelfCoveragePattern` | top/speed goods、price band goods | 识别竞品承接、货架拥挤/空白、增长方向。 | 不能直接证明用户需求。 |
| `priceBandGap` | price band summary/goods | 看价格带商品数、销售额、增长、自有覆盖缺口。 | 空白可能是机会，也可能是需求弱，需标风险。 |
| `competitorBenchmark` | 竞品商品、榜单、详情/主图 | 输出竞品卖点、价格、增长、视觉承接。 | 只作为参照，不直接生成我方动作。 |
| `ownCoverageStrength` | own_product/performance | 输出我方已覆盖能力和可承接 SKU。 | 自有已覆盖是反向证据来源之一。 |
| `ownCoverageWeakness` | 转化、退款、评价、详情缺口 | 输出我方弱项和补数任务。 | 不包装成新机会。 |
| `visualProofGap` | 内容视觉、商品图、详情页、买家秀 | 判断是否缺前后对比、发缝/网底/边缘近景、9 图证明顺序。 | 缺证明时动作只能 proof/data needed。 |
| `reverseEvidenceFinding` | own coverage、proxy-only、data gap、弱指标 | 汇总机会风险和扣减项。 | 必须被 optimizer 和 action evaluator 消费。 |

### C.4 Output boundary

- finding 可以形成业务判断，但必须引用 fact/evidence。
- finding 不输出 opportunity score。
- proxy-only finding 不得直接升级为 validated opportunity。

### C.5 Demand term cleaning TODO

`demandConcentration` 的词抽取必须优先保留业务需求词，过滤或降权表情/语气 token。

必须过滤/降权：

```text
流泪、黑脸、捂脸、泪奔、黄脸祈祷、可怜、笑哭、哈哈、啊啊啊
```

必须优先保留：

```text
怕假发感、厚重、不自然、色差、遮白发、高颅顶、发缝、轻薄、购买入口、色号、掉、不稳、闷、油、贵
```

输出要求：

```text
businessDemandTerms[]
filteredNoiseTerms[]
termEvidenceStats[]
```

验收要求：

- WIG `demandConcentrations[0].summary` 不出现表情/语气词。
- WIG `demandConcentrations[0].businessDemandTerms` 至少包含 3 个业务需求词。
- 测试覆盖“表情词高频但不得进入 demand summary”的场景。

## 13. 附录 D：Lane Candidate Generation Rules

本附录补齐 TP-P1-5 的 lane-first candidate generation 规则。

### D.1 Candidate generation flow

```text
normalized_fact_matrix
→ insight_findings
→ lane_evidence_matrix
→ lane combination candidates
→ opportunity vectors
→ identityKey merge
→ validated / candidate_needs_proof / duplicate / rejected
```

### D.2 Candidate minimum fields

```text
candidateId
sourceMode
demandCluster
painJob
audienceLane
scenarioLane
hairProblemLane
craftLane
styleLane
trendSignal
visualPromise
shelfGap
competitionGap
ownCoverage
reverseEvidence
missingProofTasks
supportingFindingRefs
supportingFactRefs
proxyOnly
candidateStatus
```

### D.3 Generation strategy

1. 从 `demandConcentration / purchaseBarrier / negativeExpressionFinding` 找 `demandCluster + painJob`。
2. 从 `audienceProfileSignal / scenarioPreference` 绑定 `audienceLane / scenarioLane`。
3. 从 lane taxonomy 绑定 `hairProblemLane / craftLane / styleLane`。
4. 从 `keywordTrendProxy / shelfCoveragePattern / priceBandGap` 补 `trendSignal / shelfGap`。
5. 从 `competitorBenchmark / ownCoverageStrength / ownCoverageWeakness` 补 `competitionGap / ownCoverage / reverseEvidence`。
6. 从 `visualProofGap` 补 `visualPromise` 和 `missingProofTasks`。
7. 生成 `opportunityIdentityKey` 并合并重复候选。

### D.4 Validity rules

- `verifiedDemand` 缺失且只有 proxy signal：不得进入 validated。
- audience 和 scenario 全 unknown：不得计入 valid distinct opportunity。
- 缺 audience 或缺 scenario：默认 `candidate_needs_proof`，除非 direct demand 和商业承接极强，并在 brief 中显式标缺口。
- 同一 demandCluster 下，audience/scenario/hair/craft/style 无实质差异：合并为 duplicate variant。
- 仅关键词、标题、动作类型不同：默认是表达或链接裂变变体，不是独立机会。
- 自有已覆盖且无新增场景/人群/缺口：进入 reverseEvidence，不包装成新机会。

### D.5 opportunityIdentityKey

```text
categoryId
demandClusterId
audienceLaneKey
scenarioLaneKey
hairProblemLaneKey
painJobFingerprint
craftLaneKey or styleLaneKey
competitionGapType
ownCoverageState
```

禁止进入 key：

```text
title
seedTheme
actionType
score
ranking
recommendedStatus
```

### D.6 sourceMode

```text
lane_space_discovery              从 lane + findings 主动发现
lane_enriched_from_candidate_cards 旧机会卡召回后补 lane
legacy_candidate_card_only        仅旧机会卡，质量报告必须降权
```

P1 目标：`legacyCardDerivedCandidateRate ≤ 0.50`。

## 14. 附录 E：Action Intent to Candidate Mapping Table

本附录补齐 TP-P2-2 的动作意图到动作候选映射规则。

### E.1 Mapping flow

```text
verifiableActionCandidates[]
→ resolve actionType
→ resolve targetObjects / benchmarkObjects
→ bind actionEvidenceBundle
→ fill dataRequirements / analysisNeeded
→ assign validationMetric / exitCriteria
→ compute readiness
```

### E.2 Action intent minimum fields

```text
actionType
reasonFromOpportunity
targetObjectIntent
requiredEvidenceRoles
expectedBusinessEffect
validationMetricIntent
exitCriteriaIntent
readinessSeed
```

### E.3 Action candidate minimum fields

```text
actionId
opportunityId
actionType
sourceActionIntentRef
targetObjects
benchmarkObjects
actionEvidenceBundle
dataRequirements
analysisNeeded
executionBoundary
validationMetric
exitCriteria
readiness
hiddenReason
```

### E.4 Evidence bundle rules

```text
opportunityEvidenceRefs     解释动作来自哪个机会，只能作为背景
actionSpecificEvidenceRefs  证明为什么做这个动作，不能为空
targetObjectRefs            要改、测、补证或投放的对象
benchmarkObjectRefs         自有高销款、竞品标杆、优质内容样本
reverseEvidenceRefs         风险、阻断、弱项、不能放大的原因
missingProofTasks           缺什么数据、素材、拆解或实验
```

`opportunityEvidenceRefs` 不能替代 `actionSpecificEvidenceRefs`。

### E.5 actionType mapping

| actionType | Required evidence roles | Target object rule | Benchmark rule | Readiness boundary |
|---|---|---|---|---|
| `title_optimizer` / `first_screen_expression` | `verifiedDemand`, `trendProxy`, `ownCoverage`, `competitorBenchmark`, `metricEvidence` | 必须落到具体自有商品、SKU 或链接组。 | 竞品标题、搜索词、价格和成交参照。 | 缺点击/加购/成交指标时最高 `proof_ready`。 |
| `main_image_spec` / `visual_proof_material` | `visualProof`, `purchaseBarrier`, `ownCoverage`, `competitorBenchmark` | 必须落到具体商品主图或素材任务。 | 竞品主图、买家秀、前后对比样本。 | 缺视觉素材或拍摄对象时 `data_needed`。 |
| `detail_page_builder` | `purchaseBarrier`, `visualProof`, `ownCoverage`, `competitorBenchmark`, `metricEvidence` | 必须落到具体自有商品详情页。 | 必须有竞品详情页 9 图/9 模块拆解。 | 缺自有或竞品 9 图拆解时不能 `action_ready`。 |
| `content_script` / `video_storyboard` | `verifiedDemand`, `scenarioPreference`, `contentExpressionPreference`, `visualProof` | 必须落到渠道、内容形态和素材对象。 | 优质内容样本、镜头证据、评论场景。 | 缺镜头素材和 CTA 证据时只能输出脚本框架。 |
| `link_fission` | `trendProxy`, `verifiedDemand`, `ownCoverage`, `metricEvidence`, `reverseEvidence` | 必须落到 SKU/货号/链接列表。 | 可用竞品链接或自有高销链接作对照。 | 缺链接对象、分组规则、验证指标时不能 `action_ready`。 |
| `new_product_validation` | `demandConcentration`, `shelfGap`, `competitionGap`, `priceBandGap`, `reverseEvidence` | 必须有样品或可建 SKU 假设。 | 竞品结构、价格带、评价/买家秀。 | 缺样品/SKU/成本/竞品结构时 `data_needed`。 |
| `modify_product` | `ownCoverageWeakness`, `purchaseBarrier`, `metricEvidence`, `competitorBenchmark` | 必须落到可改自有 SKU。 | 竞品结构和自有高销款。 | 缺评价、退款、客服咨询或改品对象时不能 `action_ready`。 |

### E.6 Readiness rules

```text
action_ready =
  targetObjects 非空
  AND actionSpecificEvidenceRefs 非空
  AND validationMetric 非空
  AND exitCriteria 非空
  AND 无 blocking reverseEvidence

proof_ready =
  targetObjects 非空
  AND actionSpecificEvidenceRefs 非空
  AND missingProofTasks 可通过小样本补齐
  AND 不允许放大

data_needed =
  缺关键对象、素材、指标、详情页拆解、链接列表或样品/SKU

blocked =
  未绑定 opportunityId
  OR 机会低于可见阈值
  OR proxy-only 且无 direct/context 补强
  OR 缺失无法在本轮补齐的基础数据
```

### E.7 Brief rendering rule

- 业务简报动作卡区只展示 `action_ready / proof_ready`。
- `data_needed / blocked` 进入「待补材料 / 基础诊断任务」。
- 无 `opportunityId` 的动作不得进入业务简报动作卡区；否则计入 `standaloneActionLeakageCount`。
