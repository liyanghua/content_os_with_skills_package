# 06 Derived Task Packages

## TP-E2E-2e：DataAPI v2 Shelf Runner Adapter

Priority: P0 blocking  
Source: E2E-2 correction run `run-20260612-1712`

Scope:

- Add a DataAPI growth v2 execution path to shelf collection.
- Do not remove legacy Sky Tree support because existing tests and prior categories still use it.
- Select endpoint family from plan/source config.
- Add URL builder rule for baseUrl with or without `/data`.
- Add DataAPI header auth: `x-ca-appCodeKey` from `ZICHEN_APP_CODE_KEY`, `x-ca-appCode` from `ZICHEN_APP_CODE`.
- Preserve `tenantId` and `userId` as query params.
- Correct weekly speed endpoint to `ads_ind_sycm_category_speed_goods_w`.

Acceptance:

- Synthetic runner test proves DataAPI v2 endpoints are called.
- Synthetic runner test proves auth headers are attached without logging raw secrets.
- Legacy runner tests still pass.
- E2E-2 can be rerun without `/ind-api` or `/self-api` endpoints.

## TP-E2E-2b：XHS Content Raw Collection For Entryway Mat

Priority: P0 after shelf interface correction  
Source: unchanged from previous E2E-2 run

Acceptance:

- XHS raw files exist for at least 80% of must-collect keywords.
- Raw manifest records query, platform, page/cursor, record count and failure reason.
