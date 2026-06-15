# Gap To Target

## Status

`passed`

The task reached the minimum acceptance target:

- Generated business-readable audience persona groups.
- Bound each group to XHS users and history notes.
- Preserved the evidence boundary as `proofPower=context`.
- Avoided old wig-category term leakage and `demandStrength` leakage.

## Remaining Gaps

### Non-Blocking Gap: Grouping Rules Are Still Broad

The current grouping method uses deterministic term rules. This is traceable and safe, but a few wide terms such as `防滑`, `耐脏`, `软装`, and `猫` can pull in broader home-decor notes that are adjacent to entryway mats but not always strongly entryway-specific.

Impact:

- Does not block TP-E2E-3a-2 because the artifact is context-only and carries supporting note refs.
- Could reduce precision if emergent lane generation consumes groups without requiring category-term overlap and direct content/comment support.

Suggested fix:

- Add a later precision task that requires each group match both:
  - at least one audience/scenario term, and
  - at least one hard category term such as `入户地垫`, `玄关地垫`, `门口地垫`, `门垫`, `地垫`.

### Non-Blocking Gap: Age Tags Are Sparse But Covered By Group Output

Age tags come from sparse XHS profile tags. The current report shows group-level age coverage because each group has at least one age-tagged user, but this does not mean every user has age.

Impact:

- Do not use age tags as a hard opportunity scoring signal.
- Keep age as diagnostic distribution only.

Suggested fix:

- In downstream lane generation, consume `ageTags` only as weak audience context.
