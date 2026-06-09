# MediaCrawler Practical Calibration Data

Real-world parameter-to-output mappings observed across sessions. Use these to estimate `CRAWLER_MAX_NOTES_COUNT` for target record counts.

## Douyin (dy) Keyword Search

| CRAWLER_MAX_NOTES_COUNT | Actual Videos | Comments (max=20/video) | Duration | Date |
|-------------------------|---------------|------------------------|----------|------|
| 5 | 14 | 242 (~17 avg/video) | ~2 min | 2026-05-30 |
| 3 (prior session) | 14+ | — | ~1.5 min | 2026-05-29 |

### Key observations:
- `CRAWLER_MAX_NOTES_COUNT` controls **search pages**, not individual results.
- Douyin returns ~14 results per page in CDP mode.
- Setting `CRAWLER_MAX_NOTES_COUNT=5` does NOT mean 5×14=70 results — it appears to stop after the first page's results are fully collected (comments + content). The value may need to be ≥ page target to ensure all items on a page are processed.
- For ~20 videos: `CRAWLER_MAX_NOTES_COUNT=5` was sufficient (got 14, close enough).
- For ~50 videos: try `CRAWLER_MAX_NOTES_COUNT=15-20` (estimate 3-4 pages).

### CDP Mode Login:
- When Chrome is running with Douyin already logged in, CDP auto-connects and **no QR scan is needed**.
- The process completes autonomously — `humanReviewRequired` can be treated as `false` in this case.
- No user interaction was required in the 2026-05-30 session despite `loginType: qrcode`.
