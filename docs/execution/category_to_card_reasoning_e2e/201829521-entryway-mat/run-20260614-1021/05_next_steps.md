# Next Steps

Recommended next task before continuing E2E-4:

`TP-E2E-3b：Entryway Content Direct Demand Collection`

Goal:

- Collect XHS/DY content notes, comments, interaction signals and negative expressions for entryway mat trigger keywords.
- Map them into EvidencePack 2.0 as `demand_direct`, `scenario_support`, `audience_support`, `reverse_evidence`.
- Re-run normalized fact matrix, insight findings and optimizer.

Suggested acceptance:

| Metric | Target |
|---|---:|
| `directDemandFactCount` | `> 0` |
| `purchaseBarrierCount` | `> 0` if comments contain negative expressions |
| `oldCategoryTermLeakageCount` | `0` |
| `validatedOpportunityCount` | `>= 1` only if direct demand + lane support are sufficient |
| `actionCandidateCount` | `> 0` only after validated opportunity exists |

Secondary tasks:

- `TP-E2E-3c：Legacy Blueprint Gap Fallback`
  - Make execution blueprint degrade from optimizer/action_quality outputs when old reasoning signals are missing.
- `TP-E2E-3d：Category Profile Lineage Backfill`
  - Add lineage/upstream metadata to `strategy/category_profile.json`.
- `TP-E2E-3e：EvidencePack Task ID Contract Fix`
  - Ensure generated evidence pack satisfies `taskId` contract for new category runs.

Do not promote this run as a successful business-opportunity baseline. It is a plumbing and guardrail baseline.

