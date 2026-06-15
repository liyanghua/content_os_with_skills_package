# Gap To Target

Status: `partial_pass`

## Closed Gaps

- `dim_ind_goods_m` 自有商品池已经进入 EvidencePack。
- `ownCoverageFacts` 从 `0` 提升到 `2`。
- 同一自有 `goodsId` 被排除出 competitor 分组，排除数为 `9`。
- action candidate 目标对象已经绑定真实自有商品：`896924077268`、`983239253951`。

## Remaining Gaps

### G1: live top300 raw 未刷新

采集计划已经切到 `/data/ads_rpt_category_top300_analysis`，但本轮 live 网络执行被环境授权层拦截，未生成新的 top300 raw。当前下游重建仍基于已有本地 raw。

Impact:

- 代码与计划层已就绪。
- 真实 top300 数据质量仍需用户本地重新跑采集命令确认。

### G2: business brief 仍无正式机会

`opportunity_standard_gate.json` 显示：

- `opportunityCandidateCount = 0`
- `dataNeededCount = 10`

Impact:

- TP-E2E-3d 只解决对象证明绑定，不负责放宽机会标准。
- 这说明当前候选在“已验证需求 × 增长趋势 × 供给缺口 × 我方可执行 × 可验证动作”标准下仍未成为正式机会。

### G3: action-specific evidence 仍弱

Action quality:

- `actionSpecificityRate = 0.3333`
- `actionEvidenceOverlapRate = 0.6667`

虽然 target objects 已有自有商品，但 action evidence 仍混入内容笔记和机会依据，说明动作专属依据还没有收紧。

Impact:

- 进入 `TP-E2E-3i：Action-specific Evidence Tightening`。

### G4: 自有经营反向证据仍缺

当前 `reverseEvidenceFacts = 0`。自有商品池能证明“有对象可承接”，但还没有评价、退款、详情页、客服咨询、转化弱项等反向证据。

Impact:

- 机会扣减和动作边界仍不够强。
