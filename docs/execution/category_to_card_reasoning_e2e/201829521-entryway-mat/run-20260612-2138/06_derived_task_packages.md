# Derived Task Packages

## TP-E2E-2h：weekly speed endpoint direct probe

优先级：P0 before E2E-3

来源：`ads_ind_sycm_category_speed_goods_w` 返回非 JSON/空响应，旧 runner 无响应摘要。

验收：

- 至少比较以下请求：
  - `/data/ads_ind_sycm_category_speed_goods_w`，`2026-06-01~2026-06-07`
  - `/data/ads_ind_sycm_category_speed_goods_w`，`2026-06-01~2026-06-01`
  - `/data/ads_ind_sycm_category_speed_goods_w`，`2026-06-07~2026-06-07`
- 如接口仍非 JSON，再人工 probe 旧 endpoint `/data/ads_ind_category_speed_goods_w`，但只能作为诊断，不直接进入正式 plan。
- 输出 DataAPI 周增速 endpoint 口径结论。

## TP-E2E-2i：weekly speed fallback policy

优先级：P1

来源：如果 DataAPI v2 周增速 endpoint 长期不可用，需要规范 fallback。

验收：

- 明确是否允许用月增速 + 周热销 trend 字段替代。
- 在 EvidencePack 中标记为 proxy fallback，不得冒充周增速事实。

