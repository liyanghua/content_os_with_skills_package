# 06 Derived Task Packages

## TP-E2E-2e Addendum：Header Auth

Priority: P0 blocking

Add to `TP-E2E-2e`:

- DataAPI v2 runner must support `x-ca-appCodeKey` and `x-ca-appCode`.
- Header values must come from runtime secret source, not artifact JSON.
- Tests must assert headers are attached but raw values are not persisted.

## TP-E2E-2f：Runtime Secret Hygiene

Priority: P0 before commit

Acceptance:

- `.env` remains untracked.
- Runtime plan files do not commit raw secret values.
- Execution docs reference env keys only.
