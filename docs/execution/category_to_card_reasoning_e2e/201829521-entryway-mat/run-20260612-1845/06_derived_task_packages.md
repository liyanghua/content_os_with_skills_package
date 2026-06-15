# 06 Derived Task Packages

## TP-E2E-2h：DataAPI Date Window Review

优先级：P1

来源：`weekly_top_goods` 和 `industry_keywords_7d` 成功返回空。

目标：

- 复核 `weekStartDate/weekEndDate` 和近 7 天关键词接口日期口径。
- 如果是日期窗口不合适，更新 plan 的日期选择规则。

验收：

- 成功空结果能被判定为业务真实空或日期配置问题。

## TP-E2E-2i：Price Band Goods Retry Policy

优先级：P1

来源：`price_band_goods` 单次 502 导致部分组合未完成。

目标：

- 对 DataAPI tool 增加有限 retry/backoff。
- 保持单组合失败不影响已成功 raw。

验收：

- 临时 502 可重试。
- 重试失败仍记录 `partial` 和 fileBreakdown。
