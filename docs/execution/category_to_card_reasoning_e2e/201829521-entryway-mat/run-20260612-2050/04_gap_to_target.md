# Gap To Target

## 差距

配置层已经切换为上一完整周，但还没有用真实 DataAPI 重跑，因此不能判断：

- `/data/ads_ind_trade_category_goods_w` 在 `2026-06-01~2026-06-07` 是否有数据。
- `/data/ads_ind_sycm_category_speed_goods_w` 在 `2026-06-01~2026-06-07` 是否有数据。
- `/data/ads_industry_keywords_7d` 在 `2026-06-01~2026-06-07` 是否仍为空。

## 影响

旧 `raw_shelf_manifest.json` 和 `collection/raw_data_manifest.json` 仍然是上一轮 raw 结果，不能代表新日期口径。

## 风险

如果上一完整周仍返回 0，则需要进一步确认：

- 该类目是否确实无周榜数据。
- DataAPI 周接口是否要求单周分区日，而不是日期区间。
- 周接口是否存在数据延迟或业务周定义差异。

