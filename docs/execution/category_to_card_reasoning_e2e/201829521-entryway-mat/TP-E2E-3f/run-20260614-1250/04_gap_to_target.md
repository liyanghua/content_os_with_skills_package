# Gap To Target

Status: `blocked`

Known pre-existing gaps:

1. `insight/social_persona_segments.json` is missing for entryway mat.
2. `collection/xhs_user_info_*.jsonl` is missing.
3. `collection/xhs_user_posted_notes_*.jsonl` is missing.
4. `normalized_fact_matrix.audienceFacts = 0`.
5. `normalized_fact_matrix.scenarioFacts = 0`.
6. `collection/raw_data_manifest.json` still reflects an older E2E-2 content status and must be refreshed or reconciled with the XHS content/persona manifests.

Expected gap resolution in this task:

- XHS author profile and posted-note raw exist.
- `social_persona_segments.json` exists and has non-empty segments, or explains filtered/no-data reasons.
- EvidencePack includes `socialPersonaEvidence`.
- Fact matrix includes `audienceFacts` and `scenarioFacts`.

Actual gap after this run:

- XHS persona search did not reach TikHub because DNS/network resolution failed in the sandbox.
- Escalated network execution was rejected by the approval backend.
- `collection/raw_data_manifest.json` was overwritten with a persona-only partial manifest from the failed run.
- `collection/data_gap_report.json` correctly blocks advancement with `canAdvanceToEvidencePack=false`.

Recovery requirement:

- Rerun `collect_xhs_persona_tikhub.py` in an environment with working network access and TikHub auth.
- Only after `selectedAuthorCount/userInfoSuccessCount/postedNotesSuccessCount > 0` should the chain rebuild start from `social-persona-segments`.

Out of scope:

- DY content gap closure.
- Business brief low-score validated opportunity visibility.
- Action-specific evidence tightening.
