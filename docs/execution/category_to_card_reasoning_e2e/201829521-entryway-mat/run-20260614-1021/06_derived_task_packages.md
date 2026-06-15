# Derived Task Packages

## TP-E2E-3b：Entryway Content Direct Demand Collection

Priority: P0 blocking before formal opportunity/action quality assessment.

Source: E2E-3 shows `directDemandFactCount=0` and all opportunities are proxy-only.

Scope:

- Use configured trigger keywords plus DataAPI keyword ranking suggestions.
- Collect XHS/DY notes, comments, interactions and negative expressions.
- Preserve channel distinction while mapping to the unified content/comment protocol.
- Do not treat shelf proxy as direct demand.

Acceptance:

- `directDemandFactCount > 0`
- `scenarioPreferences` or `purchaseBarriers` populated when evidence exists
- No old category term leakage
- Re-run E2E-3 and compare L2 metrics.

## TP-E2E-3c：Legacy Blueprint Gap Fallback

Priority: P1.

Source: `build_execution_blueprint.py` fails because `reasoning/demand_signals.json` is absent for the new P1/P2 chain.

Scope:

- If P2 `action_quality_report.json` exists, blueprint should produce a gap-only or empty blueprint instead of crashing.
- It must not fabricate action cards.

Acceptance:

- `blueprints/execution_blueprint.json` exists with `overallPass=false`.
- No formal action plan is emitted unless action candidates are `action_ready/proof_ready`.

## TP-E2E-3d：Category Profile Lineage Backfill

Priority: P1.

Source: `inputFreshnessPass=false` due `strategy/category_profile.json:missing_lineage`.

Acceptance:

- Category profile has lineage/upstream refs.
- Freshness check no longer marks it as stale solely due missing lineage.

## TP-E2E-3e：EvidencePack Task ID Contract Fix

Priority: P1.

Source: L1 schema conformance reports `evidence_pack` missing required `taskId`.

Acceptance:

- `evidence/evidence_pack.json` includes `taskId=e2e_201829521`.
- `schemaConformanceRate` improves on the next eval run.

