# Execution Process

## 执行步骤

1. 复盘 `TP-E2E-2m-b` 缺口：`/data/goods/list/byUserIds` 仍无法稳定解析为商品 seed，导致商品级 probe 被跳过。
2. 查阅 DataAPI 文档，确认 `/agent/goods_id/ads_fact_item_summary_d` 参数为 query：`goods_id/start_time/end_time`。
3. 写 failing test：当 `/data/dim_ind_goods_m` 返回 `goods_id` 时，probe 必须调用 `/agent/goods_id/ads_fact_item_summary_d`。
4. 实现最小代码：
   - 新增 `OWN_GOODS_SEED_TOOLS`，让 `dim_ind_goods_m` 在 `goods_list_by_user_ids` 之前作为 seed 探针。
   - 新增 `collect_own_goods_seed()`，返回 `goods_ids` 和 `ownGoodsSeedSource`。
   - 新增 endpoint `dataapi.shelf.agent_goods_id_fact_item_summary_d`。
   - 在 `sampleInputs` 写入 `ownGoodsSeedSource`。
5. 更新规范：
   - `category_to_card_reasoning_end_to_end_implementation_guide.md` 新增 `TP-E2E-2m-c`。
   - `shelf-market-intelligence/SKILL.md` 写入 `dim_ind_goods_m` seed 与 agent 商品核心指标口径。

## 关键判断

- `/data/dim_ind_goods_m` 当前按用户确认作为本租户商品 seed 使用，但 artifact 仍记录 seed 来源，便于后续人工确认自有/竞品边界。
- 市场榜单商品仍只能进入 `marketSampleGoodsIds`，不能作为 own operation probe 的替代。
- `/agent/goods_id/ads_fact_item_summary_d` 是商品级经营指标 probe，不直接证明需求成立，也不直接生成 action readiness。

## 已运行命令

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_data_completeness_probe_contract.py::test_probe_uses_dim_ind_goods_as_goods_seed_for_agent_goods_core_metrics -q

PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_data_completeness_probe_contract.py -q
```

