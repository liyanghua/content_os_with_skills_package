# 01 Execution Process

## Diagnosis

检查当前 manifest 和 raw 文件后，发现 `recordCount=0` 分三类：

1. `weekly_top_goods`：API 成功返回空，`code=200`、`totalNum=0`、`result=[]`。
2. `industry_keywords_7d`：API 成功返回空，`code=200`、`totalNum=0`、`result=[]`。
3. `price_band_goods`：runner bug。已有 16 个真实 raw 文件，合计 669 行，但后续某次请求 502 后，manifest 把整个 tool 记为 failed / 0。
4. `weekly_speed_goods`：响应解码失败，错误为非 UTF-8 bytes。

## Fix

- 增加 `decode_response_payload()`，按 charset、UTF-8、UTF-8-SIG、GB18030 顺序尝试解码。
- `price_band_goods` 改为逐个价格带 × 关键词记录结果。
- 单个组合失败时保留之前成功 raw 文件，tool 状态记为 `partial`。
- `dataApiRawFileCount` 按真实成功文件数统计。

## Commands

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python -m pytest tests/test_shelf_collection_runner_contract.py -q
```
