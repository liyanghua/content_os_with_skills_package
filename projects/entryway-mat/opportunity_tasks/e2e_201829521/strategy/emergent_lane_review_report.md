# Emergent Lane Review Report

本报告只展示数据驱动的候选赛道，不会自动覆盖稳定 lane taxonomy。

## Quality

- 候选数：10
- Trace 覆盖：1.0
- Direct 支撑比例：0.2
- Proxy-only 候选数：5
- 人工审核要求比例：1.0
- 旧类目词泄露：0

## Candidates

| ID | Type | Label | Boundary | Relation | Confidence |
|---|---|---|---|---|---|
| emergent_lane_001 | problemLane | 购买入口/链接询问需求 | direct_supported | rename | 0.74 |
| emergent_lane_002 | problemLane | 油问题/顾虑 | context_only | new | 0.56 |
| emergent_lane_003 | problemLane | 贵问题/顾虑 | context_only | new | 0.56 |
| emergent_lane_004 | problemLane | 退问题/顾虑 | context_only | new | 0.56 |
| emergent_lane_005 | problemLane | 色差问题/顾虑 | direct_supported | new | 0.74 |
| emergent_lane_006 | scenarioLane | 关键词代理：入户地垫 | proxy_only | merge | 0.45 |
| emergent_lane_007 | scenarioLane | 关键词代理：门口地垫 | proxy_only | merge | 0.45 |
| emergent_lane_008 | scenarioLane | 关键词代理：玄关地垫 | proxy_only | merge | 0.45 |
| emergent_lane_009 | problemLane | 关键词代理：防滑地垫 | proxy_only | merge | 0.45 |
| emergent_lane_010 | problemLane | 关键词代理：可裁剪地垫 | proxy_only | merge | 0.45 |

## Merge Suggestions

- `emergent_lane_001` 购买入口/链接询问需求 → 家用入户/玄关人群
- `emergent_lane_006` 关键词代理：入户地垫 → 家用入户/玄关人群
- `emergent_lane_007` 关键词代理：门口地垫 → 家用入户/玄关人群
- `emergent_lane_008` 关键词代理：玄关地垫 → 家用入户/玄关人群
- `emergent_lane_009` 关键词代理：防滑地垫 → 防滑安全问题
- `emergent_lane_010` 关键词代理：可裁剪地垫 → 可裁剪/尺寸适配
