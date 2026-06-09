# Category Alignment

## Purpose

EvidencePack must be built per category. Content data and shelf data may use different surface labels:

```text
content query: 刘海假发片
shelf categoryName: 刘海片
categoryId: 50023285
```

The alignment must come from an explicit `CategoryProfile` or reviewed mapping, not keyword guessing.

## Required Alignment Fields

```text
categoryId
categoryName
contentQueries[]
shelfTaskId optional
sourceManifests[]
```

## Rules

- Content candidates without categoryRef cannot be normalized.
- Shelf candidates without categoryId in sourceRef or categoryProfile cannot be normalized.
- If content category and shelf category mismatch, stop or write a blocking quality gap.
- EvidencePack should preserve both original content query and shelf category name.