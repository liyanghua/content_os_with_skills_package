# Shelf Visual Report

## Task Summary

```text
taskId:
categoryId:
categoryName:
interfaceCount:
rawFileCount:
cardCount:
evidenceCandidateCount:
```

## Interface Groups

Expected interface groups:

```text
sky_tree.market.monthly_top_goods
sky_tree.market.monthly_speed_goods
sky_tree.market.weekly_top_goods
sky_tree.market.weekly_speed_goods
sky_tree.market.price_band_summary
sky_tree.market.price_band_goods
sky_tree.self.goods_list
sky_tree.self.goods_metrics_nd
```

`sky_tree.market.price_band_goods` may reference many raw files, but remains one interface group.

## Card Checks

Each card should show:

```text
interfaceName
interfaceDisplayName
rawRefs
entityType
entityId
title/subtitle
rank optional
primaryMetrics
secondaryMetrics
dimensions
priceBand optional
keyword optional
warnings
evidenceCandidateRefs optional
```

## Guardrail

This report is a shelf interface preview only. It must not include opportunity judgment, business recommendation, score, or final EvidencePack normalization.