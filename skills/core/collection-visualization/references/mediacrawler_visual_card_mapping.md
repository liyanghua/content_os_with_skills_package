# MediaCrawler Visual Card Mapping

## Purpose

Map MediaCrawler raw collection records into visual card data for review.

This mapping is display-only. It does not produce insights, opportunity cards, scores, or rankings.

## Douyin Content Mapping

| Raw field | Card field | Notes |
| --- | --- | --- |
| `aweme_id` | `card.id` | Primary content id |
| `title` | `card.title` | Keep original text |
| `desc` | `card.desc` | Keep original text |
| `create_time` | `card.createdAt` | Keep unix timestamp unless runtime formats it |
| `source_keyword` | `card.sourceKeyword` | Query source |
| `user_id` | `card.author.userId` | Author id |
| `sec_uid` | `card.author.secUid` | Platform secure uid |
| `short_user_id` | `card.author.shortUserId` | Nullable |
| `user_unique_id` | `card.author.userUniqueId` | Nullable |
| `user_signature` | `card.author.signature` | Nullable |
| `nickname` | `card.author.nickname` | Author display name |
| `avatar` | `card.author.avatar` | Avatar URL |
| `liked_count` | `card.metrics.likedCount` | Normalize to number |
| `collected_count` | `card.metrics.collectedCount` | Normalize to number |
| `comment_count` | `card.metrics.commentCount` | Normalize to number |
| `share_count` | `card.metrics.shareCount` | Normalize to number |
| `cover_url` | `card.media.coverUrl` | Do not fetch or validate externally |
| `video_download_url` | `card.media.videoUrl` | Do not fetch or validate externally |
| `music_download_url` | `card.media.musicUrl` | May be empty |
| `note_download_url` | `card.media.noteDownloadUrl` | May be empty |
| `aweme_url` | `card.links.awemeUrl` | Original platform URL |

## Douyin Comment Mapping

| Raw field | Card comment field | Notes |
| --- | --- | --- |
| `comment_id` | `comment.commentId` | Primary comment id |
| `aweme_id` | join key | Attach to card with same `aweme_id` |
| `content` | `comment.content` | Keep original text |
| `create_time` | `comment.createdAt` | Keep unix timestamp unless runtime formats it |
| `ip_location` | `comment.ipLocation` | May be empty |
| `user_id` | `comment.author.userId` | Comment author id |
| `sec_uid` | `comment.author.secUid` | Comment author secure uid |
| `short_user_id` | `comment.author.shortUserId` | Nullable |
| `user_unique_id` | `comment.author.userUniqueId` | Nullable |
| `user_signature` | `comment.author.signature` | Nullable |
| `nickname` | `comment.author.nickname` | Comment author display name |
| `avatar` | `comment.author.avatar` | Avatar URL |
| `like_count` | `comment.likeCount` | Normalize to number |
| `sub_comment_count` | `comment.subCommentCount` | Normalize to number |
| `parent_comment_id` | `comment.parentCommentId` | Keep original string |
| `pictures` | `comment.pictures` | May be empty or URL string |

## Join Rule

```text
content.aweme_id == comment.aweme_id
```

If no comments are found for a content record:

```json
"comments": []
```

This is not a failure.

## Degradation Rules

- Missing cover: keep `media.coverUrl` empty and let UI show fallback.
- Missing video URL: keep `media.videoUrl` empty.
- Missing comments: keep `comments: []` and optionally add a warning.
- Unreadable comment file: preserve content cards and add data gap.
- Unknown numeric value: use `0` only if raw value is empty; otherwise preserve parse failure as warning.
- Platform path mismatch, such as `dy` vs `douyin`, must be recorded in warnings when known.

## Prohibited Output

Do not include:

```text
insight
opportunity
score
rank
trend conclusion
business recommendation
```