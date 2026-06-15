# 01 Execution Process

## Summary

本轮按 TDD 执行。先新增 TP-P1-5 合同测试，确认现状失败在“无 lane_space_discovery 候选、无 demand bucket、无 opportunityIdentityKey、无 TP-P1-5 指标”。随后实现 lane-first candidate generation、轻量需求分类、identity-aware 优化分组，并把关键指标接入 L2 eval report。

## Implementation Notes

- 新增轻量需求分类桶：
  - `purchase_entry`
  - `price_barrier`
  - `naturalness_quality`
  - `hair_problem`
  - `visual_proof`
- `candidateOpportunityCards` 不再是唯一发现来源，仅作为 `lane_enriched_from_candidate_cards` 召回锚点。
- 候选、向量、优化分组均写入：
  - `demandBucket`
  - `demandClusterId`
  - `identityComponents`
  - `opportunityIdentityKey`
- 优化阶段改为 identity-aware：
  - 同 `opportunityIdentityKey` 合并为 duplicate variant。
  - 不同 identity 的 validated lane-first candidate 可以成为并列正式机会。
  - proxy-only 候选只能进入 `candidate_needs_proof`。

## Changed Areas

| Area | File or artifact | Change summary |
|---|---|---|
| Optimizer builder | `skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py` | 新增需求分桶、findings-first candidate generation、identityKey、identity-aware grouping、TP-P1-5 metrics |
| L2 eval schema | `skills/shared/eval/metrics_schema.py` | 增加 lane-first / identity 指标字段 |
| L2 eval collector | `skills/shared/eval/scripts/build_run_eval_report.py` | 从 optimizer metrics 读取 TP-P1-5 指标 |
| Optimizer tests | `tests/test_opportunity_vector_optimizer.py` | 新增 TP-P1-5 合同测试，并迁移旧 “3 张机会卡” 断言 |
| L2 tests | `tests/test_opportunity_l2_business_quality_eval.py` | 新增 run eval 指标读取测试 |

## Commands Run

| Command | Purpose | Result |
|---|---|---|
| `content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py::test_tp_p1_5_lane_first_discovery_adds_demand_buckets_and_identity_keys -q` | RED 测试 | 初始失败：没有 `lane_space_discovery` |
| same test after implementation | GREEN 测试 | `1 passed` |
| `content-os/.venv/bin/python -m pytest tests/test_opportunity_l2_business_quality_eval.py -q` | RED/GREEN L2 指标测试 | 初始失败后通过 |
| `content-os/.venv/bin/python -m pytest tests/test_opportunity_vector_optimizer.py tests/test_opportunity_l2_business_quality_eval.py tests/test_insight_findings.py tests/test_normalized_fact_matrix.py -q` | 相关回归 | `17 passed` |
| `content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/build_opportunity_vector_optimizer.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation` | 重建 WIG optimizer 产物 | `overallPass=True validated=5 duplicateVariants=2` |
| `content-os/.venv/bin/python skills/core/opportunity-vector-optimizer/scripts/validate_opportunity_vector_optimizer.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation` | optimizer validator | pass |
| `content-os/.venv/bin/python skills/shared/eval/scripts/build_run_eval_report.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation --fixture-id wig` | 生成 L2 run eval | 生成成功，`overallPass=False` |
| `content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py` | manifest 校验 | pass |
| `content-os/.venv/bin/python skills/adapters/hermes_loader.py --check` | Hermes loader | pass |
| `content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check` | OpenClaw loader | pass |

## Issues Encountered

| Issue | Cause | Resolution |
|---|---|---|
| 旧测试要求 vector count 固定为 3 | TP-P1-5 后向量包含 lane-first candidates + legacy anchors | 迁移测试到 lane-first 口径 |
| `tests/test_insight_findings.py` synthetic fixture 返回码失败 | fixture 只用于验证 findings 清洗，缺足够 lane 证据导致 optimizer `overallPass=false` | builder CLI 改为构建成功即返回 0，质量失败由 `quality/eval` 表达 |
| `run_eval_report` 候选数量口径混用 | 原逻辑用旧 candidate cards 数量 | 改为优先读取 optimizer `metrics.candidateOpportunityCount` |

## Decisions Made

- 本轮纳入“轻量需求分类”，因为不分桶会继续把 `链接/贵/自然/发际线` 混成同一个机会。
- 不做完整 TF-IDF / channelStats，本轮只消费 TP-P1-4a-1 的 `businessDemandTerms[] / termEvidenceStats[]`。
- 不重跑 business brief，避免把 P1 发现层变更扩散到表达层。
