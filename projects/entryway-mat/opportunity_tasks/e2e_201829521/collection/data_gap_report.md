# E2E-2 Data Gap Report：入户地垫 / 201829521

生成时间：2026-06-12T21:38:00+08:00

## 结论

`TP-E2E-2f` 后已按上一完整周 `2026-06-01~2026-06-07` 重跑 DataAPI v2 runner。当前不是“全量失败”，而是 `partial`：

```text
6/7 tools executed successfully; 1 gap(s) recorded.
```

> 2026-06-12 21:38 更新：周热销 `weekly_top_goods` 已从旧口径 0 行恢复为 300 行，说明 latest completed week 口径有效。当前唯一失败项是周增速 `weekly_speed_goods`，失败发生在 JSON 解析前，runner 已补充非 JSON 响应诊断；需要再重跑一次以捕获响应状态、Content-Type 和响应片段。

关键结果：

- `monthly_top_goods` 成功，300 行。
- `monthly_speed_goods` 成功，383 行。
- `weekly_top_goods` 成功，300 行。
- `price_band_summary` 成功，6 行。
- `industry_keywords_7d` 成功但真实返回空，0 行。
- `price_band_goods` 成功，已保留 48 个 raw 文件，合计 1508 行；开放价格带使用 `max_price=99999` 作为 API ceiling。
- `weekly_speed_goods` 当前失败，错误为 `Expecting value: line 1 column 1 (char 0)`；说明接口返回不是可解析 JSON 或为空响应。runner 已补非 JSON 响应诊断，需要重跑捕获响应摘要。

因此，货架侧已经有一批可检查的真实 raw，但 E2E-3 仍不建议直接放行：周增速 endpoint 还需要定位，内容侧 XHS/DY raw 也尚未执行。

## DataAPI Runner 状态

| 指标 | 当前值 |
|---|---:|
| `categoryTreeCategoryValidated` | true |
| `shelfEndpointFamilyValid` | true |
| `dataApiEndpointFamilyValid` | true |
| `dataApiHeaderAuthPresent` | true |
| `rawSecretLeakageCount` | 0 |
| `dataApiRawFileCount` | 53 |
| `configuredToolCoverageRate` | 0.8571 |
| `unsupportedConfiguredToolCount` | 0 |
| `catalogTraceCoverageRate` | 1.0 |

## 本轮 Tool 执行结果

| 工具 | endpoint | 状态 | rows | 当前判断 |
|---|---|---:|---:|---|
| monthly_top_goods | `ads_ind_trade_category_goods_m` | success | 300 | 可进入后续货架事实层 |
| monthly_speed_goods | `ads_ind_sycm_speed_category_goods_m` | success | 383 | 可进入后续货架事实层 |
| weekly_top_goods | `ads_ind_trade_category_goods_w` | success | 300 | latest completed week 口径可用 |
| weekly_speed_goods | `ads_ind_sycm_category_speed_goods_w` | failed | 0 | 非 JSON/空响应；runner 已补响应摘要诊断，需重跑 |
| price_band_summary | `ads_price_range_rank_m` | success | 6 | 可作为 price-band goods 依赖 |
| industry_keywords_7d | `ads_industry_keywords_7d` | success | 0 | API 成功返回空，不是 runner 失败 |
| price_band_goods | `ads_goods_price_range_rank_m_cust_price` | success | 1508 | 已保留 48 个 raw 文件 |

## recordCount=0 分类

| 类型 | 工具/文件 | 是否是问题 | 说明 |
|---|---|---|---|
| 旧口径空结果 | `weekly_top_goods` | 已修正 | 当前未完成周 `2026-06-08` 返回空；改为上一完整周后返回 300 行。 |
| 成功空结果 | `industry_keywords_7d` | 不一定 | API 返回 `code=200`、`totalNum=0`、`result=[]`。可能是该类目近 7 天无关键词数据或日期口径不匹配。 |
| 接口失败 | `weekly_speed_goods` | 是 | endpoint 返回非 JSON/空响应；需要捕获响应摘要判断是网关、接口错误还是参数不被接受。 |
| 部分成功被误记 0 | `price_band_goods` | 已修正 | 之前后续失败导致整组记 0；当前 manifest 保留 1508 行和 48 个 raw 文件。 |
| 组合真实为空 | 部分 `price_band_goods_*` 文件 | 不一定 | 比如某些价格带 × 关键词组合真实无商品，单文件 0 行是正常信号。 |

## 必采关键词覆盖

| 关键词 | XHS raw | DY raw | 说明 |
|---|---:|---:|---|
| 入户地垫 | 0 | 0 | 内容采集本轮未执行 |
| 防滑地垫 | 0 | 0 | 内容采集本轮未执行 |
| 吸水地垫 | 0 | 0 | 内容采集本轮未执行 |
| 门口地垫 | 0 | 0 | 内容采集本轮未执行 |

`mustCollectKeywordRawCoverageRate = 0.0`，内容侧指标未达标。

## 建议重跑

runner 已补两个修复：

- `weekly_speed_goods` 响应支持 GB18030 fallback。
- `price_band_goods` 部分成功会保留真实 raw 和 fileBreakdown，不再被后续失败抹成 0。

建议重跑：

```bash
PYTHONDONTWRITEBYTECODE=1 content-os/.venv/bin/python \
  skills/core/shelf-market-intelligence/scripts/run_shelf_collection.py \
  --artifact-root projects/entryway-mat/opportunity_tasks/e2e_201829521 \
  --collection-plan projects/entryway-mat/opportunity_tasks/e2e_201829521/shelf/shelf_collection_plan_dataapi_v2.json \
  --timeout-sec 45
```

重跑后重点看：

```text
weekly_speed_goods.status
weekly_speed_goods.recordCount
price_band_goods.status
price_band_goods.recordCount
price_band_goods.fileBreakdown
```

## 对后续链路的影响

- 已成功的月热销、月增速、价格带 summary 和部分 price-band goods 可以作为货架 raw 检查样本。
- 进入 EvidencePack 前，建议先补跑失败/部分失败 tool，避免机会卡只覆盖月度热销和部分价格带。
- 内容侧 XHS/DY raw 尚未执行，仍不能形成内容侧需求证据。
