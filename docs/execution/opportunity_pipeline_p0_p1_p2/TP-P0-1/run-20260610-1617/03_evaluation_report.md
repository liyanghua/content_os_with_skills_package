# 03 Evaluation Report

## Summary

本轮 TP-P0-1 结论：`partial_pass`。

主目标 `lineageBlockCoverageRate = 1.0` 已达成。存在非阻塞差距：当前 L2 `run_eval_report.overallPass=false`，以及 broad business brief regression 因 g1 真实产物重跑后 blockedTodos 文案从 `缺视觉证据 ×2` 漂移到 `×3` 而失败。二者不阻塞 TP-P0-1 的 lineage 写入目标，但需要在后续任务或派生任务处理。

## Metric Results

| Metric | Target | Actual | Status | Notes |
|---|---:|---:|---|---|
| `lineageBlockCoverageRate` | `1.0` | `1.0` | pass | 7/7 主 JSON 有 `lineage.upstream[]` |
| `run_eval_report.overallPass` | not target for TP-P0-1 | `false` | diagnostic | TP-P0-2/TP-P0-3 前已有 L2 问题 |

## Test Results

| Command | Expected | Actual | Status |
|---|---|---|---|
| `content-os/.venv/bin/python -m pytest tests/test_lineage_contract.py -q` | pass | `3 passed` | pass |
| `content-os/.venv/bin/python -m py_compile ...` | pass | pass | pass |
| 7-builder g1 rebuild | pass | pass | pass |
| lineage coverage check | `1.0000` | `1.0000` | pass |
| broad affected regression group | pass | `43 passed, 1 failed` | diagnostic fail |

## Baseline Comparison

| Metric | Baseline | Current | Delta |
|---|---:|---:|---:|
| `lineageBlockCoverageRate` | not implemented | `1.0` | +1.0 |

## Validation Notes

- `build_run_eval_report.py` wrote `eval/run_eval_report.json` but reported `overallPass=False`.
- L2 report still shows existing issues such as `reverseEvidenceAttachedRate=0.0` and `triggeredGateOutsideActive=[promiseProofGap]`.
- Freshness pass is not expected yet because TP-P0-2 has not been implemented.
