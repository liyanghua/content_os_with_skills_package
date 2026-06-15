# Gap To Target

This run is a `partial_pass`.

## What Improved

1. XHS content/comment collection is usable.
   - 51 content notes and 36 comments were mapped.
   - `directDemandFactCount` moved from 0 to 36.
   - `missingJoinKeyCount=0`, so comments are traceable.

2. Opportunity optimizer now has a real validated opportunity.
   - `validatedOpportunityCount=1`.
   - The validated opportunity is purchase-entry/link demand.

3. Score gate no longer blocks validated optimizer output as `optimizer_gap`.
   - New input mode: `optimizer_validated`.
   - `rankedOpportunityCards=1`.

4. Business brief old category leakage is removed.
   - No `刘海/假发/高颅顶/遮白发/发缝/网底/真人试戴` leaks in entryway brief and main P1 artifacts.

## Remaining Gaps

### Gap 1: L2 overall still fails

`eval/run_eval_report.json`:

```text
overallPass=false
inputFreshnessPass=false
staleArtifactCount=11
```

Main reasons:

- `strategy/category_profile.json` missing lineage.
- Optimizer artifacts are marked stale after score gate rebuild due current freshness dependency graph.
- Legacy artifacts are absent: `opportunity_cards`, `execution_blueprint`, `opportunity_action_plan`。

Impact:

- E2E-3 cannot be promoted as a fully green baseline.

### Gap 2: Brief opportunity section is still thin

Although optimizer has one validated opportunity, brief still reports it as low score/candidate in visible grouping:

```text
scoreBand=low
baseWeightedScore=0.3628
validatedCount in brief groups=0
candidateCount in brief groups=1
```

Root cause:

- New P1/P2 direct artifacts are available, but brief opportunity framework still relies on legacy reasoning card chains for rich category/scenario/pain/framework rows.
- Score gate fallback respects optimizer `optimizationScore=0.3628`, so visible threshold logic hides the opportunity as formal visible opportunity.

Impact:

- Action cards are visible, but one-line conclusion and opportunity card details are not yet decision-grade.

### Gap 3: Action-specific evidence remains weak

`action_quality_report`:

```text
actionSpecificityRate=0.3333
actionEvidenceOverlapRate=0.6667
quality.overallPass=false
```

Only `link_fission` is `action_specific`; title optimizer and content script still need stronger action-specific evidence separation.

Impact:

- This matches the earlier product concern: action cards still risk sharing opportunity-level rationale.

### Gap 4: Validator is not category-aware

`validate_business_brief.py` still expects wig-specific proof tasks:

```text
真人试戴前后对比
发缝/网底近景
厚薄/透气孔
真实评价/买家秀
```

For entryway mat, the correct proof standards should come from `category_profile.proofStandards`:

```text
防滑 / 吸水 / 刮泥 / 门缝高度 / 易清洁
```

Impact:

- The validator is not a valid pass/fail gate for non-wig categories yet.

### Gap 5: DY direct demand remains absent

XHS direct demand is now available, but DY content/comment collection remains a recorded gap.

Impact:

- Cross-channel confidence is still limited.

## Blocking Assessment

- Blocking for E2E-3 full approval: yes.
- Blocking for reviewing current business brief manually: no.
- Blocking for entering P2 action-specific evidence tightening: no.

Recommended status: `partial_pass`, stop for user review.
