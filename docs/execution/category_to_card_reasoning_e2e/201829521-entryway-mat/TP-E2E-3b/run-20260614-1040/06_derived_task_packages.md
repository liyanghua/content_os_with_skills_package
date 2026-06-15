# Derived Task Packages

## TP-E2E-3b-live

Priority: P0 blocking.

Source: TP-E2E-3b code path is ready, but live TikHub collection was blocked by sandbox approval backend.

Scope:

- Execute the TikHub XHS content/comment collection command with network access.
- Generate category content candidates.
- Rebuild E2E-3 downstream artifacts.
- Recalculate L2 metrics.

Acceptance:

- `collection/xhs_content_raw_manifest.json` exists and validates.
- `category/content_evidence_candidates.json` has `commentEvidence > 0`.
- `directDemandFactCount > 0` after EvidencePack/normalized matrix rebuild.
- If direct comments are still weak or unrelated, optimizer keeps opportunities as candidate and records the evidence gap.
