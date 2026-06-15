# 04 Gap To Target

## Gap 1: Persona Aggregate Not Yet Ingested Into Real WIG EvidencePack

| Field | Value |
|---|---|
| Gap id | `gap-persona-ingest-deferred` |
| Blocking for TP-P1-1? | No |
| Blocking for TP-P1-3? | Yes |

TP-P1-1 implemented the semantic mapping for `socialPersonaEvidence` and tested that it maps to `audienceLaneSupport` with `proofPower=context`.

However, the real WIG EvidencePack rebuild does not yet ingest `insight/social_persona_segments.json`, so the current WIG distribution has no `audienceLaneSupport / scenarioPreference / contentExpressionPreference` persona aggregate blocks. That belongs to TP-P1-3.

## Gap 2: Downstream Artifacts Are Now Stale By Design

| Field | Value |
|---|---|
| Gap id | `gap-downstream-stale-after-evidencepack` |
| Blocking for TP-P1-1? | No |
| Blocking for evaluating P1 opportunity quality? | Yes |

This TP rebuilt `evidence/evidence_pack.json`. Downstream artifacts such as lane matrix, optimizer outputs, score gate, action plan and business brief were not rebuilt in this TP.

That is intentional because TP-P1-1 is only the fact-boundary expansion. Opportunity quality should not be evaluated from old downstream artifacts until the following P1 tasks rebuild their derived outputs.

## Gap 3: Context Bucket Still Counted Inside `proxyOnlyFactCount`

| Field | Value |
|---|---|
| Gap id | `gap-context-bucket-naming` |
| Blocking for TP-P1-1? | No |
| Suggested follow-up | TP-P1-2 can split matrix-level context counts |

The roadmap target metric requires:

```text
proxyOnlyFactCount + directDemandFactCount + reverseFactCount = totalEvidenceCount
```

For TP-P1-1 closure, `proxyOnlyFactCount` currently means all non-direct and non-reverse facts, including context facts such as `ownCoverage` and content expression context. TP-P1-2 can split this into more precise matrix-level buckets without changing this TP's acceptance.
