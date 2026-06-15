# 06 Derived Task Packages

## TP-P1-3-blocking: Persona Facts Into EvidencePack And Matrix

| Field | Value |
|---|---|
| Priority | P1 required |
| Source | TP-P1-2 WIG matrix |
| Problem | `personaFactCount=0`, `audienceFacts=0`, `scenarioFacts=0` |
| Acceptance | EvidencePack includes `socialPersonaEvidence` blocks and matrix groups them into `audienceFacts / scenarioFacts` |

## TP-P1-2a: Multi-Row Expansion

| Field | Value |
|---|---|
| Priority | P1 optional, useful before advanced TF/IDF |
| Source | TP-P1-2 conservative row design |
| Problem | current matrix uses one row per evidence block |
| Acceptance | comments can split into demand, negative expression, scenario terms; products can split into shelf, price, visual and metric rows while preserving source evidence refs |

## TP-P1-4-prep: TF/IDF Consumer Contract

| Field | Value |
|---|---|
| Priority | P1 planned |
| Source | TP-P1-2 lane term index |
| Problem | `laneTermIndex` currently indexes extracted candidate tags but does not calculate TF/IDF |
| Acceptance | `insight_findings.json` calculates TF/IDF or ranking features from matrix rows without modifying matrix facts |
