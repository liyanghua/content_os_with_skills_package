# 05 Next Steps

## Recommended Next Step

进入 TP-P1-4：`insight_findings` 产物。

## Why

TP-P1-3 已经把 persona 从旁路收口到 EvidencePack；下一步需要把 normalized matrix 中的事实转成机器可读 findings，尤其是：

- demand concentrations
- audience distributions
- scenario preferences
- purchase barriers
- negative expression findings
- keyword demand signals
- shelf/competitive/own coverage findings

## Suggested TP-P1-4 Focus

- 不直接读取 raw/persona artifacts。
- 只消费 `insight/normalized_fact_matrix.json`。
- persona 的 TF/IDF、用户数、笔记数、互动量进入 audience/scenario/barrier findings。
- keyword/shelf 仍保持 proxy，不进入 direct demand。
- 负向评论和 persona negative stats 要进入 `purchaseBarriers / negativeExpressionFindings`。

## Hold For Review

按用户要求，本轮 TP-P1-3 完成后停止，不继续实施 TP-P1-4，等待人工审核。
