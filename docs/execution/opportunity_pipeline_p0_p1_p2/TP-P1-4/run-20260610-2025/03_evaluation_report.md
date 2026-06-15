# 03 Evaluation Report

## Summary

本轮评估结论：`passed`。

TP-P1-4 的核心目标已经满足：WIG g1 真实 artifact root 成功生成 `insight/insight_findings.json`，其中 `purchaseBarriers=6`、`keywordDemandSignals=5`，超过 roadmap 要求的 `>=1 / >=3`。

## WIG Normalized Matrix Quality

```json
{
  "factRowCount": 3743,
  "proxyOnlyFactCount": 3298,
  "contextFactCount": 63,
  "directDemandFactCount": 242,
  "reverseEvidenceCount": 140,
  "personaFactCount": 3,
  "shelfFactCount": 3279,
  "keywordProxyFactCount": 5,
  "missingJoinKeyCount": 0,
  "unmappedSignalRoleCount": 0,
  "unmappedProofPowerCount": 0
}
```

## WIG Insight Findings Quality

```json
{
  "inputAvailable": true,
  "findingCount": 27,
  "purchaseBarrierCount": 6,
  "keywordDemandSignalCount": 5,
  "proxyOnlyFindingCount": 9
}
```

## Boundary Checks

| Boundary | Result | Evidence |
|---|---|---|
| keyword proxy 不进入 direct demand | pass | `keywordDemandSignals[0].proxyOnly=true`，且 keyword fact 不在 `demandConcentrations.supportingFactRefs` |
| finding 不输出机会分数 | pass | test asserts no `opportunityScore` in JSON |
| finding 不输出动作卡 | pass | test asserts no `actionCards` in JSON |
| persona 只作为 context/support | pass | `audienceProfileSignals.sampleStats.sampleUserCount=63`，未进入 demandStrength |
| optimizer 机会分组不回退 | pass | `validated=1 duplicateVariants=2` |

## Test Results

| Command | Expected | Actual | Status |
|---|---|---|---|
| `content-os/.venv/bin/python -m pytest tests/test_insight_findings.py -q` before implementation | fail | missing `insight_findings.json` | red confirmed |
| `content-os/.venv/bin/python -m pytest tests/test_insight_findings.py -q` | pass | `2 passed` | pass |
| `content-os/.venv/bin/python -m pytest tests/test_insight_findings.py tests/test_normalized_fact_matrix.py tests/test_opportunity_vector_optimizer.py -q` | pass | `14 passed` | pass |
| WIG normalized matrix build | pass | `factRowCount=3743 missingJoinKeyCount=0 directDemandFactCount=242 proxyOnlyFactCount=3298 reverseEvidenceCount=140` | pass |
| WIG optimizer build | pass | `overallPass=True validated=1 duplicateVariants=2` | pass |
| optimizer validator | pass | `OK opportunity vector optimizer outputs valid` | pass |
| `jq` acceptance | `purchaseBarriers>=1 keywordDemandSignals>=3` | `6 / 5` | pass |
| `content-os/.venv/bin/python skills/adapters/validate_skill_manifests.py` | pass | `ok: 42 manifests validated` | pass |
| `content-os/.venv/bin/python skills/adapters/hermes_loader.py --check` | pass | `ok (check); drift=0` | pass |
| `content-os/.venv/bin/python skills/adapters/openclaw_loader.py --check` | pass | `ok (check); drift=0` | pass |

## Acceptance

| Requirement | Status |
|---|---|
| optimizer 内拆出 `discover_findings(matrix)` | pass |
| 输出 `insight/insight_findings.json` | pass |
| finding 类型覆盖 P1 spec §6 / roadmap appendix C 的核心类型 | pass |
| keyword/shelf 只作为 proxy finding | pass |
| 不输出 opportunity score | pass |
| 不输出 action card | pass |
| WIG 至少产出 `purchaseBarriers >= 1` | pass, actual `6` |
| WIG 至少产出 `keywordDemandSignals >= 3` | pass, actual `5` |
| skill manifest / Hermes / OpenClaw 校验通过 | pass |
