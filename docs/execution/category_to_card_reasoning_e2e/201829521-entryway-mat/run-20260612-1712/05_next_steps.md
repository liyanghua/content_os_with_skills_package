# 05 Next Steps

## Recommended Next Task

Create `TP-E2E-2e：DataAPI v2 shelf runner adapter`.

Minimum acceptance:

- Reads `shelf/shelf_collection_plan_dataapi_v2.json`.
- Builds URL using:

```text
docEndpoint if baseUrl ends before /data
relativeEndpointWhenBaseUrlIncludesData if baseUrl already ends with /data
```

- Writes real responses to `shelf/raw/*.json`.
- Writes `raw_shelf_manifest.json` with `status=success/failed` based on real DataAPI responses.
- Preserves category tree lineage.
- Reads `x-ca-appCodeKey` and `x-ca-appCode` from runtime secrets / `.env` without writing raw values into artifacts.

## Rerun Rule

After adapter implementation, rerun E2E-2. Do not proceed to E2E-3 until:

```text
shelfEndpointFamilyValid = true
dataApiHeaderAuthPresent = true
shelf raw files exist or API failure reasons are real DataAPI responses
sampleDataSubstitutionCount = 0
```

## Content Follow-Up

Run XHS content collection for:

- 入户地垫
- 防滑地垫
- 吸水地垫
- 门口地垫
