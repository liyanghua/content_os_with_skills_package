# Entryway Mat Goal 70 Opportunity + 3 Specific Actions Implementation Plan

> **For agentic workers:** REQUIRED: Use `superpowers:subagent-driven-development` if available, or `superpowers:executing-plans` to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking. Each implementation task must create an execution package under `docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/<TASK>/run-YYYYMMDD-HHMM/` and stop for user review before the next task.

**Goal:** Upgrade and verify the `入户地垫 / 201829521` Content OS chain so `business_brief` contains at least one formal opportunity card with score `>70` and at least three visible action cards with action-specific cause analysis, target object, evidence bundle, validation metric, and exit criteria.

**Architecture:** Keep the five-layer chain intact: raw collection -> unified evidence -> computable facts/findings -> opportunity/action reasoning -> business expression. Do not raise scores by display-layer overrides; the formal opportunity must pass the standard gate, and the three action cards must pass P2 action quality checks. New data should bind own goods, competitor proof, user demand, scene, and action-specific evidence through traceable refs.

**Tech Stack:** Python builders, JSON artifacts, pytest contract tests, existing DataAPI/TikHub runners, EvidencePack 2.0, normalized fact matrix, insight findings, opportunity standard gate, action candidate matrix, action quality report, business brief renderer.

---

## 1. Current Baseline Review

Artifact root:

`projects/entryway-mat/opportunity_tasks/e2e_201829521`

Current status from local artifacts:

| Layer | Current Result | Assessment |
| --- | --- | --- |
| Raw/content | XHS content/comment/persona exists; persona manifest shows `selectedAuthorCount=75`, `userInfoSuccessCount=75`, `postedNotesSuccessCount=62` from prior run | Content side is usable, but persona/scene signals are still thin in computable layer |
| Shelf/enterprise | Own goods from `dim_ind_goods_m`: `896924077268`, `983239253951`; top300 competitor facts are present | Own goods exist, but own-vs-competitor proof differences are not yet bound to scenes/actions |
| EvidencePack | `evidenceCount=2645`; `commentEvidence=36`, `contentEvidence=51`, `engagementEvidence=56`, `enterpriseEvidence=2`, `shelfEvidence=2497`, `socialPersonaEvidence=3` | Evidence volume is high, but reverse/proof-difference evidence is missing |
| Normalized matrix | `demandFacts=36`, `audienceFacts=3`, `scenarioFacts=1`, `keywordProxyFacts=5`, `competitorFacts=2488`, `ownCoverageFacts=2`, `reverseEvidenceFacts=0` | Direct demand exists; opportunity cannot yet prove supply gap and own execution quality |
| Findings | `findingCount=21`; includes demand concentration, scenario preference, audience signal, 4 purchase barriers, 4 negative expressions, 5 keyword proxies, shelf/price/competitor/own coverage findings | Findings are structurally present, but need stronger scene x demand x supply binding |
| Opportunity gate | `sceneGateCount=10`, `opportunityCandidateCount=0`, `dataNeededCount=10`; first gate has demand/trend/own/action pass, `supplyCarryGap=partial`, missing `补我方与竞品的证明/表达差异拆解` | Gate is correctly preventing formal opportunity promotion |
| Business brief | No validated opportunities/actions rendered as formal cards | Correct consequence of standard gate returning no formal opportunities |
| P2 action quality | `visibleActionCardCount=3`, `actionReadyOpportunityRate=1.0`, `targetObjectSpecificityRate=1.0`, but `actionSpecificityRate=0.3333`, `actionEvidenceOverlapRate=0.6667` | Action cards exist, but only link fission is sufficiently action-specific |

Important inconsistency to fix:

- Standard gate entries currently show a high `fiveFactorPassScore`/candidate score in some fields, while business conclusion remains `36` and hidden. This is a scoring and rendering contract mismatch. The target is not to display the 90 directly; the target is to make one opportunity honestly reach `>70` under the canonical business score after all required proof bindings are present.

## 2. Goal Acceptance Criteria

The implementation is complete only when all criteria pass on the entryway mat artifact root:

| Metric | Target |
| --- | --- |
| `formalOpportunityCount` | `>= 1` |
| `maxFormalOpportunityScore` | `> 70` |
| `businessBriefVisibleOpportunityCount` | `>= 1` |
| `visibleActionCardCount` | `>= 3` |
| `visibleActionCardsWithSpecificCauseAnalysis` | `3 / 3` |
| `actionSpecificityRate` | `>= 0.85`; preferably `1.0` for visible cards |
| `actionEvidenceOverlapRate` | `<= 0.10`; preferably `0` for visible cards |
| `targetObjectSpecificityRate` | `1.0` |
| `validationMetricCoverageRate` | `1.0` |
| `oldCategoryOpportunityLeakageCount` | `0` |
| `oldCategoryTermLeakageCount` in brief | `0` |
| `lineage/input freshness` | pass or explicitly explained |

Visible action cards must each answer:

1. Which own SKU/link/material/content object is being changed?
2. Which competitor or benchmark object proves the gap?
3. Which user demand or negative expression explains why this action matters?
4. Which action-specific proof is used, not copied from opportunity evidence?
5. What metric verifies success, and what exit condition stops the action?

## 3. Root Causes Blocking the Goal

### RC-1: Opportunity promotion is blocked by supply proof, not demand

Demand, trend proxy, own feasibility, and verifiable action are present. The blocking factor is `supplyCarryGap=partial`: the chain does not yet prove how own goods differ from competitor/top products on入户地垫 proof standards such as防滑、吸水、刮泥、尺寸、门缝高度、易清洁、颜值风格.

### RC-2: Current scoring has multiple score surfaces

The gate can show candidate score-like values, while the business conclusion score remains `36`. This creates confusing reports and makes it unclear which artifact owns the canonical `>70` decision.

### RC-3: Action-specific evidence is too broad

The three actions use many shared refs. Title and content-script actions still rely on the same demand evidence rather than action-specific proof:

- Title needs title/search/click/keyword/title-gap evidence.
- Content script needs content scene, hook, comment, interaction, CTA evidence.
- Link fission needs SKU/link/price/image split evidence and conversion metrics.

### RC-4: Target object binding is polluted by content note IDs

Action target objects include own goods and XHS content notes together. This is useful for context, but a business action target should distinguish `ownProductTarget`, `contentAssetTarget`, and `referenceEvidence` instead of treating all as product-like targets.

### RC-5: Persona and scene are available but under-consumed

XHS persona collection and cleaned persona groups exist, but normalized matrix currently has only `audienceFacts=3` and `scenarioFacts=1`. The opportunity card does not yet feel like a scene-specific business opportunity because audience, trigger moment, constraint, expected result, and proof standard are not fully assembled into the scoreable opportunity identity.

## 4. Implementation Tasks

### Task G70-0: Baseline Goal Audit and Canonical Metric Probe

**Purpose:** Add a small goal-specific audit so every run can answer whether the chain meets `>70 + 3 actions`.

**Files:**
- Create: `skills/shared/eval/scripts/build_goal_70_action_audit.py`
- Create: `tests/test_entryway_goal_70_action_audit.py`
- Output: `evaluation/goal_70_action_audit.json`
- Output: `evaluation/goal_70_action_audit.md`

**Steps:**
- [ ] Write a failing test with a synthetic artifact root containing one `>70` formal opportunity and three specific actions.
- [ ] Implement audit fields: `formalOpportunityCount`, `maxFormalOpportunityScore`, `visibleActionCardCount`, `visibleActionCardsWithSpecificCauseAnalysis`, `actionEvidenceOverlapRate`, `targetObjectSpecificityRate`, `oldCategoryTermLeakageCount`.
- [ ] Run the audit on `projects/entryway-mat/opportunity_tasks/e2e_201829521`.
- [ ] Record baseline in an execution package.

**Verify:**

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_entryway_goal_70_action_audit.py -q
python3 skills/shared/eval/scripts/build_goal_70_action_audit.py --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

**Acceptance:** Audit reports current failure clearly: `formalOpportunityCount=0`, `visibleActionCardCount=3`, `actionSpecificityRate=0.3333`.

### Task G70-1: Canonical Opportunity Score Contract

**Purpose:** Make the standard gate, score list, brief JSON, and HTML use one canonical score/status contract.

**Files:**
- Modify: `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py`
- Modify: `skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py`
- Modify: `skills/core/opportunity-reasoning-report/scripts/build_business_brief.py` if the standard brief path also consumes the same score
- Extend: `tests/test_opportunity_standard_gate.py`
- Extend: `tests/test_e2e_business_brief_direct_renderer.py`

**Steps:**
- [ ] Write a failing test where a gate entry with `supplyCarryGap=partial` cannot be rendered as a formal `>70` opportunity even if a legacy candidate score is high.
- [ ] Define canonical fields: `canonicalScore`, `canonicalScoreBand`, `formalOpportunityEligible`, `blockingFactors`, `scoreContributors`.
- [ ] Ensure brief consumes only canonical score/status.
- [ ] Preserve candidate/debug score only under diagnostics.

**Verify:**

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_opportunity_standard_gate.py \
  tests/test_e2e_business_brief_direct_renderer.py \
  -q
```

**Acceptance:** Reports no longer show contradictory `90` vs `36` without explaining which is diagnostic and which is canonical.

### Task G70-2: Own-vs-Competitor Proof Binder

**Purpose:** Convert shelf/top300/own goods into scene-specific supply gap proof.

**Files:**
- Modify: `skills/core/shelf-market-intelligence/scripts/build_shelf_evidence_candidates.py`
- Modify: `skills/core/evidence-pack/scripts/build_evidence_pack.py`
- Modify: `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py`
- Extend: `tests/test_shelf_evidence_candidates_full_contract.py`
- Extend: `tests/test_evidence_pack_mapping.py`
- Extend: `tests/test_normalized_fact_matrix.py`

**Required evidence roles:**
- `ownProductProof`
- `competitorBenchmarkProof`
- `supplyGapProof`
- `proofStandardGap`

**Steps:**
- [ ] Add extraction for入户地垫 proof standards from own and competitor product rows:防滑、吸水、刮泥、尺寸、门缝高度、易清洁、材质、风格.
- [ ] Add a binder that links each proof standard to own goods refs and competitor refs.
- [ ] Keep top300 competitors separate from own goods; never count own goods as competitor benchmark.
- [ ] Generate `shelf/own_competitor_proof_matrix.json`.
- [ ] Feed proof matrix into EvidencePack and normalized fact matrix.

**Verify:**

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_evidence_candidates_full_contract.py \
  tests/test_evidence_pack_mapping.py \
  tests/test_normalized_fact_matrix.py \
  -q
```

**Acceptance:** `supplyCarryGap` can move from `partial` to `pass` only when own/competitor proof matrix has at least one scene-relevant proof gap.

### Task G70-3: Optional Own SKU Detail Enrichment

**Purpose:** Use `/get_sku_info_pro` for own goods detail if live credentials/data are available.

**Files:**
- Modify: `skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py`
- Modify: `skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py`
- Extend: `tests/test_shelf_data_completeness_probe_contract.py`
- Extend: `tests/test_shelf_collection_runner_contract.py`

**Steps:**
- [ ] Add a DataAPI tool registry entry for `/get_sku_info_pro?goods_id_list=${ownGoodsIdsCsv}`.
- [ ] Read own goods IDs from `dim_ind_goods_m`.
- [ ] Store raw response under `shelf/raw/own_sku_info_pro.json`.
- [ ] Map SKU/spec/title/image/price/material fields into proof matrix when present.
- [ ] If endpoint is unavailable, record `dataGaps[]`; do not fake SKU details.

**Verify:**

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_data_completeness_probe_contract.py \
  tests/test_shelf_collection_runner_contract.py \
  -q
```

**Acceptance:** Own SKU detail improves target object labels from raw goods IDs to business-readable product/SKU labels when live data exists.

### Task G70-4: Scene x Demand x Supply Opportunity Assembler

**Purpose:** Promote one opportunity only when the full opportunity definition is satisfied.

**Files:**
- Modify: `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py`
- Modify: `skills/core/opportunity-vector-optimizer/scripts/build_scene_candidate_matrix.py` if scene fields are missing
- Extend: `tests/test_opportunity_standard_gate.py`
- Extend: `tests/test_multi_opportunity_split.py`

**Canonical opportunity definition:**

`已验证需求 × 趋势/增长信号 × 当前供给承接缺口 × 我方可执行性 × 可验证动作`

**Steps:**
- [ ] Require a scene candidate to carry:人群/角色、任务/触发时刻、使用情境、约束条件、期望结果、顾虑/证明标准.
- [ ] Bind each gate factor to concrete refs, not generic category-level text.
- [ ] Compute canonical score from factor statuses and proof strength.
- [ ] Promote formal opportunity only when canonical score `>70` and no blocking factor remains.
- [ ] Keep lower-score candidates visible only as material todos or diagnostic candidates.

**Verify:**

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_opportunity_standard_gate.py \
  tests/test_multi_opportunity_split.py \
  -q
```

**Acceptance:** At least one entryway mat scene becomes formal only after proof matrix is present; otherwise the report explains exactly which factor blocks it.

### Task G70-5: Action-Specific Evidence Tightening

**Purpose:** Ensure three visible actions each have distinct cause analysis and proof.

**Files:**
- Modify: `skills/core/opportunity-action-plan/scripts/build_action_candidate_matrix.py`
- Modify: `skills/core/opportunity-action-plan/scripts/build_action_quality_report.py`
- Modify: `skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py`
- Extend: `tests/test_action_candidate_matrix.py`
- Extend: `tests/test_action_quality_report.py`
- Extend: `tests/test_tp_p2_5_business_brief_action_readiness.py`

**Action-specific minimum proof:**
- `link_fission`: own SKU/link groups, split basis, price/title/image variables, conversion metric.
- `title_optimizer`: current own title/title keywords, competitor title/search terms, demand phrase gap.
- `content_script`: scene notes/comments, content hook, proof shot requirement, CTA/comment behavior.

**Steps:**
- [ ] Split action target refs into `ownProductTargets`, `contentAssetTargets`, `benchmarkTargets`, and `referenceEvidence`.
- [ ] Prevent content note IDs from being rendered as product targets.
- [ ] Mark title/content actions `proof_ready` or `data_needed` unless action-specific evidence exists.
- [ ] Generate action rationale from `actionEvidenceBundle.actionSpecificEvidenceRefs`, not opportunity summary.
- [ ] Add overlap penalty when action-specific refs duplicate opportunity refs.

**Verify:**

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_action_candidate_matrix.py \
  tests/test_action_quality_report.py \
  tests/test_tp_p2_5_business_brief_action_readiness.py \
  -q
```

**Acceptance:** Three visible actions have different rationale, different evidence bundle shape, and no product target pollution.

### Task G70-6: Business Brief Goal Rendering

**Purpose:** Render the final brief as a decision artifact, not a debug dump.

**Files:**
- Modify: `skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py`
- Modify: `skills/core/opportunity-reasoning-report/scripts/validate_e2e_business_brief.py`
- Extend: `tests/test_e2e_business_brief_direct_renderer.py`
- Extend: `tests/test_business_brief_contract.py`

**Steps:**
- [ ] Render only formal opportunity cards in the main opportunity section.
- [ ] Show one-line explanation for why the opportunity is `>70`.
- [ ] Render three action cards with `为什么做这个动作`, `针对什么对象`, `证据是什么`, `怎么验证`, `何时停止`.
- [ ] Move weak candidates and missing proof tasks into待补材料.
- [ ] Add category-aware validation for old-category term leakage.

**Verify:**

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_e2e_business_brief_direct_renderer.py \
  tests/test_business_brief_contract.py \
  -q
python3 skills/core/opportunity-reasoning-report/scripts/validate_e2e_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

**Acceptance:** `business_brief.html` shows at least one formal `>70` opportunity and three concrete action cards, with no wig-category wording.

### Task G70-7: Full Chain Rebuild and Goal Audit

**Purpose:** Rebuild from evidence through brief and produce the final evaluation package.

**Commands:**

```bash
python3 skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/build_emergent_lane_candidates.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/build_scene_candidate_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_opportunity_insight_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-action-plan/scripts/build_action_candidate_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-action-plan/scripts/build_action_quality_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/shared/eval/scripts/build_goal_70_action_audit.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

**Acceptance:** Final execution package includes code changes, generated artifacts, metric results, gaps, and next-step recommendation.

## 5. Full Regression Suite

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_collection_runner_contract.py \
  tests/test_shelf_data_completeness_probe_contract.py \
  tests/test_shelf_evidence_candidates_full_contract.py \
  tests/test_evidence_pack_mapping.py \
  tests/test_normalized_fact_matrix.py \
  tests/test_insight_findings.py \
  tests/test_opportunity_standard_gate.py \
  tests/test_action_candidate_matrix.py \
  tests/test_action_quality_report.py \
  tests/test_e2e_business_brief_direct_renderer.py \
  tests/test_business_brief_contract.py \
  tests/test_entryway_goal_70_action_audit.py \
  -q

python3 skills/adapters/validate_skill_manifests.py
python3 skills/adapters/hermes_loader.py --check
python3 skills/adapters/openclaw_loader.py --check
```

## 6. Recommended Execution Order

1. `G70-0`: create goal audit first, so every run has the same scorecard.
2. `G70-1`: fix canonical score/status contract before changing data logic.
3. `G70-2`: bind own-vs-competitor proof gap; this is the main reason opportunities are not formal.
4. `G70-3`: optionally enrich own SKU details with `/get_sku_info_pro` if live data is available.
5. `G70-4`: promote one scene-backed opportunity only when the five-factor definition closes.
6. `G70-5`: tighten action-specific evidence and target object typing.
7. `G70-6`: render the brief from canonical opportunity/action artifacts.
8. `G70-7`: rebuild and produce final goal audit.

## 7. Stop Conditions

Stop and ask for review if any of these happen:

- Live DataAPI does not return own SKU/top300 fields needed for proof binding.
- The only way to reach `>70` is to relax the opportunity definition or ignore a blocking proof gap.
- Fewer than three action cards can be made action-specific without fabricating evidence.
- Old category terms appear in opportunity or action outputs.
- The chain produces contradictory score/status fields after `G70-1`.
