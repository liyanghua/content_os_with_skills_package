# Next Steps

## Recommended Next Step

Stop for user review.

After approval, proceed to:

```text
TP-E2E-3a-2：Emergent Lane Candidate Builder
```

`TP-E2E-3a-2` should consume:

- `insight/audience_persona_groups.json`
- `insight/social_persona_segments_clean.json`
- `insight/insight_findings.json`
- `insight/normalized_fact_matrix.json`
- direct XHS content/comment evidence
- shelf proxy and reverse evidence

## Guardrails For Next Task

- Do not turn audience persona groups into direct demand proof.
- Require direct content/comment or other fact support before a candidate lane becomes an opportunity candidate.
- Keep `audience_persona_groups.json` as context input for audience/scenario lanes.
- If group precision matters, create a precision tightening task before using groups as strong lane evidence.
