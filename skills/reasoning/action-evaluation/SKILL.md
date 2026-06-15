---
name: action-evaluation
description: "Evaluate opportunity-born action intents and, in later P2 tasks, turn them into action candidates, quality reports, and executability metrics."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, reasoning, action-evaluation, p2]
    related_skills: [opportunity-vector-optimizer, opportunity-execution-blueprint, opportunity-action-plan, opportunity-reasoning-report]
---

# Action Evaluation

## Overview

`action-evaluation` is the P2 bridge between opportunity-level action intents and executable action cards.

P1 outputs `verifiableActionCandidates[]` inside `OpportunityOptimizationResult`. This skill owns the next step:

```text
validated opportunity
→ verifiableActionCandidates[]
→ actionCandidates[]
→ actionEvidenceBundle
→ action readiness
→ business brief action cards
```

TP-P2-1 creates the skeleton and writes `opportunity/action_evaluation_status.json` to prove the skill is registered and executable.

TP-P2-2 adds `opportunity/action_candidate_matrix.json`: one action candidate per opportunity-born action intent, with action-specific evidence bundle, target/benchmark object hints, data requirements, analysis requirements, validation metric intent, exit criteria intent, and `readinessSeed`. It still does not compute final `readiness`.

TP-P2-3 adds `opportunity/action_quality_report.json` and `opportunity/action_quality_report.md`: final action readiness, action executability metrics, and diagnostics for reused rationale, standalone leakage, missing data, and overlap between opportunity evidence and action-specific evidence.

## Layer Boundary

- Opportunity cards answer what the opportunity is and why it matters.
- Action intents answer which action directions may verify or承接 the opportunity.
- Action candidates answer which object to act on, which evidence supports that action, what data is missing, how to verify it, and when to stop.

This skill must not rediscover opportunities, rescore opportunities, mutate gates, or rewrite action-plan status.

## TP-P2-1 Skeleton Run

```bash
python3 skills/reasoning/action-evaluation/scripts/build_action_evaluation.py \
  --artifact-root <artifactRoot>

python3 skills/reasoning/action-evaluation/scripts/validate_action_evaluation.py \
  --artifact-root <artifactRoot>
```

## TP-P2-1 Output

```text
opportunity/action_evaluation_status.json
```

The status file records:

- skeleton readiness
- expected P2 inputs
- future output paths
- which outputs are not available yet
- quality evaluation for the skeleton contract

## TP-P2-2 Output

```text
opportunity/action_candidate_matrix.json
```

TP-P2-3 adds:

```text
opportunity/action_quality_report.json
opportunity/action_quality_report.md
```

The quality report computes:

- `actionReadyOpportunityRate`
- `actionSpecificityRate`
- `targetObjectSpecificityRate`
- `validationMetricCoverageRate`
- `missingDataExplicitRate`
- `reusedRationaleRate`
- `standaloneActionLeakageCount`
- `actionEvidenceOverlapRate`

Readiness values are:

```text
action_ready | proof_ready | data_needed | blocked
```

## Guardrails

- Do not fabricate target objects, benchmark objects, evidence bundles, readiness, validation metrics, or exit criteria in TP-P2-1.
- In TP-P2-2, bind target and benchmark object hints from available facts; if objects are incomplete, write missing proof tasks instead of pretending readiness.
- Emit final `readiness` only in TP-P2-3 `action_quality_report`, not in `action_candidate_matrix`.
- `opportunityEvidenceRefs` can only explain where an action came from; it cannot replace action-specific evidence.
- If `opportunityEvidenceRefs` and `actionSpecificEvidenceRefs` overlap, report it as `actionEvidenceOverlapRate` and mark affected actions as `needs_action_specific_proof`.
- `business_brief` must consume evaluated action readiness later; it must not compute actions itself.
