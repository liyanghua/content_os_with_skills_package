# 04 Gap To Target

## Remaining Gaps

- `weekly_speed_goods` 需要重跑，验证 GB18030 fallback 是否解决真实响应。
- `price_band_goods` 需要重跑，补齐 502 后未完成的价格带 × 关键词组合。
- `weekly_top_goods` 和 `industry_keywords_7d` 是成功空结果，需要复核业务日期和接口口径。
- 内容 raw 未采集，E2E-3 仍不能正式放行。

## Impact

当前已有部分货架 raw 可人工检查，但进入 EvidencePack 前建议重跑失败/部分失败 tool。
