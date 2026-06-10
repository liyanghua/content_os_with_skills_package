# Content Evidence Mapping

## Input

```text
category/content_evidence_candidates.json
```

Content-side candidates should follow the shared `ContentEvidenceProtocol`.
XHS and DY use the same normalized fields while preserving channel identity:

| Normalized field | XHS source | DY source | Notes |
| --- | --- | --- | --- |
| `platform` | `xhs` | `dy` | Short platform code for filtering. |
| `channel` | `xiaohongshu` | `douyin` | Business-readable channel. |
| `content.contentId` | `note.id` | `aweme_id` / `aweme.aweme_id` | Stable join key for content, engagement, comments. |
| `content.contentType` | `note.type` | `aweme_type` / video marker | Normalize to `note/video/image_text/unknown`. |
| `content.title` | `note.title` / `display_title` | `desc` title fallback | Use best human-readable title. |
| `content.desc` | `note.desc` | `desc` | Raw post text. |
| `content.authorUserId` | `note.user.userid` | `author_user_id` / `author.uid` | Used for optional persona collection. |
| `content.authorNickname` | `note.user.nickname` | `author.nickname` | Visible author label only in engineering explorers. |
| `content.coverUrl` | `images_list[0].url` / `video_info_v2.image.thumbnail` | cover / video cover URL | Do not fabricate images. |
| `content.imageUrls` | `images_list[].url` | image list when present | Optional. |
| `engagement.likedCount` | `liked_count` | `liked_count` / `digg_count` | Interaction proxy only. |
| `engagement.collectedCount` | `collected_count` | `collect_count` | Interaction proxy only. |
| `engagement.commentCount` | `comments_count` | `comment_count` | Interaction proxy only. |
| `engagement.shareCount` | `shared_count` | `share_count` | Interaction proxy only. |
| `engagement.searchRelevanceScore` | `click_score` | search score if available | Ranking/relevance proxy. |
| `comments[].commentId` | comment `id` | comment `cid` / `comment_id` | Stable comment key. |
| `comments[].contentId` | comment `note_id` | comment `aweme_id` | Must join back to content. |
| `comments[].commentText` | comment content/text | comment text | Only traceable user expression can support demand. |
| `comments[].authorUserId` | comment `user_id` | comment user id | Keep as source trace, not visible business text. |
| `comments[].ipLocation` | comment IP field | IP/location field if available | Optional. |

Platform-specific fields such as XHS `xsec_token`, DY raw IDs, cursor values,
and nested media structures must stay in `rawFields` or `sourceRef`. Downstream
opportunity code should consume normalized protocol fields and use
`platform/channel` only for channel slicing.

## Mapping

| Candidate evidenceType | EvidenceBlock type | usableFor |
| --- | --- | --- |
| `contentEvidence` | `contentEvidence` | `contentPotential`, `visualConsistency` |
| `engagementEvidence` | `engagementEvidence` | `contentPotential` |
| `commentEvidence` | `commentEvidence` | `demandStrength` |

## Rules

- Keep candidate facts as facts.
- Preserve `categoryRef` and `sourceRef`.
- Comment evidence is raw user expression, not final demand judgment.
- Engagement evidence cannot verify demand alone.
- `contentEvidence` and `engagementEvidence` must not receive `demandStrength` unless they have first been converted into explicit `commentEvidence` with traceable user demand text.
- Shelf-side `keyword_price_demand_proxy` may add `trendStrength` because it carries price-band movement signals, but it remains proxy evidence and must not become `demandStrength`.
- `contentEvidence`, `engagementEvidence`, and `commentEvidence` for the same normalized `contentId` should remain joinable. Evidence Explorer should show engagement and comments under their parent content card even though EvidencePack stores them as separate evidence blocks.
