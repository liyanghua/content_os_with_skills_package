# E2E-3 Task Brief：Content OS P0/P1/P2 正向链路

Task: `E2E-3`

Artifact root: `projects/entryway-mat/opportunity_tasks/e2e_201829521`

目标：基于 E2E-1/E2E-2 已生成的类目配置、货架 raw、关键词 raw、probe manifest 和 shelf evidence candidates，跑通 Content OS 正向链路：

```text
EvidencePack -> normalized_fact_matrix -> insight_findings -> opportunity optimizer
-> score gate -> action evaluation -> business brief -> run eval report
```

本轮边界：

- 不触网重新采集 raw。
- 不伪造 XHS/DY 用户原话、评论、画像或历史笔记。
- proxy-only opportunity 不进入 validated opportunity。
- data_needed / blocked 动作不进入正式行动卡。
- 入户地垫输出不得泄露旧假发/刘海类目词。

目标指标：

| Metric | Target |
|---|---:|
| `oldCategoryTermLeakageCount` | `0` |
| `directDemandFactCount` | 如为 `0`，必须降级为候选/缺口 |
| `validatedOpportunityCount` | 有直接需求证据才允许 `>0` |
| `standaloneActionLeakageCount` | `0` |
| `actionReadyOpportunityRate` | 无 validated opportunity 时允许 `0`，但必须解释 |

本轮结论状态：`partial_pass`。

