# MediaCrawler Actual CLI Interface

Discovered 2026-05-29 by inspecting `cmd_arg/arg.py` (typer-based CLI).

## Entry Point

```bash
cd "${MEDIACRAWLER_ROOT:-/path/to/MediaCrawler}"
.venv/bin/python main.py [OPTIONS]
```

## Real CLI Flags (typer Options)

| Flag | Type | Default Source | Description |
|---|---|---|---|
| `--platform` | enum: xhs/dy/ks/bili/wb/tieba/zhihu | config.PLATFORM (xhs) | Media platform |
| `--type` | enum: search/detail/creator | config.CRAWLER_TYPE (search) | Crawling type |
| `--keywords` | str | config.KEYWORDS | Comma-separated keywords |
| `--lt` | enum: qrcode/phone/cookie | config.LOGIN_TYPE (qrcode) | Login type |
| `--start` | int | config.START_PAGE | Starting page number |
| `--headless` | str (bool-like) | config.HEADLESS (False) | Headless browser mode |
| `--save_data_option` | enum: csv/db/json/jsonl/sqlite/mongodb/excel/postgres | config.SAVE_DATA_OPTION (jsonl) | Storage format |
| `--get_comment` | str (bool-like) | config.ENABLE_GET_COMMENTS | Enable first-level comments |
| `--get_sub_comment` | str (bool-like) | config.ENABLE_GET_SUB_COMMENTS | Enable second-level comments |
| `--max_comments_count_singlenotes` | int | config value (10) | Max comments per post |
| `--max_concurrency_num` | int | config.MAX_CONCURRENCY_NUM | Concurrent crawler count |
| `--save_data_path` | str | config.SAVE_DATA_PATH ("") | Custom output path |
| `--cookies` | str | config.COOKIES ("") | Cookie for cookie login |
| `--specified_id` | str | "" | Post IDs for detail mode |
| `--creator_id` | str | "" | Creator IDs for creator mode |
| `--enable_ip_proxy` | str (bool-like) | config.ENABLE_IP_PROXY (False) | IP proxy toggle |
| `--ip_proxy_pool_count` | int | config value (2) | Proxy pool count |
| `--ip_proxy_provider_name` | str | config value (kuaidaili) | Proxy provider |
| `--init_db` | enum: sqlite/mysql/postgres | None | Database init |

## Flags That Do NOT Exist

These are commonly assumed but NOT implemented in the typer CLI:

- `--max_notes` — max notes is only in `config/base_config.py:CRAWLER_MAX_NOTES_COUNT`
- `--sort_type` — no such flag
- `--status_path` — no such flag
- `--session_id` — no such flag
- `--max_comments` (without `_count_singlenotes` suffix)

## Config-Only Settings (No CLI Flag)

These must be set by editing `config/base_config.py` directly:

| Setting | Default | Effect |
|---|---|---|
| `CRAWLER_MAX_NOTES_COUNT` | 10 | Controls search pages/iterations, NOT individual result count |
| `SAVE_LOGIN_STATE` | True | Persist login state to browser_data |
| `ENABLE_IP_PROXY` | False | Use proxy IPs |
| `CDP_ENABLED` | (auto) | Auto-detect Chrome on port 9222 |

## CDP Browser Mode (Auto-Detected)

MediaCrawler checks if Chrome is already running with `--remote-debugging-port=9222`.
If found, it connects via CDP instead of launching Playwright.

Benefits:
- Uses the user's **real** browser session (logged-in state preserved)
- Better anti-detection (real Chrome fingerprint)
- `browser_data/cdp_dy_user_data_dir/` stores CDP session data

Login state freshness: CDP mode uses the running Chrome's session, so stored
`browser_data/dy_user_data_dir/` age is irrelevant when CDP connects.

## Output Path Behavior

```text
data/{platform_full_name}/{format}/
  ├── douyin/jsonl/search_contents_2026-05-29.jsonl
  ├── douyin/jsonl/search_comments_2026-05-29.jsonl
  ├── xhs/jsonl/search_contents_2026-05-29.jsonl
  └── xhs/jsonl/search_comments_2026-05-29.jsonl
```

Key: the directory uses the **full platform name** (`douyin`), not the CLI abbreviation (`dy`).

## Example: Direct Execution via Hermes (dy keyword search)

```bash
# Step 1: Temporarily set max notes via patch tool (no CLI flag for this)
# patch(mode='replace', path='config/base_config.py',
#   old_string='CRAWLER_MAX_NOTES_COUNT = 10',
#   new_string='CRAWLER_MAX_NOTES_COUNT = 3')

# Step 2: Run in background with PTY for browser interaction
# terminal(command='...', background=true, pty=true, notify_on_complete=true)
cd "${MEDIACRAWLER_ROOT:-/path/to/MediaCrawler}"
.venv/bin/python main.py \
  --platform dy \
  --type search \
  --keywords "儿童桌垫 护眼 桌垫" \
  --lt qrcode \
  --headless False \
  --save_data_option jsonl \
  --get_comment true \
  --max_comments_count_singlenotes 2

# Step 3: Restore default via patch tool
# patch(mode='replace', path='config/base_config.py',
#   old_string='CRAWLER_MAX_NOTES_COUNT = 3',
#   new_string='CRAWLER_MAX_NOTES_COUNT = 10')
```

**Execution tips:**
- Use `process(action='wait', timeout=60)` to stream output and detect when collection finishes.
- CDP mode logs show `[CDPBrowserManager]` — confirms CDP connection and browser reuse.
- If QR-code needed, the browser will display it; user scans with phone.
- Typical run: 30–90 seconds for 1 page of results.
- After process exits (code 0), verify files at `data/{full_name}/jsonl/`.

## Record Schema (key fields)

### Content record (search_contents)
```json
{
  "aweme_id": "7639299013779688691",
  "aweme_type": "0",
  "title": "...",
  "desc": "...",
  "create_time": 1778662907,
  "user_id": "105465643868",
  "sec_uid": "MS4wLjABAAAA...",
  "nickname": "...",
  "avatar": "https://...",
  "liked_count": 5183,
  "collected_count": 101,
  "comment_count": 67,
  "share_count": 51,
  "digg_count": null,
  "cover_url": "https://...",
  "video_download_url": "https://...",
  "aweme_url": "https://www.douyin.com/video/7639299013779688691"
}
```

Note: Douyin content records use `liked_count` (not `digg_count`) for the like/heart metric.
`digg_count` is consistently null in dy JSONL output. `liked_count` is the authoritative field.

### Comment record (search_comments)
```json
{
  "comment_id": "7641909041825284913",
  "aweme_id": "7639299013779688691",
  "content": "这张用久了会不会像pvc那样发黄啊",
  "nickname": "Uomy的小家",
  "ip_location": "四川",
  "create_time": 1779270603,
  "sub_comment_count": 0
}
```
