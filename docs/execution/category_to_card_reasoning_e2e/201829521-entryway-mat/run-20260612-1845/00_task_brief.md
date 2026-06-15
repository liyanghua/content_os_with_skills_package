# 00 Task Brief

Task: `TP-E2E-2e follow-up：recordCount=0 诊断与修复`  
Run: `run-20260612-1845`  
Status: `partial_pass`

## Objective

解释并修复 DataAPI runner manifest 中大量 `recordCount=0` 的问题，区分：

- API 成功返回空。
- API 请求/响应失败。
- 部分成功后被后续失败误记为 0。

## Inputs

- `shelf/raw_shelf_manifest.json`
- `shelf/raw/*.json`
- 用户反馈：manifest 中存在很多 `recordCount=0`

## Outputs

- 修复 `run_shelf_collection.py`
- 增加 runner regression tests
- 更新 `raw_shelf_manifest.json`
- 更新 `raw_data_manifest.json`
- 更新 `data_gap_report.md`

## Acceptance

- `price_band_goods` 部分成功时保留成功文件、行数和 `fileBreakdown`。
- 非 UTF-8 JSON 响应可以 fallback 解码。
- 成功空结果和失败结果能在 gap report 中区分。
