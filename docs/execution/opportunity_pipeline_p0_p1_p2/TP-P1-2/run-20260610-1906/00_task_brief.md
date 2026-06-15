# 00 Task Brief

## Task

`TP-P1-2`: `normalized_fact_matrix.json` artifact.

## Roadmap Reference

`docs/specs/implementation_roadmap_p0_p1_p2.md#TP-P1-2`

## Goal

Build `insight/normalized_fact_matrix.json` from EvidencePack 2.0.

The matrix is a computation-facing view of EvidencePack. It must group and index facts by entity, signal role, proof power, lane terms and join keys, without reclassifying truth or turning proxy evidence into direct demand evidence.

## Inputs

- `evidence/evidence_pack.json` from TP-P1-1.

## Outputs

- New builder: `skills/core/evidence-pack/scripts/build_normalized_fact_matrix.py`
- New tests: `tests/test_normalized_fact_matrix.py`
- Updated skill docs: `skills/core/evidence-pack/SKILL.md`
- Generated WIG artifact: `projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation/insight/normalized_fact_matrix.json`

## Target Metric

```text
quality.missingJoinKeyCount = 0
```

## Scope

In scope:

- Convert EvidencePack blocks into `factRows`.
- Build `factGroups`, `entityIndex`, `laneTermIndex`, `proofPowerSummary`, and `quality`.
- Use EvidencePack's existing `signalRole`, `proofPower`, and `joinKeys`.
- Add lineage back to `evidence/evidence_pack.json`.

Out of scope:

- Generate `insight_findings.json`.
- Recompute lane opportunity candidates.
- Ingest persona into EvidencePack.
- Rebuild business brief or opportunity outputs.
