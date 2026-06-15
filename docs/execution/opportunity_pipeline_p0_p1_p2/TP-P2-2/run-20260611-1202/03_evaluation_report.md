# TP-P2-2 Evaluation Report

## Verification Commands

```bash
content-os/.venv/bin/python -m pytest tests/test_action_evaluation_skill_contract.py -q

content-os/.venv/bin/python skills/reasoning/action-evaluation/scripts/build_action_evaluation.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

content-os/.venv/bin/python skills/reasoning/action-evaluation/scripts/validate_action_evaluation.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation

jq '[.actions[].actionEvidenceBundle | (.opportunityEvidenceRefs|length>0) and (.actionSpecificEvidenceRefs|length>0)] | (map(select(.))|length) / length' \
  projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/opportunity/action_candidate_matrix.json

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
| RED: matrix missing before implementation | failed as expected |
| RED: status warning still said skeleton only | failed as expected |
| `tests/test_action_evaluation_skill_contract.py` | `4 passed` |
| WIG action-evaluation build | passed |
| WIG action-evaluation validate | passed |
| Roadmap jq metric | `1` |
| Combined P1/P2 regression | `23 passed` |
| Skill manifest validation | `ok: 43 manifests validated` |
| Hermes loader | `ok (check); drift=0` |
| OpenClaw loader | `ok (check); drift=0` |

## Metric Status

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `actionEvidenceBundleCompleteRate` | `>= 0.90` | `1.0` | passed |
| `readinessFinalized` | `false` | `false` | passed |
| `actionQualityReportAvailable` | `false` | `false` | passed |
| `validatedOpportunityCount` | informational | 5 | recorded |
| `actionCandidateCount` | informational | 15 | recorded |

## Interpretation

TP-P2-2 已经把一个机会下的多个动作意图转成了独立动作候选，并且每张候选动作卡都同时绑定了：

- 机会背景证据。
- 动作专属证据。
- 目标对象。
- 竞品或标杆对象。
- 反向证据。
- 数据需求与分析需求。
- 验证指标意图与退出条件意图。

这说明 P2 已经具备后续计算动作可执行性的输入基础，但还不能说明动作卡已经可以进入业务简报，因为最终 readiness 尚未计算。
