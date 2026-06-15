# TP-P2-3 Evaluation Report

## Verification Commands

```bash
content-os/.venv/bin/python -m pytest tests/test_action_evaluation_skill_contract.py -q

content-os/.venv/bin/python skills/reasoning/action-evaluation/scripts/build_action_evaluation.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/reasoning/action-evaluation/scripts/validate_action_evaluation.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python -m pytest \
  tests/test_action_evaluation_skill_contract.py \
  tests/test_opportunity_vector_optimizer.py \
  tests/test_opportunity_l2_business_quality_eval.py \
  tests/test_insight_findings.py \
  tests/test_normalized_fact_matrix.py -q

content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
```

## Results

| Check | Result |
|---|---|
| RED: manifest/report missing | failed as expected |
| RED: status did not expose actionQualityReport | failed as expected |
| `tests/test_action_evaluation_skill_contract.py` | `5 passed` |
| WIG action-evaluation build | passed |
| WIG action-evaluation validate | passed |
| Combined P1/P2 regression | `24 passed` |
| Skill manifest validation | `ok: 43 manifests validated` |
| Hermes loader | `ok (check); drift=0` |
| OpenClaw loader | `ok (check); drift=0` |

## Roadmap Metrics

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `actionReadyOpportunityRate` | `>= 0.70` | `1.0` | passed |
| `actionSpecificityRate` | `>= 0.70` | `0.7333` | passed |
| `standaloneActionLeakageCount` | `= 0` | `0` | passed |
| `reusedRationaleRate` | `<= 0.30` | `0.0` | passed |

## Additional Diagnostics

| Diagnostic | Actual | Interpretation |
|---|---:|---|
| `targetObjectSpecificityRate` | 1.0 | 每张动作卡都有目标对象 |
| `validationMetricCoverageRate` | 1.0 | 每张动作卡都有验证指标和退出条件 |
| `missingDataExplicitRate` | 0.0 | 当前没有被判为 proof/data/blocked 的动作，因此分母为 0 |
| `actionEvidenceOverlapRate` | 0.2667 | 4/15 动作卡存在机会证据与动作专属证据重叠 |

## Interpretation

TP-P2-3 已经让动作质量从“看起来有动作卡”变成可计算：

- 有最终 readiness。
- 有动作可执行性指标。
- 有复用行动依据和 standalone leakage 检查。
- 有机会依据与动作专属依据重叠诊断。

当前主要风险是 readiness 仍偏结构完整判断：WIG 15 张动作全部为 `action_ready`，但其中 4 张仍标记 `needs_action_specific_proof`。后续需要在 TP-P2-3c 或 TP-P2-5 前决定这些动作是否应降级为 `proof_ready`。
