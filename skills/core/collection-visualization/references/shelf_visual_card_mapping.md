# Shelf Visual Card Mapping

## Purpose

`collection-visualization` can render shelf interface outputs into review cards before the data enters EvidencePack.

This layer is for readable verification only:

```text
Sky Tree raw response -> interface group -> shelf visual cards -> static dashboard
```

It does not call APIs, normalize evidence, create final business conclusions, or produce recommendations.

## Interface Groups

| Interface | Display | Entity type | Raw files |
| --- | --- | --- | --- |
| `sky_tree.market.monthly_top_goods` | 月热销商品 | `product` | `shelf/raw/monthly_top_goods.json` |
| `sky_tree.market.monthly_speed_goods` | 月增速商品 | `product` | `shelf/raw/monthly_speed_goods.json` |
| `sky_tree.market.weekly_top_goods` | 周热销商品 | `product` | `shelf/raw/weekly_top_goods.json` |
| `sky_tree.market.weekly_speed_goods` | 周增速商品 | `product` | `shelf/raw/weekly_speed_goods.json` |
| `sky_tree.market.price_band_summary` | 价格带概览 | `priceBand` | `shelf/raw/price_band_summary.json` |
| `sky_tree.market.price_band_goods` | 价格带商品 | `product` | `shelf/raw/price_band_goods_*.json` |
| `sky_tree.self.goods_list` | 自有商品列表 | `ownProduct` | `shelf/raw/own_goods.json` |
| `sky_tree.self.goods_metrics_nd` | 自有商品多日指标 | `ownProductMetric` | `shelf/raw/own_goods_metrics_nd.json` |

`price_band_goods` is one interface group even when it expands to many files by price band and keyword.

## Raw Response Contract

```text
root.code
root.msg
root.data.pageNum optional
root.data.pageSize optional
root.data.totalNum optional
root.data.result[]
```

If `data.result` is missing or not a list, the renderer keeps the interface group and records a warning.

## Card Contract

```text
cardId
taskId
domain: shelf
interfaceName
interfaceDisplayName
rawFile
rawRefs[]
entityType
entityId
title
subtitle
rank optional
primaryMetrics[]
secondaryMetrics[]
dimensions
priceBand optional
keyword optional
warnings[]
evidenceCandidateRefs[] optional
```

## Warning Rules

The renderer should preserve checkable warnings:

```text
raw_file_missing
empty_result:<rawPath>
non_200_code:<rawPath>:<code>
missing_field:<field>
unrecognized_interface
```

## Guardrails

- Do not invent missing fields.
- Do not mutate raw files.
- Do not call Sky Tree endpoints.
- Do not turn cards into opportunity, insight, recommendation, or score outputs.
- Keep `tenantId` and `userId` as presence flags in visualization summary unless raw evidence already requires sourceRef-level traceability.