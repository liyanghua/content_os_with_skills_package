# Gap Type Labels（机会洞察链统一缺口枚举）

`gap_type_labels.json` 是 opportunity-blueprint 推理链里 `materialGaps[].gapType`
的唯一允许集与人读标签来源。

## 设计约束

- 推理产物（`execution_blueprint.json`、`opportunity_action_plan.json`）只携带
  `gapType` + 中性指针（`sourceRef` / `missingFieldPath` / `expectedSignalIds` /
  `evidenceOverlap` / `severity`），不写任何中文 `description`。
- 需要人读文案的渲染层（action-plan 的 markdown、未来的 `opportunity-expression`）
  必须通过本表把 `gapType` 解析成 `zh` / `en`，不得在代码里直写中文字面量。
- `scope = opportunity-blueprint`。其它 skill（`evidence-pack`、`data-collection`、
  `collection-visualization`）各自的 `gapType` 是私有命名空间，不归本表管辖。

## 允许集（14 项）

```text
demand_signal_unresolved              需求信号未能绑定证据链            high
visual_signal_unresolved              视觉承诺信号未能绑定证据链        high
shelf_signal_unresolved               货架适配信号未能绑定证据链        high
visual_proof_missing                  视觉承诺缺可验证证据素材          high
shelf_sku_missing                     缺自有 SKU 承接需求方向           high
demand_evidence_coverage_gap          需求证据覆盖不足，降级不阻断      medium
side_routing_empty                    两侧路由均未命中，仅 fallback     high
over_split                            切片超 side 上限，已截断          medium
link_fission_dimensions_insufficient  链路裂变维度不足 2 个             medium
visual_expression_policy_missing      三层 visual policy 全空           medium
render_map_missing                    枚举键不在 render-map 允许集      medium
gate_rejected                         score-gate 拒绝，仅记 gap         high
trend_signal_unresolved               趋势信号未能绑定证据链            medium
metric_trace_missing                  指标矩阵无可溯源指标组            medium
```

## severity 用法

- `severityHint` 是该 gapType 的默认建议级别；具体 gap 实例的 `severity` 由
  build 脚本按上下文写入，可覆盖 hint。
- 下游排序（如 `materialGapsRollup`）以实例 `severity` 为准，hint 仅作缺省。

## 扩展规范

- 新增 gapType 必须先在本表登记 `zh` / `en` / `severityHint`，再允许 build
  脚本发射；validator 会拒绝未登记的 `gapType`。
- 命名遵循蛇形小写，语义可归并的旧名走合并而非新增，避免枚举膨胀。
- 历史合并记录：`demand_missing_desired_outcome → demand_signal_unresolved`、
  `visual_no_consistent_promise → visual_signal_unresolved`、
  `shelf_no_own_product → shelf_signal_unresolved`、
  `visual_proof → visual_proof_missing`、`shelf_sku → shelf_sku_missing`。