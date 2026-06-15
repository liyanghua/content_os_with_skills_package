# 04 Gap To Target

## Gap 1：真实 DataAPI raw rows 未采集

目标要求 `dataApiRawFileCount > 0` 或真实 API gap。当前是环境阻塞：

```text
dataApiRawFileCount = 0
configuredToolCoverageRate = 0.0
```

原因：

- Codex sandbox 阻止外网调用。
- escalation 请求未获得执行机会。

影响：

- E2E-3 不能开始。
- EvidencePack 不能消费 shelf raw。
- E2E-3a emergent lane discovery 仍缺真实数据。

处理：

- 需要在本机 shell 或可联网环境重跑同一 runner 命令。

## Gap 2：内容 raw 未采集

XHS/DY 对入户地垫必采关键词尚未执行：

```text
mustCollectKeywordRawCoverageRate = 0.0
```

影响：

- 不能形成内容侧需求证据。
- 不能验证用户表达、评论、场景和负向需求。

## Gap 3：自有商品边界未确认

own brand/shop/goods 未人工确认。

影响：

- own coverage、reverse evidence、action targetObjects 暂不能稳定计算。

## 是否阻塞后续

阻塞 E2E-3 正式链路。  
不阻塞代码层 review 和合并 adapter。
