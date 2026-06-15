# 06 Derived Task Packages

## TP-P1-3-blocking: Persona Aggregate Evidence Ingestion

| Field | Value |
|---|---|
| Priority | P1 planned |
| Source | TP-P1-1 real WIG rebuild |
| Problem | Real EvidencePack does not yet ingest `insight/social_persona_segments.json` into `audienceLaneSupport / scenarioPreference / contentExpressionPreference` blocks |
| Acceptance | WIG EvidencePack contains persona aggregate evidence blocks and optimizer no longer side-loads persona directly |

## TP-P1-2-context-split: Matrix-Level Context Count Split

| Field | Value |
|---|---|
| Priority | P1 optional inside TP-P1-2 |
| Source | TP-P1-1 semantic coverage |
| Problem | TP-P1-1 count closure puts context facts into `proxyOnlyFactCount` to satisfy roadmap closure |
| Acceptance | `normalized_fact_matrix.json` exposes separate `proxyFactCount`, `contextFactCount`, `directDemandFactCount`, `reverseFactCount` while preserving compatibility with TP-P1-1 closure |

## TP-P1-refresh-downstream: Rebuild Derived Chain After P1 Fact Boundary

| Field | Value |
|---|---|
| Priority | P1 required after matrix/findings/optimizer updates |
| Source | TP-P1-1 WIG EvidencePack rebuild |
| Problem | Downstream artifacts now depend on the previous EvidencePack digest |
| Acceptance | After the relevant P1 tasks, rerun lane matrix, optimizer, score gate, action plan, business brief and run eval with `inputFreshnessPass=true` |
