# TP-P2-1 Gap To Target

## In-Scope Result

TP-P2-1 target is met:

- `action-evaluation` skill exists.
- It is registered in manifest/Hermes/OpenClaw.
- Builder and validator run.
- Skeleton status artifact is generated and validated.

## Remaining P2 Gaps

### 1. No ActionCandidateMatrix yet

Missing artifact:

- `opportunity/action_candidate_matrix.json`

Reason:

- Belongs to TP-P2-2.

Impact:

- No action-level objects, evidence bundles, data requirements, analysis needs or validation metrics are computed yet.

### 2. No ActionQualityReport yet

Missing artifacts:

- `opportunity/action_quality_report.json`
- `opportunity/action_quality_report.md`

Reason:

- Belongs to TP-P2-3.

Impact:

- L2 cannot yet compute action-specific executability metrics from P2 outputs.

### 3. Business brief still consumes old action-plan/brief logic

Reason:

- P2-5 is not started.

Impact:

- Current business brief should not be used to judge P2 action quality.

### 4. L2 `actionExecutability` sublayer not wired

Reason:

- Belongs to TP-P2-6 after `action_quality_report` exists.

Impact:

- Run eval can validate skeleton existence indirectly, but cannot yet report P2 readiness metrics.
