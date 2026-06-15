# 03 Evaluation Report

## Summary

本轮评估结论：`passed`。

WIG 真实 EvidencePack 已完成 P1 语义字段扩展，3740 条 evidence block 全部完成字段标注，没有未分类 block，没有缺 joinKey，且 `proxyOnlyFactCount + directDemandFactCount + reverseFactCount = totalEvidenceCount` 闭合。

## WIG Semantic Coverage

```json
{
  "totalEvidenceCount": 3740,
  "classifiedEvidenceCount": 3740,
  "unclassifiedEvidenceCount": 0,
  "fieldCoverageRate": 1.0,
  "proxyOnlyFactCount": 3358,
  "directDemandFactCount": 242,
  "reverseFactCount": 140,
  "missingJoinKeyCount": 0
}
```

Count closure:

```text
3358 + 242 + 140 = 3740
```

## Signal Role Distribution

| `signalRole` | Count |
|---|---:|
| `shelfCoverage` | 2624 |
| `trendProxy` | 674 |
| `verifiedDemand` | 242 |
| `reverseEvidence` | 140 |
| `ownCoverage` | 46 |
| `contentExpressionPreference` | 14 |

## Proof Power Distribution

| `proofPower` | Count |
|---|---:|
| `proxy` | 3298 |
| `direct` | 242 |
| `reverse` | 140 |
| `context` | 60 |

## Contract Validation

```text
EvidencePack.from_dict(evidence_pack).validate() == []
lineageUpstreamCount = 4
```

## Test Results

| Command | Expected | Actual | Status |
|---|---|---|---|
| `content-os/.venv/bin/python -m pytest tests/test_evidence_pack_mapping.py -q` before implementation | fail | `3 failed, 14 passed` | red confirmed |
| `content-os/.venv/bin/python -m pytest tests/test_evidence_pack_mapping.py -q` after implementation | pass | `17 passed` | pass |
| `content-os/.venv/bin/python -m py_compile skills/shared/contracts/evidence_pack.py skills/core/evidence-pack/scripts/build_evidence_pack.py` | pass | pass | pass |
| `content-os/.venv/bin/python skills/core/evidence-pack/scripts/build_evidence_pack.py --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation` | pass | 3740 blocks rebuilt | pass |
| `content-os/.venv/bin/python -m pytest tests/test_evidence_pack_mapping.py tests/test_evidence_pack_report.py tests/test_lineage_contract.py -q` | pass | `26 passed` | pass |

## Acceptance

| Requirement | Status |
|---|---|
| Every evidence block has P1 semantic fields | pass |
| Keyword, shelf and engagement remain proxy/context | pass |
| Comment evidence can be direct verified demand | pass |
| Own product performance can be reverse evidence | pass |
| WIG `fieldCoverageRate=1.0` | pass |
| WIG `missingJoinKeyCount=0` | pass |
| EvidencePack contract registry integrated | pass |
