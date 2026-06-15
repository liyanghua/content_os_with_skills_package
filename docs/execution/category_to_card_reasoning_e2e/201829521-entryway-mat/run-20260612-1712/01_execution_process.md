# 01 Execution Process

## 1. Root Cause Investigation

The user pointed out that `collection/raw_data_manifest.json` used the wrong shelf acquisition interface.

I traced:

```text
DataAPI/category-tree.json
-> category path for 201829521
-> shelf_collection_plan.json
-> shelf_collection_plan_runtime.json
-> run_shelf_collection.py endpoint catalog
-> raw_shelf_manifest.json
```

Finding:

- `DataAPI/category-tree.json` validates the tenant category path:

```text
居家布艺 / 地垫(新) / 入户地垫
```

- The DataAPI interface document defines the correct shelf endpoint family as `经营增长体系2.0 /data/...`.
- The existing runner catalog uses legacy `/ind-api/data/...` and `/self-api/data/...` endpoints.
- The weekly speed endpoint was also wrong in the legacy catalog: valid DataAPI endpoint is `ads_ind_sycm_category_speed_goods_w`.

Therefore, the previous E2E-2 result should be interpreted as invalid endpoint family, not a valid network-level API failure.

## 2. Correct Endpoint Plan

Added:

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json
```

This plan defines:

- `interfaceFamily = dataapi_growth_v2`
- category tree path
- hidden tenant runtime config references
- doc endpoint `/data/...`
- relative endpoint for the case where configured baseUrl already ends with `/data`

## 3. Manifest Correction

Updated:

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json
projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/data_gap_report.md
```

The corrected state is:

```text
shelfRawCollection.overallStatus = blocked_invalid_endpoint_family
raw_shelf_manifest.overallStatus = blocked_invalid_endpoint_family
readyForE2E3 = false
```

## 4. Existing Plan Correction

Updated:

```text
projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan.json
```

It now points to:

```text
shelf/shelf_collection_plan_dataapi_v2.json
DataAPI/category-tree.json
DataAPI/智能体数仓完整接口文档_整理版.md
```

and explicitly marks:

```text
legacySkyTreeEndpointFamilyAllowed = false
runnerAdapterStatus = missing_dataapi_v2_adapter
```

## 5. Verification

Ran JSON static validation for:

```text
collection/raw_data_manifest.json
shelf/raw_shelf_manifest.json
shelf/shelf_collection_plan_dataapi_v2.json
shelf/shelf_collection_plan.json
```

All parse successfully.
