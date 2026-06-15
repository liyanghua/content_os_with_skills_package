# 05 Next Steps

## Before Rerun

Add the following runtime keys to `.env` or the runtime secret source:

```text
ZICHEN_APP_CODE_KEY=<do not commit>
ZICHEN_APP_CODE=<do not commit>
```

## Runner Adapter Requirements

`TP-E2E-2e` must:

- Read `ZICHEN_TENANT_ID`, `ZICHEN_USER_ID`, `ZICHEN_BASE_URL`.
- Read `ZICHEN_APP_CODE_KEY`, `ZICHEN_APP_CODE`.
- Put tenant/user in query params.
- Put appCodeKey/appCode in headers.
- Avoid logging or writing raw header values to artifacts.

## Review Gate

Do not rerun E2E-2 as `passed` until:

```text
dataApiHeaderAuthPresent = true
shelfEndpointFamilyValid = true
rawSecretLeakageCount = 0
```
