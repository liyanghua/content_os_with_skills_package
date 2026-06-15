# Derived Task Packages

## TP-E2E-2g：DataAPI weekly endpoint live rerun

优先级：P0 blocking before E2E-3

来源：TP-E2E-2f 只修正了日期口径，尚未完成真实接口重跑。

验收：

- `weekly_top_goods` 使用 `2026-06-01~2026-06-07`。
- `weekly_speed_goods` 使用 `2026-06-01~2026-06-07`。
- 成功空结果和请求失败在 gap report 中分开记录。

## TP-E2E-2h：DataAPI weekly partition probe

优先级：P1 if TP-E2E-2g still returns zero

来源：如果区间 `2026-06-01~2026-06-07` 仍为空，需要验证接口是否要求周一、周日或单个 `statist_date`。

验收：

- 对比 `2026-06-01~2026-06-07`、`2026-06-01~2026-06-01`、`2026-06-07~2026-06-07` 三组结果。
- 形成 DataAPI 周接口日期规范。

