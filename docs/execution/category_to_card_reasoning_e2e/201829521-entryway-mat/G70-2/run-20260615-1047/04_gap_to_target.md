# Gap To Target

## 已解决

- 机会侧从 `formalOpportunityCount=0` 推进到 `formalOpportunityCount=10`。
- 最高正式机会分从 `0` 推进到 `100`。
- business brief 可见正式机会从 `0` 推进到 `10`。
- `supplyCarryGap` 已从 `partial` 变成 `pass`。
- `reverseEvidenceCount` 从 `0` 变成 `8`。
- 旧假发类目词泄露仍为 `0`。

## 未达成

- `visibleActionCardsWithSpecificCauseAnalysis = 1 / 3`，目标是 `3 / 3`。
- `actionSpecificityRate = 0.3333`，目标是 `>= 0.85`。
- `actionEvidenceOverlapRate = 0.6667`，目标是 `<= 0.10`。

## 原因

G70-2 只把自有/竞品 proof gap 绑定到机会 gate。动作卡仍沿用旧 P2 evidence bundle：

- `title_optimizer` 和 `content_script` 的 action-specific evidence 与 opportunity evidence 重叠。
- 动作依据仍偏“为什么有这个机会”，不是“为什么做这个动作”。
- 部分 targetProducts 把 proof gap 文本渲染成商品对象，需要 G70-5 拆分 target/reference roles。

## 风险

- 当前 10 个正式机会都给到 100 分，说明 supply gap 关闭后 gate 区分度不足。后续 G70-4/G70-5 应考虑 proof strength 和场景差异的分层评分，避免正式机会过多且同质。
- L2 `briefQuality` 仍读旧 brief 结构，报告里会显示 `actionCardCount=0`，需要后续对齐 E2E brief schema。

## 是否阻塞后续

不阻塞进入 G70-5。G70-2 的输入产物已经足够支撑动作卡差异化绑定。
