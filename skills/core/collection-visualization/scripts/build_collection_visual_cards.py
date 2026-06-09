#!/usr/bin/env python3
"""Build visual collection cards from MediaCrawler manifests and JSONL files.

The script is display-only. It does not fetch URLs, mutate raw records, or create insights.
"""

from __future__ import annotations

import argparse
import html
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FORBIDDEN_TERMS = ["机会", "洞察", "评分", "趋势结论", "商业建议", "opportunity", "insight", "score", "ranking"]


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: root must be an object")
    return data


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not path.exists():
        return records
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        item = json.loads(stripped)
        if not isinstance(item, dict):
            raise ValueError(f"{path}:{line_no}: line must be an object")
        item["_rawLine"] = line_no
        records.append(item)
    return records


def as_int(value: Any) -> int:
    if value is None or value == "":
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def first_source(raw_manifest: dict[str, Any]) -> dict[str, Any]:
    sources = raw_manifest.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("raw_data_manifest.sources must be a non-empty list")
    source = sources[0]
    if not isinstance(source, dict):
        raise ValueError("raw_data_manifest.sources[0] must be an object")
    return source


def find_file(output_root: Path, file_items: Any, fallback_pattern: str) -> Path | None:
    if isinstance(file_items, list):
        for item in file_items:
            if isinstance(item, dict):
                file_name = str(item.get("fileName") or item.get("path") or "").strip()
            else:
                file_name = str(item or "").strip()
            if not file_name:
                continue
            path = Path(file_name)
            if not path.is_absolute():
                path = output_root / file_name
            if path.exists():
                return path
    matches = sorted(output_root.glob(fallback_pattern)) if output_root.exists() else []
    return matches[-1] if matches else None


def gap_warnings(data_gap_report: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not data_gap_report:
        return []
    warnings: list[dict[str, Any]] = []
    for key in ("gaps", "resolvedGaps"):
        items = data_gap_report.get(key)
        if not isinstance(items, list):
            continue
        for item in items:
            if isinstance(item, dict):
                copied = dict(item)
                copied["source"] = key
                warnings.append(copied)
    return warnings


def build_cards(
    collection_plan: dict[str, Any],
    raw_manifest: dict[str, Any],
    data_gap_report: dict[str, Any] | None,
) -> dict[str, Any]:
    source = first_source(raw_manifest)
    output_root = Path(str(source.get("outputRoot") or ""))
    content_file = find_file(output_root, source.get("contentFiles") or [], "search_contents_*.jsonl")
    comment_file = find_file(output_root, source.get("commentFiles") or [], "search_comments_*.jsonl")
    if content_file is None:
        raise ValueError(f"content file not found under {output_root}")

    content_records = read_jsonl(content_file)
    comment_records = read_jsonl(comment_file) if comment_file else []
    join_key = str(source.get("commentJoinKey") or source.get("contentIdKey") or "aweme_id")

    comments_by_content: dict[str, list[dict[str, Any]]] = defaultdict(list)
    orphan_comments: list[dict[str, Any]] = []
    for comment in comment_records:
        comment_join_id = str(comment.get(join_key) or "")
        if comment_join_id:
            comments_by_content[comment_join_id].append(comment)
        else:
            orphan_comments.append(comment)

    cards = []
    for record in content_records:
        content_id = str(record.get(join_key) or record.get("aweme_id") or "")
        joined_comments = comments_by_content.get(content_id, [])
        card_warnings = []
        if not content_id:
            card_warnings.append("missing_content_id")
        if not joined_comments:
            card_warnings.append("no_joined_comments")
        cards.append({
            "id": content_id,
            "platform": source.get("platform") or "dy",
            "platformLabel": "抖音" if (source.get("platform") in {"dy", "douyin"}) else str(source.get("platform") or ""),
            "title": record.get("title") or "",
            "desc": record.get("desc") or "",
            "createdAt": record.get("create_time"),
            "sourceKeyword": record.get("source_keyword") or "",
            "author": {
                "userId": record.get("user_id") or "",
                "secUid": record.get("sec_uid") or "",
                "shortUserId": record.get("short_user_id"),
                "userUniqueId": record.get("user_unique_id"),
                "nickname": record.get("nickname") or "",
                "avatar": record.get("avatar") or "",
                "signature": record.get("user_signature"),
            },
            "metrics": {
                "likedCount": as_int(record.get("liked_count")),
                "collectedCount": as_int(record.get("collected_count")),
                "commentCount": as_int(record.get("comment_count")),
                "shareCount": as_int(record.get("share_count")),
            },
            "media": {
                "coverUrl": record.get("cover_url") or "",
                "videoUrl": record.get("video_download_url") or "",
                "musicUrl": record.get("music_download_url") or "",
                "noteDownloadUrl": record.get("note_download_url") or "",
            },
            "links": {
                "awemeUrl": record.get("aweme_url") or "",
            },
            "comments": [
                {
                    "commentId": item.get("comment_id") or "",
                    "content": item.get("content") or "",
                    "createdAt": item.get("create_time"),
                    "ipLocation": item.get("ip_location") or "",
                    "author": {
                        "userId": item.get("user_id") or "",
                        "secUid": item.get("sec_uid") or "",
                        "shortUserId": item.get("short_user_id") or "",
                        "userUniqueId": item.get("user_unique_id") or "",
                        "nickname": item.get("nickname") or "",
                        "avatar": item.get("avatar") or "",
                        "signature": item.get("user_signature"),
                    },
                    "likeCount": as_int(item.get("like_count")),
                    "subCommentCount": as_int(item.get("sub_comment_count")),
                    "parentCommentId": item.get("parent_comment_id") or "0",
                    "pictures": item.get("pictures") or "",
                    "rawLine": item.get("_rawLine"),
                }
                for item in joined_comments
            ],
            "rawRefs": {
                "contentFile": str(content_file),
                "contentLine": record.get("_rawLine"),
                "commentFile": str(comment_file) if comment_file else None,
                "commentLines": [item.get("_rawLine") for item in joined_comments],
                "joinKey": join_key,
            },
            "warnings": card_warnings,
        })

    query = ""
    keywords: list[Any] = []
    plan_sources = collection_plan.get("sources")
    if isinstance(plan_sources, list) and plan_sources and isinstance(plan_sources[0], dict):
        query = str(plan_sources[0].get("query") or "")
        keywords = plan_sources[0].get("keywords") if isinstance(plan_sources[0].get("keywords"), list) else []

    warnings = gap_warnings(data_gap_report)
    if comment_file is None:
        warnings.append({"gapType": "comment_file_missing", "severity": "warning", "detail": "No comment file found; cards keep comments as empty arrays."})
    if orphan_comments:
        warnings.append({"gapType": "orphan_comments", "severity": "warning", "count": len(orphan_comments), "detail": "Some comments do not contain the configured join key."})

    return {
        "taskId": raw_manifest.get("taskId") or collection_plan.get("taskId") or "",
        "skillName": "collection-visualization",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "source": {
            "platform": source.get("platform") or "dy",
            "platformLabel": "抖音" if (source.get("platform") in {"dy", "douyin"}) else str(source.get("platform") or ""),
            "collector": raw_manifest.get("collector") or "mediacrawler",
            "query": query,
            "keywords": keywords or source.get("keywords") or [],
            "contentCount": len(content_records),
            "commentCount": len(comment_records),
            "cardCount": len(cards),
            "contentIdKey": source.get("contentIdKey") or join_key,
            "commentJoinKey": join_key,
            "outputRoot": str(output_root),
        },
        "cards": cards,
        "dataGaps": data_gap_report.get("gaps", []) if data_gap_report else [],
        "warnings": warnings,
    }


def validate_output(data: dict[str, Any]) -> None:
    text = json.dumps(data.get("cards", []), ensure_ascii=False)
    forbidden_hits = [term for term in FORBIDDEN_TERMS if term.lower() in text.lower()]
    if forbidden_hits:
        raise ValueError(f"forbidden terms found in card payload: {forbidden_hits}")
    cards = data.get("cards")
    if not isinstance(cards, list):
        raise ValueError("cards must be a list")


def render_report(data: dict[str, Any], cards_output: Path) -> str:
    source = data.get("source") if isinstance(data.get("source"), dict) else {}
    cards = data.get("cards") if isinstance(data.get("cards"), list) else []
    warnings = data.get("warnings") if isinstance(data.get("warnings"), list) else []
    sample_lines = []
    for card in cards[:5]:
        if not isinstance(card, dict):
            continue
        title = str(card.get("title") or "").replace("\n", " ")[:80]
        comment_count = len(card.get("comments", [])) if isinstance(card.get("comments"), list) else 0
        sample_lines.append(f"- `{card.get('id')}`｜评论 {comment_count} 条｜{title}")
    if not sample_lines:
        sample_lines.append("- 无可展示内容卡片")

    warning_lines = []
    for item in warnings:
        if isinstance(item, dict):
            label = item.get("gapType") or item.get("type") or item.get("id") or item.get("source") or "warning"
            severity = item.get("severity") or item.get("status") or "info"
            detail = item.get("detail") or item.get("description") or item.get("message") or ""
            warning_lines.append(f"- `{label}`｜{severity}｜{detail}")
    if not warning_lines:
        warning_lines.append("- 无额外 warning")

    return "\n".join([
        "# Collection Visual Report",
        "",
        "## Source",
        "",
        f"- taskId: `{data.get('taskId') or ''}`",
        f"- platform: `{source.get('platform') or ''}`",
        f"- collector: `{source.get('collector') or ''}`",
        f"- query: `{source.get('query') or ''}`",
        f"- contentCount: `{source.get('contentCount')}`",
        f"- commentCount: `{source.get('commentCount')}`",
        f"- cardCount: `{len(cards)}`",
        "",
        "## Output",
        "",
        f"- cards: `{cards_output}`",
        "",
        "## Sample Cards",
        "",
        *sample_lines,
        "",
        "## Warnings and Data Gaps",
        "",
        *warning_lines,
        "",
        "## Guardrail",
        "",
        "This report is a collection preview only. It does not include insights, opportunity cards, scores, rankings, or business judgments.",
        "",
    ])


def escape_html(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def format_count(value: Any) -> str:
    number = as_int(value)
    if number >= 10000:
        return f"{number / 10000:.1f}w"
    return str(number)


def render_comments_preview(comments: Any) -> str:
    if not isinstance(comments, list) or not comments:
        return '<div class="empty-comments">暂无采集到的评论</div>'
    rows = []
    for item in comments[:3]:
        if not isinstance(item, dict):
            continue
        author = item.get("author") if isinstance(item.get("author"), dict) else {}
        nickname = escape_html(author.get("nickname") or "匿名用户")
        content = escape_html(item.get("content") or "")
        ip_location = escape_html(item.get("ipLocation") or "")
        like_count = format_count(item.get("likeCount"))
        rows.append(
            "".join([
                '<div class="comment-row">',
                f'<div class="comment-main"><span class="comment-name">{nickname}</span><span class="comment-text">{content}</span></div>',
                f'<div class="comment-meta">{ip_location} · 赞 {like_count}</div>',
                "</div>",
            ])
        )
    hidden_count = len(comments) - len(rows)
    if hidden_count > 0:
        rows.append(f'<div class="more-comments">还有 {hidden_count} 条评论未展开</div>')
    return "".join(rows)


def render_card_html(card: dict[str, Any], index: int) -> str:
    author = card.get("author") if isinstance(card.get("author"), dict) else {}
    metrics = card.get("metrics") if isinstance(card.get("metrics"), dict) else {}
    media = card.get("media") if isinstance(card.get("media"), dict) else {}
    links = card.get("links") if isinstance(card.get("links"), dict) else {}
    raw_refs = card.get("rawRefs") if isinstance(card.get("rawRefs"), dict) else {}
    warnings = card.get("warnings") if isinstance(card.get("warnings"), list) else []
    comments = card.get("comments") if isinstance(card.get("comments"), list) else []

    title = escape_html(card.get("title") or card.get("desc") or "未命名内容")
    desc = escape_html(card.get("desc") or "")
    nickname = escape_html(author.get("nickname") or "未知作者")
    avatar = escape_html(author.get("avatar") or "")
    cover_url = escape_html(media.get("coverUrl") or "")
    video_url = escape_html(media.get("videoUrl") or "")
    aweme_url = escape_html(links.get("awemeUrl") or "")
    keyword = escape_html(card.get("sourceKeyword") or "")
    content_id = escape_html(card.get("id") or "")
    content_file = escape_html(raw_refs.get("contentFile") or "")
    content_line = escape_html(raw_refs.get("contentLine") or "")
    comment_lines = escape_html(", ".join(str(item) for item in raw_refs.get("commentLines", []) if item is not None))
    warning_badges = "".join(f'<span class="warning-badge">{escape_html(item)}</span>' for item in warnings)

    cover_block = (
        f'<img class="cover-image" src="{cover_url}" alt="{title}" loading="lazy" />'
        if cover_url
        else '<div class="cover-placeholder">无封面</div>'
    )
    avatar_block = (
        f'<img class="avatar" src="{avatar}" alt="{nickname}" loading="lazy" />'
        if avatar
        else '<div class="avatar avatar-placeholder">抖</div>'
    )
    video_link = f'<a class="ghost-link" href="{video_url}" target="_blank" rel="noreferrer">视频源</a>' if video_url else ""
    aweme_link = f'<a class="primary-link" href="{aweme_url}" target="_blank" rel="noreferrer">打开原帖</a>' if aweme_url else ""

    return "".join([
        f'<article class="feed-card" data-card-index="{index}" data-content-id="{content_id}">',
        '<div class="media-wrap">',
        cover_block,
        '<div class="media-gradient"></div>',
        '<div class="platform-pill">抖音采集</div>',
        '</div>',
        '<div class="card-body">',
        '<div class="author-row">',
        avatar_block,
        '<div class="author-text">',
        f'<div class="nickname">{nickname}</div>',
        f'<div class="content-id">aweme_id · {content_id}</div>',
        '</div>',
        '</div>',
        f'<h2>{title}</h2>',
        f'<p class="desc">{desc}</p>',
        f'<div class="keyword">关键词：{keyword}</div>' if keyword else "",
        '<div class="metric-grid">',
        f'<div><strong>{format_count(metrics.get("likedCount"))}</strong><span>点赞</span></div>',
        f'<div><strong>{format_count(metrics.get("collectedCount"))}</strong><span>收藏</span></div>',
        f'<div><strong>{format_count(metrics.get("commentCount"))}</strong><span>平台评论</span></div>',
        f'<div><strong>{format_count(metrics.get("shareCount"))}</strong><span>分享</span></div>',
        '</div>',
        '<section class="comments-box">',
        f'<div class="section-title">采集评论预览 · {len(comments)} 条</div>',
        render_comments_preview(comments),
        '</section>',
        '<div class="link-row">',
        aweme_link,
        video_link,
        '</div>',
        '<details class="raw-details">',
        '<summary>原始引用与采集状态</summary>',
        f'<div>contentFile: {content_file}</div>',
        f'<div>contentLine: {content_line}</div>',
        f'<div>commentLines: {comment_lines or "无"}</div>',
        f'<div class="warning-list">{warning_badges or "无卡片级 warning"}</div>',
        '</details>',
        '</div>',
        '</article>',
    ])


def render_feed_html(data: dict[str, Any], cards_output: Path) -> str:
    source = data.get("source") if isinstance(data.get("source"), dict) else {}
    cards = data.get("cards") if isinstance(data.get("cards"), list) else []
    warnings = data.get("warnings") if isinstance(data.get("warnings"), list) else []
    comments_count = sum(len(card.get("comments", [])) for card in cards if isinstance(card, dict))
    card_html = "\n".join(render_card_html(card, index + 1) for index, card in enumerate(cards) if isinstance(card, dict))
    warning_html = "".join(
        f'<li><strong>{escape_html(item.get("gapType") or item.get("type") or item.get("source") or "warning")}</strong><span>{escape_html(item.get("severity") or item.get("status") or "info")}</span><p>{escape_html(item.get("detail") or item.get("description") or item.get("message") or "")}</p></li>'
        for item in warnings
        if isinstance(item, dict)
    ) or "<li>无额外 warning</li>"

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>采集信息流预览 · {escape_html(data.get('taskId'))}</title>
  <style>
    :root {{
      color-scheme: dark;
      --bg: #08090d;
      --panel: #12141c;
      --panel-soft: #191c27;
      --text: #f7f8fb;
      --muted: #9aa3b2;
      --line: rgba(255,255,255,.1);
      --accent: #fe2c55;
      --accent-2: #25f4ee;
      --warning: #f6c85f;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC", "Microsoft YaHei", sans-serif;
      background: radial-gradient(circle at top, rgba(254,44,85,.18), transparent 28rem), var(--bg);
      color: var(--text);
    }}
    a {{ color: inherit; text-decoration: none; }}
    .page {{ max-width: 1120px; margin: 0 auto; padding: 28px 18px 56px; }}
    .hero {{
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 16px;
      margin-bottom: 24px;
    }}
    .hero-card {{
      border: 1px solid var(--line);
      background: linear-gradient(135deg, rgba(255,255,255,.1), rgba(255,255,255,.03));
      border-radius: 28px;
      padding: 22px;
      box-shadow: 0 24px 80px rgba(0,0,0,.32);
    }}
    .eyebrow {{ color: var(--accent-2); font-size: 13px; letter-spacing: .14em; text-transform: uppercase; }}
    h1 {{ margin: 10px 0 8px; font-size: clamp(28px, 5vw, 46px); line-height: 1.05; }}
    .subtitle {{ color: var(--muted); line-height: 1.7; margin: 0; }}
    .stats {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-top: 18px; }}
    .stat {{ background: rgba(255,255,255,.07); border: 1px solid var(--line); border-radius: 18px; padding: 14px; }}
    .stat strong {{ display: block; font-size: 24px; }}
    .stat span {{ display: block; color: var(--muted); font-size: 12px; margin-top: 4px; }}
    .feed {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 420px)); justify-content: center; gap: 22px; }}
    .feed-card {{
      overflow: hidden;
      border: 1px solid var(--line);
      background: var(--panel);
      border-radius: 30px;
      box-shadow: 0 18px 60px rgba(0,0,0,.35);
    }}
    .media-wrap {{ position: relative; min-height: 420px; background: #050507; }}
    .cover-image {{ width: 100%; height: 420px; object-fit: cover; display: block; }}
    .cover-placeholder {{ height: 420px; display: grid; place-items: center; color: var(--muted); background: linear-gradient(135deg, #171923, #0b0c10); }}
    .media-gradient {{ position: absolute; inset: 0; background: linear-gradient(to top, rgba(0,0,0,.78), transparent 48%); pointer-events: none; }}
    .platform-pill {{ position: absolute; top: 16px; left: 16px; padding: 8px 12px; border-radius: 999px; background: rgba(0,0,0,.55); border: 1px solid var(--line); backdrop-filter: blur(12px); font-size: 12px; }}
    .card-body {{ padding: 18px; }}
    .author-row {{ display: flex; align-items: center; gap: 12px; margin-bottom: 14px; }}
    .avatar {{ width: 44px; height: 44px; border-radius: 50%; object-fit: cover; border: 2px solid rgba(255,255,255,.7); }}
    .avatar-placeholder {{ display: grid; place-items: center; background: linear-gradient(135deg, var(--accent), var(--accent-2)); color: #fff; font-weight: 800; }}
    .nickname {{ font-weight: 700; }}
    .content-id {{ color: var(--muted); font-size: 12px; margin-top: 2px; }}
    h2 {{ font-size: 20px; line-height: 1.35; margin: 0 0 10px; }}
    .desc {{ color: #d8dce6; line-height: 1.65; margin: 0 0 12px; }}
    .keyword {{ display: inline-flex; color: #fff; background: rgba(254,44,85,.22); border: 1px solid rgba(254,44,85,.35); padding: 7px 10px; border-radius: 999px; font-size: 12px; margin-bottom: 14px; }}
    .metric-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 4px 0 16px; }}
    .metric-grid div {{ background: var(--panel-soft); border: 1px solid var(--line); border-radius: 16px; padding: 10px 8px; text-align: center; }}
    .metric-grid strong {{ display: block; font-size: 16px; }}
    .metric-grid span {{ display: block; color: var(--muted); font-size: 11px; margin-top: 4px; }}
    .comments-box {{ background: rgba(255,255,255,.045); border: 1px solid var(--line); border-radius: 18px; padding: 12px; }}
    .section-title {{ color: var(--muted); font-size: 12px; margin-bottom: 10px; }}
    .comment-row {{ padding: 8px 0; border-top: 1px solid rgba(255,255,255,.07); }}
    .comment-row:first-of-type {{ border-top: 0; }}
    .comment-main {{ line-height: 1.55; }}
    .comment-name {{ color: var(--accent-2); margin-right: 8px; font-weight: 700; }}
    .comment-text {{ color: #f0f2f7; }}
    .comment-meta, .more-comments, .empty-comments {{ color: var(--muted); font-size: 12px; margin-top: 4px; }}
    .link-row {{ display: flex; gap: 10px; margin: 16px 0 10px; }}
    .primary-link, .ghost-link {{ flex: 1; text-align: center; border-radius: 999px; padding: 11px 12px; font-weight: 700; }}
    .primary-link {{ background: linear-gradient(135deg, var(--accent), #ff6a88); color: #fff; }}
    .ghost-link {{ border: 1px solid var(--line); background: rgba(255,255,255,.05); color: #fff; }}
    .raw-details {{ color: var(--muted); font-size: 12px; line-height: 1.7; border-top: 1px solid var(--line); padding-top: 10px; }}
    .raw-details summary {{ cursor: pointer; color: #dfe4ef; }}
    .warning-badge {{ display: inline-block; color: #1b1300; background: var(--warning); border-radius: 999px; padding: 3px 8px; margin: 4px 4px 0 0; }}
    .audit {{ margin-top: 26px; border: 1px solid var(--line); background: rgba(255,255,255,.045); border-radius: 24px; padding: 18px; }}
    .audit h2 {{ margin-bottom: 12px; }}
    .audit ul {{ margin: 0; padding-left: 18px; color: var(--muted); line-height: 1.65; }}
    .audit strong {{ color: #fff; margin-right: 8px; }}
    .audit span {{ color: var(--warning); margin-right: 8px; }}
    @media (max-width: 760px) {{
      .page {{ padding: 18px 12px 40px; }}
      .stats {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .feed {{ grid-template-columns: minmax(0, 1fr); }}
      .media-wrap, .cover-image, .cover-placeholder {{ height: 76vh; min-height: 420px; }}
    }}
  </style>
</head>
<body>
  <main class="page">
    <section class="hero">
      <div class="hero-card">
        <div class="eyebrow">Collection Visualization</div>
        <h1>{escape_html(source.get('platformLabel') or source.get('platform') or '采集')} 信息流预览</h1>
        <p class="subtitle">关键词：{escape_html(source.get('query') or '未提供')} · taskId：{escape_html(data.get('taskId'))}</p>
        <div class="stats">
          <div class="stat"><strong>{escape_html(source.get('contentCount'))}</strong><span>内容记录</span></div>
          <div class="stat"><strong>{escape_html(source.get('commentCount'))}</strong><span>原始评论</span></div>
          <div class="stat"><strong>{escape_html(len(cards))}</strong><span>展示卡片</span></div>
          <div class="stat"><strong>{escape_html(len(warnings))}</strong><span>数据提示</span></div>
        </div>
      </div>
    </section>
    <section class="feed">
      {card_html}
    </section>
    <section class="audit">
      <h2>采集提示与追溯</h2>
      <ul>{warning_html}</ul>
      <p class="subtitle">cards: {escape_html(cards_output)} · joined comments: {comments_count}</p>
    </section>
  </main>
</body>
</html>
"""

def main() -> int:
    parser = argparse.ArgumentParser(description="Build collection visual cards")
    parser.add_argument("--collection-dir", type=Path)
    parser.add_argument("--collection-plan", type=Path)
    parser.add_argument("--raw-manifest", type=Path)
    parser.add_argument("--data-gap-report", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--report-output", type=Path)
    parser.add_argument("--html-output", type=Path)
    args = parser.parse_args()

    collection_dir = args.collection_dir
    collection_plan_path = args.collection_plan or (collection_dir / "collection_plan.json" if collection_dir else None)
    raw_manifest_path = args.raw_manifest or (collection_dir / "raw_data_manifest.json" if collection_dir else None)
    data_gap_report_path = args.data_gap_report or (collection_dir / "data_gap_report.json" if collection_dir else None)
    output_path = args.output or ((args.output_dir or collection_dir) / "collection_visual_cards.json" if (args.output_dir or collection_dir) else None)
    report_output_path = args.report_output or ((args.output_dir or collection_dir) / "collection_visual_report.md" if (args.output_dir or collection_dir) else None)
    html_output_path = args.html_output or ((args.output_dir or collection_dir) / "collection_visual_feed.html" if (args.output_dir or collection_dir) else None)

    if collection_plan_path is None or raw_manifest_path is None or output_path is None:
        raise ValueError("Provide --collection-dir, or provide --collection-plan, --raw-manifest, and --output.")

    collection_plan = load_json(collection_plan_path)
    raw_manifest = load_json(raw_manifest_path)
    data_gap_report = load_json(data_gap_report_path) if data_gap_report_path and data_gap_report_path.exists() else None
    output = build_cards(collection_plan, raw_manifest, data_gap_report)
    validate_output(output)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if report_output_path:
        report_output_path.parent.mkdir(parents=True, exist_ok=True)
        report_output_path.write_text(render_report(output, output_path), encoding="utf-8")
    if html_output_path:
        html_output_path.parent.mkdir(parents=True, exist_ok=True)
        html_output_path.write_text(render_feed_html(output, output_path), encoding="utf-8")
    print(f"collection visual cards generated: {output_path}")
    if report_output_path:
        print(f"collection visual report generated: {report_output_path}")
    if html_output_path:
        print(f"collection visual feed generated: {html_output_path}")
    print(f"cards: {len(output['cards'])}")
    print(f"comments: {sum(len(card.get('comments', [])) for card in output['cards'])}")
    print(f"warnings: {len(output['warnings'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())