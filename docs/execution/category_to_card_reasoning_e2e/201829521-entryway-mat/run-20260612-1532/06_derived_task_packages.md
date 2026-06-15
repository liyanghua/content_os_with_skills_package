# 06 Derived Task Packages

## TP-E2E-2a：Network-Enabled Shelf Raw Rerun

Priority: P0 blocking  
Source: E2E-2 run `run-20260612-1532`  
Reason: Current environment blocked DataAPI/Sky Tree network calls.

Acceptance:

- `shelf/raw_shelf_manifest.json` has at least one successful market tool execution.
- `shelf/raw/*.json` exists.
- Each failed tool has a concrete API or data reason, not sandbox network failure.

## TP-E2E-2b：XHS Content Raw Collection For Entryway Mat

Priority: P0 blocking for content evidence  
Source: E2E-2 run `run-20260612-1532`  
Reason: Must-collect content keywords have 0 raw coverage.

Acceptance:

- XHS raw files exist for at least 80% of must-collect keywords.
- Raw manifest records query, platform, page/cursor, record count and failure reason.
- No DY change is required unless the user explicitly expands scope.

## TP-E2E-2c：Own Goods Boundary Confirmation

Priority: P1 for reverse evidence and action target specificity  
Source: E2E-2 run `run-20260612-1532`  
Reason: Own goods and own metrics collection remains disabled until boundary review.

Acceptance:

- Own brands, shops and goods candidates are reviewed.
- Excluded brands/shops are recorded.
- Own goods / own metrics calls can be safely enabled in collection plan.

## TP-E2E-2d：Runtime Plan Commit Safety

Priority: P0 before git commit  
Source: E2E-2 run `run-20260612-1532`  
Reason: `shelf_collection_plan_runtime.json` contains tenant-level runtime values.

Acceptance:

- Decide whether runtime plan should be committed, redacted, or regenerated locally from `.env`.
- If committed, confirm it does not violate repository secret policy.
