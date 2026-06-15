# 02 Result Artifacts

## Code Artifacts

| Path | Summary |
|---|---|
| `skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py` | 新增 DataAPI v2 runner branch、env descriptor resolution、CA headers、redacted manifest、unsupported gap。 |
| `tests/test_shelf_collection_runner_contract.py` | 新增 DataAPI registry runner contract tests，并保留 legacy runner regression。 |
| `skills/core/shelf-market-intelligence/SKILL.md` | 补充 DataAPI v2 plan 使用说明和 pitfalls。 |

## Project Artifacts

| Path | Status |
|---|---|
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json` | `partial`；0/7 success；网络被 sandbox 阻止。 |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json` | 已更新为 adapter implemented + live network blocked。 |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/data_gap_report.md` | 已更新当前 gap，不再说 adapter/auth 缺失。 |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json` | `runner_adapter_implemented_pending_live_network_rerun`。 |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan.json` | `runner_adapter_implemented_pending_live_network_rerun`。 |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/category_runtime_config_check.json` | `dataApiHeaderAuthPresent=true`。 |

## Hashes

| Path | sha256 |
|---|---|
| `skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py` | `587b49dfe98a9d4a8320d4f3ab0f593da538b9da297bd71e86437bbfb3624e7c` |
| `tests/test_shelf_collection_runner_contract.py` | `21ce6fdb5f0966cffe533829c746f06b2d3672038f38adf7d9a548a0b2310fe0` |
| `skills/core/shelf-market-intelligence/SKILL.md` | `b206adb94601e547267bbbdaeae739a2aca59bd50b440c8654349c785ddba046` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/raw_shelf_manifest.json` | `785a29c3036eb752a696b98eb1281dfd10d1b09196bf0526aeffb951bef612f8` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/raw_data_manifest.json` | `b387b4e4dae1aac2f166ddd963e78b23a110c4812fda762e309015109c575b01` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/collection/data_gap_report.md` | `070b0e0f289709bb2d7732c73ef8891048401bc7346cc2bf543a7099f8d66e71` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json` | `b549d41d4d664e00fa1da587ae317b659e9a3361976ae41784681d18ba0068ef` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan.json` | `65bbdde61215040c89d9a7f11032cbb50f252b6029c059c1cf97b5f7d2a3f617` |
| `projects/entryway-mat/opportunity_tasks/e2e_201829521/strategy/category_runtime_config_check.json` | `e5768f258f8f6854325f55c1bb227a0f670abf33825727df5122febc500d5967` |
