# Content Category Mapping

## Purpose

Content records are collected by platform and date. Shelf records are collected by category.

This skill bridges that mismatch by creating a reviewed category binding before EvidencePack normalization.

```text
MediaCrawler date files -> collection visual cards -> explicit CategoryProfile -> content evidence candidates
```

## Binding Rule

Category binding must be explicit:

```text
contentQuery: 刘海假发片
categoryId: 50023285
categoryName: 刘海片
matchType: explicit_category_profile
```

Do not infer category only from keyword similarity.

## Candidate Mapping

| Source | Candidate evidenceType | subType | Source ref |
| --- | --- | --- | --- |
| Visual content card | `contentEvidence` | `platform_content` | visual cards path + card index + raw content file/line |
| Visual content metrics | `engagementEvidence` | `platform_content_engagement` | visual cards path + card index + content id |
| Joined comments | `commentEvidence` | `platform_comment` | visual cards path + card index + comment raw line |

## Required Fields

Each candidate must include:

```text
candidateId
evidenceType
subType
facts
categoryRef
sourceRef
confidence
limitations
```

## Guardrails

- Content engagement is not demand strength.
- Comment text is not interpreted here.
- Category alignment is a reviewed mapping, not a model guess.
- Missing raw lines must become warnings, not fabricated refs.