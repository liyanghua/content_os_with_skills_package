# Entryway Mat Goal 70 + 3 Action Cards Implementation Plan

> **For agentic workers:** REQUIRED: Use `superpowers:executing-plans` to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking. Execute one task batch at a time, create the required execution package, then stop for user review.

**Goal:** Make the `入户地垫 / 201829521` pipeline produce at least one formal opportunity card with canonical score `>70` and at least three visible action cards, each with action-specific cause analysis, target object, evidence bundle, validation metric, and exit criteria.

**Architecture:** Keep the five-layer chain intact: raw collection -> unified evidence -> computable facts/findings -> opportunity/action reasoning -> business expression/eval. The opportunity card must pass the standard gate; the action cards must pass P2 action quality rather than copying opportunity rationale. Do not relax the score gate or fabricate evidence.

**Tech Stack:** Python builders, JSON artifacts, pytest contract tests, DataAPI/TikHub artifacts, EvidencePack 2.0, normalized fact matrix, insight findings, opportunity standard gate, action candidate matrix, action quality report, business brief renderer, L2 eval report.

---

## Current Chain Review

Artifact root:

`projects/entryway-mat/opportunity_tasks/e2e_201829521`

Current goal audit:

| Metric | Current | Target | Status |
| --- | ---: | --- | --- |
| `formalOpportunityCount` | 10 | `>=1` | passed |
| `maxFormalOpportunityScore` | 100.0 | `>70` | passed |
| `businessBriefVisibleOpportunityCount` | 10 | `>=1` | passed |
| `visibleActionCardCount` | 3 | `>=3` | passed |
| `visibleActionCardsWithSpecificCauseAnalysis` | 1 | `>=3` | failed |
| `actionSpecificityRate` | 0.3333 | `>=0.85` | failed |
| `actionEvidenceOverlapRate` | 0.6667 | `<=0.10` | failed |
| `targetObjectSpecificityRate` | 1.0 | `1.0` | passed |
| `validationMetricCoverageRate` | 1.0 | `1.0` | passed |
| `oldCategoryTermLeakageCount` | 0 | `0` | passed |

Current opportunity gate:

- `opportunityCandidateCount=10`
- `dataNeededCount=0`
- `allFiveFactorCoverageRate=1.0`
- `verifiedDemandSpecificityRate=1.0`
- `oldCategoryOpportunityLeakageCount=0`

Current action quality:

- `actionCandidateCount=3`
- `visibleActionCardCount=3`
- `actionReadyOpportunityRate=1.0`
- `actionSpecificityRate=0.3333`
- `actionEvidenceOverlapRate=0.6667`
- Overlap actions: `title_optimizer`, `content_script`

Current L2 eval:

- `overallPass=false`
- `inputFreshnessPass=false`
- L2 still reports `briefQuality.actionCardCount=0` because the shared L2 adapter has not fully read the E2E brief schema.

## Diagnosis

The goal is no longer blocked by opportunity score. The standard gate can now produce formal opportunities above 70, with no旧品类词 leakage. The remaining blocker is action quality.

Main issues:

1. `title_optimizer` and `content_script` reuse opportunity demand refs as action-specific refs.
2. `targetObjects` mixes real own products with proof-gap evidence, so proof standards such as `防滑证明` are rendered as target products.
3. `business_brief` renders `reasonFromOpportunity` as `actionRationale`, so the action cause sounds like a generic opportunity reason.
4. L2 report has two adapter/freshness issues that should be fixed after action cards are made correct.

## Acceptance Criteria

The goal can be considered complete only when these pass on the entryway-mat artifact root:

- `formalOpportunityCount >= 1`
- `maxFormalOpportunityScore > 70`
- `businessBriefVisibleOpportunityCount >= 1`
- `visibleActionCardCount >= 3`
- `visibleActionCardsWithSpecificCauseAnalysis >= 3`
- `actionSpecificityRate >= 0.85`
- `actionEvidenceOverlapRate <= 0.10`
- `targetObjectSpecificityRate == 1.0`
- `validationMetricCoverageRate == 1.0`
- `oldCategoryOpportunityLeakageCount == 0`
- `oldCategoryTermLeakageCount == 0`

Each visible action card must explicitly answer:

- Why this action, not merely why this opportunity exists?
- What exact object is changed?
- Which action-specific evidence supports it?
- Which benchmark or reverse evidence proves the gap?
- What metric validates it?
- What exit criteria stops it?

## Task G70-5: Action-Specific Evidence Tightening

**Purpose:** Make the three visible action cards each have distinct action-specific cause analysis and non-overlapping evidence bundles.

**Files:**

- Modify: `skills/reasoning/action-evaluation/scripts/build_action_evaluation.py`
- Modify: `skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py`
- Extend: `tests/test_action_quality_report.py`
- Extend: `tests/test_e2e_business_brief_direct_renderer.py`
- Extend: `tests/test_entryway_goal_70_action_audit.py`

**Execution package:**

`docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/G70-5/run-YYYYMMDD-HHMM/`

**Steps:**

- [ ] Write failing tests proving `title_optimizer` and `content_script` cannot count overlapping opportunity refs as action-specific refs.
- [ ] Write failing tests proving proof-gap evidence is not rendered as a product target.
- [ ] Add action-type evidence selection:
  - `link_fission`: own SKU/link refs, split dimensions, price/title/image variables, conversion metric.
  - `title_optimizer`: own product/title refs, keyword/title gap refs, competitor title/search refs, proof-standard gap refs.
  - `content_script`: content notes/comments, negative expressions, scene hooks, proof shot requirements, CTA/comment behavior.
- [ ] Split action objects into `ownProductTargets`, `contentAssetTargets`, `benchmarkTargets`, and `referenceEvidence`.
- [ ] Generate `actionRationale` from action-specific evidence, not `reasonFromOpportunity`.
- [ ] Rebuild action matrix, action quality, business brief, goal audit, and L2 eval.
- [ ] Write execution package with process, artifacts, metrics, gaps, and next-step recommendation.

**Verify:**

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_action_quality_report.py \
  tests/test_e2e_business_brief_direct_renderer.py \
  tests/test_entryway_goal_70_action_audit.py \
  -q

python3 skills/reasoning/action-evaluation/scripts/build_action_evaluation.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521

python3 skills/shared/eval/scripts/build_goal_70_action_audit.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

**Acceptance:**

- `visibleActionCardsWithSpecificCauseAnalysis >= 3`
- `actionSpecificityRate >= 0.85`
- `actionEvidenceOverlapRate <= 0.10`
- `targetProducts` contains only own products, not proof gaps.
- `business_brief.html` shows three distinct action reasons.

## Task G70-6: L2 Adapter and Freshness Reconciliation

**Purpose:** Make shared L2 evaluation understand the E2E brief/action schema and remove stale lineage false negatives after a rebuild.

**Files:**

- Modify: `skills/shared/eval/scripts/build_run_eval_report.py`
- Modify: `skills/shared/eval/metrics_schema.py`
- Extend: `tests/test_opportunity_l2_business_quality_eval.py`

**Execution package:**

`docs/execution/category_to_card_reasoning_e2e/201829521-entryway-mat/G70-6/run-YYYYMMDD-HHMM/`

**Steps:**

- [ ] Write failing test where E2E `business_brief.json.actionCards[]` counts toward `briefQuality.actionCardCount`.
- [ ] Teach L2 action executability to read `action_quality_report.json.metrics`.
- [ ] Rebuild the chain in dependency order to refresh lineage.
- [ ] Treat unresolved static config lineage gaps separately from generated artifact staleness.
- [ ] Write execution package and stop for review.

**Verify:**

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_opportunity_l2_business_quality_eval.py \
  -q

python3 skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --fixture-id entryway_mat_201829521
```

**Acceptance:**

- L2 no longer reports `briefQuality.actionCardCount=0` when E2E action cards exist.
- L2 action metrics match `action_quality_report`.
- Remaining freshness gaps are either fixed or explicitly classified as non-blocking static config gaps.

## Task G70-7: Final End-to-End Rebuild and Review Package

**Purpose:** Produce the final artifacts the user can inspect: opportunity insight report, business brief, action cards, and evaluation reports.

**Files/Outputs:**

- Output: `opportunity/opportunity_standard_gate.json`
- Output: `opportunity/action_quality_report.json`
- Output: `opportunity/business_brief.html`
- Output: `evaluation/goal_70_action_audit.json`
- Output: `eval/run_eval_report.json`
- Execution package under `G70-7/run-YYYYMMDD-HHMM/`

**Steps:**

- [ ] Run the full rebuild from evidence/normalized facts through brief and eval.
- [ ] Run validators for opportunity gate, insight report, E2E business brief, and goal audit.
- [ ] Capture key metrics and links to generated HTML/MD reports.
- [ ] Record any residual quality gap such as overly broad `10` formal opportunities or weak score differentiation as a follow-up, not as a hidden pass.

**Verify:**

```bash
python3 skills/core/evidence-pack/scripts/build_evidence_pack.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/insight-report/scripts/build_insight_findings.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/build_emergent_lane_candidates.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/build_scene_candidate_matrix.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-vector-optimizer/scripts/build_opportunity_standard_gate.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/reasoning/action-evaluation/scripts/build_action_evaluation.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_opportunity_insight_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/core/opportunity-reasoning-report/scripts/build_e2e_business_brief.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/shared/eval/scripts/build_goal_70_action_audit.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
python3 skills/shared/eval/scripts/build_run_eval_report.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --fixture-id entryway_mat_201829521
```

**Acceptance:**

- Goal audit status is `passed`.
- `business_brief.html` has at least one formal opportunity score `>70`.
- `business_brief.html` has three concrete action cards with distinct reasons.
- Old category leakage remains zero.
- Execution package states whether L2 is fully passed or has explicitly non-blocking freshness/config warnings.

## Follow-Up Candidates After Goal Pass

These are not required for the immediate `>70 + 3 actions` goal, but should be recorded if still visible:

- Reduce excessive formal opportunities from `10` to a smaller, differentiated opportunity set.
- Improve product labels by consuming `/get_sku_info_pro` if live own SKU detail is available.
- Improve opportunity score spread so not every formal opportunity scores `100`.
- Promote E2E schema support into the standard `business_brief` and L2 eval contracts.

