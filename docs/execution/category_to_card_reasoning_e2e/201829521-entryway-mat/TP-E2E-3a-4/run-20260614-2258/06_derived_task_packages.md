# Derived Task Packages

## TP-E2E-3d：Own/Competitor Proof Gap Binder

优先级：P1 blocking for formal opportunity promotion

来源：`TP-E2E-3a-4` gate 结果显示所有场景均卡在自有/竞品证明与对象边界。

目标：

- 把 `dim_ind_goods_m` 的租户商品池、自有商品 ID、店铺/品牌边界映射为 `ownCoverageFindings`。
- 对竞品/热销商品生成防滑、吸水、尺寸、门缝高度、耐磨、易清洁等证明表达拆解。
- 输出可被 gate 消费的 `ownCoverageFindings` 和 `supplyCarryGap` refs。

验收：

- `ownFeasibility.status = pass` 的场景比例提升。
- `supplyCarryGap.status = pass` 且有竞品/自有证明拆解 refs。
- 不把货架热度或关键词代理升级为 direct demand。
