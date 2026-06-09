# Scenario Split Policy

How a single opportunity card splits into one or more scenarios in
`execution_blueprint.json`. The split logic lives in
`scripts/build_execution_blueprint.py` (`decide_scenarios`); this doc is
the contract that script must obey, and what reviewers grade against.

## 状态机（一个 opportunity → N 个 scenario）

```text
                +--------------------------------------+
                | input: ranked_card + crossStagePatterns |
                |        + shelfFitSignals + demandSignals  |
                |        + visualPromises                  |
                +-------------------+------------------+---+
                                    |
              +---------------------+---------------------+
              |                     |                     |
              v                     v                     v
     [shelf_side eligible?]   [content_side eligible?]   [neither?]
              |                     |                     |
   crossStagePatterns ⊇       crossStagePatterns ⊇        emit single
   { demand_shelf_fit          { full_chain_thread         content_side
     full_chain_thread          demand_trend_alignment     scenario as
     trend_shelf_commercial     demand_visual_alignment }  fallback +
     visual_shelf_consistency } AND demandSignals ≥ 1     gapType=
   AND shelfFitSignals ≥ 1     AND visualPromises ≥ 1     side_routing_empty
              |                     |
              v                     v
   produce shelf_side scenario   produce content_side scenario
```

## 切分规则汇总

```text
sideRouting.shelfSide=true     当 shelfFitSignals 至少有一条 ownShelfFit ∈
                               { strong, medium }，并且 score_gate 非 reject
sideRouting.contentSide=true   当 demandSignals 至少有一条 strength=strong/medium，
                               并且 visualPromises 至少有一条 confidence ≥ medium
sideRouting 全 false           只产 1 个 fallback content_side scenario，并写
                               materialGaps.gapType=side_routing_empty
```

## 多场景切片维度（同一 side 内部的 sliceKey）

```text
audience    crossStagePatterns 含 demand_visual_alignment 且 demandSignals
            按 customer 字段聚类 ≥ 2 个明显人群
scene       demandSignals.scenario 字段聚类 ≥ 2 个明显场景
sku         shelfFitSignals.skuFit 字段携带多个独立 SKU 候选
priceBand   shelfFitSignals.priceBandFit 含 ≥ 2 个 band 命中

切片优先级       audience > scene > priceBand > sku
切片产物上限     shelf_side ≤ 3 个 / content_side ≤ 4 个；超出走 materialGaps.gapType=over_split
缺省切片         不切；scenarioId = <opportunityId>_<side>
```

## 命名约定

```text
单切片     <opportunityId>_<side>                                 e.g. opp_001_shelf_side
多切片     <opportunityId>_<side>__<sliceType>__<sliceKey>        e.g. opp_001_content_side__audience__busy_mom
```

注：当前 build 脚本只产单切片版本；多切片切分由后续迭代承接，但 scenarioId 命名空间已预留双下划线分隔符。

## 路由结果与 materialGaps 联动

```text
shelf_side 跳过      materialGaps += { gapType=shelf_signal_unresolved,
                                       sourceRef=primary shelfFitSignal.signalId,
                                       severity=high }
content_side 跳过    materialGaps += { gapType=visual_signal_unresolved,
                                       sourceRef=primary visualPromise.promiseId,
                                       severity=medium }
两侧都跳过           qualityEval.overallPass=false 并把 issues 写明
```

## 跨品类适用性

```text
品类      典型 sideRouting 模式
假发      shelf_side 强 + content_side 强（评论与种草同时强）
小家电    shelf_side 强 + content_side 中（更依赖货架转化）
快消      content_side 强 + shelf_side 中（前期靠种草，后续靠货架补位）
工业品    shelf_side 强 + content_side 弱（rule-based fallback）
```

## 与上下游 skill 的契约

```text
score-gate          只读 rankedOpportunityCards[] 的 scoreBand / recommendedPath
                    决定 sideRouting，不重算分数
expression layer    把每个 scenario 视为一个独立渲染单元；同一 opportunity
                    多个 scenario 之间的文案不做 dedup（这是切片的本意）
action-plan handoff 按 (opportunityId, scenarioId) 维度生成 executionHandoffs[]
```

## 验收

```text
[ ] 每个 high/medium scoreBand 的 opportunity 至少出 1 个 scenario
[ ] 每个 scenario.scenarioId 满足 strategy_enum.md 的正则
[ ] sideRouting.shelfSide=false ⇒ 该 opportunity 没有 scenarioType=shelf_side 的 scenario
[ ] sideRouting.contentSide=false ⇒ 同理（除 fallback 情形）
[ ] sideRouting 全 false ⇒ exactly one fallback scenario + materialGaps.gapType=side_routing_empty
[ ] sliceKey 切片产物数量未超上限
```