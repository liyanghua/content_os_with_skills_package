# 03 Evaluation Report

## Summary

本轮评估结论：`passed`。

WIG `normalized_fact_matrix.json` 已生成，`quality.missingJoinKeyCount=0`，符合 TP-P1-2 验收目标。矩阵只消费 EvidencePack 2.0 的 `signalRole / proofPower / joinKeys`，没有把 proxy row 放入 direct `demandFacts`。

## WIG Quality

```json
{
  "factRowCount": 3740,
  "proxyOnlyFactCount": 3298,
  "contextFactCount": 60,
  "directDemandFactCount": 242,
  "reverseEvidenceCount": 140,
  "personaFactCount": 0,
  "shelfFactCount": 3279,
  "keywordProxyFactCount": 5,
  "missingJoinKeyCount": 0,
  "unmappedSignalRoleCount": 0,
  "unmappedProofPowerCount": 0
}
```

## Indexes

| Index | Count |
|---|---:|
| `entityIndex` | 1660 |
| `laneTermIndex` | 237 |

## Proof Power Summary

```json
{
  "context": 60,
  "direct": 242,
  "proxy": 3298,
  "reverse": 140
}
```

## Signal Role Summary

```json
{
  "contentExpressionPreference": 14,
  "ownCoverage": 46,
  "reverseEvidence": 140,
  "shelfCoverage": 2624,
  "trendProxy": 674,
  "verifiedDemand": 242
}
```

## Test Results

| Command | Expected | Actual | Status |
|---|---|---|---|
| `content-os/.venv/bin/python -m pytest tests/test_normalized_fact_matrix.py -q` before implementation | fail | `3 failed`, script missing | red confirmed |
| `content-os/.venv/bin/python -m pytest tests/test_normalized_fact_matrix.py -q` after implementation | pass | `3 passed` | pass |
| `content-os/.venv/bin/python -m py_compile skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py` | pass | pass | pass |
| WIG matrix build | pass | `missingJoinKeyCount=0` | pass |
| `content-os/.venv/bin/python -m pytest tests/test_normalized_fact_matrix.py tests/test_evidence_pack_mapping.py tests/test_lineage_contract.py -q` | pass | `23 passed` | pass |
| `python3 skills/adapters/validate_skill_manifests.py` | pass | `ok: 42 manifests validated` | pass |
| `python3 skills/adapters/hermes_loader.py --check` | pass | `ok (check); drift=0` | pass |
| `python3 skills/adapters/openclaw_loader.py --check` | pass | `ok (check); drift=0` | pass |

## Acceptance

| Requirement | Status |
|---|---|
| `insight/normalized_fact_matrix.json` exists | pass |
| `inputRefs.evidencePackRef` exists | pass |
| `factRows / factGroups / entityIndex / laneTermIndex / proofPowerSummary / quality` exist | pass |
| `quality.missingJoinKeyCount = 0` | pass |
| proxy keyword rows do not enter direct `demandFacts` | pass |
| lineage points to `evidence/evidence_pack.json` | pass |
