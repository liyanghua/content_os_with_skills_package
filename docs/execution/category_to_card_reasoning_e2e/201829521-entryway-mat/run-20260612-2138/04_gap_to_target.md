# Gap To Target

## 未解决

`/data/ads_ind_sycm_category_speed_goods_w` 仍失败。当前已知信息：

- 请求日期：`2026-06-01~2026-06-07`
- 同周周热销：成功 300 行
- 周增速：失败，旧 warning 只有 `Expecting value: line 1 column 1 (char 0)`

## 当前不能下的结论

- 不能说该类目没有周增速数据，因为目前不是成功空结果。
- 不能把 endpoint 改成旧的 `/data/ads_ind_category_speed_goods_w`，除非 direct probe 证明 DataAPI v2 文档 endpoint 不可用。
- 不能进入 E2E-3 时把周增速当作有效货架事实。

## 影响

机会发现仍可使用月热销、月增速、周热销、价格带和价格带商品明细，但缺少周增速 proxy。后续机会卡中的“近期增速”证据需要降级或标为 data gap。

