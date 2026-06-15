# 机会向量与动作卡链路优化实施计划

> **For agentic workers:** REQUIRED: Use `superpowers:executing-plans` or subagent-driven development to implement this plan. Steps use checkbox syntax for tracking.

**Goal:** 按三份规范把现有链路升级为“统一事实模型 -> 可计算事实矩阵 -> 赛道驱动机会发现 -> 动作卡独立评估 -> 业务简报渲染”的稳定链路。

**Architecture:** 保持现有 skill 边界不乱：`evidence-pack` 负责统一事实边界，`social-persona-segments` 负责画像事实，`opportunity-vector-optimizer` 负责机会计算，新增动作评估层负责动作卡质量，`business_brief` 只做表达。所有新增产物先兼容旧链路，不一次性删除 legacy candidate card 输入。

**Tech Stack:** Python builders, JSON artifacts, pytest contract tests, existing skill manifests and adapters.

---

## Chunk 0：现状基线与评估口径固化

**目标：** 先让每轮优化都有可比较的 L2 报告，避免后续只靠主观观察判断质量。

**Files:**

- Modify: `skills/shared/eval/scripts/build_run_eval_report.py`
- Modify: `skills/shared/eval/metrics_schema.py`
- Create or extend tests: `tests/test_opportunity_l2_business_quality_eval.py`
- Output: `evaluation/l2_business_quality_report.json`
- Output: `evaluation/l2_business_quality_report.md`

**Steps:**

- [ ] 写 failing test：断言 L2 报告包含核心指标：`inputFreshnessPass`、`qualifiedOpportunityRate`、`distinctOpportunityRate`、`evidenceGroundingRate`、`reverseEvidenceCoverageRate`、`actionReadyOpportunityRate`、`actionSpecificityRate`。
- [ ] 实现 `inputFreshnessPass`：检查关键 artifacts 的 upstream digest / generatedAt / inputRefs 是否一致；缺失时标记 false。
- [ ] 实现 `distinctOpportunityRate`：基于 `opportunityIdentityKey` 或 fallback key 去重。
- [ ] 暂时把动作相关指标标记为 `not_available` 或 `0`，并写明原因：P2 action quality 尚未生成。
- [ ] 在 g1 artifact root 上跑一轮报告，保存当前 baseline。
- [ ] 验证命令：`pytest tests/test_opportunity_l2_business_quality_eval.py -q`。

**Acceptance:**

- L2 报告能明确区分“指标没实现 / 产物缺失 / 指标真实低”。
- 后续每轮优化都能用同一口径比较。

---

## Chunk 1：EvidencePack 2.0 统一事实边界

**目标：** 让所有事实源先进入同一事实模型，减少下游直接读 persona、shelf、metric 的分叉。

**Files:**

- Modify: `skills/core/evidence-pack/scripts/build_evidence_pack.py`
- Modify: `skills/core/evidence-pack/SKILL.md`
- Extend tests: `tests/test_evidence_pack_mapping.py`

**Key Changes:**

- 为 evidence 增加统一字段：
  - `signalRole`: `demand_direct | scenario_support | audience_support | trend_proxy | shelf_proxy | competitive_reference | own_coverage | reverse_evidence`
  - `proofPower`: `direct | proxy | diagnostic | reverse`
  - `joinKeys`: `contentId / commentId / goodsId / keyword / userClusterId / laneId`
  - `lineage`: 来源 artifact、raw path、mapper name、生成时间。
- 明确 XHS 画像只进入 `audience_support / scenario_support`。
- 明确关键词、互动、货架数据是 proxy，不能直接进入 `demandStrength`。
- 明确自有覆盖、退款、转化弱项进入 reverse evidence。

**Steps:**

- [ ] 写 contract test：content comment evidence 具备 direct demand proof；keyword/shelf evidence 只能是 proxy。
- [ ] 写 contract test：social persona evidence 不包含 `demandStrength`。
- [ ] 在 mapper 层补字段，不改原始 facts。
- [ ] 保持旧字段兼容，确保现有 business brief/vector tests 不挂。
- [ ] 验证命令：`pytest tests/test_evidence_pack_mapping.py tests/test_evidence_pack_report.py -q`。

**Acceptance:**

- EvidencePack 成为事实边界；下游原则上不再直接消费 raw manifest。

---

## Chunk 2：normalized_fact_matrix

**目标：** 把 EvidencePack 2.0 转成机会计算友好的事实矩阵。

**Files:**

- Create: `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py`
- Create: `tests/test_normalized_fact_matrix.py`
- Output: `insight/normalized_fact_matrix.json`

**Interface:**

- `inputRefs.evidencePackRef`
- `factGroups.demandFacts[]`
- `factGroups.audienceFacts[]`
- `factGroups.scenarioFacts[]`
- `factGroups.keywordProxyFacts[]`
- `factGroups.shelfFacts[]`
- `factGroups.competitorFacts[]`
- `factGroups.ownCoverageFacts[]`
- `factGroups.reverseEvidenceFacts[]`
- `quality.proxyOnlyFactCount`
- `quality.directDemandFactCount`
- `quality.missingJoinKeyCount`

**Steps:**

- [ ] 写 failing test：给 synthetic EvidencePack，输出分组事实矩阵。
- [ ] 实现 builder CLI：`--artifact-root`。
- [ ] 从 `signalRole / proofPower / joinKeys` 分组，不重新判断事实真伪。
- [ ] 生成 input lineage。
- [ ] 加 manifest entry，确保 skill loader 校验通过。
- [ ] 验证命令：`pytest tests/test_normalized_fact_matrix.py -q`。

**Acceptance:**

- normalized matrix 不新增事实，只重组可计算字段。
- 后续 optimizer 可只消费 normalized matrix，而不用散读多个 artifact。

---

## Chunk 3：insight_findings

**目标：** 从事实矩阵中沉淀机器可读洞察，供机会发现使用。

**Files:**

- Create: `skills/core/insight-report/scripts/build_insight_findings.py`
- Create: `tests/test_insight_findings.py`
- Output: `insight/insight_findings.json`

**Interface:**

- `demandConcentrations[]`
- `audienceDistributions[]`
- `scenarioPreferences[]`
- `purchaseBarriers[]`
- `negativeExpressionFindings[]`
- `keywordDemandSignals[]`
- `shelfGapFindings[]`
- `competitiveReferenceFindings[]`
- `ownCoverageFindings[]`
- `dataGaps[]`

**Steps:**

- [ ] 写 failing test：负向评论能进入 `purchaseBarriers / negativeExpressionFindings`。
- [ ] 写 failing test：关键词只能进入 `keywordDemandSignals`，不进入 direct demand。
- [ ] 实现 TF/IDF、样本量、命中笔记数、用户数、互动汇总字段消费。
- [ ] 不输出机会分数，不输出动作卡。
- [ ] 验证命令：`pytest tests/test_insight_findings.py -q`。

**Acceptance:**

- 洞察层回答“看到了什么模式”，但不直接回答“做哪个机会”。

---

## Chunk 4：赛道驱动 Opportunity Vector Optimizer

**目标：** 把机会发现从“旧机会卡后处理”升级为“基于 lane + findings 的候选发现”。

**Files:**

- Modify: `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py`
- Extend tests: `tests/test_opportunity_vector_optimizer.py`

**Key Changes:**

- 优先读取：
  - `insight/normalized_fact_matrix.json`
  - `insight/insight_findings.json`
  - `insight/social_persona_segments.json`
- 旧 `candidateOpportunityCards` 只作为 fallback，并在 quality 中标记 `legacyInputMode=true`。
- 新增或稳定：
  - `opportunityIdentityKey`
  - `laneOpportunityCandidates[]`
  - `opportunityVectorMatrix.vectors[]`
  - `verifiableActionCandidates[]`

**Identity Key:**

`demandCluster + audienceLane + scenarioLane + hairTypeLane + craftLane + styleLane + shelfGap + ownCoverage`

**Steps:**

- [ ] 写 test：同一 demandCluster 但 audience/scenario/style 无差异时合并为 duplicate。
- [ ] 写 test：有不同 scenario/persona 支撑时生成 distinct opportunity。
- [ ] 写 test：proxy-only candidate 不能进入 validated opportunity。
- [ ] 实现 findings-first candidate generation。
- [ ] 生成 `verifiableActionCandidates[]`，只表达动作意图，不生成完整动作卡。
- [ ] 验证命令：`pytest tests/test_opportunity_vector_optimizer.py -q`。

**Acceptance:**

- `distinctOpportunityRate` 能反映真实差异，而不是标题差异。
- 机会卡能说明命中了哪些 lane，缺哪些 lane，哪些只是 proxy。

---

## Chunk 5：P2 Action Candidate Matrix

**目标：** 一个机会可以带多个动作意图，但完整动作卡必须独立计算。

**Files:**

- Create: `skills/core/opportunity-action-plan/scripts/build_action_candidate_matrix.py`
- Create: `tests/test_action_candidate_matrix.py`
- Output: `opportunity/action_candidate_matrix.json`

**Interface:**

- `actionId`
- `opportunityId`
- `actionType`
- `targetObjects[]`
- `benchmarkObjects[]`
- `actionEvidenceBundle`
- `dataRequirements[]`
- `analysisNeeded[]`
- `executionBoundary`
- `validationMetric`
- `exitCriteria`
- `readinessSeed`

**actionEvidenceBundle:**

- `opportunityEvidenceRefs`
- `actionSpecificEvidenceRefs`
- `targetObjectRefs`
- `benchmarkObjectRefs`
- `reverseEvidenceRefs`
- `missingProofTasks`

**Steps:**

- [ ] 写 test：标题、主图、详情页、内容脚本、链接裂变分别需要不同 evidence roles。
- [ ] 写 test：详情页缺自有/竞品 9 图拆解时不能 ready。
- [ ] 写 test：链接裂变必须有目标商品、裂变依据、验证指标。
- [ ] 实现 action intent 到 action candidate 的映射。
- [ ] 保持 `opportunity-action-plan` thin handoff，不让它重判事实。
- [ ] 验证命令：`pytest tests/test_action_candidate_matrix.py -q`。

**Acceptance:**

- 动作卡不再复制机会卡依据。
- 每张动作卡有自己的对象、证据、边界和验证指标。

---

## Chunk 6：P2 Action Quality Report

**目标：** 单独评估动作卡是否可执行、具体、可验证。

**Files:**

- Create: `skills/core/opportunity-action-plan/scripts/build_action_quality_report.py`
- Create: `tests/test_action_quality_report.py`
- Output: `opportunity/action_quality_report.json`
- Output: `opportunity/action_quality_report.md`

**Metrics:**

- `actionReadyOpportunityRate`
- `actionSpecificityRate`
- `targetObjectSpecificityRate`
- `validationMetricCoverageRate`
- `missingDataExplicitRate`
- `reusedRationaleRate`
- `standaloneActionLeakageCount`

**Steps:**

- [ ] 写 test：两张动作卡复用同一行动依据时，`reusedRationaleRate` 上升。
- [ ] 写 test：无 action-specific evidence 的动作不能算 action-specific。
- [ ] 写 test：未绑定机会的补数任务不得进入机会行动卡。
- [ ] 实现 readiness：`action_ready | proof_ready | data_needed | blocked`。
- [ ] 回写 L2 报告引用的动作指标。
- [ ] 验证命令：`pytest tests/test_action_quality_report.py tests/test_opportunity_l2_business_quality_eval.py -q`。

**Acceptance:**

- L2 能解释动作卡为什么不可执行，而不是只说“动作卡不具体”。

---

## Chunk 7：Business Brief 消费新产物

**目标：** 业务简报只做表达，不再自行推断机会和动作依据。

**Files:**

- Modify: `skills/core/opportunity-reasoning-report/scripts/build_business_brief.py`
- Extend tests: `tests/test_business_brief_contract.py`

**Key Changes:**

- 机会区消费 optimizer 的 validated opportunities 和 lane summary。
- 动作区消费 `action_quality_report`，只展示 `action_ready / proof_ready`。
- `data_needed / blocked` 进入“待补材料 / 基础诊断任务”。
- 去掉重复判断、泛化动作和抽象话术。
- 保持 70 分以下机会默认隐藏。

**Steps:**

- [ ] 写 test：business brief 不展示 `data_needed / blocked` 为正式行动卡。
- [ ] 写 test：每张行动卡行动依据不同，且来自 `actionEvidenceBundle`。
- [ ] 写 test：链接裂变展示“裂变依据 + 做法 + 验证指标”，不展示工程变量表。
- [ ] 实现新 artifact 消费；缺 P2 产物时 fallback 到旧逻辑并加 warning。
- [ ] 验证命令：`pytest tests/test_business_brief_contract.py -q`。

**Acceptance:**

- 业务简报从“能看”升级为“能决策、能派工、能验收”。

---

## End-to-End 回归命令

```bash
python3 skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

python3 skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

python3 skills/core/insight-report/scripts/build_insight_findings.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

python3 skills/core/opportunity-action-plan/scripts/build_action_candidate_matrix.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

python3 skills/core/opportunity-action-plan/scripts/build_action_quality_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

python3 skills/core/opportunity-reasoning-report/scripts/build_business_brief.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

python3 skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation
```

## Full Test Plan

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_evidence_pack_mapping.py \
  tests/test_evidence_pack_report.py \
  tests/test_social_persona_segments.py \
  tests/test_normalized_fact_matrix.py \
  tests/test_insight_findings.py \
  tests/test_opportunity_vector_optimizer.py \
  tests/test_action_candidate_matrix.py \
  tests/test_action_quality_report.py \
  tests/test_business_brief_contract.py \
  tests/test_opportunity_l2_business_quality_eval.py \
  -q

python3 skills/adapters/validate_skill_manifests.py
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check
```

## Implementation Order

1. Chunk 0：先固化 L2 baseline。
2. Chunk 1：升级 EvidencePack 2.0。
3. Chunk 2：新增 normalized fact matrix。
4. Chunk 3：新增 insight findings。
5. Chunk 4：升级 optimizer。
6. Chunk 5-6：新增动作卡计算和评估。
7. Chunk 7：最后改 business brief 渲染。

## Assumptions

- 新链路先增量兼容旧链路。
- 不伪造 XHS 画像、关键词、货架或竞品数据。
- `EvidencePack` 是统一事实边界；`normalized_fact_matrix` 是计算视图；`insight_findings` 是机器洞察；`opportunity-vector-optimizer` 是机会计算；`action quality` 是动作计算；`business_brief` 是表达层。
- P1 不生成完整动作卡，P2 不重新发现机会。
