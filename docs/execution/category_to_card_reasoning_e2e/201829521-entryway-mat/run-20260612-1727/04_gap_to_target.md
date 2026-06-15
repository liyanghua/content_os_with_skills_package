# 04 Gap To Target

## Blocking Gap：Header auth not configured

Expected:

- `.env` or runtime secret source provides `ZICHEN_APP_CODE_KEY` and `ZICHEN_APP_CODE`.
- Runner attaches them as `x-ca-appCodeKey` and `x-ca-appCode`.

Actual:

- Key presence check shows those env keys are missing.

Impact:

- Even with corrected `/data/...` endpoints, DataAPI calls may fail signature/auth checks.

## Still Blocking

- DataAPI v2 shelf runner adapter is still missing.
- No real shelf raw rows exist yet.
- XHS/DY content raw has not been collected.
