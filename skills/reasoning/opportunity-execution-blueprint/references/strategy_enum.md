# Strategy Enum Allow-list (per blueprint field)

This file describes which `visual_expression_render_map.json` keys are
allowed in each blueprint slot. The validator (`scripts/validate_execution_blueprint.py`)
enforces it; the build script (`scripts/build_execution_blueprint.py`) only emits keys
that fall in these buckets.

> 机器源表请见 [shared/visual_expression_render_map.json](../../../shared/visual_expression_render_map.json)。
> Markdown 文件只做人读说明和镜像，不再承担机器解析。
> 品类与租户专属枚举通过 `categories/<id>/visual_taxonomy.override.json` 与
> `tenants/<id>/overrides/visual_taxonomy.override.json` 注入；本表只列允许出现的前缀域。

## 字段 → 允许枚举前缀

```text
shotList[].shotKey                        shot_*
detailPageBlocks[].moduleKey              detail_block_*
contentVariants[].hookPatternKey          hook_*
contentVariants[].sceneKey                scene_*
contentVariants[].voiceKey                voice_*
renderEnums.languageRegister              register_*
renderEnums.hookPatterns[]                hook_*
renderEnums.mustAvoidPhrases[]            claim_* / forbidden_*
linkFissionHints.recommendedDimensions[].dimensionKey  dim_*
shelfRepair.directives[].directiveType    sku_differentiation | price_band_hold |
                                          review_seeding | main_image_replace
                                          (枚举内置，不走 render-map)
materialGaps[].gapType                    内置枚举（见 shared/gap_type_labels.json）
```

## materialGaps[].gapType 内置枚举

`materialGaps[].gapType` 的唯一允许集与人读标签来源是
[shared/gap_type_labels.json](../../../shared/gap_type_labels.json)
（说明见 [shared/gap_type_labels.md](../../../shared/gap_type_labels.md)）。
validator 加载该表，拒绝任何不在允许集内的 `gapType`。

```text
demand_signal_unresolved
visual_signal_unresolved
shelf_signal_unresolved
visual_proof_missing
shelf_sku_missing
side_routing_empty
over_split
link_fission_dimensions_insufficient
visual_expression_policy_missing
render_map_missing
gate_rejected
```

reasoning 产物只携带 `gapType` + 中性指针（`sourceRef` / `missingFieldPath` /
`expectedSignalIds` / `evidenceOverlap` / `severity`），不写中文 `description`；
人话文案由下游渲染层按 `gapType` 查 shared 表得到。

render-map 缺键统一归为 `gapType=render_map_missing`，不阻塞写入但 validator 记 issue。

## 字段 → 推荐 default

```text
firstScreen.headlinePtr                source = demand_signals.desiredOutcome 优先；
                                       否则 demand_signals.painOrJob
firstScreen.sublinePtr                 shelf_fit_report.proofPoint / priceBandFit
firstScreen.objectionHookPtr           demand_signals.topFear / objections[0]
shotList                               按 visualExpressionPolicy.shelfSide.video.mustShow ∪
                                       visualExpressionPolicy.contentSide.videoStoryboard.mustShow
detailPageBlocks                       按 visualExpressionPolicy.shelfSide.detailPage.modules 顺序；
                                       缺省走 4-block 序列
                                       (selling_proof → material_struct → objection_q → review_proof)
contentVariants                        至少 2 条：v_primary（pain_resonance）+ v_before_after
linkFissionHints.recommendedDimensions 按 client_opportunity_policy.linkSplitMethod.dimensions
                                       的 evidenceCoverage 过滤；不足 2 个走 materialGaps
```

## 验证用例

```text
[ ] 每个 scenarioId 满足 ^[a-zA-Z0-9_]+_(shelf_side|content_side)$
[ ] 每个 shotKey 命中 render-map（行业默认 ∪ category override ∪ tenant override）
[ ] 每个 moduleKey 命中 render-map detail_block_* 子集
[ ] 每个 dimensionKey 命中 render-map dim_* 子集
[ ] 每个 hookPatternKey / sceneKey / voiceKey 命中各自子集
[ ] 每个 sourceRef / sourceRefs[] 能在对应上游产物里反查到
[ ] qualityEval.overallPass=true ⇔ issues=[]
```

## 跨品类扩展示例

```text
新品类要新增 shot_*：
  categories/<id>/visual_taxonomy.override.json
  {
    "entries": [
      { "key": "shot_kitchen_steam_close", "label": "厨房蒸汽特写", "scope": "shot" }
    ]
  }
  resolver 把 entries 合并进允许集合，验证器自动放行。

不允许：
  在 build_execution_blueprint.py 或 expression skill 里直写 "shot_kitchen_steam_close"
  字面量；任何品类专用键必须先登记。
```
