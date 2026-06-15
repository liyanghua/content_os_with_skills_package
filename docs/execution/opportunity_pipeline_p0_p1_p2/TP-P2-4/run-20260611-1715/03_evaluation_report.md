# TP-P2-4 Evaluation Report

## Verification Commands

```bash
content-os/.venv/bin/python -m pytest tests/test_tp_p2_4_action_blueprint_plan.py -q

content-os/.venv/bin/python -m pytest \
  tests/test_opportunity_action_plan_contract.py \
  tests/test_action_plan_quality_eval_validator.py \
  tests/test_action_evaluation_skill_contract.py \
  tests/test_main_image_slot_plan_completeness.py \
  tests/test_detail_page_slot_plan_completeness.py \
  tests/test_lineage_contract.py -q

content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py
content-os/.venv/bin/python skills/adapters/hermes_loader.py --check
content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check
```

## Results

| Check | Result |
|---|---|
| RED: TP-P2-4 tests before implementation | `2 failed` as expected |
| `tests/test_tp_p2_4_action_blueprint_plan.py` | `2 passed` |
| Blueprint/action-plan/action-evaluation regression | `12 passed` |
| Focused chain regression | `19 passed` |
| WIG blueprint build | passed |
| WIG blueprint validate | `overallPass=True` |
| WIG action-plan build | passed |
| WIG action-plan validate | `overallPass=True` |
| Skill manifest validation | `ok: 43 manifests validated` |
| Hermes loader | `ok (check); drift=0` |
| OpenClaw loader | `ok (check); drift=0` |

## Metrics

| Metric | Target | Actual | Status |
|---|---:|---:|---|
| `blueprintFromCandidateMatrixRate` | `1.0` | `1.0` | passed |
| `actionPlanRecomputeReadinessCount` | `0` | `0` | passed |

## Interpretation

TP-P2-4 已完成 structural handoff 改造：

- blueprint 不再从旧机会卡模板推 scenario。
- action-plan 不再从 scenario 模板扩散动作，而是一个 action candidate 对应一个 handoff。
- readiness 来自 `action_quality_report.json`，action-plan 只做派发状态映射。
