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

## XHS User Persona Collection

XHS content collection should collect user profile and posted-note history in
the same collection window whenever the downstream task needs audience,
scenario, or expression understanding. A note/comment-only XHS run can support
content context and direct demand comments, but it must not be marked as persona
ready. This stays in `data-collection` because it is content-side collection,
not shelf intelligence.

Use the verified TikHub XHS endpoints documented in:

```text
content-os/docs/clients_policy/XHS API 端点实测参考 ( 2026-06-01验证).md
```

Supported persona collection endpoints:

```text
search_notes             -> find category-relevant authors from note results
get_user_info            -> fetch gender, age tags, region, profile, account type
get_user_posted_notes    -> fetch user history notes for persona aggregation
```

Supported content direct-demand collection endpoints:

```text
search_notes             -> collect category-relevant notes as content context
get_note_comments        -> collect traceable user comments for direct demand candidates
```

TikHub app_v2 content/comment runtime:

```bash
export TIKHUB_API_KEY=<token>

python3 skills/core/data-collection/scripts/collect_xhs_content_tikhub.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --keywords 入户地垫 门口地垫 玄关地垫 \
  --search-pages 1 \
  --comments-max-pages 1 \
  --max-comment-notes 10
```

This runtime writes:

```text
collection/xhs_content_notes_YYYY-MM-DD.jsonl
collection/xhs_note_comments_YYYY-MM-DD.jsonl
collection/xhs_content_raw_manifest.json
collection/xhs_content_data_gap_report.json
```

After collection, run content-category aggregation to map raw records into the
unified content/comment evidence protocol:

```bash
python3 skills/core/content-category-aggregation/scripts/build_content_category_candidates.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521
```

Only `get_note_comments` rows with traceable `note_id/comment.id` can become
`commentEvidence` and later direct demand facts. `search_notes` content and
interaction metrics remain scenario/content-expression/proxy context.

TikHub app_v2 persona runtime:

```bash
export TIKHUB_API_KEY=<token>

python3 skills/core/data-collection/scripts/collect_xhs_persona_tikhub.py \
  --artifact-root projects/wig_bangs_validation/opportunity_tasks/g1_insight_validation \
  --keywords 刘海片 高颅顶 遮白发 \
  --max-users 100 \
  --search-pages 3 \
  --posted-notes-max-pages 3
```

This runtime writes:

```text
collection/xhs_search_notes_YYYY-MM-DD.jsonl
collection/xhs_user_info_YYYY-MM-DD.jsonl
collection/xhs_user_posted_notes_YYYY-MM-DD.jsonl
collection/raw_data_manifest.json
collection/data_gap_report.json
```

It only records raw collection outputs and manifest quality. It does not infer
personas, demand, opportunities, scores, or actions. Downstream
`social-persona-segments` builds the aggregated persona view.

For category E2E runs, prefer a combined XHS collection manifest that records
both content/comment and author persona outputs:

```text
collection/raw_data_manifest.json.sources[].contentFiles[]
collection/raw_data_manifest.json.sources[].commentFiles[]
collection/raw_data_manifest.json.sources[].userProfileFiles[]
collection/raw_data_manifest.json.sources[].userPostedNoteFiles[]
collection/raw_data_manifest.json.sources[].contentCommentExecutionSummary
collection/raw_data_manifest.json.sources[].userProfileExecutionSummary
```

If `search_notes/get_note_comments` have run but `get_user_info` or
`get_user_posted_notes` have not, write an explicit gap:

```text
xhs_persona_raw_not_collected
```

In that state, downstream `normalized_fact_matrix.audienceFacts` and
`scenarioFacts` may legitimately be `0`, but reports must explain that the XHS
author persona branch was not collected.

Default XHS persona collection scale:

```json
{
  "maxPersonaUsers": 100,
  "postedNotesMaxPages": 3,
  "maxPostedNotesPerUser": 60,
  "excludeAccountTypes": ["brand", "buyer", "official_seller"]
}
```

Default user posted-note selection policy:

```json
{
  "mode": "hybrid",
  "topN": 20,
  "timeWindowDays": 180,
  "sortBy": "relevance_then_engagement",
  "fallback": "if_not_enough_notes_use_recent_topN",
  "minNotesForPersona": 8
}
```

Interpretation:

- `hybrid` means select the most category-relevant and engaged notes inside
  the time window, then backfill with recent notes if the user has too few.
- Exclude likely brand, buyer, or official seller accounts from ordinary user
  persona samples unless the task explicitly asks for seller personas.
- `get_user_posted_notes` paginates with the last-note cursor when available;
  stop on empty page, missing cursor, max page count, or enough notes.
- User history notes explain long-term persona, interests, scenarios, and
  expression preferences. They are not direct verified demand evidence.

Downstream aggregation should write `insight/social_persona_segments.json`.
That optional fact-layer file can improve audience wording in reasoning reports
and business briefs, but must not alter scores, gates, GAPs, action status, or
opportunity ranking.

## XHS User Persona Acceptance

验收 XHS 用户画像采集时，先看 raw 和 manifest 是否真实闭环，不用接口文档样例替代真实数据。

接口 raw 验收：

- `search_notes` 必须能从类目关键词笔记里提取候选作者，关键字段包括 `note.id/title/desc/liked_count/comments_count/xsec_token/note.user.userid/red_id/nickname`。
- `get_user_info` 必须返回同一批作者的用户详情，关键字段包括 `userid/red_id/nickname/gender/fans/ip_location/tags/brand_account_info/buyer_info/red_official_verified`。
- `get_user_posted_notes` 必须返回作者历史笔记，关键字段包括 `id/display_title/desc/create_time/likes/cursor/user.userid`；分页使用 `has_more` 和最后一条 `note.cursor`，遇到空页、无 cursor、页数上限或已达到所需笔记数即停止。

关键连接键：

```text
search_notes.note.user.userid
→ get_user_info.userid
→ get_user_posted_notes.userid / user_id / note.user.userid
```

`red_id` 主要来自 `get_user_info`，用于用户唯一性和人工抽查；历史笔记响应没有 `red_id` 属正常，不应因此判定采集失败。

Manifest 验收：

- `collection/raw_data_manifest.json` 中 XHS source 必须声明 `contentFiles[]`、`commentFiles[]`、`userProfileFiles[]` 和 `userPostedNoteFiles[]`；如果 persona 未启用，必须写明 `xhs_persona_raw_not_collected`。
- 真实采集完成后，对应文件状态应为 `available`，`recordCount` 应与落盘 JSONL 记录数一致。
- `userProfileExecutionSummary.status` 应为 `available` 或能表达真实部分完成状态；`selectedAuthorCount`、`userInfoSuccessCount`、`postedNotesSuccessCount` 应大于 0。
- `failedUserCount`、`pageStopReasons`、warnings 和 data gaps 必须记录；失败数不要求为 0，但不能静默丢失。

可计算层验收：

- 运行 `social-persona-segments` 后应生成 `insight/social_persona_segments.json`。
- 重建 EvidencePack 后应出现 `socialPersonaEvidence`，且 `signalRole` 包含 `audienceLaneSupport`、`scenarioPreference`、`contentExpressionPreference`。
- 重建 `normalized_fact_matrix.json` 后，启用 XHS persona 的任务应看到 `audienceFacts > 0` 和 `scenarioFacts > 0`；若仍为 0，必须在 data gaps 中解释是 raw 缺失、商家过滤、历史笔记过期还是品类相关度不足。
- 画像 evidence 不能进入 `verifiedDemand` 或 `demandStrength`。

采样口径验收：

- 默认最多选择 `100` 位 XHS 作者。
- 每位作者最多采集 `3` 页历史笔记，最多 `60` 条。
- 画像聚合时每人最多使用 Top `20` 条，优先 `180` 天窗口。
- 普通消费者画像必须过滤 `brand`、`buyer`、`official_seller` 和明显商家号；如果任务明确要分析卖家画像，应在 collection plan 中另行声明。

人工 spot check 建议随机抽 5 个用户，确认其来自类目相关 `search_notes`，`get_user_info.userid` 与历史笔记作者一致，历史笔记确实与品类、人群或场景有关，且商家号没有混入普通消费者画像样本。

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

## Unified Content Evidence Protocol

XHS and DY raw outputs must remain channel-distinct in collection manifests, but
downstream content evidence should map them into one protocol before evidence
and opportunity calculation:

```text
note/video content  -> contentEvidence
interaction metrics -> engagementEvidence
comment text        -> commentEvidence
```

The normalized protocol keeps `platform` and `channel` as first-class fields
(`xhs/xiaohongshu`, `dy/douyin`) while using common fields such as
`contentId`, `title`, `desc`, `authorUserId`, `coverUrl`, `likedCount`,
`collectedCount`, `commentCount`, `shareCount`, and `commentText`.

Collection does not judge demand or opportunity. It only records raw data and
source identity; evidence-pack and downstream skills handle protocol mapping,
proof roles, and business interpretation.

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
