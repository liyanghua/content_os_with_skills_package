# Next Steps

建议进入 `G70-5: Action-Specific Evidence Tightening`。

优先处理：

1. 将 action target refs 拆成：
   - `ownProductTargets`
   - `contentAssetTargets`
   - `benchmarkTargets`
   - `referenceEvidence`
2. 把 proof gap refs 从 targetProducts 中移出，避免 proof gap 文本被渲染成商品。
3. 为三张动作卡绑定不同 evidence roles：
   - `link_fission`：SKU/链接组、分流依据、词价图人场性变量、转化指标。
   - `title_optimizer`：自有标题、竞品标题、搜索词、需求词 gap。
   - `content_script`：场景笔记、评论原话、内容 hook、镜头证明、CTA 行为。
4. action rationale 只能来自 `actionEvidenceBundle.actionSpecificEvidenceRefs`，不能复制 opportunity summary。
5. 目标指标：
   - `visibleActionCardsWithSpecificCauseAnalysis >= 3`
   - `actionSpecificityRate >= 0.85`
   - `actionEvidenceOverlapRate <= 0.10`

本轮请审核后再继续。
