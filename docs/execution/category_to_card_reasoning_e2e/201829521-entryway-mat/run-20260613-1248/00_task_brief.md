# TP-E2E-2m-c Task Brief：Dim Goods Seed + Agent Goods Core Metrics Probe

## 目标

将用户已验证可用的两个 DataAPI 端点纳入 shelf completeness probe：

- `/data/dim_ind_goods_m`：作为当前租户/用户下的商品 seed 来源。
- `/agent/goods_id/ads_fact_item_summary_d`：基于 seed 出来的 `goods_id` 探测商品核心经营指标。

本轮只恢复 raw/probe 能力，不生成机会卡、动作卡或评分。

## 输入

- `docs/specs/category_to_card_reasoning_end_to_end_implementation_guide.md`
- `skills/core/shelf-market-intelligence/scripts/probe_shelf_data_completeness.py`
- `tests/test_shelf_data_completeness_probe_contract.py`
- `DataAPI/智能体数仓完整接口文档_整理版.md`
- 用户确认：`/data/dim_ind_goods_m` 有自有商品列表，`/agent/goods_id/ads_fact_item_summary_d` 可用。

## 输出

- 更新后的 shelf completeness probe endpoint registry。
- 新增合同测试，覆盖 `dim_ind_goods_m -> goods_id -> agent goods summary`。
- 更新后的 skill/spec 规范。

## 目标指标

| 指标 | 目标 |
|---|---:|
| `ownGoodsSeedResolved` | true when `dim_ind_goods_m` returns rows |
| `ownGoodsSeedSource` | present |
| `ownGoodsMarketGoodsMixingCount` | 0 |
| `rawSecretLeakageCount` | 0 |
| probe contract tests | pass |

