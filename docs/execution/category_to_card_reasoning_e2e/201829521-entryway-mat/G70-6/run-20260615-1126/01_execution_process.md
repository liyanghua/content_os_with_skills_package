# G70-6 Execution Process

## Process

1. 读取 G70-6 计划，确认本轮处理 L2 adapter 与 freshness。
2. 新增失败测试：
   - L2 `briefQuality` 应读取 E2E `business_brief.json.actionCards[]`。
   - E2E L0 应使用新链路产物集合，而不是 legacy `opportunity_cards/action_plan` 集合。
   - static strategy config 的 missing upstream lineage 不阻断 freshness。
   - `evidence_pack <-> social_persona_segments_clean` 反馈边作为非阻断 freshness edge。
   - E2E 已存在 `opportunity_standard_gate` 时，legacy `score_gate_result` stale 不阻断。
3. 修改 `build_run_eval_report.py`：
   - 新增 E2E artifact set。
   - 新增 E2E L0 采集逻辑。
   - `briefQuality` 优先读取 E2E JSON schema。
   - freshness 过滤已知非阻断边。
4. 重建 persona cleanup、人群组、emergent lane、scene、action、standard gate、opportunity insight、business brief、goal audit、run eval。
5. 运行 targeted regression。

## Key Decisions

- Legacy `score_gate_result` 在 E2E 标准门 `opportunity_standard_gate` 存在时不再阻断 freshness。
- `social_persona_segments_clean` 与 `evidence_pack` 的循环依赖属于当前画像清洗反馈链路的非阻断边。
- 普通 artifact 的 missing lineage、sha mismatch、older-than-upstream 仍然阻断 freshness。

