# Gap To Target

## Remaining Gap 1：TF-IDF Is Still Simple

The rebuild currently uses deterministic term matching and simple `tf`/interaction ordering, not a full corpus-level TF-IDF model.

Impact:

- Good enough for `TP-E2E-3a-2` lane candidate generation.
- Later ranking quality can improve with a stronger IDF denominator and stopword handling.

Suggested follow-up:

- `TP-E2E-3a-1b：Persona TF-IDF Ranking Calibration`

## Remaining Gap 2：Some Category Terms Are Broad

Terms like `地` are too broad and can increase relevant note count. The cleaner still prevents old-category leakage, but broad terms may make some context labels noisier.

Impact:

- Emergent lane builder should rely on label distributions and note refs, not only global relevant note count.

Suggested follow-up:

- Add category stopword filtering before final lane promotion.
