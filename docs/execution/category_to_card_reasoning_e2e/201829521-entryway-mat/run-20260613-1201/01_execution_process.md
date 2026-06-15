# Execution Process

## RED

新增合同测试并先确认失败：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest \
  tests/test_shelf_data_completeness_probe_contract.py \
  tests/test_shelf_collection_runner_contract.py::test_default_post_json_resolves_non_data_endpoint_when_base_url_includes_data \
  -q
```

失败点符合预期：

- probe 仍把 RuntimeError 归为 `failed`，不是 `api_error`。
- `/data/goods/list/byUserIds` 没有传 `userIdList` query，导致参数错误。
- base URL 已含 `/data` 时，`../agent/...` 被拼成 `/data/../agent/...`，没有回到 API root。

## GREEN

实现最小修复：

1. 在 `run_shelf_collection.py` 增加 `dataapi_request_url()`：
   - 普通 endpoint 仍拼在当前 base 下。
   - `../<endpoint>` 会在 base 以 `/data` 结尾时回退到 API root。
2. 在 `probe_shelf_data_completeness.py` 中：
   - `/data/...` endpoint 保持 data-relative。
   - `/agent/...`、`/goods/...`、`/get_*`、`/analysis/...`、`/product_*` endpoint 生成 `../` relative endpoint。
   - `/data/goods/list/byUserIds` 改为 `userIdList` query。
   - `goods_fact_item_summary_d` 补 `userIdList` query。
   - `goods_fact_item_summary_nd`、`goods_task_cm/cw` 使用 quoted list 形态。
   - 新增 `parameter_error / api_error` 分类。
   - 分离 `marketSampleGoodsIds` 和 `ownGoodsIds`。
   - 没有 own goods seed 时，依赖 own goods 的 action-phase probe 标记 `skipped_missing_dependency`。
3. 更新 `shelf-market-intelligence/SKILL.md`，固化 probe 状态分类、URL family、own goods seed 边界。

## 未执行内容

- 未跑 live DataAPI probe。
- 未覆盖所有 DataAPI 文档接口，只校准本轮 probe 首批接口族。

