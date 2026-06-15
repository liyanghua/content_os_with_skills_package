# Gap To Target

## 当前差距

- 尚未执行 live DataAPI keyword collection，因此真实 `keyword/raw_keyword_manifest.json`、真实 `keyword/raw/*.json`、真实 `trigger_keyword_ranking_report.md` 尚未生成。
- 当前指标是 synthetic contract 指标，不代表 `入户地垫 / 201829521` 的接口真实返回质量。
- `bluekeyword/trend` 和 `blue_keyword_relation` 的真实日期窗口、权限和入参兼容性仍需 live run 验收。

## 风险

- live DataAPI 运行可能受网络、权限、日期窗口或接口空数据影响。
- `industry_keywords_7d` 已知可能为空，本 TP 必须把它视为 gap，而不是 blocking failure。
- 如果 live run 后 `mustCollectKeywords` 仍无指标，后续 E2E 只能把这些词作为内容采集入口，不能作为关键词强指标。
