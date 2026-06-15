# G70-5 Next Steps

## Recommended Next Task

进入 `G70-6: L2 Adapter and Freshness Reconciliation`。

## G70-6 Focus

1. 让 L2 `briefQuality` 识别 E2E brief schema：
   - `business_brief.json.actionCards[]`
   - `targetProducts[]`
   - `contentAssetTargets[]`
   - `referenceEvidence[]`
   - `actionReadiness / actionSpecificityStatus`
2. 让 L2 action metrics 对齐 `action_quality_report.json.metrics`。
3. 处理或分类 freshness：
   - generated artifact staleness 应通过重建解决。
   - static config missing lineage 应明确为 config gap 或补 lineage。

## Stop Point

本轮按用户要求停在 G70-5 后等待审核，不继续 G70-6。

