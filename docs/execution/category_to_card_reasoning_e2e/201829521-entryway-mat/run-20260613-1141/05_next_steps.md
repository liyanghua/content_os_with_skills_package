# Next Steps

## 建议下一轮

执行 `TP-E2E-2m-a` 代码实施：

1. 写 failing tests：
   - base URL 以 `/data` 结尾时，非 `/data` endpoint 能解析到正确 URL family。
   - `code=10005` 或 Required parameter 被分类为 `parameter_error`。
   - CBOR/NullPointer 被分类为 `api_error`。
   - own operation 不使用 market sample goods ids。
2. 实现 URL resolver 和参数 registry。
3. 更新 probe status taxonomy 和报告字段。
4. 跑 synthetic tests。
5. 经人工批准后重跑 live probe。

## 完成后再继续

如果 `TP-E2E-2m-a` 通过，再回到：

- `TP-E2E-2m-live`：重跑完整 shelf completeness probe。
- `TP-E2E-2n`：Competitor Benchmark Runner。
- `TP-E2E-2o`：Own Goods Operation Runner。

