# Derived Task Packages

## TP-E2E-3g：Category-aware Business Brief Validator

Priority: P0 before full E2E-3 approval.

Source: `validate_business_brief.py` still requires wig-specific proof tasks for entryway mat.

Scope:

- Load `strategy/category_profile.json`.
- Replace hardcoded proof task expectations with `category_profile.proofStandards`.
- Keep wig fixture expectations when category profile lacks rendering config.

Acceptance:

- Entryway brief validation no longer requires `真人试戴前后对比 / 发缝/网底近景`。
- Entryway validation requires `防滑 / 吸水 / 刮泥 / 门缝高度 / 易清洁` proof standards when present.

## TP-E2E-3h：Direct P1/P2 Opportunity Brief Rendering

Priority: P0 before business review baseline.

Source: brief one-line conclusion and opportunity details remain thin because legacy reasoning card chains are absent.

Scope:

- Build opportunity conclusion/framework directly from:
  - `opportunity_optimization_result.validatedOpportunities`
  - `laneSummary`
  - `insight_findings`
  - `normalized_fact_matrix`
  - `category_profile`
- Do not require `reasoning_card_report.json` for new P1/P2 chain.

Acceptance:

- `business_brief.json.opportunityGroups.validatedOpportunities` includes optimizer validated opportunities when business rule accepts them.
- Opportunity detail has `机会主题 / 痛点陈述 / 需求证据 / 竞争空白 / 我方承接现状 / 先验证什么`。

## TP-E2E-3i：Action-specific Evidence Tightening

Priority: P1.

Source: `actionSpecificityRate=0.3333` and `actionEvidenceOverlapRate=0.6667`.

Scope:

- For title optimizer: require title/search/click/SKU-specific evidence.
- For content script: require content scene/comment/script/material evidence.
- Do not mark generic opportunity refs as action-specific.

Acceptance:

- `actionSpecificityRate >= 0.70`。
- `actionEvidenceOverlapRate` decreases.
- Brief action rationales clearly differ by action type.

## TP-E2E-3j：Freshness Lineage Repair

Priority: P1.

Source:

- `inputFreshnessPass=false`
- `strategy/category_profile.json:missing_lineage`
- optimizer artifacts marked older than score gate.

Scope:

- Add lineage to category profile or create adapter-side accepted bootstrap lineage.
- Review freshness dependency direction between optimizer and score gate to avoid cycle-like stale flags.

Acceptance:

- `inputFreshnessPass=true` after a clean E2E rebuild.

## TP-E2E-3k：DY Content Gap Closure

Priority: P2.

Source: TP-E2E-3b live only covers XHS.

Scope:

- Add or validate DY content/comment collection for entryway mat.
- Preserve channel distinction and do not merge XHS/DY as one source.

Acceptance:

- DY raw manifest available, or gap report explicitly records why DY is unavailable.
