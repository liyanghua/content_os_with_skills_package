# Next Steps

## 推荐下一步

优先执行：

```text
TP-E2E-2m-c：Own Goods Seed Parameter Probe
```

目标：

- 针对 `/data/goods/list/byUserIds` 和 `/self-api/data/goods/ind-dim_goods_shop_basic_all` 做小矩阵参数探针。
- 对比 `userIdList` query、body、quoted list、plain id、不同 endpoint family 的真实可用性。
- 输出一个明确的 own goods seed endpoint/param contract。

可并行或随后执行：

```text
TP-E2E-2n：Competitor Benchmark Runner
```

依据：

- `competition_pattern_analysis_v3`
- `shop_competition_pattern_analysis_v3`
- `ads_cust_competition_pattern_m`
- `dim_ind_goods_m`

这些接口已经返回真实数据，可进入正式竞品 benchmark runner 设计。

暂缓：

```text
TP-E2E-2o：Own Goods Operation Runner
TP-E2E-2p：Product Proof / Review Runner
TP-E2E-2q：Traffic / Link Validation Runner
```

原因：它们依赖 `ownGoodsIds`，当前 `ownGoodsSeedResolved=false`。

## 检查命令

```bash
jq '.quality' \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json

jq '.sampleInputs' \
  projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/probe/shelf_data_completeness_probe.json
```
