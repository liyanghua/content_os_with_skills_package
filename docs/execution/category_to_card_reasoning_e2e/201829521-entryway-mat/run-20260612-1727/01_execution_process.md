# 01 Execution Process

## 1. New Evidence

The user provided a working DataAPI curl shape for tenant category tree:

```text
POST .../5/data/goods/dim_ea_tb_cate?tenantId=...&userId=...
headers: x-ca-appCodeKey, x-ca-appCode, Content-Type
```

The important implementation detail is not the secret value; it is the auth contract:

```text
tenantId/userId in query
x-ca-appCodeKey/x-ca-appCode in headers
Content-Type: application/json
```

## 2. Runtime Config Check

Checked `.env` key presence only. Current available keys include:

```text
ZICHEN_TENANT_ID
ZICHEN_USER_ID
ZICHEN_BASE_URL
```

Missing keys:

```text
ZICHEN_APP_CODE_KEY
ZICHEN_APP_CODE
```

No raw secret values were printed or written.

## 3. Artifact Updates

Updated the DataAPI v2 shelf plan to include:

```json
"auth": {
  "style": "tenant_user_query_plus_ca_headers",
  "headers": {
    "x-ca-appCodeKey": {"envKey": "ZICHEN_APP_CODE_KEY"},
    "x-ca-appCode": {"envKey": "ZICHEN_APP_CODE"}
  }
}
```

Also updated raw manifest, shelf manifest, config check, and data gap report so the auth requirement is visible before rerun.

## 4. Verification

Ran JSON parse checks and searched for accidental raw secret leakage. No raw appCode values were found under the E2E project or execution docs.
