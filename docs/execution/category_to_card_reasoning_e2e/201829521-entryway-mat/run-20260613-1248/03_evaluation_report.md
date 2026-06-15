# Evaluation Report

## 测试结果

| 命令 | 结果 |
|---|---|
| `pytest tests/test_shelf_data_completeness_probe_contract.py::test_probe_uses_dim_ind_goods_as_goods_seed_for_agent_goods_core_metrics -q` | pass |
| `pytest tests/test_shelf_data_completeness_probe_contract.py -q` | pass：3 passed |

## 指标评估

| 指标 | 目标 | 当前结果 | 状态 |
|---|---:|---:|---|
| `ownGoodsSeedResolved` | true when seed rows exist | synthetic true | pass |
| `ownGoodsSeedSource` | present | `dataapi.shelf.dim_ind_goods_m` | pass |
| `agentGoodsCoreMetricsProbeAvailable` | true or explicit gap | synthetic true | pass |
| `ownGoodsMarketGoodsMixingCount` | 0 | synthetic 0 | pass |
| `rawSecretLeakageCount` | 0 | not live-run | not_run |

## 结论

本轮 synthetic contract 达成：`/data/dim_ind_goods_m` 可作为 goods seed，且会触发 `/agent/goods_id/ads_fact_item_summary_d`。真实 DataAPI 仍需 live rerun 验证可用性和字段覆盖。

