# Gap To Target

## 当前差距

- 尚未执行 live DataAPI shelf completeness probe。
- 当前 `candidateEndpointCount / probeAttemptCoverageRate / gapReasonCoverageRate` 来自 synthetic contract，不代表 `入户地垫 / 201829521` 的真实接口可用率。
- 部分接口在 DataAPI 文档中已标记返回示例为空对象或字段说明为空，需要 live probe 判定是否可用。

## 风险

- live probe 可能出现权限不足、接口返回空对象、参数格式不一致。
- probe 不是正式采集，不应直接进入机会或动作计算。
- mixed endpoint family 可能受 `ZICHEN_BASE_URL` 是否包含 `/data` 影响，probe 结果需要结合 raw warning 判断 URL family。
