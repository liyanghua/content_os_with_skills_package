# 06 Derived Task Packages

## Derived Packages

| Task ID | Title | Priority | Blocking | Source |
|---|---|---|---|---|
| TP-P1-3a | Persona per-lane expansion | P2 | no | 当前 persona 一 segment 拆三 block；后续如要按每个 coreNeed/scene/barrier 单独追踪，可扩展 |
| TP-P1-4-persona-tfidf | Consume persona TF/IDF in insight findings | P1 | yes for richer findings | TP-P1-4 需要消费 `dimensionDistributions` |
| TP-P1-5-persona-summary | Business brief persona summary | P2 | no | 等 opportunity vectors 使用 persona findings 后再进入表达 |

## Notes

这些派生任务不阻塞 TP-P1-4 的开始。当前 EvidencePack 已经保留 persona 的 `dimensionDistributions` 和样本统计，TP-P1-4 可以先直接读取 normalized fact row 中的 facts。
