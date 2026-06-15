# Execution Process

## 本轮执行

1. 复盘 `TP-E2E-2m-live` 的真实 probe 结果。
2. 对照 DataAPI 文档确认以下问题不应被归为普通 `empty_data`：
   - `Required parameters:userIdList Does not exist`
   - `SQL run failed ... can not cast literal value 2025-11 to target type decimal`
   - `application/cbor + NullPointerException`
3. 在 E2E 总流程规范中新增 `TP-E2E-2m-a`。
4. 在上一轮 `TP-E2E-2m` 的 derived task 中补充该阻塞任务。
5. 创建本 planned run 文档包，等待人工审核后再实施代码。

## 关键判断

- 参数错误不是业务空数据。
- 非 `/data` endpoint 在 base URL 已含 `/data` 时不能沿用同一个相对路径规则。
- 自有商品经营指标必须先解析自有 goods pool；市场榜单 goodsId 只能作为 market sample。
- Probe report 必须区分 `empty_data / parameter_error / api_error / skipped_missing_dependency`。

## 未执行内容

- 未修改 runner 代码。
- 未重跑 live DataAPI。
- 未生成新的 probe JSON/MD。

