# 04 Gap To Target

## Blocking Gap 1：DataAPI v2 runner adapter missing

Expected:

- Shelf collection runner builds URLs from `shelf_collection_plan_dataapi_v2.json`.
- It supports `/data/...` DataAPI endpoints.
- It handles configured baseUrl that may already end with `/data`.

Actual:

- Existing runner endpoint catalog is still legacy Sky Tree.
- DataAPI header auth is not yet represented by the runner.

Impact:

- No real shelf raw rows can be trusted from the previous attempt.
- E2E-3 formal EvidencePack remains blocked.

## Blocking Gap 2：DataAPI header auth missing

Expected:

- Runtime config provides `x-ca-appCodeKey` and `x-ca-appCode`.
- Runner attaches them as headers.
- Artifacts record only env key refs, never raw secret values.

Actual:

- `.env` key presence check found no `ZICHEN_APP_CODE_KEY` or `ZICHEN_APP_CODE`.

Impact:

- Correct `/data/...` endpoint calls may still fail signature/auth checks.

## Blocking Gap 3：Content raw still missing

Expected:

- XHS content raw covers required keywords.

Actual:

- XHS/DY content raw not executed.

Impact:

- No direct content-side demand evidence.

## Non-Blocking Gap：Own boundary pending

Own goods and own metrics remain disabled until brand/shop/goods boundaries are reviewed.

## Does This Block Next Task?

Yes, it blocks formal E2E-3.  
The next task should be the DataAPI v2 runner adapter, followed by a network-enabled E2E-2 rerun.
