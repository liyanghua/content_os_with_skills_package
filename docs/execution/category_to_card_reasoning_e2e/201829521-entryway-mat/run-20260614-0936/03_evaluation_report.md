# Evaluation Report

## 当前 probe 摘要

| 指标 | 当前值 | 判定 |
|---|---:|---|
| `candidateEndpointCount` | 34 | runner 正常枚举 |
| `availableEndpointCount` | 0 | invalid：沙箱网络失败 |
| `apiErrorEndpointCount` | 34 | invalid：沙箱网络失败 |
| `ownGoodsSeedResolved` | true | 来自历史 `dim_ind_goods_m` raw，不代表本轮 live 成功 |
| `ownGoodsSeedSource` | `dataapi.shelf.dim_ind_goods_m` | seed 解析逻辑正常 |
| `ownGoodsMarketGoodsMixingCount` | 1 | 需要后续边界确认；当前 own seed 与 market sample 有重叠 |
| `rawSecretLeakageCount` | 0 | pass |

## 关键 endpoint 当前状态

| endpoint | 当前状态 | 说明 |
|---|---|---|
| `dataapi.shelf.dim_ind_goods_m` | `api_error` | 沙箱网络 `Operation not permitted` |
| `dataapi.shelf.agent_goods_id_fact_item_summary_d` | `api_error` | 沙箱网络 `Operation not permitted` |

## 结论

本轮 live 验收未完成，状态为 `blocked`。阻塞条件是 Codex 当前会话无法访问外部 DataAPI 网络，不是接口参数或业务数据结论。

