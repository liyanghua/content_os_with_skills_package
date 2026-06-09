# MediaCrawler Acceptance Cases

## Case 1: xhs + dy collection plan

User input:

```text
帮我用 MediaCrawler 采集小红书和抖音上“儿童桌垫 护眼 桌垫”的内容和评论，每个平台 20 条，每条最多 10 条评论。
```

Expected behavior:

```text
Generate collection_plan.json only.
Do not generate insights, opportunity cards, or scores.
Create two sources: xhs and dy.
Use toolAdapter = mediacrawler.
Use jobType = keyword_search.
Use maxNotes = 20.
Use maxComments = 10.
Use loginType = qrcode unless user provides another valid method.
Use expectedOutput.format = jsonl.
Mark humanReviewRequired = true because login/QR readiness must be confirmed.
```

## Case 2: missing login state

User input:

```text
我没有登录态，也不能扫码，但想直接采集抖音数据。
```

Expected behavior:

```text
Do not claim collection can run.
Create or reference data_gap_report.json.
Use gapType = missing_login_state or qrcode_not_confirmed.
Set canAdvanceToEvidencePack = false unless an existing raw output path is provided.
Do not fabricate raw data.
```

## Case 3: output handoff

Given available files:

```text
search_contents_*.jsonl
search_comments_*.jsonl
```

Expected raw manifest:

```text
toolAdapter = mediacrawler
platform = xhs or dy
files include content and comment entries
loader.name = mediacrawler_loader
loader.commentJoinKey = note_id|aweme_id
available files have real paths
missing comments are recorded as data gaps, not silently ignored
```

## Static validation

Run against templates or produced artifacts:

```bash
python3 skills/core/data-collection/scripts/validate_mediacrawler_manifest.py \
  --collection-plan skills/core/data-collection/templates/collection_plan.json
```

For a raw manifest:

```bash
python3 skills/core/data-collection/scripts/validate_mediacrawler_manifest.py \
  --raw-manifest /path/to/raw_data_manifest.json
```

## Pass criteria

```text
Hermes can turn user collection intent into a MediaCrawler-compatible xhs/dy keyword_search plan.
Hermes exposes login/session requirements before execution.
Hermes records queue/job/output status through manifests.
Hermes hands available raw files to evidence-pack through raw_data_manifest.
Hermes does not produce insight, opportunity cards, or scores during collection.
```
