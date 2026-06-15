# TP-E2E-3f-d Derived Task Packages

## TP-E2E-3f-e：Purchase Barrier Term Quality Cleanup

Priority: P1

Source: After clean persona consumption, purchase barrier findings still include short generic terms such as `油 / 贵`.

Scope:

- Filter context-only purchase barrier terms unless backed by direct comments or category proof standards.
- Add category-aware stopwords and minimum semantic length.
- Prefer proof-standard labels such as `防滑`, `吸水`, `门缝高度`, `易清洁`, `发霉藏污`.

Acceptance:

- `purchaseBarriers` do not promote one-character generic terms as top business barriers.
- Barrier summaries use business-readable category terms.

## Carried Forward

- `TP-E2E-4a：Raw Trace Coverage Uplift`
- `TP-E2E-3d：Own/Competitor Proof Gap Binder`
- `TP-E2E-3i：Action-specific Evidence Tightening`
