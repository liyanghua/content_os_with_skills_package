---
name: data-collection
description: "Use when turning a business opportunity question into a multi-source collection plan and raw data manifest without making insights or scores."
version: 0.1.0
author: "Content OS"
license: Proprietary
platforms: [macos, linux]
metadata:
  hermes:
    tags: [content-os, collection]
    related_skills: [industry-opportunity-brain, evidence-pack]
---

# Data Collection

## Overview

This skill converts a business question into a collection plan and raw data manifest. It abstracts third-party collection tools behind a stable contract.

It does not produce insight, opportunity cards, or scores.

## When to Use

Use when the user has:

- a category or business question
- a target scene or enterprise goal
- no normalized evidence pack yet

Do not use when:

- the user already has a usable `EvidencePack`
- the task is to interpret data or score opportunities

## Inputs

```text
BusinessQuestion
CategoryProfile
SceneProfile optional
EnterpriseStrategy optional
DataSourceProfile[]
ToolAdapterConfig[]
```

## Outputs

```text
collection/collection_plan.json
collection/crawl_job_manifest.json
collection/raw_data_manifest.json
collection/data_gap_report.json
```

## MediaCrawler Adapter

The first supported collection adapter is `mediacrawler` for Xiaohongshu and Douyin keyword search.

MediaCrawler is an optional external runtime for this skills package. The
default report, reasoning, business brief, and manifest validation flows do not
require a local MediaCrawler checkout. When real collection is needed, set one
of these environment variables before running the collection runtime:

```text
MEDIACRAWLER_ROOT=/path/to/MediaCrawler
CONTENT_OS_APP_ROOT=/path/to/content-os-app
```

If neither variable is configured, keep the collection artifacts in
`pending_upload` / data-gap state and do not fabricate raw data.

Supported platforms:

```text
xhs  小红书
dy   抖音
```

Supported job type in the current Content OS chain:

```text
keyword_search
```

The following MediaCrawler modes are treated as future extensions unless a runtime explicitly confirms them:

```text
detail
comments
creator
```

Default MediaCrawler output format:

```text
jsonl
```

Expected output root when `MEDIACRAWLER_ROOT` is configured:

```text
${MEDIACRAWLER_ROOT}/data/{platform_full_name}/jsonl/
```

**Important: MediaCrawler uses full platform names in directory paths, not the `--platform` abbreviations:**

```text
--platform dy  → data/douyin/jsonl/
--platform xhs → data/xhs/jsonl/
```

Expected file patterns (dated, one file per day):

```text
search_contents_YYYY-MM-DD.jsonl
search_comments_YYYY-MM-DD.jsonl
```

## MediaCrawler CLI Pitfalls

- `CRAWLER_MAX_NOTES_COUNT` has **no CLI argument**. It must be set by editing `config/base_config.py` (default: 10). Restore after use.
- `CRAWLER_MAX_NOTES_COUNT` controls search pages/iterations, **not** individual record count. A value of 3 may still yield a full page (14+ items) in CDP mode.
- `--max_comments_count_singlenotes` is the CLI flag for per-note comment limit.
- There is **no** `--max_notes`, `--sort_type`, or `--status_path` CLI flag. See `references/mediacrawler_cli_actual.md` for the real interface.
- MediaCrawler auto-detects **CDP mode** (connects to existing Chrome on port 9222) when available. This preserves login state from the user's real browser session — stored `browser_data/` sessions may be stale but CDP mode will still work.
- After collection, **always verify** output files at `data/{full_name}/jsonl/` — not at `data/{abbreviation}/jsonl/`.

## Collection Plan to CrawlJob Mapping

Each `collection_plan.sources[]` item with `toolAdapter: "mediacrawler"` maps to one `CrawlJob`:

```text
source.platform      → CrawlJob.platform
source.jobType       → CrawlJob.job_type
source.keywords      → CrawlJob.payload.keywords
source.maxNotes      → CrawlJob.payload.max_notes
source.maxComments   → CrawlJob.payload.max_comments
source.loginType     → CrawlJob.payload.login_type
source.sortType      → CrawlJob.payload.sort_type
source.headless      → CrawlJob.payload.headless
```

The runtime path is:

```text
CrawlJob
→ FileJobQueue
→ collector_worker.execute_keyword_search
→ crawl_runner.build_legacy_crawl_command
→ legacy_intel_hub_runner
→ MediaCrawler (CDP auto-detect if Chrome running)
→ data/{platform_full_name}/jsonl   (douyin for dy, xhs for xhs)
→ mediacrawler_loader
→ raw_data_manifest
→ evidence-pack
```

## Execution Mode (Hermes Terminal)

When running MediaCrawler via Hermes `terminal()`:

- Use `background: true` — the process takes 30–90s and may need user QR-code interaction.
- Use `pty: true` — required for CDP/browser interaction (QR-code display, sliding captcha).
- Pair with `notify_on_complete: true` to get notification when collection finishes.
- Use `process(action='wait', timeout=N)` to poll for completion with output streaming.
- After exit, restore any temporarily patched config values immediately.

Prefer the Hermes `patch` tool (find-and-replace) over `sed` for temporary `CRAWLER_MAX_NOTES_COUNT` changes — it's atomic, shows a diff, and is easier to reverse.

## Login State and Headless Rules

For `xhs` and `dy`, collection depends on login state or QR-code confirmation.

Rules:

- If `headless: true` and no usable session exists, do not claim collection can run automatically.
- If `loginType: "qrcode"`, mark `humanReviewRequired: true` until the user confirms scan/login readiness.
- If login state is missing, create a `data_gap_report` item with `gapType: "missing_login_state"`.
- Do not move to completed raw data state until output files are actually available.
- In CDP mode, login state from the user's running Chrome is reused — stored `browser_data/` age is irrelevant.

## Output Manifest Rules

After MediaCrawler finishes, record raw outputs in `raw_data_manifest.json`.

Recommended manifest shape is task-level `sources[]`. The legacy flat single-dataset manifest is accepted only for backward compatibility.

Minimum task-level facts:

```text
taskId
collector: mediacrawler
collectorVersion
sources[]
overallStatus
```

Minimum facts per `sources[]` item:

```text
datasetId
platform
jobType
keywords
outputRoot
contentFiles[]
commentFiles[]
record counts when known
status per file
loader: mediacrawler_loader
contentIdKey
commentJoinKey
source status
```

Platform id rules:

```text
xhs content id: note_id
xhs comment join key: note_id
dy content id: aweme_id
dy comment join key: aweme_id
```

Validation rules:

```text
status=available files must exist
recordCount must match actual non-empty JSONL rows
all completed sources imply overallStatus=completed
mixed success/failure sources imply overallStatus=partial
no available files must not be marked overallStatus=completed
```

## Failure and Degradation Rules

Do not fabricate data on failure.

Common gaps:

```text
missing_login_state
qrcode_not_confirmed
browser_launch_failed
platform_risk_control
empty_result
content_file_missing
comment_file_missing
output_dir_missing
loader_unsupported_format
max_notes_deviation      # actual count exceeds requested maxNotes (CDP page behavior)
output_dir_mismatch      # checked wrong directory (dy vs douyin)
```

Degradation rules:

- Empty results produce `data_gap_report`; do not create fake records.
- Missing comment files do not block content ingestion, but must mark `commentEvidence` as missing.
- Failed `dy` collection must not be replaced by `xhs` results.
- If only one platform succeeds, keep successful files available and mark the failed platform separately.

## Data Sources

Plan across these source types when available:

```text
content platform
comments / Q&A / customer service
competitor products
own products
enterprise strategy
historical experiments
manual uploads
```

## Pending Upload Pattern

When the user mentions having raw data (reviews, screenshots, video summaries) but hasn't provided file paths or pasted content yet, record each dataset in `raw_data_manifest.json` with `status: "pending_upload"` and a descriptive `note`. Do NOT block the collection plan or fabricate data. The pipeline advances to `evidence-pack` only after the user actually provides the data.

Manifest entry pattern:

```json
{
  "datasetId": "<descriptive_id>_pending",
  "sourceType": "<type>",
  "description": "<what the user said they have>",
  "fileRef": null,
  "status": "pending_upload",
  "note": "用户提到已有，尚未提供文件路径或文本内容"
}
```

## CDP Auto-Login Shortcut

When Chrome is already running with the target platform logged in (CDP on port 9222), MediaCrawler auto-connects and reuses the session. In this case:
- **No QR scan or user interaction is required** — the process runs autonomously.
- `humanReviewRequired` can effectively be treated as `false` even when `loginType: qrcode`.
- Confirm CDP connection by checking logs for `[CDPBrowserManager]` messages.
- Only fall back to QR scan requirement when no CDP connection is available.

See `references/mediacrawler_calibration.md` for real-world parameter-to-output numbers.

## Guardrails

- Collection only indexes and records raw inputs.
- Do not infer opportunities at this stage.
- Do not produce insight, opportunity cards, scoring, or ranking.
- For MediaCrawler, only declare `xhs` / `dy` `keyword_search` as the current supported automated path.
- Expose missing login state, QR-code confirmation, platform risk control, empty output, or missing comments as data gaps.
- Preserve source references for evidence traceability.
- Support dataset freezing for later auto-research.

## Hermes Usage Pattern

When the user asks Hermes to collect Xiaohongshu or Douyin data:

1. Convert the request into `collection_plan.json`.
2. Ask the user to confirm platform, keywords, max notes, max comments, and login readiness.
3. If runtime/CrawlJob API is available, map the plan to `CrawlJob` entries.
4. If running directly (no CrawlJob API), execute MediaCrawler via `main.py` CLI:
   - Temporarily set `CRAWLER_MAX_NOTES_COUNT` in `config/base_config.py` (no CLI flag).
   - Run with correct flags (see `references/mediacrawler_cli_actual.md`).
   - Restore `CRAWLER_MAX_NOTES_COUNT` to default (10) after completion.
5. After execution, **verify output at `data/{full_name}/jsonl/`** (not `data/{abbreviation}/`).
6. Build task-level `raw_data_manifest.json` with `sources[]`, actual file paths or `outputRoot + fileName`, record counts, platform id keys, and per-source status.
7. Build `data_gap_report.json` for any deviations or failures; only `blocking` gaps prevent evidence-pack advancement.
8. Validate the contracts:

```bash
python3 skills/core/data-collection/scripts/validate_mediacrawler_manifest.py \
  --collection-plan collection/collection_plan.json \
  --raw-manifest collection/raw_data_manifest.json \
  --data-gap-report collection/data_gap_report.json
```

Never tell the user that collection completed unless output files are confirmed present at the correct path and the manifest validator passes.

## References

- `references/mediacrawler_adapter.md`
- `references/mediacrawler_acceptance.md`
- `references/mediacrawler_cli_actual.md` — real CLI flags, config-only settings, CDP mode, output paths (discovered 2026-05-29)
- `templates/collection_plan.json`
- `templates/crawl_job_manifest.json`
- `templates/raw_data_manifest.json`
- `templates/data_gap_report.json`
- `scripts/validate_mediacrawler_manifest.py`

## Verification Checklist

- [ ] Collection scope matches the business question.
- [ ] MediaCrawler platform is `xhs` or `dy`.
- [ ] Job type is `keyword_search` unless a runtime explicitly supports another mode.
- [ ] Keywords, max notes, max comments, login type, headless, and output format are explicit.
- [ ] Login/session requirements are explicit.
- [ ] Raw data manifest is traceable.
- [ ] Data gaps are listed.
- [ ] No insight, opportunity card, or score is produced.
