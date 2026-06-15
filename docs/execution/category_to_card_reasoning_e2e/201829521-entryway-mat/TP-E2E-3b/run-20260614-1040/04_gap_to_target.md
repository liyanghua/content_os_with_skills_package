# Gap To Target

## Blocking Gap

Live XHS collection did not run because network approval was rejected by the sandbox approval backend. Therefore the main TP target has not been measured on real data:

- `directDemandFactCount > 0`
- `commentEvidenceCount > 0`
- `scenarioPreferences / purchaseBarriers` from real comments
- downstream validated opportunity decision

## Non-Blocking Progress

- The missing XHS content/comment collector has been implemented.
- The TikHub raw -> category evidence candidate mapping has been implemented.
- Unit and contract tests prove that comments become direct `commentEvidence` in EvidencePack.
- DY remains unchanged and should be recorded as a runtime/data gap unless MediaCrawler login/CDP runtime is available.
