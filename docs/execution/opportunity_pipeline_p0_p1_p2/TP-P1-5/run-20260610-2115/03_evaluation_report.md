# 03 Evaluation Report

## Summary

本轮评估结论：`passed`。

TP-P1-5 目标指标已达到：optimizer 可以从 `insight_findings + lane_evidence_matrix` 生成 lane-first candidates，并通过 `opportunityIdentityKey` 输出多条独立机会。

`run_eval_report.overallPass=false` 已记录为非本 TP blocking：主要来自 business brief 未重跑导致 freshness 失败、L0 全链路覆盖门槛、以及自有覆盖反向证据阈值。

## Metric Results

| Metric | Target | Actual | Status | Notes |
|---|---:|---:|---|---|
| `validDistinctOpportunityCount` | `>= 2` | `5` | pass | 基于 optimizer identity grouping |
| `distinctOpportunityRate` | `>= 0.70` | `1.0` | pass | 8 个向量有 8 个 identity |
| `legacyCardDerivedCandidateRate` | `<= 0.50` | `0.375` | pass | 3/8 来自旧机会卡召回 |
| `qualifiedOpportunityRate` | `>= 0.30` | `0.625` | pass | 当前为 optimizer readiness 代理口径 |
| `laneSpaceDiscoveryCandidateCount` | `> 0` | `5` | pass | 已出现 lane-first discovery |
| `proxyOnlyCandidateCount` | diagnostic | `1` | pass | `visual_proof` 进入待补证候选 |

## Test Results

| Command | Expected | Actual | Status |
|---|---|---|---|
| TP-P1-5 RED test | fail before implementation | failed on missing `lane_space_discovery` | red confirmed |
| TP-P1-5 GREEN test | pass | `1 passed` | pass |
| L2 eval RED/GREEN test | pass after collector update | `1 passed` | pass |
| `content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py tests/test_opportunity_l2_business_quality_eval.py tests/test_insight_findings.py tests/test_normalized_fact_matrix.py -q` | pass | `17 passed` | pass |
| WIG optimizer build | pass | `overallPass=True validated=5 duplicateVariants=2` | pass |
| optimizer validator | pass | `OK opportunity vector optimizer outputs valid` | pass |
| `content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py` | pass | `ok: 42 manifests validated` | pass |
| `content-os/.venv/bin/python skills/adapters/hermes_loader.py --check` | pass | `ok (check); drift=0` | pass |
| `content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check` | pass | `ok (check); drift=0` | pass |

## Baseline Comparison

| Metric | Baseline | Current | Delta |
|---|---:|---:|---:|
| validated opportunity count | `1` | `5` | `+4` |
| duplicate variants | `2` | `2` | `0` |
| valid distinct opportunity count | `1` | `5` | `+4` |
| distinct opportunity rate | `0.333` | `1.0` | `+0.667` |
| legacy card derived candidate rate | `1.0` | `0.375` | `-0.625` |

## Validation Notes

- `business brief` 未重跑，因此 `eval/run_eval_report.json` 的 freshness 仍为 false。
- 本轮不 promote baseline。
- `qualifiedOpportunityRate` 当前是 optimizer readiness 代理口径。严格 L2 口径中的 `score >= 70` 需要 score-gate 迁移到 lane-first candidate 后再收口。
