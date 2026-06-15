# Gap To Target

## 仍未达标

- `nonDataEndpointUrlCalibrationCoverageRate` 尚未实现。
- `parameterErrorMisclassifiedCount` 尚未计算。
- `apiErrorMisclassifiedCount` 尚未计算。
- `ownGoodsSeedResolved` 尚未实现。
- `ownGoodsMarketGoodsMixingCount` 尚未计算。

## 阻塞影响

在该任务实施前，不建议基于当前 probe report 判断：

- 自有商品经营指标是否真的缺失。
- 视觉/详情页/评论/问大家接口是否真的不可用。
- 入户地垫动作卡是否缺自有商品、评论或投流证明。

因为当前报告混合了参数错误、URL family 错误、服务端异常和真实空数据。

## 风险

- DataAPI 文档中同一接口存在 query/body、snakeCase/camelCase、quoted list/plain CSV 等冲突，需要用 synthetic contract + 小样本 live reprobe 双重确认。
- 修 URL resolver 时不能破坏已跑通的 `/data/...` 类目与竞品接口。
- 不能把 `.env` 中的 appCode、tenantId、userId 写入 artifact。

