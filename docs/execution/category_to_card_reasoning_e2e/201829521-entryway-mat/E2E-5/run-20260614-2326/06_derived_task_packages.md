# E2E-5 Derived Task Packages

## TP-E2E-5a：Export Lineage Completeness Uplift

优先级：P2 non-blocking

来源：E2E-5 manifest 显示部分 strategy/Markdown artifacts 的 `lineageAvailable=false`。当前 sourceRef 覆盖已达标，但后续 open_llm_wiki 编译如果要解释 profile 和 Markdown summary 的来源，最好补齐这些 artifact 的 lineage 或 export-side lineage wrapper。

范围：

- 为 `strategy/category_profile.json`、`strategy/trigger_keyword_plan.json` 增加稳定 lineage。
- 对 Markdown 导出物保留对应 JSON artifact sourceRef。
- export manifest 增加 `lineageCoverageRate` 诊断，不把 Markdown 缺 lineage 当作 export failure。

验收：

- `lineageCoverageRate` 可计算。
- `content_os_export_manifest.json` 能区分 JSON lineage、Markdown sourceRef 和 wrapper lineage。
- 不改变业务机会分、gate decision 或 action readiness。

## Carried Forward

以下任务来自前序 run，E2E-5 继续保留：

- `TP-E2E-4a：Raw Trace Coverage Uplift`
- `TP-E2E-3d：Own/Competitor Proof Gap Binder`
- `TP-E2E-3i：Action-specific Evidence Tightening`
