# Gap To Target

Passed:

- `actionExecutability` exists in L2.
- Missing action quality artifact behavior is explicit (`available=false`, metrics as `None`).
- g1 action quality metrics are copied into run eval.
- Freshness passed after adding action-evaluation lineage and rerunning P2 downstream artifacts.

Remaining gaps:

- `missingDataExplicitRate = 0.0` because all 15 actions are currently `action_ready`; this is mathematically expected but gives no signal for data-needed cases in g1.
- `actionEvidenceOverlapRate = 0.2667`; some actions still reuse opportunity evidence as action-specific evidence.
- `actionSpecificityRate = 0.7333` passes the 0.70 warning threshold but still leaves room for stricter P2 quality.
- Full eval remains false for L0 and opportunity-quality reasons outside TP-P2-6.

