# 00 Task Brief

## Task

`TP-P1-1`: EvidencePack 2.0 semantic field expansion.

## Roadmap Reference

`docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P1-1`

## Goal

Extend every EvidencePack block with the P1 Unified Evidence Model semantic fields while keeping existing v1 fields compatible.

Required new fields:

- `entityType`
- `factType`
- `signalRole`
- `proofPower`
- `joinKeys`
- `lineage`
- `quality`
- `visibilityPolicy`

## Inputs

- Existing EvidencePack v1 candidates from content and shelf sources.
- P1 mapping rules from `docs/specs/implementation_roadmap_p0_p1_p2.md` appendix A.
- Unified Evidence Model from `docs/specs/unified_evidence_model_p1_design.md`.

## Outputs

- New contract helper: `skills/shared/contracts/evidence_pack.py`.
- Updated EvidencePack builder semantic mapping.
- Updated WIG `evidence/evidence_pack.json`.
- Updated WIG `evidence/evidence_quality_report.json`.
- Contract tests for direct/proxy/context/reverse boundaries.

## Target Metric

```text
proxyOnlyFactCount + directDemandFactCount + reverseFactCount = totalEvidenceCount
fieldCoverageRate = 1.0
missingJoinKeyCount = 0
unclassifiedEvidenceCount = 0
```

## Scope

In scope:

- Add semantic fields to existing evidence blocks.
- Preserve original `facts`, `metrics`, `sourceRef`, `usableFor` and `limitations`.
- Ensure keyword, engagement and shelf data remain proxy/context rather than direct demand.
- Ensure own product performance and risk evidence can become reverse evidence.
- Register EvidencePack in L1 contract registry.

Out of scope:

- Build `normalized_fact_matrix.json`.
- Ingest `social_persona_segments.json` into EvidencePack real WIG data.
- Recompute opportunity vectors, score gate, action plan or business brief.
