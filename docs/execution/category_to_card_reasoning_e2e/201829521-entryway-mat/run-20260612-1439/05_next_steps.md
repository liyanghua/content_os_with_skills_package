# 05 Next Steps

Run: `run-20260612-1439`

## Recommended Next Step

Stop for human review before E2E-2.

Review questions:

1. Are the bootstrap trigger keywords correct?
2. Which own brands, shops and goods should be included?
3. Which competitor brands or shops must be included or excluded?
4. Should XHS and DY both be collected in the first raw run?
5. Is the lane taxonomy business-readable for 入户地垫?
6. Are the proof standards complete enough for action cards?

## After Approval

Proceed to E2E-2:

- Call DataAPI keyword metrics.
- Call shelf hot/speed goods and price band APIs.
- Pull own goods after boundary confirmation.
- Collect reviews/Q&A if API supports.
- Produce `collection/raw_data_manifest.json`.
- Produce `shelf/raw_shelf_manifest.json`.
- Produce `collection/data_gap_report.md`.

## Do Not Proceed Yet

Do not run:

- EvidencePack
- normalized_fact_matrix
- insight_findings
- opportunity optimizer
- action evaluation
- business brief
- open_llm_wiki export

until E2E-2 raw and manifests exist.
