# MediaCrawler Adapter

## Purpose

This adapter defines how `data-collection` turns a Hermes user request into a MediaCrawler-compatible collection plan and, when runtime support is available, into `CrawlJob` entries.

The adapter is a contract. It does not run MediaCrawler by itself.

MediaCrawler is optional for the standalone skills package. Core reasoning,
business brief rendering, and skill manifest validation do not require it. For
real collection, configure:

```text
MEDIACRAWLER_ROOT=/path/to/MediaCrawler
CONTENT_OS_APP_ROOT=/path/to/content-os-app
```

If no external runtime path is configured, keep collection manifests in
`pending_upload` / data-gap state.

## Supported Platforms

| Platform | Label | Current status |
| --- | --- | --- |
| `xhs` | 小红书 | supported keyword search |
| `dy` | 抖音 | supported keyword search, login/session dependent |

Do not advertise other MediaCrawler platforms from this skill unless the Content OS runtime explicitly enables them.

## Supported Job Type

Current supported automated path:

```text
keyword_search
```

Future extensions:

```text
detail
comments
creator
```

## CollectionPlan to CrawlJob Mapping

```text
collection_plan.sources[].platform      → CrawlJob.platform
collection_plan.sources[].jobType       → CrawlJob.job_type
collection_plan.sources[].keywords      → CrawlJob.payload.keywords
collection_plan.sources[].maxNotes      → CrawlJob.payload.max_notes
collection_plan.sources[].maxComments   → CrawlJob.payload.max_comments
collection_plan.sources[].loginType     → CrawlJob.payload.login_type
collection_plan.sources[].sortType      → CrawlJob.payload.sort_type
collection_plan.sources[].headless      → CrawlJob.payload.headless
```

Expected `CrawlJob.payload` shape:

```json
{
  "platform": "xhs",
  "engine": "auto",
  "site": "",
  "keywords": "儿童桌垫 护眼 桌垫",
  "entry_url": "",
  "max_notes": 20,
  "max_items": 20,
  "max_comments": 10,
  "login_type": "qrcode",
  "sort_type": "popularity_descending",
  "headless": false
}
```

## Runtime Chain

```text
CrawlJob
→ FileJobQueue.enqueue
→ collector_worker.process_one_job
→ execute_keyword_search
→ crawl_runner.build_legacy_crawl_command
→ legacy_intel_hub_runner
→ MediaCrawler (CDP mode auto-detected if Chrome running on 9222)
→ third_party/MediaCrawler/data/{platform_full_name}/jsonl
  (douyin/ for dy, xhs/ for xhs)
→ mediacrawler_loader.load_mediacrawler_records
→ raw_data_manifest
→ evidence-pack
```

## MediaCrawler Command Shape

The actual MediaCrawler typer CLI (main.py) accepts these flags (as of 2025):

```text
.venv/bin/python main.py
  --platform dy|xhs|ks|bili|wb|tieba|zhihu
  --type search|detail|creator
  --keywords "关键词1 关键词2"
  --lt qrcode|cookie|phone
  --headless true|false
  --save_data_option jsonl|json|csv|db|sqlite|excel|postgres|mongodb
  --get_comment true|false
  --get_sub_comment true|false
  --max_comments_count_singlenotes <int>
  --max_concurrency_num <int>
  --save_data_path <path>
  --cookies <string>
  --specified_id <ids>
  --creator_id <ids>
  --start <page_number>
  --enable_ip_proxy true|false
  --init_db sqlite|mysql|postgres
```

**Flags that do NOT exist** (previously assumed):
- `--max_notes` → not a CLI flag; use `CRAWLER_MAX_NOTES_COUNT` in `config/base_config.py`
- `--sort_type` → not a CLI flag
- `--status_path` → not a CLI flag
- `--session_id` → not a CLI flag

**CRAWLER_MAX_NOTES_COUNT caveat**: Controls search iterations/pages, not individual result count. Set to 3 and get 14 items from a single CDP search page. Edit `config/base_config.py` before run, restore after.

**CDP mode**: MediaCrawler auto-detects running Chrome on port 9222 and connects via CDP instead of launching a new Playwright browser. This preserves the user's real browser login state and provides better anti-detection.

Runtime command via legacy runner (Content OS wrapper):

```text
python legacy_intel_hub_runner.py
  --platform xhs|dy
  --lt qrcode
  --type search
  --save_data_option jsonl
  --keywords <keywords>
  --headless true|false
```

## Output Contract

Expected output root (**full platform name, not abbreviation**) when
`MEDIACRAWLER_ROOT` is configured:

```text
${MEDIACRAWLER_ROOT}/data/douyin/jsonl/    (for --platform dy)
${MEDIACRAWLER_ROOT}/data/xhs/jsonl/        (for --platform xhs)
```

**⚠ Common pitfall**: `data/dy/` directory may exist (created by mkdir) but MediaCrawler writes to `data/douyin/`. Always check the full-name directory after collection.

Expected files:

```text
search_contents_*.jsonl
search_comments_*.jsonl
```

`mediacrawler_loader` also supports:

```text
search_contents_*.json
SQLite xhs_note table
```

## Platform ID Rules

```text
xhs content id: note_id
dy content id: aweme_id
comments join key: note_id or aweme_id
```

## Login and Session Rules

- `xhs` and `dy` usually require QR-code login or reusable login state.
- If `headless=true` and no imported session exists, mark the run as blocked before execution.
- If `loginType=qrcode`, mark `humanReviewRequired=true` until the user confirms scan/login readiness.
- Missing login/session is a data gap, not a reason to fabricate data.
- **CDP mode overrides session age**: When Chrome is running locally (port 9222), MediaCrawler auto-connects via CDP and uses the user's **real browser session**. The stored `browser_data/dy_user_data_dir/` modification date becomes irrelevant. Do not assume login is expired just because the stored directory is old.
- In CDP mode, even if `loginType=qrcode`, no QR scan may be needed if the user is already logged into douyin.com in their Chrome browser.

## Failure and Degradation

| Failure | Manifest handling |
| --- | --- |
| missing login state | `data_gap_report.gapType = missing_login_state` |
| QR code not confirmed | `gapType = qrcode_not_confirmed` |
| browser launch failed | `gapType = browser_launch_failed` |
| platform risk control | `gapType = platform_risk_control` |
| empty output | `gapType = empty_result` |
| content file missing | file status `missing`, do not advance evidence completion |
| comment file missing | file status `missing`, mark comment evidence gap |
| output dir missing | `gapType = output_dir_missing` |
| max notes deviation | `gapType = max_notes_deviation`, severity `info`; actual count > requested due to CDP page behavior |
| output dir mismatch | `gapType = output_dir_mismatch`; checked `data/dy/` but actual output was in `data/douyin/` |

If one platform succeeds and another fails, keep the successful platform available and mark the failed platform separately.

## Handoff to Evidence Pack

`raw_data_manifest.json` must include:

```text
toolAdapter = mediacrawler
platform
jobIds
outputRoot
files[]
loader.name = mediacrawler_loader
loader.commentJoinKey = note_id|aweme_id
dataGaps[]
```

`evidence-pack` should only treat files with `status: available` as available raw inputs.
