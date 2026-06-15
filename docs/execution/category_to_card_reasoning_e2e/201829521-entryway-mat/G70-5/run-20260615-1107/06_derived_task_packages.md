# G70-5 Derived Task Packages

## G70-6: L2 Adapter and Freshness Reconciliation

Priority: P0 for full active goal completion.

Source: G70-5 eval shows goal audit passed but L2 remains failed.

Acceptance:

- L2 `briefQuality.actionCardCount >= 3`
- L2 `actionExecutability.actionSpecificityRate == 1.0`
- L2 `actionExecutability.actionEvidenceOverlapRate == 0.0`
- Freshness gaps are either fixed or explicitly classified.

## G70-8: Opportunity Set Differentiation

Priority: P1 after active goal.

Source: standard gate currently promotes 10 formal opportunities with max score 100.

Acceptance:

- Formal opportunity set is deduplicated by scene / demand / supply gap identity.
- Score spread explains why the top opportunity ranks above other scene candidates.

## G70-9: Own SKU Label Enrichment

Priority: P2 after active goal.

Source: action target labels still use goodsId in many places.

Acceptance:

- `targetProducts[].title` uses business-readable goods title when available.
- Data gaps are recorded if SKU detail endpoint lacks fields.

