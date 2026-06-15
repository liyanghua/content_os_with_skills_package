# DataAPI 类目能力 Gap Report

Run: `run-20260612-1439`  
Status: `planned_not_called`

## Summary

E2E-1 已生成 DataAPI 能力矩阵，但未执行真实接口调用。当前所有 DataAPI 指标均不得用于判断需求强度、货架机会或动作 ready。

## Blocking Before E2E-3

- 自有商品边界未确认：不能稳定计算 ownCoverage 和 action targetObjects。
- DataAPI 热销/增速/价格带/评价/问大家未采集：不能形成 shelf evidence、competitor benchmark 或 reverse evidence。

## Non-blocking For E2E-1

- 触发关键词可用 manual bootstrap 先生成计划。
- lane taxonomy 可先以人工草案方式建立。
- proof standard 可先作为 rule/proof requirement，不作为 evidence。

## Required Before E2E-2

- 调用关键词排名或关键词指标接口。
- 调用货架热销/增速/价格带接口。
- 确认 ownBrandNames、ownShopIds、ownGoodsCandidates。
- 确认是否启用社媒人群接口。

## Boundary

DataAPI 社媒人群只能作为 persona/context。关键词、货架排名和热度指标只能作为 proxy，不得直接证明需求成立。
