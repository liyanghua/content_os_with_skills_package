# G70-5 Gap To Target

## G70-5 Status

`passed`

本轮动作卡质量目标已达成。

## Full Goal Remaining Gaps

完整 active goal 尚未完成，原因是 L2 报告仍有非 G70-5 范围内失败：

- `inputFreshnessPass=false`
- `staleArtifactCount=40`
- `briefQuality.actionCardCount=0`
- `briefQuality.productCardCount=0`
- `briefQuality.allActionsHaveStatus=0.0`

## Interpretation

- `actionExecutability` 已正确读取 `action_quality_report`，且动作质量指标已达标。
- `briefQuality` 仍未识别 E2E `business_brief.json.actionCards[]` schema，所以错误报告 action card 为 0。
- freshness 仍受上游 persona、lane、score gate、static config lineage 影响，需要 G70-6 单独处理。

## Non-Blocking Quality Notes

- 当前正式机会数量为 10，目标只要求至少 1 个，但后续应优化机会去重和 score spread。
- 自有商品 label 仍多为 goodsId，后续可通过 `/get_sku_info_pro` 或 DataAPI 详情补齐业务可读标题。

