# Execution Process

## 过程

1. 读取当前 `raw_shelf_manifest.json`。
2. 确认上一完整周口径下：
   - `weekly_top_goods` 已成功返回 300 行。
   - `price_band_goods` 已成功返回 1508 行。
   - `weekly_speed_goods` 仍失败，`recordCount=0`，warning 为 `Expecting value: line 1 column 1 (char 0)`。
3. 对照 DataAPI 文档：
   - 文档路径为 `/data/ads_ind_sycm_category_speed_goods_w`。
   - 请求字段为 `cid/start_date/end_date/pageNum/pageSize`。
4. 判断当前失败不是“类目整体无周数据”，因为同周 `weekly_top_goods` 已有 300 行。
5. 写 failing test：模拟 API 返回 HTML/非 JSON，要求 runner 报错包含 endpoint、status、Content-Type 和 response head。
6. 修复 runner：新增 `parse_json_response_payload()`，非 JSON 响应抛出可诊断错误。
7. 刷新 `collection/data_gap_report.md`，避免继续展示旧的周热销 0 行结论。

## 当前判断

`weekly_speed_goods` 的真实根因还需要再跑一次接口才能看清。旧 runner 吞掉了响应体，只剩 JSONDecodeError。现在 runner 已经能在 warning 中保留响应摘要。

