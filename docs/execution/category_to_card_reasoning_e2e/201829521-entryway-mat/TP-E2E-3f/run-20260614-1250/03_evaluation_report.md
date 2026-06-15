# Evaluation Report

Status: `blocked`

Downstream evaluation was not run because `collection/data_gap_report.json` says `canAdvanceToEvidencePack=false`.

## Baseline Before This Task

From the latest artifact inspection before TP-E2E-3f:

| Metric | Current |
|---|---:|
| `socialPersonaEvidenceCount` | `0` |
| `audienceFactsCount` | `0` |
| `scenarioFactsCount` | `0` |
| `validatedOpportunityCount` | `1` |
| `candidateOpportunityCount` | `7` |
| `actionSpecificityRate` | `0.3333` |
| `inputFreshnessPass` | `false` |

## Target After This Task

| Metric | Target |
|---|---|
| `socialPersonaEvidenceCount` | `> 0` |
| `audienceFactsCount` | `> 0` |
| `scenarioFactsCount` | `> 0` |
| `personaEvidenceDemandStrengthLeakageCount` | `= 0` |

## Actual Collection Metrics

| Metric | Actual | Status |
|---|---:|---|
| `selectedAuthorCount` | `0` | fail |
| `userInfoSuccessCount` | `0` | fail |
| `postedNotesSuccessCount` | `0` | fail |
| `searchFailureCount` | `3` | fail |
| `canAdvanceToEvidencePack` | `false` | blocked |

Blocking gaps:

- `xhs_persona_search_failed`
- `xhs_persona_no_authors`
- `xhs_persona_posted_notes_missing`

Root cause in this run:

```text
Sandbox/network DNS failure: nodename nor servname provided, or not known.
Escalated rerun rejected by approval backend.
```
