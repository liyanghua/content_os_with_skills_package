# 04 Gap To Target

## Gap 1: Persona Facts Are Still Absent

| Field | Value |
|---|---|
| Gap id | `gap-persona-facts-absent` |
| Metric | `personaFactCount=0` |
| Blocking for TP-P1-2? | No |
| Blocking for lane-first audience/scenario quality? | Yes |

The matrix builder can group `userPersona` facts, but real WIG EvidencePack currently has no persona aggregate blocks. This remains assigned to TP-P1-3.

## Gap 2: Scenario Facts Are Still Absent

| Field | Value |
|---|---|
| Gap id | `gap-scenario-facts-absent` |
| Metric | `scenarioFacts=0` |
| Blocking for TP-P1-2? | No |
| Blocking for P1 lane discovery? | Yes |

The current EvidencePack content rows are mapped mainly to `contentExpressionPreference`, `trendProxy`, `verifiedDemand`, shelf, own, and reverse roles. Scenario rows will become meaningful once persona and richer content scene mapping are added.

## Gap 3: Row Expansion Is Conservative

| Field | Value |
|---|---|
| Gap id | `gap-one-row-per-evidence` |
| Current behavior | one EvidencePack block becomes one fact row |
| Target direction | later split aggregate and text blocks into multiple semantic rows |

The roadmap allows one evidence block to expand into multiple fact rows. This first TP-P1-2 implementation chooses one conservative row per evidence block to stabilize the matrix contract. TP-P1-4 findings can still consume it, but richer TF/IDF and negative expression extraction may benefit from later multi-row expansion.

## Gap 4: Downstream Derived Artifacts Not Rebuilt

| Field | Value |
|---|---|
| Gap id | `gap-downstream-not-rebuilt` |
| Blocking for TP-P1-2? | No |
| Blocking for business brief quality evaluation? | Yes |

This TP only produces `normalized_fact_matrix.json`. `insight_findings`, optimizer, score gate, action plan and business brief are not rebuilt here.
